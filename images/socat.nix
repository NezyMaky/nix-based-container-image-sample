{ pkgs, imageName, baseImage, baseEnv }:

let
  socatPackages = [ pkgs.socat ];
in
{
  name = imageName;
  tag = "socat";
  fromImage = baseImage;
  contents = socatPackages;
  config = {
    Cmd = [ "socat" "-h" ];
    Env = baseEnv;
  };
}
