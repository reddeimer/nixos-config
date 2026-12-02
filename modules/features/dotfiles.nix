{ self, inputs, ... }:

{
  flake.nixosModules.dotfiles = { ... }: {
    imports = [ inputs.home-manager.nixosModules.home-manager ];

    # Expose wlogout icons at /run/current-system/sw/share/wlogout (used by wlogout/style.css)
    environment.pathsToLink = [ "/share/wlogout" ];

    home-manager = {
      useGlobalPkgs = true;
      useUserPackages = true;

      # Existing files in ~/.config are moved to <name>.hm-backup instead of failing
      backupFileExtension = "hm-backup";

      users.diego =
        { config, ... }:
        let
          dotfiles = "${config.home.homeDirectory}/myNixOS/dotfiles";

          # Symlink ~/.config/<name> straight to the repo, so edits apply without a rebuild
          link = name: {
            source = config.lib.file.mkOutOfStoreSymlink "${dotfiles}/${name}";
          };
        in
        {
          home.stateVersion = "26.05";

          xdg.configFile = {
            "niri" = link "niri";
            "waybar" = link "waybar";
            "swaylock" = link "swaylock";
            "swaync" = link "swaync";
            "fuzzel" = link "fuzzel";
            "fastfetch" = link "fastfetch";
            "wlogout" = link "wlogout";
            "kitty" = link "kitty";
            "cava" = link "cava";
            "btop" = link "btop";
          };
        };
    };
  };
}
