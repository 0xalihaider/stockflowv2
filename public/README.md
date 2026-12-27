# Client branding

Edit `branding.json`, then restart the app. Every key is optional.

| Key | Meaning |
| --- | --- |
| `company_name` | Shown on sign-in, the sidebar, the window title and prints (when Settings has no factory name) |
| `logo` | Image path inside this folder (PNG, JPG or WebP) |
| `help_urdu` | `true` shows Urdu in the field help pop-up to everyone; `false` only to users whose language is Urdu or Both |
| `colors` | `#RRGGBB` values: `accent`, `accent_dark`, `accent_soft`, `canvas`, `surface`, `border`, `hover`, `text`, `muted` |

For another client, replace these files before building the installer. On an installed PC, a `public` folder
beside the program file takes priority over the built-in one.
