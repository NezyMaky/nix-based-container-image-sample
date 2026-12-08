{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      imageName = "nix-based-container-image-sample";
      base = import ./images/base.nix { inherit pkgs imageName; };
      baseImage = pkgs.dockerTools.buildLayeredImage base;
      baseEnv = base.config.Env;
      ruby = import ./images/ruby.nix {
        inherit pkgs imageName baseImage baseEnv;
      };
      rubyImage = pkgs.dockerTools.buildLayeredImage ruby;
      rubyEnv = ruby.config.Env;
    in
    {
      packages.${system} = {
        default = baseImage;
        base = baseImage;
        ruby = rubyImage;
        rails = pkgs.dockerTools.buildLayeredImage (import ./images/rails.nix {
          inherit pkgs imageName rubyImage rubyEnv;
        });
      };

      devShells.${system}.default = pkgs.mkShell {
        packages = [ pkgs.syft pkgs.grype ];
      };
    };
}
