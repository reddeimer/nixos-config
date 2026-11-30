{ self, inputs, ... }:

{
  flake.nixosModules.bluetooth =
    { ... }:
    {
      hardware.bluetooth = {
        enable = true;
        powerOnBoot = true;

        settings = {
          General = {
            Experimental = true;
            FastConnectable = true;
          };

          Policy = {
            AutoEnable = true;
          };
        };
      };
    };
}
