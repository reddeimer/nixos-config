{ self, inputs, ... }:

{
  flake.nixosModules.syncthing =
    { ... }:
    {
      services.syncthing = {
        enable = true;
        user = "diego";
        dataDir = "/home/diego/Documents/Personal/";
      };
    };
}
