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

      # Calendar popup opened from the waybar clock (dotfiles/waybar/scripts/calendar-panel.py).
      # gtk4-layer-shell must be loaded before libwayland-client, hence LD_PRELOAD.
      calendar-panel = pkgs.stdenvNoCC.mkDerivation {
        name = "calendar-panel";
        dontUnpack = true;
        nativeBuildInputs = with pkgs; [ wrapGAppsHook4 gobject-introspection ];
        buildInputs = with pkgs; [ gtk4 gtk4-layer-shell ];
        installPhase = ''
          install -Dm755 ${../../dotfiles/waybar/scripts/calendar-panel.py} $out/bin/calendar-panel
          substituteInPlace $out/bin/calendar-panel \
            --replace-fail "#!/usr/bin/env python3" \
                           "#!${pkgs.python3.withPackages (ps: [ ps.pygobject3 ])}/bin/python3"
        '';
        preFixup = ''
          gappsWrapperArgs+=(--set LD_PRELOAD ${pkgs.gtk4-layer-shell}/lib/libgtk4-layer-shell.so)
        '';
      };
    in
    {
      environment.systemPackages = with pkgs; [
        waybar
        tailscale-panel
        calendar-panel
      ];
    };
}
