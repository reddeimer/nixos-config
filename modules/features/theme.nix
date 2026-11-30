{ self, inputs, ... }:

{
  flake.nixosModules.theme =
    { lib, pkgs, ... }:
    let
      # Cursor for niri, GTK, Qt and SDDM. To switch, use one of:
      #   { name = "Bibata-Modern-Classic"; size = 20; }   (also Bibata-Modern-Ice / Bibata-Modern-Amber)
      #   { name = "breeze_cursors"; size = 24; }
      cursor = {
        name = "Bibata-Modern-Classic";
        size = 20;
      };
    in
    {
      # Qt/KDE apps (Dolphin, Ark) read their colors and icons from ~/.config/kdeglobals,
      # which the dark mode toggle in waybar rewrites (dotfiles/kde/apply-colors.py).
      qt = {
        enable = true;
        platformTheme = "kde";
        style = "breeze";
      };

      fonts.packages = with pkgs; [
        noto-fonts
        noto-fonts-cjk-sans
        nerd-fonts.fira-code
        nerd-fonts.jetbrains-mono
        # Microsoft fonts so university .docx files keep their layout
        corefonts # Arial, Times New Roman, Courier New, Verdana...
        vista-fonts # Calibri, Cambria, Consolas...
      ];

      environment.systemPackages = with pkgs; [
        kdePackages.breeze
        kdePackages.breeze-icons
        bibata-cursors
      ];

      # niri loads this from dotfiles/niri/config.kdl (include optional=true)
      environment.etc."niri/cursor.kdl".text = ''
        cursor {
            xcursor-theme "${cursor.name}"
            xcursor-size ${toString cursor.size}
        }
      '';

      environment.variables = {
        XCURSOR_THEME = cursor.name;
        XCURSOR_SIZE = toString cursor.size;
      };

      # Default for GTK apps (gsettings); your own dconf settings still take precedence
      programs.dconf.profiles.user.databases = [
        {
          settings."org/gnome/desktop/interface" = {
            cursor-theme = cursor.name;
            cursor-size = lib.gvariant.mkInt32 cursor.size;
          };
        }
      ];

      services.displayManager.sddm.settings.Theme = {
        CursorTheme = cursor.name;
        CursorSize = cursor.size;
      };
    };
}
