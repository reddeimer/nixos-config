{ self, inputs, ... }: {

  flake.nixosModules.waybar = { pkgs, ... }:
    let
      # Popup opened from the waybar Tailscale module (dotfiles/waybar/scripts/tailscale-panel.py)
      tailscale-panel = pkgs.stdenvNoCC.mkDerivation {
        name = "tailscale-panel";
        dontUnpack = true;
        nativeBuildInputs = with pkgs; [ wrapGAppsHook4 gobject-introspection ];
        buildInputs = with pkgs; [ gtk4 libadwaita ];
        installPhase = ''
          install -Dm755 ${../../dotfiles/waybar/scripts/tailscale-panel.py} $out/bin/tailscale-panel
          substituteInPlace $out/bin/tailscale-panel \
            --replace-fail "#!/usr/bin/env python3" \
                           "#!${pkgs.python3.withPackages (ps: [ ps.pygobject3 ])}/bin/python3"
        '';
      };
    in
    {
      environment.systemPackages = with pkgs; [
        waybar
        tailscale-panel
      ];
    };
}
