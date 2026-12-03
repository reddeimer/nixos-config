{ self, inputs, ... }:

{
  flake.nixosModules.polkit =
    { pkgs, ... }:
    let
      # Polkit agent styled like wlogout (dotfiles/polkit/polkit-agent.py).
      # gtk4-layer-shell must be loaded before libwayland-client, hence LD_PRELOAD.
      polkit-agent = pkgs.stdenvNoCC.mkDerivation {
        name = "polkit-agent";
        dontUnpack = true;
        nativeBuildInputs = with pkgs; [ wrapGAppsHook4 gobject-introspection ];
        buildInputs = with pkgs; [ gtk4 gtk4-layer-shell polkit graphene ];
        installPhase = ''
          install -Dm755 ${../../dotfiles/polkit/polkit-agent.py} $out/bin/polkit-agent
          substituteInPlace $out/bin/polkit-agent \
            --replace-fail "#!/usr/bin/env python3" \
                           "#!${pkgs.python3.withPackages (ps: [ ps.pygobject3 ])}/bin/python3"
        '';
        preFixup = ''
          gappsWrapperArgs+=(--set LD_PRELOAD ${pkgs.gtk4-layer-shell}/lib/libgtk4-layer-shell.so)
        '';
      };
    in
    {
      environment.systemPackages = [ polkit-agent ];

      # Polkit agent for graphical admin password prompts
      systemd.user.services.polkit-agent = {
        description = "Polkit authentication agent (wlogout style)";
        wantedBy = [ "graphical-session.target" ];
        wants = [ "graphical-session.target" ];
        after = [ "graphical-session.target" ];
        serviceConfig = {
          Type = "simple";
          ExecStart = "${polkit-agent}/bin/polkit-agent";
          Restart = "on-failure";
          RestartSec = 1;
          TimeoutStopSec = 10;
        };
      };
    };
}
