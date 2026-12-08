{ pkgs, imageName, rubyImage, rubyEnv }:

let
  railsPackages = [
    (pkgs.ruby.withPackages (gems: [ gems.rails gems.railties ]))
  ];
  # Rails searches parent directories for bin/rails, including /bin/rails.
  # Expose the CLI through PATH without linking it into /bin.
  railsEnv = map (
    entry:
    if pkgs.lib.hasPrefix "PATH=" entry then
      "PATH=${pkgs.lib.makeBinPath railsPackages}:${pkgs.lib.removePrefix "PATH=" entry}"
    else
      entry
  ) rubyEnv;
in
{
  name = imageName;
  tag = "rails";
  fromImage = rubyImage;
  config = {
    Cmd = [ "/bin/sh" ];
    Env = railsEnv;
  };
}
