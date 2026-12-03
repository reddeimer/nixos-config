#!/usr/bin/env python3
"""Theme switcher: one palette file per theme, rendered into every app's colors.

Layout (all under dotfiles/themes/):
  palettes/<id>.conf   one file per theme: colors + wallpapers (the only place colors live)
  templates/*          files with {{role}} placeholders, one per app
  current/             rendered templates for the active theme (generated, gitignored);
                       apps include these files from their own configs

Usage:
  theme.py menu                      pick a theme with fuzzel (bound to Mod+T)
  theme.py apply [id] [--no-reload]  render a theme (default: the current one) and reload apps
  theme.py list                      list theme ids
  theme.py current                   print the current theme id
  theme.py from-image IMG ID [NAME]  generate palettes/ID.conf from a wallpaper's colors

Placeholders: {{accent}} -> #1cffff, {{accent.hex}} -> 1cffff, {{accent.rgb}} -> 28, 255, 255,
{{accent.ansi}} -> 28;255;255 (for "38;2;..." escape codes), {{accent.csv}} -> 28,255,255 (KDE),
plus {{name}}, {{wallpaper}} and {{lock-wallpaper}} (absolute paths).
"""

import colorsys
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PALETTES = ROOT / "palettes"
TEMPLATES = ROOT / "templates"
CURRENT = ROOT / "current"
WALLPAPERS = ROOT.parent / "wallpapers"
DEFAULT = "cyan"

# Every palette must define these. See palettes/cyan.conf for what each one is used for.
ROLES = [
    "accent", "accent2",
    "bg", "surface", "surface-dim", "surface-hover", "card",
    "fg", "fg-bright", "fg-dim", "muted", "on-accent",
    "red", "yellow", "green", "lavender",
    *[f"color{i}" for i in range(16)],
]
PATH_KEYS = ["wallpaper", "lock-wallpaper"]


def mix(a, b, t):
    """Blend two #rrggbb colors: t=0 gives a, t=1 gives b."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


# Computed from the palette unless a palette sets them itself
DERIVED = {
    "selection": lambda p: mix(p["surface"], p["accent"], 0.35),  # opaque selected-item background
}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
PLACEHOLDER = re.compile(r"\{\{\s*([\w-]+)(?:\.(hex|rgb|ansi|csv))?\s*\}\}")


# ───────────── palettes ─────────────

def load_palette(theme_id):
    path = PALETTES / f"{theme_id}.conf"
    if not path.exists():
        sys.exit(f"theme: no palette {path}")
    values = {}
    for n, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        # Comments start the line ("# ..."); a color value is "key = #rrggbb"
        if not line or line.startswith("#") or line.startswith("["):
            continue
        key, sep, value = line.partition("=")
        if not sep:
            sys.exit(f"theme: {path}:{n}: expected 'key = value'")
        values[key.strip()] = value.split("  #")[0].strip()

    missing = [k for k in ROLES + ["name", "wallpaper"] if k not in values]
    if missing:
        sys.exit(f"theme: {path} is missing: {', '.join(missing)}")
    for key in ROLES:
        if not HEX.match(values[key]):
            sys.exit(f"theme: {path}: {key} = {values[key]!r} is not #rrggbb")
    for key, fn in DERIVED.items():
        if key not in values:
            values[key] = fn(values)
        elif not HEX.match(values[key]):
            sys.exit(f"theme: {path}: {key} = {values[key]!r} is not #rrggbb")
    values.setdefault("lock-wallpaper", values["wallpaper"])
    for key in PATH_KEYS:
        p = Path(values[key]).expanduser()
        values[key] = str(p if p.is_absolute() else WALLPAPERS / p)
    return values


def list_themes():
    return sorted(p.stem for p in PALETTES.glob("*.conf"))


def current_theme():
    try:
        return (CURRENT / "name").read_text().strip() or DEFAULT
    except FileNotFoundError:
        return DEFAULT


# ───────────── rendering ─────────────

def render(text, values, source):
    def sub(m):
        key, fmt = m.group(1), m.group(2)
        if key not in values:
            sys.exit(f"theme: {source}: unknown placeholder {m.group(0)}")
        value = values[key]
        if fmt and key not in ROLES and key not in DERIVED:
            sys.exit(f"theme: {source}: {m.group(0)} only works on colors")
        if fmt == "hex":
            return value[1:]
        if fmt in ("rgb", "ansi", "csv"):
            rgb = [str(int(value[i:i + 2], 16)) for i in (1, 3, 5)]
            return {"rgb": ", ", "ansi": ";", "csv": ","}[fmt].join(rgb)
        return value
    return PLACEHOLDER.sub(sub, text)


def apply(theme_id, reload=True):
    values = load_palette(theme_id)
    CURRENT.mkdir(exist_ok=True)
    for template in sorted(TEMPLATES.iterdir()):
        out = render(template.read_text(), values, template.name)
        # Write then rename, so watchers (niri) never see a half-written file
        tmp = CURRENT / f".{template.name}.tmp"
        tmp.write_text(out)
        os.replace(tmp, CURRENT / template.name)
    previous = current_theme()
    (CURRENT / "name").write_text(theme_id + "\n")
    if reload:
        reload_apps(values, wallpaper_changed=True)
        notify(f"Theme: {values['name']}", previous != theme_id)


def run(*cmd):
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def reload_apps(values, wallpaper_changed):
    # niri reloads on its own: it watches included files (current/niri.kdl).
    # fuzzel, wlogout, swaylock and fastfetch read their config on every launch,
    # starship and zsh colors (shell.zsh, re-read by dotfiles/zsh/zshrc) on every prompt.
    # Match on the command line: on NixOS the process names are ".kitty-wrapped" etc.
    run("pkill", "-USR1", "-f", "(^|/)kitty( |$)")  # kitty: reload config in every window
    run("pkill", "-USR2", "-f", "(^|/)waybar( |$)")  # waybar: reload config + style
    run("swaync-client", "--reload-css")
    # tmux: whole config, so continuum re-hooks into the new status-right
    run("tmux", "source-file", "-q", str(Path.home() / ".config/tmux/tmux.conf"))
    run("pkill", "-USR2", "-f", "(^|/)btop( |$)")   # btop: reload config + theme
    run("pkill", "-USR2", "-f", "(^|/)cava( |$)")   # cava: reload colors
    # Dolphin & other Qt apps: re-apply the Breeze scheme of the current mode with the new colors
    dark = subprocess.run(["dconf", "read", "/org/gnome/desktop/interface/color-scheme"],
                          capture_output=True, text=True).stdout.strip() != "'prefer-light'"
    run(str(ROOT.parent / "kde" / "apply-colors.py"), "dark" if dark else "light")
    run("systemctl", "--user", "try-restart", "polkit-agent.service")
    run("pkill", "-f", "bin/calendar-panel")  # popup, reopens with the new colors
    if wallpaper_changed:
        swap_wallpaper(values["wallpaper"])


def swap_wallpaper(path):
    old = subprocess.run(["pgrep", "-f", "(^|/)swaybg( |$)"],
                         capture_output=True, text=True).stdout.split()
    # Start the new one first so the desktop never flashes empty
    subprocess.Popen(["swaybg", "-i", path, "-m", "fill"], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.6)
    for pid in old:
        run("kill", pid)


def notify(text, changed):
    if changed and shutil.which("notify-send"):
        run("notify-send", "-a", "theme", "-i", "preferences-desktop-theme", text)


# ───────────── menu ─────────────

def menu():
    current = current_theme()
    themes = list_themes()
    names = {t: load_palette(t)["name"] for t in themes}
    rows = [f"{'●' if t == current else ' '}  {names[t]}" for t in themes]
    result = subprocess.run(
        ["fuzzel", "--dmenu", "--index", "--prompt", "Theme ❯  ", "--lines", str(len(rows))],
        input="\n".join(rows), capture_output=True, text=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        return
    apply(themes[int(result.stdout.strip())])


# ───────────── palette from an image ─────────────

def hls(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(r, g, b)


def to_hex(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h % 1, max(0, min(1, l)), max(0, min(1, s)))
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def hue_distance(a, b):
    d = abs(a - b) % 1
    return min(d, 1 - d)


def image_colors(image):
    """(share, h, l, s) of the 24 main colors of the image, via ImageMagick."""
    out = subprocess.run(
        ["magick", str(image), "-resize", "256x256", "-colors", "24", "-depth", "8",
         "-format", "%c", "histogram:info:-"],
        capture_output=True, text=True, check=True,
    ).stdout
    colors = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+):.*?(#[0-9A-Fa-f]{6})", line)
        if m:
            colors.append((int(m.group(1)), m.group(2)))
    total = sum(c for c, _ in colors)
    return [(c / total, *hls(h)) for c, h in colors]


def from_image(image, theme_id, name=None):
    image = Path(image).expanduser().resolve()
    colors = image_colors(image)

    # Background hue: the most common dark color, kept very dark and only slightly tinted
    dark = max((c for c in colors if c[2] < 0.4), key=lambda c: c[0], default=max(colors))
    bh, bs = dark[1], min(dark[3], 0.35)

    # Accent: vivid and common enough; the second accent needs a clearly different hue
    def vividness(c):
        share, h, l, s = c
        return s * (share ** 0.35) * (1 - abs(l - 0.6))
    ranked = sorted(colors, key=vividness, reverse=True)
    a = ranked[0]
    a2 = next((c for c in ranked[1:] if hue_distance(c[1], a[1]) > 0.1), ranked[1])

    accent = to_hex(a[1], 0.74, max(a[3], 0.85))
    accent2 = to_hex(a2[1], 0.72, max(a2[3], 0.6))
    bg = to_hex(bh, 0.065, bs)

    p = {
        "accent": accent,
        "accent2": accent2,
        "bg": bg,
        "surface": to_hex(bh, 0.08, bs),
        "surface-dim": to_hex(bh, 0.05, bs),
        "surface-hover": to_hex(bh, 0.12, bs),
        "card": to_hex(bh, 0.14, bs * 0.6),
        "fg": to_hex(bh, 0.92, 0.25),
        "fg-bright": "#ffffff",
        "fg-dim": to_hex(bh, 0.72, 0.1),
        "muted": to_hex(bh, 0.46, 0.12),
        "on-accent": bg,
        # Status colors stay recognisable (Catppuccin Mocha), whatever the image
        "red": "#f38ba8", "yellow": "#f9e2af", "green": "#a6e3a1", "lavender": "#b4befe",
    }
    ansi = [
        to_hex(bh, 0.30, 0.15), p["red"], p["green"], p["yellow"],
        accent2, "#f5c2e7", accent, to_hex(bh, 0.88, 0.1),
    ]
    for i, c in enumerate(ansi):
        h, l, s = hls(c)
        p[f"color{i}"] = c
        p[f"color{i + 8}"] = to_hex(h, min(l + 0.1, 0.95), s) if i else p["muted"]
    p["color15"] = "#ffffff"

    lines = [
        f"# {name or theme_id.title()}: generated from {image.name} by `theme.py from-image`.",
        "# Tweak anything by hand; see palettes/cyan.conf for what each color is used for.",
        "",
        f"name = {name or theme_id.title()}",
        f"wallpaper = {image.name if image.parent == WALLPAPERS else image}",
        "",
        *[f"{k} = {p[k]}" for k in ROLES],
        "",
    ]
    out = PALETTES / f"{theme_id}.conf"
    out.write_text("\n".join(lines))
    print(f"wrote {out}")


# ───────────── main ─────────────

def main(argv):
    cmd, args = (argv[0], argv[1:]) if argv else ("menu", [])
    if cmd == "menu":
        menu()
    elif cmd == "apply":
        ids = [a for a in args if not a.startswith("--")]
        apply(ids[0] if ids else current_theme(), reload="--no-reload" not in args)
    elif cmd == "list":
        print("\n".join(list_themes()))
    elif cmd == "current":
        print(current_theme())
    elif cmd == "from-image" and len(args) in (2, 3):
        from_image(*args)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
