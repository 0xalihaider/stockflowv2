# 09. Packaging and deployment (Windows first, Linux supported)

## Builders

| | PyInstaller 6.x | Nuitka 4.x |
| --- | --- | --- |
| How | Bundles the interpreter and modules; bootloader runs your code | Compiles Python to C and builds a standalone program |
| Modes | onedir (default: folder, faster start, easier debugging) or onefile (extracts to a temp `_MEIxxxx` folder on every run, slower start, leftovers if killed) [DOC D18] | `--standalone` (folder) or `--onefile` (needs `zstandard`) with `--plugin-enable=pyside6` [DOC D19] |
| Cross-compile | No: build on each target OS with the target Python [DOC D18] | No (build per OS) |
| Hidden imports | Dynamic imports need hooks/hidden-imports [DOC D18] | Plugin handles Qt; dynamic imports need flags |
| Choice | Default: PyInstaller onedir inside an installer [REC] | Consider when start-up time or code obfuscation matters [OPT] |
Qt also ships `pyside6-deploy` (a Nuitka-based wrapper) [DOC: Qt docs list it; details not verified here].

## Installer (Windows) [REC]
- Inno Setup script: per-user install (non-admin mode installs into the user profile and uses HKCU) [DOC D21] or per-machine with admin; stable `AppId` GUID so upgrades replace the previous version; Start-menu shortcut; uninstaller.
- Install only program files; **user data (SQLite, files, logs, config) lives in the per-user data dir**, so upgrades and uninstalls never delete it (offer "remove my data" as an explicit option).
- Code-sign the exe and installer; test with Defender on.

## Linux
Ship the PyInstaller/Nuitka folder as a tarball, AppImage or .deb [OPT]; build on the oldest supported distribution (glibc compatibility); include Qt xcb/wayland platform plugin dependencies; desktop entry file.

## Configuration per environment
Build-time `env` (dev/staging/prod) selects Supabase URL + publishable key; never ship staging keys in production; runtime overrides via user config file for support cases only.

## First run
Create data dirs → create/upgrade DB (migrations) → device registration (device_id UUID) → sign in online (required on first run to download masters and roles) → initial pull with progress → ready.

## Upgrade
1. Installer replaces program files (app closed; installer checks for running instance).
2. On first start of the new version: backup DB (03) → run migrations in a transaction → integrity checks → on failure restore backup and show "contact support" (old version can still open the restored DB).
3. Server compatibility: app sends its version; server RPCs reject too-old clients with a clear "please update" message (keep N−1 compatible). [REC]

## Uninstall
Removes program files and shortcuts; keeps user data unless the user chooses removal; warn if the outbox has unsynced operations.

## Production testing (mandatory) [REC]
Test the **installed** build, not `uv run`: clean Windows VM (no Python installed), standard user account, non-ASCII username, offline first launch error message, online first launch, upgrade from previous version with real data, uninstall/reinstall keeps data, antivirus enabled, high DPI, Linux target VM.
