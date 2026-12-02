#!/usr/bin/env python3
# Tailscale popup for waybar: on/off switch plus the tailnet's devices with their IPs.
# Clicking a device copies its IPv4. Opened/closed by toggle-window.sh (app-id below).

import json

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

APP_ID = "dev.diego.TailscalePanel"
REFRESH_SECONDS = 3


def run(args, callback):
    """Run a command asynchronously; callback(ok, stdout, stderr)."""
    proc = Gio.Subprocess.new(
        args, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
    )

    def done(p, result):
        try:
            _, out, err = p.communicate_utf8_finish(result)
            callback(p.get_successful(), out or "", err or "")
        except GLib.Error as e:
            callback(False, "", e.message)

    proc.communicate_utf8_async(None, None, done)


def device_name(node):
    # DNSName ("iphone-14-plus.tailnet.ts.net.") is more useful than HostName ("localhost")
    dns = (node.get("DNSName") or "").split(".")[0]
    return dns or node.get("HostName") or "?"


def ipv4(node):
    ips = node.get("TailscaleIPs") or []
    return next((ip for ip in ips if ":" not in ip), ips[0] if ips else "")


class Panel(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Tailscale")
        self.set_default_size(460, 520)
        self.updating = False
        self.busy = False

        self.toasts = Adw.ToastOverlay()
        view = Adw.ToolbarView()
        view.add_top_bar(Adw.HeaderBar())

        page = Adw.PreferencesPage()

        status = Adw.PreferencesGroup()
        self.switch = Adw.SwitchRow(title="Tailscale")
        self.switch.connect("notify::active", self.on_switch)
        status.add(self.switch)
        page.add(status)

        self.devices = Adw.PreferencesGroup(title="Dispositivos")
        page.add(self.devices)
        self.rows = []

        view.set_content(page)
        self.toasts.set_child(view)
        self.set_content(self.toasts)

        # Escape closes the popup, like the other waybar popups
        keys = Gtk.EventControllerKey()
        keys.connect(
            "key-pressed",
            lambda _c, key, _code, _mod: key == Gdk.KEY_Escape and (self.close() or True),
        )
        self.add_controller(keys)

        self.refresh()
        GLib.timeout_add_seconds(REFRESH_SECONDS, self.refresh)

    # ── status ─────────────────────────────

    def refresh(self):
        if not self.busy:
            run(["tailscale", "status", "--json"], self.on_status)
        return GLib.SOURCE_CONTINUE

    def on_status(self, ok, out, err):
        try:
            data = json.loads(out) if out else {}
        except json.JSONDecodeError:
            data = {}

        running = data.get("BackendState") == "Running"
        me = data.get("Self") or {}

        self.updating = True
        self.switch.set_active(running)
        self.updating = False
        self.switch.set_subtitle(
            f"{device_name(me)} · {ipv4(me)}" if running and me else "Desconectado"
        )

        for row in self.rows:
            self.devices.remove(row)
        self.rows = []

        peers = list((data.get("Peer") or {}).values()) if running else []
        peers.sort(key=lambda p: (not p.get("Online"), device_name(p).lower()))

        if not peers:
            row = Adw.ActionRow(
                title="Conéctate para ver tus dispositivos" if not running else "Sin dispositivos"
            )
            self.add_row(row)
            return

        for peer in peers:
            ip = ipv4(peer)
            row = Adw.ActionRow(title=device_name(peer), subtitle=ip, activatable=True)
            row.set_tooltip_text(f"{peer.get('OS', '')} · click para copiar la IP")

            dot = Gtk.Label(label="●" if peer.get("Online") else "○")
            dot.add_css_class("success" if peer.get("Online") else "dim-label")
            dot.set_tooltip_text("En línea" if peer.get("Online") else "Desconectado")
            row.add_suffix(dot)

            row.connect("activated", self.copy_ip, ip)
            self.add_row(row)

    def add_row(self, row):
        self.devices.add(row)
        self.rows.append(row)

    # ── actions ────────────────────────────

    def on_switch(self, switch, _pspec):
        if self.updating:
            return
        self.busy = True
        cmd = ["tailscale", "up"] if switch.get_active() else ["tailscale", "down"]

        def done(ok, _out, err):
            self.busy = False
            if not ok:
                self.toast(err.strip().splitlines()[-1] if err.strip() else "Falló tailscale")
            self.refresh()

        run(cmd, done)

    def copy_ip(self, _row, ip):
        self.get_clipboard().set(ip)
        self.toast(f"{ip} copiada")

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text, timeout=2))


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        (self.props.active_window or Panel(self)).present()


if __name__ == "__main__":
    App().run(None)
