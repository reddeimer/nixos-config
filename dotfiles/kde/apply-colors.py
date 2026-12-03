#!/usr/bin/env python3
# Apply a Breeze color scheme to ~/.config/kdeglobals (used by Dolphin, Ark and other KDE/Qt apps)
# with the active theme's colors on top, and tell running KDE apps to reload their palette and icons.
# Usage: apply-colors.py dark|light
# Called by the dark mode toggle (waybar/scripts/theme.sh) and by themes/theme.py on theme switch.

import configparser
import os
import subprocess
import sys

here = os.path.dirname(os.path.realpath(__file__))
mode = sys.argv[1] if len(sys.argv) > 1 else "light"
scheme_file = os.path.join(here, "BreezeDark.colors" if mode == "dark" else "BreezeLight.colors")
kdeglobals = os.path.expanduser("~/.config/kdeglobals")


def new_parser():
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str  # KDE keys are case-sensitive
    return parser


scheme = new_parser()
scheme.read(scheme_file)

# Theme colors (dotfiles/themes/current/kde-dark.colors or kde-light.colors) override Breeze's
overlay = new_parser()
overlay.read(os.path.join(here, "..", "themes", "current", f"kde-{'dark' if mode == 'dark' else 'light'}.colors"))
for section in overlay.sections():
    if not scheme.has_section(section):
        scheme.add_section(section)
    for key, value in overlay.items(section):
        scheme.set(section, key, value)

config = new_parser()
config.read(kdeglobals)

# Replace every section the scheme defines, keep the rest (file dialog settings, etc.)
for section in scheme.sections():
    if config.has_section(section):
        config.remove_section(section)
    config.add_section(section)
    for key, value in scheme.items(section):
        config.set(section, key, value)

config.set("General", "ColorScheme", "BreezeDark" if mode == "dark" else "BreezeLight")
if not config.has_section("Icons"):
    config.add_section("Icons")
config.set("Icons", "Theme", "breeze-dark" if mode == "dark" else "breeze")

with open(kdeglobals, "w") as f:
    config.write(f, space_around_delimiters=False)

# Live-reload running KDE apps: palette changed (0) and icon theme changed
for args in (
    ["/KGlobalSettings", "org.kde.KGlobalSettings.notifyChange", "int32:0", "int32:0"],
    ["/KIconLoader", "org.kde.KIconLoader.iconChanged", "int32:0"],
):
    subprocess.run(["dbus-send", "--session", "--type=signal", *args], check=False)
