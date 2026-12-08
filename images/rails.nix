{ pkgs, imageName, rubyImage, rubyEnv }:

let
  railsPackages = [
    (pkgs.ruby.withPackages (gems: [ gems.rails gems.railties ]))
  ];
in
{
  name = imageName;
  tag = "rails";
  fromImage = rubyImage;
  contents = railsPackages;
  config = {
    Cmd = [ "/bin/sh" ];
    Env = rubyEnv;
  };
}
