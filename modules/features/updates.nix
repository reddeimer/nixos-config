{ self, inputs, ... }:

{
  flake.nixosModules.updates =
    { pkgs, ... }:
    let
      repo = "/home/diego/myNixOS";

      # One command to update everything managed by Nix:
      # flake inputs (nixpkgs, home-manager, zen, psysonic...), the system and the dev shells.
      nixup = pkgs.writeShellScriptBin "nixup" ''
        set -e
        cd ${repo}

        # Update flake.lock, show the package diff, ask, then build and switch
        nh os switch ${repo} --hostname myThinkpad --update --ask

        # Keep the shared dev shells (WIP, not in git) on the same nixpkgs as the system
        if [ -f devshells/flake.nix ]; then
          rev=$(${pkgs.jq}/bin/jq -r '.nodes.nixpkgs.locked.rev' flake.lock)
          nix flake lock "path:${repo}/devshells" \
            --override-input nixpkgs "github:nixos/nixpkgs/$rev"
        fi

        if ! git diff --quiet -- flake.lock; then
          read -rp "Commit flake.lock? [Y/n] " answer
          if [ "''${answer,,}" != "n" ]; then
            git commit -m "flake: update inputs" -- flake.lock
          fi
        fi
      '';
    in
    {
      # nh: nicer rebuilds (package diff, confirmation) and garbage collection
      programs.nh = {
        enable = true;
        flake = repo;
        clean = {
          enable = true;
          dates = "weekly";
          extraArgs = "--keep-since 14d --keep 5";
        };
      };

      # Lets plain `nh os switch` find this host (its name in the flake differs from the hostname)
      environment.sessionVariables.NH_OS_FLAKE = "${repo}#myThinkpad";

      environment.systemPackages = [ nixup ];
    };
}
