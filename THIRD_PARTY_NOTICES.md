# Third-party theme notices

Devref Classic is the project's own palette. The other built-in themes are independently implemented Qt stylesheet adaptations of established color schemes. Their names and palettes are credited to their respective upstream projects. These are unofficial adaptations, not endorsements or official ports. The original upstream licensing terms are preserved; devref's own code remains GPL-3.0-only.

| Theme | Upstream project | License notice |
| --- | --- | --- |
| Catppuccin Mocha | [catppuccin/catppuccin](https://github.com/catppuccin/catppuccin) | [MIT](licenses/catppuccin.txt) |
| Nord | [nordtheme/nord](https://github.com/nordtheme/nord) | [MIT](licenses/nord.txt) |
| Tokyo Night | [tokyo-night/tokyo-night-vscode-theme](https://github.com/tokyo-night/tokyo-night-vscode-theme) | [MIT](licenses/tokyo-night.txt) |
| Dracula | [dracula/dracula-theme](https://github.com/dracula/dracula-theme) | [MIT](licenses/dracula.txt) |
| One Dark | [atom/one-dark-syntax](https://github.com/atom/one-dark-syntax) | [MIT](licenses/one-dark.txt) |
| Gruvbox Dark | [morhetz/gruvbox](https://github.com/morhetz/gruvbox) | [MIT/X11 declaration and notice](licenses/gruvbox.txt) |

The palette values in `devref/core/theme.py` include devref-specific adjustments to surfaces, borders and contrast. The application does not bundle the original theme packages, logos, or editor implementations. Theme names identify the source palettes only. Retain these notices with redistributions of the source or release packages.

PyQt6 and Qt are separate runtime dependencies with their own licensing terms. Optional fonts are installed separately by the user.
