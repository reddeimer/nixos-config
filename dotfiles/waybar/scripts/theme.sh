#!/usr/bin/env bash
# Global dark mode toggle: GTK/libadwaita apps, browsers and Electron apps (via the portal)
# and Qt/KDE apps like Dolphin (via ~/.config/kdeglobals).
# Usage: theme.sh          -> print status as waybar JSON
#        theme.sh toggle   -> switch dark/light and refresh the module (signal 9)

key=/org/gnome/desktop/interface

if [ "$1" = "toggle" ]; then
    if [ "$(dconf read $key/color-scheme)" = "'prefer-dark'" ]; then
        dconf write $key/color-scheme "'prefer-light'"
        dconf write $key/gtk-theme "'Adwaita'"
        ~/myNixOS/dotfiles/kde/apply-colors.py light
    else
        dconf write $key/color-scheme "'prefer-dark'"
        dconf write $key/gtk-theme "'Adwaita-dark'"
        ~/myNixOS/dotfiles/kde/apply-colors.py dark
    fi
    pkill -RTMIN+9 -f '^waybar( |$)'
    exit 0
fi

if [ "$(dconf read $key/color-scheme)" = "'prefer-dark'" ]; then
    echo '{"text": "󰖔", "tooltip": "Modo oscuro\nClick: cambiar a claro\nClick derecho: cambiar tema", "class": "dark"}'
else
    echo '{"text": "󰖙", "tooltip": "Modo claro\nClick: cambiar a oscuro\nClick derecho: cambiar tema", "class": "light"}'
fi
