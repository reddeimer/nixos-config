{ self, inputs, ... }:

{
  flake.nixosModules.theme =
    { pkgs, ... }:
    {
      # Qt/KDE apps (Dolphin, Ark) read their colors and icons from ~/.config/kdeglobals,
      # which the dark mode toggle in waybar rewrites (dotfiles/kde/apply-colors.py).
      qt = {
        enable = true;
        platformTheme = "kde";
        style = "breeze";
      };

      environment.systemPackages = with pkgs; [
        kdePackages.breeze
        kdePackages.breeze-icons
      ];
    };
}
