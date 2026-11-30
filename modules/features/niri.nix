{ self, inputs, ... }:

{
  flake.nixosModules.niri =
    { ... }:
    {
      programs.niri.enable = true;

      # X11 apps run through xwayland-satellite (spawned by niri)
      services.xserver.enable = true;
      programs.xwayland.enable = true;

      # Screen sharing and screenshots via the GNOME portal, file pickers via GTK
      xdg.portal.config.niri = {
        default = [
          "gnome"
          "gtk"
        ];

        "org.freedesktop.impl.portal.ScreenCast" = [
          "gnome"
        ];

        "org.freedesktop.impl.portal.Screenshot" = [
          "gnome"
        ];

        "org.freedesktop.impl.portal.FileChooser" = [
          "gtk"
        ];
      };
    };
}
