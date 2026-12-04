#!/usr/bin/env python3
# Music popup for the waybar mpris module, styled like the swaync control center:
# cover art, title/artist, a cava visualizer, progress (click or drag to seek) and
# previous / play-pause / next. Follows whichever MPRIS player is active (Spotify,
# Firefox, mpv...) through playerctl's GObject API, so it updates live.
# Same layer-shell setup as calendar-panel.py: a transparent layer behind it closes it
# on any click outside, and running it again while open closes it (waybar toggle).
# Opens aligned with the waybar music module, and only when some player exists;
# closes by itself when the last player quits.
# Keys: Space play/pause, ←/h previous, →/l next, Esc close.
# Needs libgtk4-layer-shell preloaded and cava on PATH (the Nix wrapper sets both).

import ctypes
import hashlib
import json
import os
import signal
import subprocess
import threading
import urllib.parse
import urllib.request

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("Playerctl", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Playerctl  # noqa: E402
from gi.repository import Gtk4LayerShell as LayerShell  # noqa: E402

APP_ID = "dev.diego.MediaPanel"
WIDTH = 400
ART_SIZE = 104
BARS = 32
CACHE = os.path.join(GLib.get_user_cache_dir(), "media-panel")

# Where the waybar music module starts: after the launcher and the workspace dots,
# measured from the bar (dotfiles/waybar/style.css). Adjust if the bar layout changes.
BAR_MUSIC_X = 66   # left edge of the music module with no workspace dots
WORKSPACE_DOT = 32  # width of each workspace button


def music_module_x():
    """Left edge of the music module on the focused output (it moves with the dots)."""
    def niri(*args):
        out = subprocess.run(["niri", "msg", "-j", *args], capture_output=True, text=True)
        return json.loads(out.stdout)
    try:
        output = niri("focused-output")["name"]
        dots = sum(1 for w in niri("workspaces") if w["output"] == output)
    except (OSError, ValueError, KeyError, TypeError):
        return 8
    return BAR_MUSIC_X + WORKSPACE_DOT * dots

# Colors (@accent, @surface...) come from the active theme, see dotfiles/themes/theme.py.
# Read on every start; theme.py closes the panel when switching so it reopens recolored.
THEME_CSS = os.path.expanduser("~/myNixOS/dotfiles/themes/current/colors.css")


def theme_css():
    try:
        with open(THEME_CSS) as f:
            return f.read()
    except OSError:
        return ""


CSS = """
* {
  font-family: "JetBrainsMono Nerd Font";
  color: @fg;
}

window.cover, window.panel { background: transparent; }

.control-center {
  background: alpha(@surface, 0.94);
  border: 1px solid alpha(@accent, 0.35);
  border-radius: 10px;
  padding: 8px;
}

.title { margin: 8px; padding: 8px; }
.title > label.heading { color: @accent; font-weight: bold; font-size: 1.5rem; }
.player {
  font-size: 12px;
  color: @muted;
  border: 1px solid alpha(@accent, 0.2);
  border-radius: 10px;
  padding: 2px 10px;
}

.card {
  background: alpha(@surface, 0.95);
  border: 1px solid alpha(@accent, 0.25);
  border-radius: 10px;
  margin: 6px 12px;
  padding: 14px;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.3), 0 1px 3px 1px rgba(0, 0, 0, 0.7);
}

.art {
  border-radius: 8px;
  background: @surface-hover;
  border: 1px solid alpha(@accent, 0.2);
}
.art-fallback { font-size: 44px; color: alpha(@accent, 0.6); }

.song { font-size: 16px; font-weight: bold; color: @accent; }
.artist { font-size: 13px; }
.album { font-size: 12px; color: @muted; }
.empty { font-size: 13px; color: @muted; }

.cava { color: @accent; min-height: 64px; margin-bottom: 10px; }

scale { padding: 0; margin: 0 -2px; }
scale trough {
  background: alpha(@muted, 0.35);
  border-radius: 4px;
  min-height: 5px;
}
scale highlight { background: @accent; border-radius: 4px; }
scale slider {
  background: @accent;
  border: none;
  box-shadow: none;
  min-width: 12px;
  min-height: 12px;
  margin: -4px;
  border-radius: 50%;
}
.time { font-size: 11px; color: @muted; margin-top: 2px; }

.controls { margin-top: 10px; }
.controls button {
  background: transparent;
  border: 1px solid alpha(@accent, 0.2);
  border-radius: 50%;
  box-shadow: none;
  min-width: 42px;
  min-height: 42px;
  padding: 0;
}
.controls button label { font-size: 18px; color: inherit; }
.controls button:hover {
  color: @accent;
  border-color: alpha(@accent, 0.5);
  background: alpha(@accent, 0.08);
}
.controls button.play { background: @accent; border-color: @accent; min-width: 54px; min-height: 54px; }
.controls button.play label { color: @on-accent; font-size: 24px; }
.controls button.play:hover { background: alpha(@accent, 0.85); }
.controls button:disabled { opacity: 0.35; }
"""

ICON_PLAY = "󰐊"
ICON_PAUSE = "󰏤"
ICON_PREV = "󰒮"
ICON_NEXT = "󰒭"
ICON_NOTE = "󰎆"


def fmt(us):
    s = max(0, int(us // 1_000_000))
    h, rest = divmod(s, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def die_with_parent():
    """preexec_fn: cava gets SIGTERM if the panel dies, however it dies."""
    ctypes.CDLL("libc.so.6", use_errno=True).prctl(1, signal.SIGTERM)  # PR_SET_PDEATHSIG


class Cava(Gtk.DrawingArea):
    """Bars from `cava` in raw ascii mode, drawn in the theme accent."""

    def __init__(self):
        super().__init__(hexpand=True)
        self.add_css_class("cava")
        self.bars = [0.0] * BARS
        self.buf = b""
        self.proc = None
        self.set_draw_func(self.draw)
        self.start()

    def start(self):
        conf = os.path.join(GLib.get_user_runtime_dir(), "media-panel-cava.conf")
        with open(conf, "w") as f:
            f.write(
                "[general]\nframerate = 60\nbars = %d\n"
                "[output]\nmethod = raw\nraw_target = /dev/stdout\ndata_format = ascii\n"
                "ascii_max_range = 1000\nbar_delimiter = 59\nframe_delimiter = 10\n"
                "[smoothing]\nnoise_reduction = 70\n" % BARS
            )
        try:
            self.proc = subprocess.Popen(
                ["cava", "-p", conf], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL, preexec_fn=die_with_parent,
            )
        except OSError:
            return
        os.set_blocking(self.proc.stdout.fileno(), False)
        try:
            gi.require_version("GLibUnix", "2.0")
            from gi.repository import GLibUnix
            fd_add = GLibUnix.fd_add_full
        except (ImportError, ValueError):
            fd_add = GLib.unix_fd_add_full
        fd_add(GLib.PRIORITY_DEFAULT, self.proc.stdout.fileno(),
               GLib.IOCondition.IN | GLib.IOCondition.HUP, self.on_data)

    def on_data(self, fd, cond):
        try:
            chunk = os.read(fd, 65536)
        except BlockingIOError:
            return GLib.SOURCE_CONTINUE
        if not chunk:
            return GLib.SOURCE_REMOVE
        self.buf += chunk
        *frames, self.buf = self.buf.split(b"\n")
        if frames:
            values = [v for v in frames[-1].split(b";") if v]
            if len(values) == BARS:
                self.bars = [int(v) / 1000 for v in values]
                self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def draw(self, _area, cr, width, height):
        color = self.get_color()
        gap = 3
        bar_w = (width - gap * (BARS - 1)) / BARS
        radius = min(bar_w / 2, 3)
        for i, v in enumerate(self.bars):
            h = max(2, v * height)
            x, y = i * (bar_w + gap), height - h
            # Rounded top corners
            cr.new_sub_path()
            cr.arc(x + radius, y + radius, radius, 3.1416, 1.5 * 3.1416)
            cr.arc(x + bar_w - radius, y + radius, radius, 1.5 * 3.1416, 0)
            cr.line_to(x + bar_w, height)
            cr.line_to(x, height)
            cr.close_path()
            # Brighter as the bar grows
            cr.set_source_rgba(color.red, color.green, color.blue, 0.35 + 0.65 * v)
            cr.fill()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()


class Cover(Gtk.Window):
    """Fullscreen transparent layer behind the panel: a click anywhere closes it."""

    def __init__(self, app):
        super().__init__(application=app)
        self.add_css_class("cover")
        LayerShell.init_for_window(self)
        LayerShell.set_namespace(self, "media-panel-cover")
        LayerShell.set_layer(self, LayerShell.Layer.TOP)
        LayerShell.set_exclusive_zone(self, -1)
        for edge in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM,
                     LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
            LayerShell.set_anchor(self, edge, True)
        click = Gtk.GestureClick()
        click.connect("released", lambda *_: app.quit())
        self.add_controller(click)
        self.set_child(Gtk.Box())


class Panel(Gtk.Window):
    def __init__(self, app):
        super().__init__(application=app, title="Media")
        self.add_css_class("panel")
        self.set_default_size(WIDTH, -1)

        LayerShell.init_for_window(self)
        LayerShell.set_namespace(self, "media-panel")
        LayerShell.set_layer(self, LayerShell.Layer.OVERLAY)
        # Under the bar, left edge lined up with the music module
        LayerShell.set_anchor(self, LayerShell.Edge.TOP, True)
        LayerShell.set_anchor(self, LayerShell.Edge.LEFT, True)
        LayerShell.set_margin(self, LayerShell.Edge.TOP, 8)
        LayerShell.set_margin(self, LayerShell.Edge.LEFT, music_module_x())
        LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.EXCLUSIVE)

        self.player = None
        self.player_handlers = []
        self.art_url = None
        self.length = 0
        self.seek_timer = 0

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.add_css_class("control-center")
        root.set_size_request(WIDTH, -1)
        root.append(self.build_title())
        root.append(self.build_song())
        root.append(self.build_playback())
        self.set_child(root)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)

        self.manager = Playerctl.PlayerManager()
        self.manager.connect("name-appeared", self.on_name_appeared)
        self.manager.connect("player-vanished", self.on_player_vanished)
        for name in self.manager.props.player_names:
            self.manager.manage_player(Playerctl.Player.new_from_name(name))
        self.pick_player()
        GLib.timeout_add(500, self.tick)

    # ── layout ─────────────────────────────

    def build_title(self):
        box = Gtk.Box(spacing=8)
        box.add_css_class("title")
        heading = Gtk.Label(label="Now Playing", xalign=0, hexpand=True)
        heading.add_css_class("heading")
        self.player_label = Gtk.Label()
        self.player_label.add_css_class("player")
        box.append(heading)
        box.append(self.player_label)
        return box

    def build_song(self):
        card = Gtk.Box(spacing=14)
        card.add_css_class("card")

        self.art_stack = Gtk.Stack()
        self.art_stack.set_size_request(ART_SIZE, ART_SIZE)
        self.art_stack.add_css_class("art")
        self.art_stack.set_overflow(Gtk.Overflow.HIDDEN)
        self.art_stack.set_valign(Gtk.Align.CENTER)
        fallback = Gtk.Label(label=ICON_NOTE)
        fallback.add_css_class("art-fallback")
        self.art_stack.add_named(fallback, "fallback")
        self.art = Gtk.Image(pixel_size=ART_SIZE)
        self.art_stack.add_named(self.art, "art")
        card.append(self.art_stack)

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4,
                       valign=Gtk.Align.CENTER, hexpand=True)
        self.song = Gtk.Label(xalign=0, wrap=True, lines=2, max_width_chars=1)
        self.song.set_ellipsize(3)  # Pango.EllipsizeMode.END
        self.song.add_css_class("song")
        self.artist = Gtk.Label(xalign=0, ellipsize=3, max_width_chars=1)
        self.artist.add_css_class("artist")
        self.album = Gtk.Label(xalign=0, ellipsize=3, max_width_chars=1)
        self.album.add_css_class("album")
        for w in (self.song, self.artist, self.album):
            text.append(w)
        card.append(text)
        return card

    def build_playback(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("card")

        self.cava = Cava()
        card.append(self.cava)

        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 1)
        self.scale.set_draw_value(False)
        self.scale.connect("change-value", self.on_seek)
        card.append(self.scale)

        times = Gtk.Box()
        self.elapsed = Gtk.Label(xalign=0, hexpand=True)
        self.remaining = Gtk.Label(xalign=1)
        for w in (self.elapsed, self.remaining):
            w.add_css_class("time")
            times.append(w)
        card.append(times)

        controls = Gtk.CenterBox()
        controls.add_css_class("controls")
        row = Gtk.Box(spacing=18, halign=Gtk.Align.CENTER)
        self.prev_btn = self.control(ICON_PREV, lambda: self.player.previous())
        self.play_btn = self.control(ICON_PLAY, lambda: self.player.play_pause())
        self.play_btn.add_css_class("play")
        self.next_btn = self.control(ICON_NEXT, lambda: self.player.next())
        for b in (self.prev_btn, self.play_btn, self.next_btn):
            b.set_valign(Gtk.Align.CENTER)
            row.append(b)
        controls.set_center_widget(row)
        card.append(controls)
        return card

    def control(self, icon, action):
        btn = Gtk.Button(label=icon)

        def clicked(_b):
            if self.player:
                try:
                    action()
                except GLib.Error:
                    pass
        btn.connect("clicked", clicked)
        return btn

    # ── players ────────────────────────────

    def on_player_vanished(self, manager, _player):
        if not manager.props.players:  # nothing left to control
            self.get_application().quit()
            return
        self.pick_player()

    def on_name_appeared(self, manager, name):
        manager.manage_player(Playerctl.Player.new_from_name(name))
        self.pick_player()

    def pick_player(self):
        """The player that is playing; when none is, stay on the current one."""
        players = self.manager.props.players
        key = lambda p: p.props.player_instance  # noqa: E731
        playing = [p for p in players
                   if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING]
        current = self.player and next((p for p in players if key(p) == key(self.player)), None)
        if current and (not playing or current in playing):
            player = current
        else:
            player = (playing or players or [None])[0]
        if player is not self.player:
            self.set_player(player)

    def set_player(self, player):
        for handler in self.player_handlers:
            self.player.disconnect(handler)
        self.player_handlers = []
        self.player = player
        if player:
            self.player_handlers = [
                player.connect("metadata", lambda *_: self.update()),
                player.connect("playback-status", self.on_status),
                player.connect("seeked", lambda *_: self.tick()),
            ]
        self.update()

    def on_status(self, *_):
        # Another player may have started: follow the one that is playing
        self.pick_player()
        self.update()

    # ── state ──────────────────────────────

    def meta(self, key):
        try:
            value = self.player.props.metadata.lookup_value(key, None)
        except (AttributeError, TypeError):
            return None
        if value is None:
            return None
        value = value.unpack()
        return ", ".join(value) if isinstance(value, list) else value

    def update(self):
        p = self.player
        has = p is not None
        for b in (self.prev_btn, self.play_btn, self.next_btn):
            b.set_sensitive(has)
        self.scale.set_sensitive(has)
        if not has:
            self.player_label.set_visible(False)
            self.song.set_label("Nothing playing")
            self.artist.set_label("Play something in Spotify, a browser, mpv...")
            self.album.set_label("")
            self.set_art(None)
            self.length = 0
            self.tick()
            return

        self.player_label.set_label(p.props.player_name.capitalize())
        self.player_label.set_visible(True)
        self.song.set_label(self.meta("xesam:title") or "Unknown title")
        self.artist.set_label(self.meta("xesam:artist") or "")
        self.album.set_label(self.meta("xesam:album") or "")
        self.album.set_visible(bool(self.album.get_label()))
        self.length = int(self.meta("mpris:length") or 0)
        self.set_art(self.meta("mpris:artUrl"))

        playing = p.props.playback_status == Playerctl.PlaybackStatus.PLAYING
        self.play_btn.set_label(ICON_PAUSE if playing else ICON_PLAY)
        self.prev_btn.set_sensitive(p.props.can_go_previous)
        self.next_btn.set_sensitive(p.props.can_go_next)
        self.tick()

    def tick(self):
        position = 0
        if self.player:
            try:
                position = self.player.get_position()
            except GLib.Error:
                position = 0
        length = self.length
        self.scale.set_visible(length > 0)
        if length > 0 and not self.seek_timer:
            self.scale.set_range(0, length / 1_000_000)
            self.scale.set_value(min(position, length) / 1_000_000)
        self.elapsed.set_label(fmt(position) if self.player else "")
        self.remaining.set_label(f"-{fmt(length - position)}" if length > 0 else "")
        return GLib.SOURCE_CONTINUE

    def on_seek(self, _scale, _scroll, value):
        # Debounced: dragging fires many events, seek once it settles
        if self.seek_timer:
            GLib.source_remove(self.seek_timer)

        def seek():
            self.seek_timer = 0
            if self.player:
                try:
                    self.player.set_position(int(value * 1_000_000))
                except GLib.Error:
                    pass
            self.tick()
            return GLib.SOURCE_REMOVE
        self.seek_timer = GLib.timeout_add(150, seek)
        return False

    # ── cover art ──────────────────────────

    def set_art(self, url):
        if url == self.art_url:
            return
        self.art_url = url
        if not url:
            self.art_stack.set_visible_child_name("fallback")
            return
        if url.startswith("file://"):
            self.show_art(urllib.parse.unquote(url[7:]), url)
        elif url.startswith(("http://", "https://")):
            # Spotify & co. give web URLs: download once into ~/.cache/media-panel
            path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())
            if os.path.exists(path):
                self.show_art(path, url)
            else:
                threading.Thread(target=self.download, args=(url, path), daemon=True).start()
        else:
            self.art_stack.set_visible_child_name("fallback")

    def download(self, url, path):
        try:
            os.makedirs(CACHE, exist_ok=True)
            with urllib.request.urlopen(url, timeout=10) as r:
                data = r.read()
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
        except OSError:
            return
        GLib.idle_add(self.show_art, path, url)

    def show_art(self, path, url):
        if url != self.art_url:  # the song changed while downloading
            return
        try:
            # Center square, scaled to twice the shown size so it stays sharp
            pix = GdkPixbuf.Pixbuf.new_from_file(path)
            side = min(pix.get_width(), pix.get_height())
            pix = pix.new_subpixbuf((pix.get_width() - side) // 2,
                                    (pix.get_height() - side) // 2, side, side)
            pix = pix.scale_simple(ART_SIZE * 2, ART_SIZE * 2, GdkPixbuf.InterpType.BILINEAR)
            fmt_ = (Gdk.MemoryFormat.R8G8B8A8 if pix.get_has_alpha()
                    else Gdk.MemoryFormat.R8G8B8)
            texture = Gdk.MemoryTexture.new(pix.get_width(), pix.get_height(), fmt_,
                                            pix.read_pixel_bytes(), pix.get_rowstride())
            self.art.set_from_paintable(texture)
            self.art_stack.set_visible_child_name("art")
        except GLib.Error:
            self.art_stack.set_visible_child_name("fallback")

    # ── keys ───────────────────────────────

    def on_key(self, _c, key, _code, _mod):
        if key == Gdk.KEY_Escape:
            self.get_application().quit()
        elif key in (Gdk.KEY_space, Gdk.KEY_k):
            self.play_btn.emit("clicked")
        elif key in (Gdk.KEY_Left, Gdk.KEY_h):
            self.prev_btn.emit("clicked")
        elif key in (Gdk.KEY_Right, Gdk.KEY_l):
            self.next_btn.emit("clicked")
        else:
            return False
        return True


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)
        self.panel = None

    def do_activate(self):
        if self.props.active_window:  # second launch: toggle off
            self.quit()
            return
        if not Playerctl.list_players():  # nothing playing or paused: nothing to show
            self.quit()
            return
        provider = Gtk.CssProvider()
        provider.load_from_string(theme_css() + CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER
        )
        Cover(self).present()
        self.panel = Panel(self)
        self.panel.present()

    def do_shutdown(self):
        if self.panel:
            self.panel.cava.stop()
        Gtk.Application.do_shutdown(self)


if __name__ == "__main__":
    App().run(None)
