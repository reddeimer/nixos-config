{ self, inputs, ... }:

{
  flake.nixosModules.git =
    { ... }:
    {
      # Git identity chosen by the repo's remote:
      #   remote on github.com/reddeimer/...  -> personal identity
      #   anything else                       -> university identity (default)
      # Names and emails live outside this repo, in ~/.config/git/personal and ~/.config/git/uni:
      #   [user]
      #       name = ...
      #       email = ...
      #   [credential "https://github.com"]
      #       username = ...
      home-manager.users.diego.programs.git = {
        enable = true;

        settings = {
          init.defaultBranch = "main";
          credential = {
            helper = "manager";
            credentialStore = "secretservice";
          };
        };

        # Later includes override earlier ones, so the default goes first
        includes = [
          { path = "~/.config/git/uni"; }
          {
            condition = "hasconfig:remote.*.url:https://github.com/reddeimer/**";
            path = "~/.config/git/personal";
          }
          {
            condition = "hasconfig:remote.*.url:https://*@github.com/reddeimer/**";
            path = "~/.config/git/personal";
          }
          {
            condition = "hasconfig:remote.*.url:git@github.com:reddeimer/**";
            path = "~/.config/git/personal";
          }
        ];
      };
    };
}
