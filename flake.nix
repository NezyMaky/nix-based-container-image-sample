{
  inputs.nixpkgs.url = "https://channels.nixos.org/nixos-unstable/nixexprs.tar.zst";
  inputs.nixpkgs-stable.url = "https://channels.nixos.org/nixos-26.11/nixexprs.tar.zst";

  outputs = { nixpkgs, nixpkgs-stable, ... }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
      imageName = "nix-based-container-image-sample";
      makeImages = pkgs:
        let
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
          base = baseImage;
          ruby = rubyImage;
          rails = pkgs.dockerTools.buildLayeredImage (import ./images/rails.nix {
            inherit pkgs imageName rubyImage rubyEnv;
          });
          socat = pkgs.dockerTools.buildLayeredImage (import ./images/socat.nix {
            inherit pkgs imageName baseImage baseEnv;
          });
        };
      scanShell = pkgs: pkgs.mkShell {
        packages = [ pkgs.syft pkgs.grype ];
      };
    in
    {
      packages = nixpkgs.lib.genAttrs systems (system:
        let
          unstableImages = makeImages nixpkgs.legacyPackages.${system};
          stableImages = makeImages nixpkgs-stable.legacyPackages.${system};
        in
        unstableImages // {
          default = unstableImages.base;
          stable-base = stableImages.base;
          stable-ruby = stableImages.ruby;
          stable-rails = stableImages.rails;
          stable-socat = stableImages.socat;
        });

      devShells = nixpkgs.lib.genAttrs systems (system: {
        default = scanShell nixpkgs.legacyPackages.${system};
        stable = scanShell nixpkgs-stable.legacyPackages.${system};
      });
    };
}
