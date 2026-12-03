{ self, inputs, ... }:

{
  flake.nixosModules.shell =
    { pkgs, ... }:
    {
      # zsh as the login shell. The system part registers it in /etc/shells and links
      # completions of system packages; home-manager writes ~/.zshrc (below).
      programs.zsh = {
        enable = true;
        # home-manager's ~/.zshrc runs compinit and sets the prompt (starship): skip doing it twice
        enableGlobalCompInit = false;
        promptInit = "";
      };
      users.users.diego.shell = pkgs.zsh;

      # tmux plugins, sourced at the end of dotfiles/tmux/tmux.conf (their settings live there)
      environment.etc."tmux/plugins.conf".text = ''
        run-shell ${pkgs.tmuxPlugins.resurrect.rtp}
        run-shell ${pkgs.tmuxPlugins.continuum.rtp}
      '';

      home-manager.users.diego =
        { config, ... }:
        let
          dotfiles = "${config.home.homeDirectory}/myNixOS/dotfiles";
        in
        {
          programs.zsh = {
            enable = true;
            autosuggestion.enable = true; # grey suggestion from history, → accepts it
            syntaxHighlighting.enable = true; # commands green, unknown ones red...
            historySubstringSearch.enable = true; # type part of a command, ↑/↓ to find it

            history = {
              size = 50000;
              save = 50000;
              ignoreAllDups = true;
              ignoreSpace = true; # commands starting with a space aren't saved
              share = true; # shared between open terminals
              extended = true; # save timestamps
            };

            # Aliases, options and keys live in the repo, editable without a rebuild
            initContent = ''
              source ${dotfiles}/zsh/zshrc
            '';
          };

          # Prompt. Its config is a theme template (dotfiles/themes/templates/starship.toml)
          programs.starship.enable = true;
          xdg.configFile."starship.toml".source =
            config.lib.file.mkOutOfStoreSymlink "${dotfiles}/themes/current/starship.toml";

          # Ctrl+R fuzzy history, Ctrl+T files, Alt+C directories
          programs.fzf.enable = true;

          # `z proyecto` jumps to the most used directory matching "proyecto"
          programs.zoxide.enable = true;

          # Terminal multiplexer. Config lives in the repo (dotfiles/tmux), cheat sheet in its README
          home.packages = [ pkgs.tmux ];
          xdg.configFile."tmux".source = config.lib.file.mkOutOfStoreSymlink "${dotfiles}/tmux";
        };
    };
}
