{ self, inputs, ... }:

{
  flake.nixosModules.dev =
    { pkgs, ... }:
    {
      virtualisation.docker.enable = true;
      users.users.diego.extraGroups = [ "docker" ];

      # Per-project environments: `use flake` in an .envrc loads the dev shell on cd
      programs.direnv = {
        enable = true;
        nix-direnv.enable = true;
      };

      # Run non-Nix binaries (pip wheels, downloaded tools...)
      programs.nix-ld.enable = true;
      programs.nix-ld.libraries = with pkgs; [
        stdenv.cc.cc.lib # libstdc++ (numpy, torch, etc.)
        zlib
      ];

      services.mongodb = {
        enable = true;
        package = pkgs.mongodb-ce;
      };
    };
}
