# Build and Installers

## Build tool

PyInstaller is the default choice for a Python desktop app (Nuitka is an alternative if startup time or antivirus false positives demand it; decide with measurements).

- Prefer **one-folder** (`--onedir`) builds: faster start (no unpack to temp each launch) and fewer antivirus flags than `--onefile`.
- Pin versions in `requirements.txt` with hashes (`pip-compile --generate-hashes`).
- Build per OS on that OS (PyInstaller does not cross-compile).
- Include: Qt platform plugins (`platforms/qwindows.dll`, `libqxcb.so`) if PySide6; Tcl/Tk data if Tkinter; Pillow WebP/JPEG/PNG codecs; `certifi` CA bundle for HTTPS; SQLite (bundled with Python).
- Exclude: tests, `.env`, `sql/` seeds with test data, developer tools.

## Windows

| Item | Choice |
| --- | --- |
| Installer | Inno Setup or WiX (MSI). Per-user install (`{localappdata}\Programs\StockFlow`) avoids admin rights; per-machine if IT requires |
| Data | `%LOCALAPPDATA%\StockFlow\` (platformdirs) |
| Shortcuts | Start menu + optional desktop |
| Signing | Authenticode with timestamp if a certificate is available; otherwise publish SHA-256 |
| Uninstall | removes program files only; asks before removing data; never removes data silently |
| Versions | Windows 10/11 64-bit (confirm EQ-09) |

## Linux

| Item | Choice |
| --- | --- |
| Package | AppImage (portable) or `.deb` for Debian/Ubuntu; decide per EQ-09 |
| Data | `~/.local/share/StockFlow/` |
| Desktop entry | `.desktop` file + icon |
| Dependencies | for Qt: `libxcb-cursor0` and xcb libs on minimal distros; for Tk: bundled |
| Keyring | Secret Service (gnome-keyring/kwallet) required for token storage; detect and explain if missing |

## Clean-machine verification script (manual or automated)

1. Fresh VM snapshot, no Python, no dev tools, normal user account.
2. Install; record time and size.
3. Launch; first-run creates data folder; login as test Owner (staging).
4. Create masters (Q-01, L-07, parties, accounts).
5. Bora Entry with photo; Sales Invoice; Receive Payment.
6. Disconnect network; add Daily Production; reconnect; verify sync.
7. Close, reopen; data present.
8. Uninstall; data folder kept unless user chose removal.
9. Revert snapshot; repeat on the other OS.

Record each step's result in `RELEASE_CHECKLIST.md`.
