# Reusable build123d environment

Linux Nix development shell for Python 3.12, build123d 0.14, OCP Viewer 1.3,
save-to-refresh preview, STEP/STL export, Ruff, and the basedpyright Python
language server. No editor extension required for viewing models.

Nix pins system tools and native libraries in `flake.lock`. `pyproject.toml` and
`uv.lock` pin Python dependencies, including wheel hashes. On shell entry,
`uv sync --frozen` creates/updates the consuming project's `.venv` using Nix's
Python. Initial entry requires network access; this isn't an entirely Nix-built
Python dependency closure. No global Python installation is changed.

## Use in a model repository

Add this repository as a `cad-env` Git submodule. A project root `flake.nix`:

```nix
{
  inputs.self.submodules = true;
  inputs.cad-env.url = "path:./cad-env";
  outputs = { cad-env, ... }: { inherit (cad-env) devShells; };
}
```

Use a recent Nix with self-submodule support (tested on 2.34). For older Nix,
omit `inputs.self.submodules` and use `nix develop '.?submodules=1'` explicitly.
Link the shared direnv configuration at the project root, then approve it:

```sh
ln -s cad-env/.envrc .envrc
direnv allow
```

The host needs
a direnv shell hook and nix-direnv; both are already installed on this machine.
Alternatively run `nix develop`. Stage new flake files before using Nix.

A model is a normal Python file exposing `model`, a build123d shape or assembly.
`model = None` is a valid blank starting point. Keep display/export side effects
out of model modules: the commands below handle them.

```sh
cad watch model.py     # browser opens; Python saves refresh geometry
cad run model.py       # build once, without a viewer
cad export model.py    # outputs/model.step and outputs/model.stl
```

`cad watch` recursively watches Python files in the current project, including
imported modules. Each build uses a fresh interpreter; a failed build prints its
traceback and the watcher remains running. Open browser tabs receive a fresh
build when they connect. Use `--no-browser` to open the printed URL yourself,
or `--port 3940` for another project. Ctrl-C stops the watcher and its own server.
The server listens only on `127.0.0.1`. STEP preserves CAD geometry; STL is a
triangle mesh for slicing. Export overwrites same-named output files.

## Change the shared environment

Edit/commit here, or inside a consuming project's `cad-env` checkout. If working
inside the submodule, create a branch first (`git switch -c my-change`); submodule
checkouts may otherwise be detached. Environment changes and the parent project's
submodule pointer are separate commits.

For dependency changes, enter `nix develop`, edit `pyproject.toml`, then run
`uv lock --project "$PWD"` from this repository. For Nix changes, run
`nix flake update` here. After updating the parent project's submodule revision,
run `nix flake update cad-env` in the parent to refresh its inherited Nix lock,
then `direnv reload`.

## Python editor support

The shell provides `basedpyright-langserver` for completion, hover documentation,
signature help, navigation, and diagnostics. Configure your editor's LSP client
to use the project's `.venv/bin/python` interpreter. This machine's Neovim does
that automatically and loads direnv even when started outside an interactive shell.
Restart Neovim after changing its configuration. In Python buffers, use
Ctrl-Space for completion, `K` for hover, Ctrl-S in insert mode for signature
help, `gd` for definition, and `<leader>ca` for available code actions.
`:LspInfo` shows attached servers. Ruff supplies lint fixes and import actions;
not every cursor position has a code action.

Docs: [build123d](https://build123d.readthedocs.io/en/latest/),
[OCP Viewer](https://bernhard-42.github.io/ocp_viewer_docs/).
