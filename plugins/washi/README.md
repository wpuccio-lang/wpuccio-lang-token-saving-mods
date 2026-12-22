# washi

A restrained Japanese paper theme for the Claude desktop and mobile apps: warm washi surfaces, sumi-ink text, serif reading type with generous line height, roomy message boxes with 2-4 point corners, and no moving backdrop.

## Accent

Pick the accent in the plugin's settings (`/config`, or `pluginConfigs.washi.options` in settings.json):

| `accent` | Light | Dark |
| --- | --- | --- |
| `persimmon` (default) | `#B5543A` | `#CC6B50` |
| `ai-iro` (indigo) | `#3B4A5A` | `#7F93A8` |
| `matcha` | `#5E6B3A` | `#8E9B66` |
| `fuji` (wisteria) | `#6E5A7E` | `#9C88AC` |
| `custom` | `customAccent` | `customAccent` |

With `accent` set to `custom`, `customAccent` must be a six-digit hex color such as `#B5543A`; anything else falls back to persimmon with a toast. Changing a setting reloads the theme.

The terminal and editors don't draw themes; there the status line says why.

## Install

```
/plugin install washi --marketplace wpuccio-lang/wpuccio-lang-token-saving-mods
```
