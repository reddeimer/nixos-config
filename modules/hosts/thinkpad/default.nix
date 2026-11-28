{ self, inputs, ... }: {

  flake.nixosConfigurations.myThinkpad = inputs.nixpkgs.lib.nixosSystem {
    modules = [
      self.nixosModules.myThinkpadConfiguration
    ];
  };

}
