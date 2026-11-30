{ self, inputs, ... }:

{
  flake.nixosModules.sddm =
    { pkgs, ... }:
    let
      # Styles: astronaut, black_hole, cyberpunk, hyprland_kath, jake_the_dog, japanese_aesthetic,
      #         pixel_sakura, pixel_sakura_static, post-apocalyptic_hacker, purple_leaves
      astronaut = pkgs.sddm-astronaut.override {
        embeddedTheme = "astronaut";

        # Uncomment to use one of your wallpapers as the background
        # (it is copied to the Nix store, since SDDM cannot read your home folder)
        # themeConfig.Background = "${../../dotfiles/wallpapers/wallpaper_1.png}";
      };
    in
    {
      services.displayManager.sddm = {
        enable = true;
        wayland.enable = true;
        package = pkgs.kdePackages.sddm;
        theme = "sddm-astronaut-theme";
        extraPackages = [ astronaut ];
      };

      environment.systemPackages = [ astronaut ];
    };
}
