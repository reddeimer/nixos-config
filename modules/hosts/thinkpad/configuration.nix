{ self, inputs, ... }:

{
  flake.nixosModules.myThinkpadConfiguration =
    { pkgs, ... }:
    {
      imports = [
        # This machine
        self.nixosModules.myThinkpadHardware
        self.nixosModules.myThinkpadPackages

        # System
        self.nixosModules.audio
        self.nixosModules.bluetooth
        self.nixosModules.network
        self.nixosModules.ssh
        self.nixosModules.printing
        self.nixosModules.laptop
        self.nixosModules.syncthing
        self.nixosModules.dev
        self.nixosModules.updates

        # Desktop
        self.nixosModules.niri
        self.nixosModules.sddm
        self.nixosModules.waybar
        self.nixosModules.notifications
        self.nixosModules.clipboard
        self.nixosModules.polkit
        self.nixosModules.idle
        self.nixosModules.theme
        self.nixosModules.dotfiles
        self.nixosModules.git
        self.nixosModules.shell

        # Apps from other flakes
        self.nixosModules.psysonic
        self.nixosModules.zen-browser
      ];

      nix.settings.experimental-features = [
        "nix-command"
        "flakes"
      ];
      nixpkgs.config.allowUnfree = true;

      # Use the systemd-boot EFI boot loader with the latest kernel
      boot.loader.systemd-boot.enable = true;
      boot.loader.efi.canTouchEfiVariables = true;
      boot.kernelPackages = pkgs.linuxPackages_latest;

      networking.hostName = "nixos";

      time.timeZone = "America/Guayaquil";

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

      users.users."diego" = {
        isNormalUser = true;
        description = "diego";
        extraGroups = [
          "networkmanager"
          "wheel"
        ];
      };

      programs.firefox.enable = true;

      # This option defines the first version of NixOS you have installed on this particular machine,
      # and is used to maintain compatibility with application data (e.g. databases) created on older NixOS versions.
      # Do NOT change this value unless you have manually inspected all the changes it would make to your configuration,
      # and migrated your data accordingly. See `man configuration.nix` or
      # https://nixos.org/manual/nixos/stable/options#opt-system.stateVersion
      system.stateVersion = "26.05"; # Did you read the comment?
    };
}
