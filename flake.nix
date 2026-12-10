{
  description = "Reusable build123d and browser-preview development environment";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { nixpkgs, ... }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" ];
    in {
      devShells = nixpkgs.lib.genAttrs systems (system:
        let
          pkgs = import nixpkgs { inherit system; };
          libraries = with pkgs; [
            stdenv.cc.cc zlib expat libGL libGLU glib fontconfig freetype
            libx11 libxext libxrender libice libsm libxi libxt
          ];
        in {
          default = pkgs.mkShell {
            packages = with pkgs; [
              python312 uv ruff basedpyright
              (writeShellScriptBin "cad" ''exec python ${./cad.py} "$@"'')
            ];
            LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath libraries;
            UV_PYTHON_DOWNLOADS = "never";
            shellHook = ''
              export CAD_ENV_SOURCE=${./.}
              export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
              uv sync --project "$CAD_ENV_SOURCE" --frozen --python ${pkgs.python312}/bin/python3 || return
              export VIRTUAL_ENV="$UV_PROJECT_ENVIRONMENT"
              export PATH="$VIRTUAL_ENV/bin:$PATH"
              echo "CAD ready: cad watch model.py | cad run model.py | cad export model.py"
            '';
          };
        });
    };
}
