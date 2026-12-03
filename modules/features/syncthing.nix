{ self, inputs, ... }:

{
  flake.nixosModules.syncthing =
    { ... }:
    {
      services.syncthing = {
        enable = true;
        user = "diego";
        # configDir defaults to "${dataDir}/.config/syncthing": keep it out of the synced vault.
        # Folder paths (the vault at ~/Documents/Personal) are set in config.xml, not here.
        dataDir = "/home/diego";
        configDir = "/home/diego/.config/syncthing";
      };
    };
}
