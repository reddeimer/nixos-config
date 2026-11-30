{ self, inputs, ... }: {

  flake.nixosModules.myThinkpadConfiguration =
    { config, pkgs, ... }:

    {
      imports = [
        # Include the results of the hardware scan.
        self.nixosModules.myThinkpadHardware
        self.nixosModules.myThinkpadPackages
        self.nixosModules.niri
        self.nixosModules.waybar
        self.nixosModules.notifications
        self.nixosModules.psysonic
        self.nixosModules.zen-browser
        self.nixosModules.dotfiles
        self.nixosModules.idle
        self.nixosModules.theme
        self.nixosModules.sddm
      ];

      nix.settings.experimental-features = [
        "nix-command"
        "flakes"
      ];

      # Use the systemd-boot EFI boot loader.
      boot.loader.systemd-boot.enable = true;
      boot.loader.efi.canTouchEfiVariables = true;

      # Use latest kernel.
      boot.kernelPackages = pkgs.linuxPackages_latest;

      networking.hostName = "nixos"; # Define your hostname.

      # Configure network proxy if necessary
      # networking.proxy.default = "http://user:password@proxy:port/";
      # networking.proxy.noProxy = "127.0.0.1,localhost,internal.domain";

      # Enable networking
      networking.networkmanager = {
        enable = true;
        wifi.backend = "iwd";
      };
      # networking.wireless.enable = true;  # Enables wireless support via wpa_supplicant.

      # Enable bluetooth
      hardware.bluetooth = {
        enable = true;
        powerOnBoot = true;

        settings = {
          General = {
            Experimental = true;
            FastConnectable = true;
          };

          Policy = {
            AutoEnable = true;
          };
        };
      };

      # Set your time zone.
      time.timeZone = "America/Guayaquil";

      # Select internationalisation properties.
      i18n.defaultLocale = "en_US.UTF-8";

      i18n.extraLocaleSettings = {
        LC_ADDRESS = "es_EC.UTF-8";
        LC_IDENTIFICATION = "es_EC.UTF-8";
        LC_MEASUREMENT = "es_EC.UTF-8";
        LC_MONETARY = "es_EC.UTF-8";
        LC_NAME = "es_EC.UTF-8";
        LC_NUMERIC = "es_EC.UTF-8";
        LC_PAPER = "es_EC.UTF-8";
        LC_TELEPHONE = "es_EC.UTF-8";
        LC_TIME = "es_EC.UTF-8";
      };

      # Set fonts
      fonts.packages = with pkgs; [
        noto-fonts
        noto-fonts-cjk-sans
        nerd-fonts.fira-code
        nerd-fonts.jetbrains-mono
      ];

      nix.gc = {
        automatic = true;
        dates = "weekly";
        options = "--delete-older-than 14d";
      };
      services.mongodb = {
        enable = true;
        package = pkgs.mongodb-ce;
      };
      programs.nix-ld.enable = true;
      programs.nix-ld.libraries = with pkgs; [
        stdenv.cc.cc.lib # libstdc++ (numpy, torch, etc.)
        zlib
      ];
      # Enable the X11 windowing system.
      # You can disable this if you're only using the Wayland session.
      services.xserver.enable = true;

      # Enable the xwayland service
      programs.xwayland.enable = true;

      # Login screen: SDDM with the astronaut theme (modules/features/sddm.nix)

      # Enable CUPS to print documents.
      services.printing.enable = true;

      services.avahi = {
        enable = true;
        nssmdns4 = true;
      };
      # Enable sound with pipewire.
      services.pulseaudio.enable = false;
      security.rtkit.enable = true;
      services.pipewire = {
        enable = true;
        alsa.enable = true;
        alsa.support32Bit = true;
        pulse.enable = true;
        # If you want to use JACK applications, uncomment this
        # jack.enable = true;
      };

      # Enable touchpad support (enabled default in most desktopManager).
      # services.libinput.enable = true;

      # Define a user account. Don't forget to set a password with ‘passwd’.
      users.users."diego" = {
        isNormalUser = true;
        description = "diego";
        extraGroups = [
          "networkmanager"
          "wheel"
          "docker"
        ];
      };

      # Install firefox.
      programs.firefox.enable = true;

      # Allow unfree packages
      nixpkgs.config.allowUnfree = true;

      # Some programs need SUID wrappers, can be configured further or are
      # started in user sessions.
      # programs.mtr.enable = true;
      # programs.gnupg.agent = {
      #   enable = true;
      #   enableSSHSupport = true;
      # };

      # List services that are enable:

      # Enable the OpenSSH daemon.
      services.openssh.enable = true;

      # Enable the syncthing service
      services.syncthing = {
        enable = true;
        user = "diego";
        dataDir = "/home/diego/Documents/Personal/";
      };

      # Enable the tailscale service
      services.tailscale.enable = true;

      # Power profiles (power-saver / balanced / performance)
      services.power-profiles-daemon.enable = true;

      # Automount USB drives (used by udiskie)
      services.udisks2.enable = true;

      # BIOS and firmware updates (fwupdmgr refresh && fwupdmgr update)
      services.fwupd.enable = true;

      # Docker
      virtualisation.docker.enable = true;

      # Per-project environments: `use flake` in an .envrc loads the dev shell on cd
      programs.direnv = {
        enable = true;
        nix-direnv.enable = true;
      };

      # Clipboard history daemon for cliphist (picker: Mod+Ctrl+V in niri)
      systemd.user.services.cliphist = {
        description = "Clipboard history (cliphist)";
        wantedBy = [ "graphical-session.target" ];
        partOf = [ "graphical-session.target" ];
        after = [ "graphical-session.target" ];
        serviceConfig = {
          ExecStart = "${pkgs.wl-clipboard}/bin/wl-paste --watch ${pkgs.cliphist}/bin/cliphist store";
          Restart = "on-failure";
        };
      };

      # Polkit agent for graphical admin password prompts
      systemd.user.services.polkit-gnome-authentication-agent-1 = {
        description = "polkit-gnome-authentication-agent-1";
        wantedBy = [ "graphical-session.target" ];
        wants = [ "graphical-session.target" ];
        after = [ "graphical-session.target" ];
        serviceConfig = {
          Type = "simple";
          ExecStart = "${pkgs.polkit_gnome}/libexec/polkit-gnome-authentication-agent-1";
          Restart = "on-failure";
          RestartSec = 1;
          TimeoutStopSec = 10;
        };
      };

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
      # Open ports in the firewall.
      # networking.firewall.allowedTCPPorts = [ ... ];
      # networking.firewall.allowedUDPPorts = [ ... ];
      # Or disable the firewall altogether.
      # networking.firewall.enable = false;

      # Copy the NixOS configuration file and link it from the resulting system
      # (/run/current-system/configuration.nix). This is useful in case you
      # accidentally delete configuration.nix.
      # system.copySystemConfiguration = true;

      # This option defines the first version of NixOS you have installed on this particular machine,
      # and is used to maintain compatibility with application data (e.g. databases) created on older NixOS versions.
      #
      # Most users should NEVER change this value after the initial install, for any reason,
      # even if you've upgraded your system to a new NixOS release.
      #
      # This value does NOT affect the Nixpkgs version your packages and OS are pulled from,
      # so changing it will NOT upgrade your system - see https://nixos.org/manual/nixos/stable/#sec-upgrading for how
      # to actually do that.
      #
      # This value being lower than the current NixOS release does NOT mean your system is
      # out of date, out of support, or vulnerable.
      #
      # Do NOT change this value unless you have manually inspected all the changes it would make to your configuration,
      # and migrated your data accordingly.
      #
      # For more information, see `man configuration.nix` or https://nixos.org/manual/nixos/stable/options#opt-system.s>
      system.stateVersion = "26.05"; # Did you read the comment?

    };

}
