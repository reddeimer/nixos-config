{ self, inputs, ... }:

{
  flake.nixosModules.zen-browser = { pkgs, ... }: {
    environment.systemPackages = [
      inputs.zen-browser.packages.${pkgs.stdenv.hostPlatform.system}.zen-browser
    ];
  };
}
