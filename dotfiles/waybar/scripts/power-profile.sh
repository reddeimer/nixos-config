#!/usr/bin/env bash
# Power profile (power-profiles-daemon) for waybar.
# Usage: power-profile.sh            -> print status as waybar JSON
#        power-profile.sh next       -> cycle power-saver -> balanced -> performance (signal 10)
#        power-profile.sh prev       -> cycle the other way

current=$(powerprofilesctl get)
profiles=(power-saver balanced performance)

if [ "$1" = "next" ] || [ "$1" = "prev" ]; then
    for i in "${!profiles[@]}"; do
        [ "${profiles[$i]}" = "$current" ] && break
    done
    step=1
    [ "$1" = "prev" ] && step=2
    powerprofilesctl set "${profiles[$(( (i + step) % 3 ))]}"
    pkill -RTMIN+10 -f '^waybar( |$)'
    exit 0
fi

case "$current" in
    performance) icon="󰓅"; name="Rendimiento" ;;
    power-saver) icon="󰾆"; name="Ahorro de energía" ;;
    *)           icon="󰾅"; name="Balanceado" ;;
esac

echo "{\"text\": \"$icon\", \"tooltip\": \"Perfil: $name\\nClick: siguiente · Click derecho: anterior\", \"class\": \"$current\"}"
