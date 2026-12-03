#!/usr/bin/env python3
# Calendar popup for the waybar clock, styled like the swaync control center.
# Layer-shell panel under the bar; a transparent layer behind it closes it on any
# click outside (like swaync's layer-shell-cover-screen). Running it again while
# open closes it, so the waybar on-click works as a toggle.
# Needs libgtk4-layer-shell preloaded (the Nix wrapper sets LD_PRELOAD).

import calendar
import locale
import os
from datetime import date, datetime, timedelta

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402
from gi.repository import Gtk4LayerShell as LayerShell  # noqa: E402

APP_ID = "dev.diego.CalendarPanel"

# Colors (@accent, @surface...) come from the active theme, see dotfiles/themes/theme.py.
# Read on every start, so switching themes only needs the app restarted.
THEME_CSS = os.path.expanduser("~/myNixOS/dotfiles/themes/current/colors.css")


def theme_css():
    try:
        with open(THEME_CSS) as f:
            return f.read()
    except OSError:
        return ""
WIDTH = 380

try:
    locale.setlocale(locale.LC_ALL, "")
except locale.Error:
    pass

CSS = """
* {
  font-family: "JetBrainsMono Nerd Font";
  color: @fg;
}

window.cover { background: transparent; }
window.panel { background: transparent; }

.control-center {
  background: alpha(@surface, 0.94);
  border: 1px solid alpha(@accent, 0.35);
  border-radius: 10px;
  padding: 8px;
}

/* title row, same as swaync's widget-title */
.title { margin: 8px; padding: 8px; }
.title > label { color: @accent; font-weight: bold; font-size: 1.5rem; }
.title button, .nav button {
  background: transparent;
  border: 1px solid alpha(@accent, 0.2);
  border-radius: 10px;
  box-shadow: none;
  padding: 2px 12px;
  min-height: 0;
}
.title button:hover, .nav button:hover {
  color: @accent;
  border-color: alpha(@accent, 0.5);
  background: alpha(@accent, 0.08);
}
.title button label, .nav button label { color: inherit; }

/* cards, like swaync's notifications */
.card {
  background: alpha(@surface, 0.95);
  border: 1px solid alpha(@accent, 0.25);
  border-radius: 10px;
  margin: 6px 12px;
  padding: 14px;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.3), 0 1px 3px 1px rgba(0, 0, 0, 0.7);
}

.clock { font-size: 44px; font-weight: bold; color: @accent; }
.clock-ampm { font-size: 16px; font-weight: bold; color: alpha(@accent, 0.7); margin-bottom: 8px; }
.date { font-size: 14px; }
.dim { color: @muted; }

.nav { margin-bottom: 10px; }
.nav .month { font-size: 15px; font-weight: bold; }
.nav button { padding: 2px 8px; }

.weekday { font-size: 12px; font-weight: bold; color: @muted; margin-bottom: 4px; }
.weekday.weekend { color: alpha(@accent, 0.55); }

.day {
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  box-shadow: none;
  min-width: 36px;
  min-height: 32px;
  padding: 0;
}
.day label { font-size: 13px; color: inherit; }
.day:hover { background: @surface-hover; border-color: alpha(@accent, 0.25); }
.day.weekend { color: alpha(@accent, 0.75); }
.day.other { color: alpha(@muted, 0.6); }
.day.selected { border-color: alpha(@accent, 0.6); background: alpha(@accent, 0.08); }
.day.today { background: @accent; border-color: @accent; }
.day.today label { color: @on-accent; font-weight: bold; }

.info-title { font-weight: bold; font-size: 14px; }
.info { font-size: 12px; color: @muted; }
"""


def cap(text):
    return text[:1].upper() + text[1:]


def relative(days):
    if days == 0:
        return "Hoy"
    if days == 1:
        return "Mañana"
    if days == -1:
        return "Ayer"
    return f"En {days} días" if days > 0 else f"Hace {-days} días"


class Cover(Gtk.Window):
    """Fullscreen transparent layer behind the panel: a click anywhere closes it."""

    def __init__(self, app):
        super().__init__(application=app)
        self.add_css_class("cover")
        LayerShell.init_for_window(self)
        LayerShell.set_namespace(self, "calendar-panel-cover")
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
        super().__init__(application=app, title="Calendario")
        self.add_css_class("panel")
        self.set_default_size(WIDTH, -1)

        LayerShell.init_for_window(self)
        LayerShell.set_namespace(self, "calendar-panel")
        LayerShell.set_layer(self, LayerShell.Layer.OVERLAY)
        LayerShell.set_anchor(self, LayerShell.Edge.TOP, True)  # only top: centered
        LayerShell.set_margin(self, LayerShell.Edge.TOP, 8)
        LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.EXCLUSIVE)

        self.today = date.today()
        self.selected = self.today
        self.shown = self.today.replace(day=1)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.add_css_class("control-center")
        root.set_size_request(WIDTH, -1)
        root.append(self.build_title())
        root.append(self.build_clock())
        root.append(self.build_month())
        root.append(self.build_info())
        self.set_child(root)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)

        scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll.connect("scroll", lambda _c, _dx, dy: self.shift(1 if dy > 0 else -1) or True)
        self.grid_box.add_controller(scroll)

        self.tick()
        self.render()
        GLib.timeout_add_seconds(1, self.tick)

    # ── layout ─────────────────────────────

    def build_title(self):
        box = Gtk.Box(spacing=8)
        box.add_css_class("title")
        label = Gtk.Label(label="Calendario", xalign=0, hexpand=True)
        box.append(label)
        today = Gtk.Button(label="󰃭  Hoy")
        today.connect("clicked", lambda _b: self.go_today())
        box.append(today)
        return box

    def build_clock(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        card.add_css_class("card")
        row = Gtk.Box(spacing=8)
        self.clock = Gtk.Label(xalign=0)
        self.clock.add_css_class("clock")
        self.ampm = Gtk.Label(xalign=0, valign=Gtk.Align.END)
        self.ampm.add_css_class("clock-ampm")
        row.append(self.clock)
        row.append(self.ampm)
        self.date_label = Gtk.Label(xalign=0)
        self.date_label.add_css_class("date")
        card.append(row)
        card.append(self.date_label)
        return card

    def build_month(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        card.add_css_class("card")

        nav = Gtk.Box(spacing=8)
        nav.add_css_class("nav")
        prev = Gtk.Button(label="\uf053")
        prev.connect("clicked", lambda _b: self.shift(-1))
        nxt = Gtk.Button(label="\uf054")
        nxt.connect("clicked", lambda _b: self.shift(1))
        self.month_label = Gtk.Label(hexpand=True)
        self.month_label.add_css_class("month")
        nav.append(prev)
        nav.append(self.month_label)
        nav.append(nxt)
        card.append(nav)

        self.grid_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        grid = Gtk.Grid(column_homogeneous=True, row_spacing=2, column_spacing=2)
        for col, name in enumerate(calendar.day_abbr):  # Monday first
            label = Gtk.Label(label=cap(name.rstrip("."))[:2])
            label.add_css_class("weekday")
            if col >= 5:
                label.add_css_class("weekend")
            grid.attach(label, col, 0, 1, 1)

        self.days = []
        for i in range(42):
            btn = Gtk.Button()
            btn.add_css_class("day")
            btn.connect("clicked", self.on_day)
            grid.attach(btn, i % 7, 1 + i // 7, 1, 1)
            self.days.append(btn)

        self.grid_box.append(grid)
        card.append(self.grid_box)
        return card

    def build_info(self):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        card.add_css_class("card")
        self.info_title = Gtk.Label(xalign=0)
        self.info_title.add_css_class("info-title")
        self.info = Gtk.Label(xalign=0)
        self.info.add_css_class("info")
        card.append(self.info_title)
        card.append(self.info)
        return card

    # ── state ──────────────────────────────

    def tick(self):
        now = datetime.now()
        self.clock.set_label(now.strftime("%I:%M"))
        self.ampm.set_label("PM" if now.hour >= 12 else "AM")  # es_EC has no %p
        self.date_label.set_label(cap(now.strftime("%A, %d de %B de %Y")))
        if now.date() != self.today:  # past midnight
            self.today = now.date()
            self.render()
        return GLib.SOURCE_CONTINUE

    def render(self):
        self.month_label.set_label(cap(self.shown.strftime("%B %Y")))
        start = self.shown - timedelta(days=self.shown.weekday())
        for i, btn in enumerate(self.days):
            day = start + timedelta(days=i)
            btn.day = day
            btn.set_label(str(day.day))
            for cls, on in (
                ("other", day.month != self.shown.month),
                ("weekend", day.weekday() >= 5),
                ("today", day == self.today),
                ("selected", day == self.selected and day != self.today),
            ):
                (btn.add_css_class if on else btn.remove_css_class)(cls)

        sel = self.selected
        self.info_title.set_label(cap(sel.strftime("%A %d de %B")))
        iso_week = sel.isocalendar()[1]
        self.info.set_label(
            f"{relative((sel - self.today).days)} · día {sel.timetuple().tm_yday} · semana {iso_week}"
        )

    def shift(self, months):
        y, m = divmod(self.shown.year * 12 + self.shown.month - 1 + months, 12)
        self.shown = date(y, m + 1, 1)
        self.render()

    def go_today(self):
        self.selected = self.today
        self.shown = self.today.replace(day=1)
        self.render()

    def on_day(self, btn):
        self.selected = btn.day
        if btn.day.month != self.shown.month:
            self.shown = btn.day.replace(day=1)
        self.render()

    def on_key(self, _c, key, _code, _mod):
        if key == Gdk.KEY_Escape:
            self.get_application().quit()
        elif key in (Gdk.KEY_Left, Gdk.KEY_Page_Up, Gdk.KEY_h):
            self.shift(-1)
        elif key in (Gdk.KEY_Right, Gdk.KEY_Page_Down, Gdk.KEY_l):
            self.shift(1)
        elif key in (Gdk.KEY_t, Gdk.KEY_Home):
            self.go_today()
        else:
            return False
        return True


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        if self.props.active_window:  # second launch: toggle off
            self.quit()
            return
        provider = Gtk.CssProvider()
        provider.load_from_string(theme_css() + CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER
        )
        Cover(self).present()
        Panel(self).present()


if __name__ == "__main__":
    App().run(None)
