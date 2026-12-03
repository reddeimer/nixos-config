#!/bin/sh
# Quick settings in the swaync control center (under the brightness slider).
#   quick-settings.sh full-charge          -> true/false: is the charge limit lifted (100%)?
#   quick-settings.sh full-charge toggle   -> lift / restore the limit ($SWAYNC_TOGGLE_STATE)
#   quick-settings.sh profile              -> 0/1/2: power-saver / balanced / performance
#   quick-settings.sh profile N            -> switch to profile N (the slider's cmd_setter)
# The charge limit itself is in modules/features/laptop.nix; a polkit rule there lets these
# two systemctl calls run without a password.

# swaync runs as a systemd service with a minimal PATH
PATH="/run/current-system/sw/bin:/etc/profiles/per-user/$USER/bin:$PATH"

end=/sys/class/power_supply/BAT0/charge_control_end_threshold

case "$1" in
    full-charge)
        if [ "$2" = "toggle" ]; then
            if [ "$SWAYNC_TOGGLE_STATE" = "true" ]; then
                systemctl start battery-full-charge.service &&
                    notify-send -a battery -i battery-full-charging "Carga completa" "La batería cargará hasta el 100%."
            else
                systemctl restart battery-charge-limit.service &&
                    notify-send -a battery -i battery-good-charging "Límite de carga" "La batería vuelve a cargar solo hasta el 80%."
            fi
        else
            [ "$(cat "$end" 2>/dev/null)" = "100" ] && echo true || echo false
        fi
        ;;
    profile)
        # swaync may pass the slider value literally as "$value" with it set in the environment
        level="$2"
        [ "$level" = '$value' ] && level="$value"
        if [ -n "$level" ]; then
            case "${level%%.*}" in
                0) want=power-saver ;;
                2) want=performance ;;
                *) want=balanced ;;
            esac
            # Dragging calls this for every step: only act on a real change
            if [ "$(powerprofilesctl get)" != "$want" ]; then
                powerprofilesctl set "$want"
                pkill -RTMIN+10 -f '(^|/)waybar( |$)'  # waybar power profile module
            fi
        else
            case "$(powerprofilesctl get)" in
                power-saver) echo 0 ;;
                performance) echo 2 ;;
                *) echo 1 ;;
            esac
        fi
        ;;
    *)
        sed -n '2,7p' "$0"
        exit 1
        ;;
esac
