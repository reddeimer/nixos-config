{ self, inputs, ... }:

{
  flake.nixosModules.network =
    { ... }:
    {
      # NetworkManager with iwd as the Wi-Fi backend (iwgtk talks to iwd directly)
      networking.networkmanager = {
        enable = true;
        wifi.backend = "iwd";
      };

      services.tailscale.enable = true;
      services.openssh.enable = true;

      # Open ports in the firewall.
      # networking.firewall.allowedTCPPorts = [ ... ];
      # networking.firewall.allowedUDPPorts = [ ... ];
    };
}
