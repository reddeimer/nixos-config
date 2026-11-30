#!/usr/bin/env bash
# Caffeine toggle: start/stop the swayidle user service.
# Usage: idle.sh          -> print status as waybar JSON
#        idle.sh toggle   -> switch on/off and refresh the module (signal 8)

if [ "$1" = "toggle" ]; then
    if systemctl --user is-active -q swayidle; then
        systemctl --user stop swayidle
    else
        systemctl --user start swayidle
    fi
    pkill -RTMIN+8 -f '^waybar( |$)'
    exit 0
fi

if systemctl --user is-active -q swayidle; then
    echo '{"text": "󰒲", "tooltip": "Bloqueo automático activado\nClick: modo cafeína", "class": "on"}'
else
    echo '{"text": "󰅶", "tooltip": "Modo cafeína: la pantalla no se apaga\nClick: reactivar bloqueo", "class": "off"}'
fi
