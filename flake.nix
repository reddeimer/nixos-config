{
  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

    flake-parts.url = "github:hercules-ci/flake-parts";
    import-tree.url = "github:vic/import-tree";
    # Pinned: new commits are often not in its cache yet and take 10+ min to compile.
    # To update, change the commit here and run `nix flake update psysonic`.
    psysonic.url = "github:Psysonic/psysonic/e3b6f108471d753ff997793562c119d18591806f";
    zen-browser.url = "github:youwen5/zen-browser-flake";

    wrapper-modules.url = "github:BirdeeHub/nix-wrapper-modules";

    home-manager = {
      url = "github:nix-community/home-manager";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs = inputs: inputs.flake-parts.lib.mkFlake { inherit inputs; } (inputs.import-tree ./modules);
}
