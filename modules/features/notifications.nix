{ self, inputs, ... }: {

  flake.nixosModules.notifications = { pkgs, ... }: {

    # ==========================================
    # Servicios necesarios
    # ==========================================

    services.upower.enable = true;

    # Notification daemon + control center (package in packages.nix, config in dotfiles/swaync)
    systemd.packages = [ pkgs.swaynotificationcenter ];
    systemd.user.services.swaync.wantedBy = [ "graphical-session.target" ];

    # ==========================================
    # WIFI - NetworkManager dispatcher
    # ==========================================

    environment.etc."NetworkManager/dispatcher.d/90-wifi-notify".source =
      pkgs.writeShellScript "90-wifi-notify" ''
        interface="$1"
        status="$2"

        # Solo nos interesa la interfaz Wi-Fi
        if [ "$interface" != "wlan0" ]; then
            exit 0
        fi

        case "$status" in

            up)
                ssid="$(
                    ${pkgs.networkmanager}/bin/nmcli \
                        -g GENERAL.CONNECTION \
                        device show wlan0
                )"

                if [ -n "$ssid" ]; then
                    ${pkgs.libnotify}/bin/notify-send \
                        -i network-wireless \
                        "Wi-Fi conectado" \
                        "$ssid"
                fi
                ;;

            down)
                ${pkgs.libnotify}/bin/notify-send \
                    -i network-wireless-disconnected \
                    "Wi-Fi desconectado" \
                    "Se perdió la conexión Wi-Fi."
                ;;

        esac
      '';

    # ==========================================
    # BLUETOOTH
    # ==========================================

    systemd.user.services.bluetooth-notifications = {
      description = "Bluetooth notifications";

      wantedBy = [ "graphical-session.target" ];
      after = [ "graphical-session.target" ];

      serviceConfig = {
        Restart = "always";
        RestartSec = 2;
      };

      script = ''
        ${pkgs.glib}/bin/gdbus monitor \
            --system \
            --dest org.bluez |
        while read -r line; do

            if [[ "$line" =~ /org/bluez/hci[0-9]+/dev_([0-9A-F_]+).*PropertiesChanged.*org\.bluez\.Device1.*Connected ]]; then

                device="''${BASH_REMATCH[1]}"

                mac="''${device//_/:}"

                if [[ "$line" =~ Connected.*true ]]; then
                    connected="yes"
                elif [[ "$line" =~ Connected.*false ]]; then
                    connected="no"
                else
                    continue
                fi

                name="$(
                    ${pkgs.bluez}/bin/bluetoothctl info "$mac" 2>/dev/null |
                    ${pkgs.gnugrep}/bin/grep "Name:" |
                    ${pkgs.gawk}/bin/awk -F': ' '{print $2}'
                )"

                if [ -z "$name" ]; then
                    name="$mac"
                fi

                if [ "$connected" = "yes" ]; then

                    ${pkgs.libnotify}/bin/notify-send \
                        -i bluetooth \
                        "Bluetooth conectado" \
                        "$name"

                else

                    ${pkgs.libnotify}/bin/notify-send \
                        -i bluetooth \
                        "Bluetooth desconectado" \
                        "$name"

                fi

            fi

        done
      '';
    };

    # ==========================================
    # BATERÍA
    # ==========================================

    systemd.user.services.battery-notifications = {
      description = "Battery notifications";

      wantedBy = [ "graphical-session.target" ];
      after = [ "graphical-session.target" ];

      serviceConfig = {
        Restart = "always";
        RestartSec = 2;
      };

      script = ''
        battery="$(
            ${pkgs.upower}/bin/upower -e |
            ${pkgs.gnugrep}/bin/grep '/battery_' |
            ${pkgs.coreutils}/bin/head -n1
        )"

        if [ -z "$battery" ]; then
            exit 1
        fi

        get_percentage() {
            ${pkgs.upower}/bin/upower -i "$battery" |
            ${pkgs.gnugrep}/bin/grep "percentage" |
            ${pkgs.gawk}/bin/awk '{gsub("%","",$2); print int($2)}'
        }

        get_state() {
            ${pkgs.upower}/bin/upower -i "$battery" |
            ${pkgs.gnugrep}/bin/grep "state" |
            ${pkgs.gawk}/bin/awk '{print $2}'
        }

        previous_percentage="$(get_percentage)"
        previous_state="$(get_state)"

        ${pkgs.upower}/bin/upower --monitor |
        while read -r _; do
            percentage="$(get_percentage)"
            state="$(get_state)"

            # ==================================
            # Cargador conectado
            # ==================================

            if [ "$state" = "charging" ] &&
               [ "$previous_state" != "charging" ]; then

                ${pkgs.libnotify}/bin/notify-send \
                    -i battery-good \
                    "Cargador conectado" \
                    "La laptop está recibiendo energía."

            # ==================================
            # Cargador desconectado
            # ==================================

            elif [ "$previous_state" = "charging" ] &&
                 [ "$state" = "discharging" ]; then

                ${pkgs.libnotify}/bin/notify-send \
                    -i battery-good \
                    "Cargador desconectado" \
                    "La laptop está funcionando con batería."
            fi

            # ==================================
            # Batería baja: 20%
            # ==================================

            if [ "$state" = "discharging" ] &&
               [ "$previous_percentage" -gt 20 ] &&
               [ "$percentage" -le 20 ]; then

                ${pkgs.libnotify}/bin/notify-send \
                    -u critical \
                    -i battery-low \
                    "Batería baja" \
                    "La batería está al $percentage%."
            fi

            # ==================================
            # Batería cargada: 80%
            # ==================================

            if [ "$state" = "charging" ] &&
               [ "$previous_percentage" -lt 80 ] &&
               [ "$percentage" -ge 80 ]; then

                ${pkgs.libnotify}/bin/notify-send \
                    -i battery-full \
                    "Batería cargada" \
                    "La batería alcanzó el $percentage%."
            fi

            # ==================================
            # Carga completa: 100% (solo con el límite quitado desde swaync)
            # ==================================

            if [ "$previous_percentage" -lt 100 ] &&
               [ "$percentage" -ge 100 ]; then

                ${pkgs.libnotify}/bin/notify-send \
                    -i battery-full-charged \
                    "Batería al 100%" \
                    "Carga completa. Puedes volver a activar el límite en el centro de notificaciones."
            fi

            previous_percentage="$percentage"
            previous_state="$state"
        done
      '';
    };

    systemd.user.services.tailscale-notifications = {
      description = "Tailscale notifications";
      wantedBy = [ "graphical-session.target" ];
      after = [ "graphical-session.target" ];

      serviceConfig = {
        Restart = "always";
        RestartSec = 2;
      };

      script = ''
        previous_state=""

        ${pkgs.tailscale}/bin/tailscale debug watch-ipn --initial |
        ${pkgs.jq}/bin/jq --unbuffered -r '
            select(.State != null) |
            .State
        ' |
        while read -r state; do
            case "$state" in
                4)
                    if [ "$previous_state" = "running" ]; then
                        ${pkgs.libnotify}/bin/notify-send \
                            -i network-vpn \
                            "Tailscale desconectado" \
                            "Tailscale se ha detenido."
                    fi
                    previous_state="stopped"
                    ;;

                6)
                    if [ "$previous_state" = "stopped" ]; then
                        ${pkgs.libnotify}/bin/notify-send \
                            -i network-vpn \
                            "Tailscale conectado" \
                            "La conexión de Tailscale está activa."
                    fi
                    previous_state="running"
                    ;;
            esac
        done
      '';
    };
  };
}
