{ self, inputs, ... }:

{
  flake.nixosModules.psysonic = { pkgs, ... }: {
    environment.systemPackages = [
      inputs.psysonic.packages.${pkgs.stdenv.hostPlatform.system}.psysonic
    ];

    nix.settings = {
      extra-substituters = [ "https://psysonic.cachix.org" ];
      extra-trusted-public-keys = [
        "psysonic.cachix.org-1:M9cQyQ7tgvUWOQ5Pyt8ozlMoPLtOZir6MfRuTH9/VYA="
      ];
    };
  };
}
