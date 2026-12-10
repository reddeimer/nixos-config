{ self, inputs, ... }:

{
  flake.nixosModules.ssh =
    { ... }:
    {
      # SSH server: the main PC logs into this laptop with its key, no passwords.
      # From anywhere through Tailscale: ssh diego@100.118.228.55 (or the MagicDNS name "nixos").
      services.openssh = {
        enable = true;
        settings = {
          PasswordAuthentication = false;
          KbdInteractiveAuthentication = false;
          PermitRootLogin = "no";
        };
      };

      # Public keys allowed to log in as diego (public keys are safe to keep in the repo)
      users.users.diego.openssh.authorizedKeys.keys = [
        # Main PC (Windows)
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIHPK3xxHMvcMrj2rTK4AcM4TDyPyC68tMYLoFDY49Qo0 homelab"
      ];

      # SSH client: short names for the homelab, same as on the main PC (ssh nas, ssh root@nas...).
      # Direct LAN IPs; away from home they work too, through the Tailscale subnet router.
      # Key: ~/.ssh/id_ed25519 (this laptop's own). Its passphrase is asked once and kept by
      # the GNOME keyring agent (gcr-ssh-agent), which unlocks at login.
      home-manager.users.diego.programs.ssh = {
        enable = true;
        enableDefaultConfig = false;
        matchBlocks = {
          "*" = {
            identityFile = "~/.ssh/id_ed25519";
            addKeysToAgent = "yes";
            serverAliveInterval = 60; # keep idle sessions from being dropped
          };
          proxmox = {
            hostname = "192.168.100.10";
            user = "root";
          };
          nas = {
            hostname = "192.168.100.30";
            user = "root";
          };
          tailscale = {
            hostname = "192.168.100.40";
            user = "root";
          };
          pihole = {
            hostname = "192.168.100.50";
            user = "root";
          };
          pterodactyl = {
            hostname = "192.168.100.60";
            user = "root";
          };
          syncthing = {
            hostname = "192.168.100.70";
            user = "root";
          };
          forgejo = {
            hostname = "192.168.100.80";
            user = "root";
          };
        };
      };
    };
}
