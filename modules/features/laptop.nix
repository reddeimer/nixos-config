{ self, inputs, ... }:

{
  flake.nixosModules.laptop =
    { pkgs, ... }:
    let
      # Battery charge limit (ThinkPad firmware, thinkpad_acpi): while plugged in the battery
      # stops charging at `stop` and only charges again when it drops below `start`, so it
      # isn't kept at 100% all day (that wears it out). The laptop runs from the charger meanwhile.
      # For a trip: "Carga completa" toggle in the swaync control center (battery-full-charge
      # below). The limit comes back when turning it off, and on every boot.
      charge = {
        start = 75;
        stop = 80;
      };
    in
    {
      systemd.services.battery-charge-limit = {
        description = "Battery charge limit ${toString charge.start}-${toString charge.stop}%";
        wantedBy = [ "multi-user.target" ];
        after = [ "systemd-udev-settle.service" ];
        unitConfig.ConditionPathExists = "/sys/class/power_supply/BAT0/charge_control_end_threshold";
        serviceConfig = {
          Type = "oneshot";
          RemainAfterExit = true;
        };
        conflicts = [ "battery-full-charge.service" ];
        # start=0 first, so the new stop is always valid whatever the old values were
        script = ''
          bat=/sys/class/power_supply/BAT0
          echo 0 > $bat/charge_control_start_threshold
          echo ${toString charge.stop} > $bat/charge_control_end_threshold
          echo ${toString charge.start} > $bat/charge_control_start_threshold
        '';
      };

      # Lift the limit (charge to 100%). Not started at boot; starting one of the two services
      # stops the other, so `systemctl is-active` always tells which one applies.
      systemd.services.battery-full-charge = {
        description = "Battery charges to 100% (charge limit lifted)";
        conflicts = [ "battery-charge-limit.service" ];
        unitConfig.ConditionPathExists = "/sys/class/power_supply/BAT0/charge_control_end_threshold";
        serviceConfig = {
          Type = "oneshot";
          RemainAfterExit = true;
        };
        script = ''
          bat=/sys/class/power_supply/BAT0
          echo 100 > $bat/charge_control_end_threshold
          echo 0 > $bat/charge_control_start_threshold
        '';
      };

      # Let the swaync toggle (dotfiles/swaync/scripts/quick-settings.sh) switch between the two
      # without a password
      security.polkit.extraConfig = ''
        polkit.addRule(function(action, subject) {
          if (action.id == "org.freedesktop.systemd1.manage-units" &&
              subject.user == "diego" &&
              ["battery-full-charge.service", "battery-charge-limit.service"].indexOf(action.lookup("unit")) >= 0 &&
              ["start", "restart"].indexOf(action.lookup("verb")) >= 0) {
            return polkit.Result.YES;
          }
        });
      '';

      # Power profiles (power-saver / balanced / performance)
      services.power-profiles-daemon.enable = true;

      # Automount USB drives (used by udiskie)
      services.udisks2.enable = true;

      # BIOS and firmware updates (fwupdmgr refresh && fwupdmgr update)
      services.fwupd.enable = true;
    };
}
