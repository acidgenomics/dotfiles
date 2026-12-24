# Koopa Color Mode Sync

Koopa Color Mode Sync records the active VS Code theme's light or dark kind
for Koopa's shell integration. It does not change the VS Code theme.

## How it works

The extension writes `light` or `dark` to `~/.cache/koopa/color-mode` when it
activates and whenever the active color theme changes. Light and high-contrast
light themes map to `light`; dark and high-contrast dark themes map to `dark`.
The directory is created if needed, and each write replaces the previous value.

Koopa can read this file to detect the appearance of an integrated terminal.
The file is shared by processes using the same home directory, so the most
recent writer wins. It is written on the machine where the extension runs;
remote and local extension hosts can have different home directories.

On macOS, Koopa's shell detection uses the system appearance instead of this
file. Other detection paths, such as tmux, can also take precedence.

## Installation

Koopa's dotfiles configuration installs the bundled VSIX into supported
detected editors:

```sh
koopa configure user dotfiles
```

Alternatively, install the bundled VSIX from this directory in VS Code:

```sh
code --install-extension koopa-color-mode-sync-0.1.0.vsix
```

The extension requires VS Code 1.74 or later. It has no settings or commands.

## Troubleshooting

- Check the cache file on the machine running the extension:
  `cat ~/.cache/koopa/color-mode`
- Change the editor's color theme and check the file again. If it does not
  update, confirm the extension is enabled and inspect VS Code's extension
  host logs for errors.
- If shell colors do not match the file, check Koopa's platform and tmux
  color-mode detection; the cache file is not the only source of appearance.

## Packaging

Install the project's development dependencies and build from this directory:

```sh
npm install --no-save --no-package-lock
npm run build
```

Package with Koopa's `vsce` installation:

```sh
koopa install vsce
vsce package --no-dependencies --allow-missing-repository \
    --allow-star-activation --skip-license
```

These flags acknowledge the current manifest's missing repository and license
metadata and its startup activation event.

The bundled VSIX must be rebuilt to include README changes in the extension's
Details tab. Installing an older VSIX will not pick up a source-only README.
