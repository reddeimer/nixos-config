{ self, inputs, ... }:

{
  flake.nixosModules.laptop =
    { ... }:
    {
      # Power profiles (power-saver / balanced / performance)
      services.power-profiles-daemon.enable = true;

      # Automount USB drives (used by udiskie)
      services.udisks2.enable = true;

      # BIOS and firmware updates (fwupdmgr refresh && fwupdmgr update)
      services.fwupd.enable = true;
    };
}
