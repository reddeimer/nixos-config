{ self, inputs, ... }:

{
  flake.nixosModules.audio =
    { ... }:
    {
      # Sound with PipeWire (PulseAudio and ALSA compatible)
      services.pulseaudio.enable = false;
      security.rtkit.enable = true;
      services.pipewire = {
        enable = true;
        alsa.enable = true;
        alsa.support32Bit = true;
        pulse.enable = true;
        # If you want to use JACK applications, uncomment this
        # jack.enable = true;
      };
    };
}
