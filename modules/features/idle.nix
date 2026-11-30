{ self, inputs, ... }:

{
  flake.nixosModules.idle =
    { config, pkgs, ... }:
    let
      lock = "${pkgs.swaylock-effects}/bin/swaylock -f";
      screenOff = "${config.programs.niri.package}/bin/niri msg action power-off-monitors";
    in
    {
      # Lock after 5 min, turn the screen off after 10 min, lock before suspend.
      # Toggled from waybar (custom/idle) by starting/stopping this service.
      systemd.user.services.swayidle = {
        description = "Idle manager (lock and screen off)";
        wantedBy = [ "graphical-session.target" ];
        partOf = [ "graphical-session.target" ];
        after = [ "graphical-session.target" ];
        serviceConfig = {
          ExecStart = "${pkgs.swayidle}/bin/swayidle -w timeout 300 '${lock}' timeout 600 '${screenOff}' before-sleep '${lock}'";
          Restart = "on-failure";
        };
      };
    };
}
