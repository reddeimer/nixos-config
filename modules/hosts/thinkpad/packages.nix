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
      polkit_gnome
      kdePackages.dolphin
      kitty
      fuzzel
      swaybg
      btop
      cava
      mako
      jq
      wofi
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
      postman
      zoom-us
      obs-studio
      vscode
      obsidian
      tailscale
      syncthing
      onlyoffice-desktopeditors
      bluetui
      overskride
      vesktop
      picard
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
