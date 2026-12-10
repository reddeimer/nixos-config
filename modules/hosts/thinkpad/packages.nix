{ self, inputs, ... }: {
  flake.nixosModules.myThinkpadPackages = { pkgs, ... }: {
    environment.systemPackages = with pkgs; [
      # General Use
      udisks2
      udiskie
      imagemagick
      curl
      git
      git-credential-manager
      fastfetch
      neovim
      wget
      clipboard-jh
      wl-clipboard
      brightnessctl
      kdePackages.dolphin
      kitty
      fuzzel
      swaybg
      btop
      cava
      swaynotificationcenter
      jq
      samba
      kdePackages.kio-extras
      xwayland-satellite
      rustlings
      libnotify
      glib
      upower
      bluez
      chromaprint
      avahi
      kdePackages.ark
      unzip
      zip
      unrar
      p7zip
      mpv
      ripgrep
      fd
      bat
      eza
      lazygit
      yazi
      # Programming Languages
      go
      rustup
      nodejs
      gcc
      python3
      uv
      # Applications
      claude-code
      mongodb-compass
      dbeaver-bin
      postman
      zoom-us
      obs-studio
      vscode
      obsidian
      tailscale
      syncthing
      onlyoffice-desktopeditors
      overskride
      discord
      prismlauncher
      picard
      papers
      loupe
      zathura
      imv
      gnome-disk-utility
      gnome-calculator
      # Screenshots and clipboard history
      grim
      slurp
      satty
      cliphist
      # Audio
      pavucontrol
      playerctl
      # Network
      iwgtk
      # Power Menu / Lock
      wlogout
      swaylock-effects
      swayidle
    ];
  };
}
