#!/usr/bin/env python3
# Polkit authentication agent styled like wlogout: fullscreen dimmed layer-shell
# overlay with a centered card. Authentication itself is done by libpolkit-agent
# (PolkitAgent.Session -> setuid polkit-agent-helper-1 -> PAM); this only shows
# the prompt and hands it the password.
# Needs libgtk4-layer-shell preloaded (the Nix wrapper sets LD_PRELOAD).

import grp
import os
import pwd
import re
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("Polkit", "1.0")
gi.require_version("PolkitAgent", "1.0")
gi.require_version("Graphene", "1.0")
from gi.repository import Gdk, Gio, GLib, Graphene, Gtk, Polkit, PolkitAgent  # noqa: E402
from gi.repository import Gtk4LayerShell as LayerShell  # noqa: E402

AGENT_PATH = "/org/freedesktop/PolicyKit1/AuthenticationAgent"

# Colors (@accent, @surface...) come from the active theme, see dotfiles/themes/theme.py.
# Read on every start, so switching themes only needs the app restarted.
THEME_CSS = os.path.expanduser("~/myNixOS/dotfiles/themes/current/colors.css")


def theme_css():
    try:
        with open(THEME_CSS) as f:
            return f.read()
    except OSError:
        return ""


def theme_color(name, default):
    """A color from the theme, for pango markup (which can't use CSS colors)."""
    m = re.search(rf"@define-color {re.escape(name)} (#[0-9a-fA-F]{{6}});", theme_css())
    return m.group(1) if m else default

# Same look as dotfiles/wlogout/style.css
CSS = """
* { font-family: "JetBrainsMono Nerd Font"; color: @fg; }

window.polkit { background-color: alpha(@bg, 0.85); }

.card {
  background-color: alpha(@card, 0.9);
  border: 2px solid alpha(@accent, 0.15);
  border-radius: 16px;
  padding: 32px 36px 28px 36px;
}
.card.error { border-color: alpha(@red, 0.6); }

.icon { font-size: 64px; color: @accent; margin-bottom: 8px; }
.card.error .icon { color: @red; }
.title { font-size: 20px; font-weight: bold; color: @accent; }
.message { font-size: 13px; color: @fg-dim; margin-top: 4px; }
.user { font-size: 13px; color: @muted; margin-top: 14px; }
.user-name { color: @fg; font-weight: bold; }
.details { font-size: 11px; color: @muted; }

dropdown > button {
  background: alpha(@bg, 0.9);
  border: 2px solid alpha(@accent, 0.15);
  border-radius: 12px;
  box-shadow: none;
}

entry {
  background: alpha(@bg, 0.9);
  border: 2px solid alpha(@accent, 0.15);
  border-radius: 12px;
  box-shadow: none;
  outline: none;
  padding: 10px 14px;
  min-height: 0;
  margin-top: 6px;
  caret-color: @accent;
}
entry:focus-within { border-color: @accent; }
entry text { color: @fg; }
entry image { color: @muted; }
.card.error entry { border-color: @red; }

.status { font-size: 12px; color: @red; min-height: 18px; margin-top: 6px; }
.status.info { color: @muted; }

button.action {
  background: alpha(@card, 0.9);
  border: 2px solid alpha(@accent, 0.15);
  border-radius: 12px;
  box-shadow: none;
  padding: 8px 18px;
  margin-top: 10px;
  transition: all 0.2s ease;
}
button.action label { color: inherit; font-weight: bold; }
button.action:hover, button.action:focus-visible {
  color: @accent;
  border-color: @accent;
  background: alpha(@accent, 0.15);
}
button.action:active { color: @on-accent; background: @accent; }
button.cancel:hover, button.cancel:focus-visible {
  color: @red;
  border-color: @red;
  background: alpha(@red, 0.15);
}
button.action:disabled { color: @muted; border-color: alpha(@muted, 0.3); }
"""


def identity_label(identity):
    if isinstance(identity, Polkit.UnixUser):
        try:
            pw = pwd.getpwuid(identity.get_uid())
            real = pw.pw_gecos.split(",")[0]
            return f"{real} ({pw.pw_name})" if real and real != pw.pw_name else pw.pw_name
        except KeyError:
            return f"uid {identity.get_uid()}"
    return identity.to_string()


class Prompt(Gtk.Window):
    """One authentication request: fullscreen overlay + card."""

    def __init__(self, app, message, details, identities, cookie, done):
        super().__init__(application=app, title="Autenticación")
        self.add_css_class("polkit")
        self.cookie = cookie
        self.done = done  # done(gained: bool)
        self.identities = identities
        self.session = None
        self.finished = False

        LayerShell.init_for_window(self)
        LayerShell.set_namespace(self, "polkit-agent")
        LayerShell.set_layer(self, LayerShell.Layer.OVERLAY)
        LayerShell.set_exclusive_zone(self, -1)
        LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.EXCLUSIVE)
        for edge in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM,
                     LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
            LayerShell.set_anchor(self, edge, True)

        self.card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.card.add_css_class("card")
        self.card.set_halign(Gtk.Align.CENTER)
        self.card.set_valign(Gtk.Align.CENTER)
        self.card.set_size_request(440, -1)

        self.icon = Gtk.Label(label="\U000f033e")  # nf-md-lock
        self.icon.add_css_class("icon")
        self.card.append(self.icon)

        title = Gtk.Label(label="Autenticación requerida")
        title.add_css_class("title")
        self.card.append(title)

        msg = Gtk.Label(label=message, wrap=True, justify=Gtk.Justification.CENTER,
                        max_width_chars=44)
        msg.add_css_class("message")
        self.card.append(msg)

        # Who authenticates: a plain label for one identity, a dropdown for several
        if len(identities) > 1:
            self.picker = Gtk.DropDown.new_from_strings([identity_label(i) for i in identities])
            self.picker.set_selected(self.default_identity())
            self.picker.connect("notify::selected", lambda *_: self.start_session())
            self.picker.set_margin_top(14)
            self.card.append(self.picker)
        else:
            self.picker = None
            user = Gtk.Label(use_markup=True)
            user.set_markup(
                f"Usuario  <span weight='bold' foreground='{theme_color('fg', '#e6e6e6')}'>"
                f"{GLib.markup_escape_text(identity_label(identities[0]))}</span>"
            )
            user.add_css_class("user")
            self.card.append(user)

        self.entry = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True)
        self.entry.set_property("placeholder-text", "Contraseña")
        self.entry.connect("activate", lambda _e: self.submit())
        self.card.append(self.entry)

        self.status = Gtk.Label(xalign=0.5)
        self.status.add_css_class("status")
        self.card.append(self.status)

        buttons = Gtk.Box(spacing=12, homogeneous=True)
        cancel = Gtk.Button(label="󰜺  Cancelar")
        cancel.add_css_class("action")
        cancel.add_css_class("cancel")
        cancel.connect("clicked", lambda _b: self.cancel())
        self.ok = Gtk.Button(label="󰌾  Autenticar")
        self.ok.add_css_class("action")
        self.ok.connect("clicked", lambda _b: self.submit())
        buttons.append(cancel)
        buttons.append(self.ok)
        self.card.append(buttons)

        if details:
            exp = Gtk.Expander(label="Detalles")
            exp.add_css_class("details")
            exp.set_margin_top(10)
            text = Gtk.Label(label=details, xalign=0, wrap=True, selectable=True)
            text.add_css_class("details")
            exp.set_child(text)
            self.card.append(exp)

        self.set_child(self.card)

        # Click outside the card cancels, like wlogout
        click = Gtk.GestureClick()
        click.connect("released", self.on_click)
        self.add_controller(click)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)

        self.start_session()

    def default_identity(self):
        uid = os.getuid()
        for i, ident in enumerate(self.identities):
            if isinstance(ident, Polkit.UnixUser) and ident.get_uid() == uid:
                return i
        return 0

    # ── polkit session ─────────────────────

    def start_session(self):
        old, self.session = self.session, None
        if old:
            old.cancel()  # emits completed(False) synchronously; ignored below
        if self.finished:
            return
        idx = self.picker.get_selected() if self.picker else 0
        self.session = PolkitAgent.Session.new(self.identities[idx], self.cookie)
        self.session.connect("request", self.on_request)
        self.session.connect("show-error", lambda _s, t: self.set_status(t, error=True))
        self.session.connect("show-info", lambda _s, t: self.set_status(t, error=False))
        self.session.connect("completed", self.on_completed)
        self.busy(True)
        self.session.initiate()

    def on_request(self, _session, request, echo_on):
        prompt = request.strip().rstrip(":")
        if prompt.lower() not in ("password", "contraseña"):
            self.entry.set_property("placeholder-text", prompt)
        self.busy(False)
        self.entry.grab_focus()

    def on_completed(self, session, gained):
        if session is not self.session or self.finished:
            return
        if gained:
            self.finish(True)
            return
        # Wrong password: show it and start a fresh session for another try
        self.card.add_css_class("error")
        self.set_status("Contraseña incorrecta, inténtalo de nuevo", error=True)
        self.entry.set_text("")
        self.start_session()

    def submit(self):
        if self.session and self.ok.get_sensitive():
            self.busy(True)
            self.set_status("Verificando…", error=False)
            self.session.response(self.entry.get_text())

    def cancel(self):
        self.finish(False)

    def finish(self, gained):
        if self.finished:
            return
        self.finished = True
        session, self.session = self.session, None
        if session and not gained:
            session.cancel()
        self.close()
        self.done(gained)

    # ── ui helpers ─────────────────────────

    def busy(self, on):
        self.ok.set_sensitive(not on)
        self.entry.set_sensitive(not on)

    def set_status(self, text, error):
        self.status.set_label(text.strip())
        (self.status.remove_css_class if error else self.status.add_css_class)("info")

    def on_click(self, gesture, _n, x, y):
        ok, rect = self.card.compute_bounds(self)
        if ok and not rect.contains_point(Graphene.Point().init(x, y)):
            self.cancel()

    def on_key(self, _c, key, _code, _mod):
        if key == Gdk.KEY_Escape:
            self.cancel()
            return True
        return False


# ── D-Bus agent ────────────────────────────
# PolkitAgent.Listener's async vfunc can't be implemented from Python (PyGObject
# mangles the callback's user_data and libpolkit-agent segfaults), so the agent
# side of the protocol is spoken over D-Bus directly. PolkitAgent.Session still
# runs the actual authentication.

AGENT_XML = """
<node>
  <interface name="org.freedesktop.PolicyKit1.AuthenticationAgent">
    <method name="BeginAuthentication">
      <arg type="s" name="action_id" direction="in"/>
      <arg type="s" name="message" direction="in"/>
      <arg type="s" name="icon_name" direction="in"/>
      <arg type="a{ss}" name="details" direction="in"/>
      <arg type="s" name="cookie" direction="in"/>
      <arg type="a(sa{sv})" name="identities" direction="in"/>
    </method>
    <method name="CancelAuthentication">
      <arg type="s" name="cookie" direction="in"/>
    </method>
  </interface>
</node>
"""

CANCELLED = "org.freedesktop.PolicyKit1.Error.Cancelled"


def to_identities(raw):
    """a(sa{sv}) from polkitd -> Polkit.UnixUser list (groups expanded to members)."""
    users = []
    for kind, props in raw:
        if kind == "unix-user":
            users.append(int(props["uid"]))
        elif kind == "unix-group":
            try:
                members = grp.getgrgid(int(props["gid"])).gr_mem
            except KeyError:
                continue
            for name in members:
                try:
                    users.append(pwd.getpwnam(name).pw_uid)
                except KeyError:
                    pass
    seen = []
    for uid in users:
        if uid not in seen:
            seen.append(uid)
    return [Polkit.UnixUser.new(uid) for uid in seen]


class Agent:
    def __init__(self, app):
        self.app = app
        self.prompts = {}  # cookie -> Prompt
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        node = Gio.DBusNodeInfo.new_for_xml(AGENT_XML)
        self.bus.register_object(AGENT_PATH, node.interfaces[0], self.on_call, None, None)

    def register(self):
        session = Polkit.UnixSession.new_for_process_sync(os.getpid(), None)
        subject = ("unix-session", {"session-id": GLib.Variant("s", session.get_session_id())})
        locale = os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "C"
        self.bus.call_sync(
            "org.freedesktop.PolicyKit1",
            "/org/freedesktop/PolicyKit1/Authority",
            "org.freedesktop.PolicyKit1.Authority",
            "RegisterAuthenticationAgent",
            GLib.Variant("((sa{sv})ss)", (subject, locale, AGENT_PATH)),
            None, Gio.DBusCallFlags.NONE, -1, None,
        )

    def on_call(self, _bus, _sender, _path, _iface, method, params, invocation):
        if method == "BeginAuthentication":
            self.begin(invocation, *params.unpack())
        elif method == "CancelAuthentication":
            (cookie,) = params.unpack()
            prompt = self.prompts.get(cookie)
            if prompt:
                prompt.cancel()
            invocation.return_value(None)

    def begin(self, invocation, action_id, message, _icon, details, cookie, raw_ids):
        identities = to_identities(raw_ids)
        if not identities:
            invocation.return_dbus_error(CANCELLED, "No identities to authenticate as")
            return

        lines = [f"Acción: {action_id}"] + [f"{k}: {v}" for k, v in details.items()]

        def done(gained):
            self.prompts.pop(cookie, None)
            if gained:
                invocation.return_value(None)
            else:
                invocation.return_dbus_error(CANCELLED, "Authentication dialog was dismissed")

        prompt = Prompt(self.app, message, "\n".join(lines), identities, cookie, done)
        self.prompts[cookie] = prompt
        prompt.present()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="dev.diego.PolkitAgent",
                         flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.agent = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()  # stay alive with no windows

        provider = Gtk.CssProvider()
        provider.load_from_string(theme_css() + CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_USER
        )

        self.agent = Agent(self)
        try:
            self.agent.register()
        except Exception as e:  # noqa: BLE001 - without registering there is no point running
            print(f"polkit-agent: could not register: {e}", file=sys.stderr)
            sys.exit(1)
        print("polkit-agent: registered", file=sys.stderr)

    def do_activate(self):
        pass


if __name__ == "__main__":
    sys.exit(App().run(None))
