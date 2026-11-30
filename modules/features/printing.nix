{ self, inputs, ... }:

{
  flake.nixosModules.printing =
    { ... }:
    {
      services.printing.enable = true;

      # Finds network printers (and other .local devices)
      services.avahi = {
        enable = true;
        nssmdns4 = true;
      };
    };
}
