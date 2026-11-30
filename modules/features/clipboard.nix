{ self, inputs, ... }:

{
  flake.nixosModules.clipboard =
    { pkgs, ... }:
    {
      # Clipboard history daemon for cliphist (picker: Mod+Ctrl+V in niri)
      systemd.user.services.cliphist = {
        description = "Clipboard history (cliphist)";
        wantedBy = [ "graphical-session.target" ];
        partOf = [ "graphical-session.target" ];
        after = [ "graphical-session.target" ];
        serviceConfig = {
          ExecStart = "${pkgs.wl-clipboard}/bin/wl-paste --watch ${pkgs.cliphist}/bin/cliphist store";
          Restart = "on-failure";
        };
      };
    };
}
