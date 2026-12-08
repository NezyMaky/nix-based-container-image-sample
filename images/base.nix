{ pkgs, imageName }:

let
  imagePackages = [
    pkgs.busybox
    (pkgs.lib.getBin pkgs.curl)
    pkgs.cacert
  ];
  imageEnv = [
    "PATH=/bin"
    "SSL_CERT_FILE=/etc/ssl/certs/ca-bundle.crt"
    "CURL_CA_BUNDLE=/etc/ssl/certs/ca-bundle.crt"
  ];
in
{
  name = imageName;
  tag = "latest";
  contents = imagePackages;
  extraCommands = "install -d -m 1777 tmp";
  config = {
    Cmd = [ "/bin/sh" ];
    Env = imageEnv;
  };
}
