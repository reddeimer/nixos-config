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

      services.tailscale = {
        enable = true;
        # Lets diego run "tailscale up/down" without sudo (waybar Tailscale panel)
        extraSetFlags = [ "--operator=diego" ];
      };
      services.openssh.enable = true;

      # Phone integration (files, notifications, clipboard); opens ports 1714-1764
      programs.kdeconnect.enable = true;

      # Open ports in the firewall.
      # networking.firewall.allowedTCPPorts = [ ... ];
      # networking.firewall.allowedUDPPorts = [ ... ];
    };
}
