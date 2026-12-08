{ pkgs, imageName, baseImage, baseEnv }:

let
  rubyPackages = [ pkgs.ruby ];
in
{
  name = imageName;
  tag = "ruby";
  fromImage = baseImage;
  contents = rubyPackages;
  config = {
    Cmd = [ "/bin/sh" ];
    Env = baseEnv;
  };
}
