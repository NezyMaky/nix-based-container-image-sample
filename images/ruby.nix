{ pkgs, imageName, baseImage, baseEnv }:

let
  rubyPackages = [ pkgs.ruby ];
  rubyEnv = baseEnv ++ [ "RUBYOPT=-EUTF-8" ];
in
{
  name = imageName;
  tag = "ruby";
  fromImage = baseImage;
  contents = rubyPackages;
  config = {
    Cmd = [ "/bin/sh" ];
    Env = rubyEnv;
  };
}
