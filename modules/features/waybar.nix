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

      # Music popup opened from the waybar mpris module (dotfiles/waybar/scripts/media-panel.py).
      # playerctl provides the GObject API for MPRIS players, cava the visualizer.
      media-panel = pkgs.stdenvNoCC.mkDerivation {
        name = "media-panel";
        dontUnpack = true;
        nativeBuildInputs = with pkgs; [ wrapGAppsHook4 gobject-introspection ];
        buildInputs = with pkgs; [ gtk4 gtk4-layer-shell playerctl graphene ];
        installPhase = ''
          install -Dm755 ${../../dotfiles/waybar/scripts/media-panel.py} $out/bin/media-panel
          # Image loaders for cover art: gdk-pixbuf's own + webp (Psysonic and others use .webp)
          mkdir -p $out/lib
          ${pkgs.gdk-pixbuf.dev}/bin/gdk-pixbuf-query-loaders \
            ${pkgs.gdk-pixbuf}/lib/gdk-pixbuf-2.0/2.10.0/loaders/*.so \
            ${pkgs.webp-pixbuf-loader}/lib/gdk-pixbuf-2.0/2.10.0/loaders/*.so \
            > $out/lib/loaders.cache
          substituteInPlace $out/bin/media-panel \
            --replace-fail "#!/usr/bin/env python3" \
                           "#!${pkgs.python3.withPackages (ps: [ ps.pygobject3 ])}/bin/python3"
        '';
        preFixup = ''
          gappsWrapperArgs+=(
            --set LD_PRELOAD ${pkgs.gtk4-layer-shell}/lib/libgtk4-layer-shell.so
            --prefix PATH : ${pkgs.lib.makeBinPath [ pkgs.cava ]}
            --set GDK_PIXBUF_MODULE_FILE $out/lib/loaders.cache
          )
        '';
      };
    in
    {
      environment.systemPackages = with pkgs; [
        waybar
        tailscale-panel
        calendar-panel
        media-panel
      ];
    };
}
