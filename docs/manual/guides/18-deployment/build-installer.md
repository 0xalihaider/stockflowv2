# Build the installer

Read [Settings and environment variables](configuration.md) first. The server address is fixed at build time, so each
client gets their own installer.

## Before you build

- [ ] The source is committed and tagged; `git status` is clean
- [ ] The version is new, in both `src/stockflow/__init__.py` (`__version__`) and `pyproject.toml`
- [ ] `CHANGELOG.md` says what changed
- [ ] `public/branding.json` and its logo belong to **this** client. They are packed into the program
- [ ] `.env.production` holds the production URL and publishable key
- [ ] The server already has every migration of this version
- [ ] The Field Help check passes: `uv run python -I tools/check_help_text.py`

## Windows

In PowerShell, from the repository's main folder:

```powershell
packaging\windows\build.ps1 -EnvFile .env.production
```

What the script does, in order:

| Step | Action | Stops when |
| --- | --- | --- |
| 1 | Checks that the `-EnvFile` exists | "no such file: …" |
| 2 | Without `-EnvFile`, refuses if a `.env` exists | "say which server this installer is for: …" |
| 3 | Finds Inno Setup | "Inno Setup 6 (iscc.exe) not found" |
| 4 | Installs the locked libraries (`uv sync --frozen --group build`) | "uv sync failed …" |
| 5 | Runs all tests. `-SkipTests` leaves them out; do not use it for a release | "tests failed …" |
| 6 | Deletes any old `release.toml`, then writes a new one from the file | "… does not set STOCKFLOW_SUPABASE_URL and STOCKFLOW_SUPABASE_PUBLISHABLE_KEY" |
| 7 | Packs the program into `dist\StockFlow` with PyInstaller | "pyinstaller failed …" |
| 8 | Deletes `release.toml` from the source folder, also after an error | |
| 9 | Signs `StockFlow.exe` if a certificate is given | |
| 10 | Makes `packaging\windows\Output\StockFlow-Setup-<version>.exe` | "installer was not created: …" |
| 11 | Signs the installer if a certificate is given | |
| 12 | Writes the SHA-256 checksum beside it, `.exe.sha256` | |

With no `-EnvFile`, no `.env` and no variables, it builds an installer **without a server** and warns "no server
configured: this installer works offline only". With such an installer nobody can sign in until a `config.toml` is added.

!!! warning "Check the signature yourself"
    The script checks the exit code of every step except signing. If `signtool` fails, the build still finishes. After a
    signed build run `Get-AuthenticodeSignature <file>` and expect `Valid`.

## Linux

```bash
STOCKFLOW_SUPABASE_URL=https://YOUR-PROJECT.supabase.co \
STOCKFLOW_SUPABASE_PUBLISHABLE_KEY=sb_publishable_REPLACE_ME \
packaging/linux/build.sh
```

It runs the tests, builds, and writes `dist/StockFlow-<version>-linux-x86_64.tar.gz` with a `.sha256` file. Build on the
**oldest** Linux version you support.

Differences from the Windows script:

- It reads variables, not an env file. Without them it builds an offline-only package and only prints "no connection
  settings: this build works offline only".
- It does **not** delete `src/stockflow/release.toml` afterwards. Delete it by hand, or later runs from that source folder
  use this server.
- It makes an archive, not an installer: no menu entry, no uninstaller.

The current version has not been built or run on Linux (**Not verified**).

## GitHub Actions

`.github/workflows/ci.yml` builds a Windows installer on a version tag (`v…`) or when started by hand
(`gh workflow run ci.yml`).

!!! warning "The cloud build has no server address"
    The workflow passes no address or key. Its installer is therefore **offline only** and is not a client installer. It
    also uploads only the `.exe`, not the checksum. It can prove that the program builds on a clean machine. Its
    comment says tests are not run on GitHub, but the build script it calls does run them.

There is no Linux job.

## Verify the package

Do this for every file you hand over.

**1. Checksum.** Run on the build PC, and again on the PC where it will be installed. Compare with the `.sha256` file.

```powershell
Get-FileHash .\StockFlow-Setup-0.2.0.exe -Algorithm SHA256
```

**2. Server address inside.** On the build PC:

```powershell
Get-Content dist\StockFlow\_internal\stockflow\release.toml
```

It must show the client's address and a **publishable** key. `dist` belongs to the last build only, so check directly
after building.

**3. No private files.**

```powershell
Get-ChildItem dist\StockFlow -Recurse -File | Where-Object Name -match '\.env|\.sqlite3|\.pfx|\.pem'
Get-ChildItem dist\StockFlow -Recurse -File -Include *.toml,*.json,*.txt | Select-String -Pattern 'sb_secret_|service_role'
```

Look at every hit. The first list may show a library's public certificate file (`cacert.pem`); that is normal. There must
be no `.env`, no database, no signing file and no secret key.

**4. Try it** on a clean PC or virtual machine, never on a PC with a StockFlow in use.

## Telling installers apart

Neither the file name nor the program's screens show the server. Two installers of the same version for development and
production have the **same name** and the same identity. Even the packed `environment` always says `production`.

| Way to tell | Shows |
| --- | --- |
| A folder and file list you keep: client, server, version, SHA-256, date | The only quick way. Rename or file the installer directly after building |
| `release.toml` in the installed program, `%LOCALAPPDATA%\Programs\StockFlow\_internal\stockflow\` | The packed address |
| The log after a start: `server=… settings_from=… database=…` | The address really used, including a `config.toml` |
| Windows Settings > Apps | `StockFlow` or `StockFlowTest`, and the version |

Suggested release record:

| Client | Kind | Server | Version | Commit | SHA-256 | Built by, date |
| --- | --- | --- | --- | --- | --- | --- |
| DEMO DATA Example Mills | production | `YOUR-PROJECT` | 0.2.0 | | | |

### A test installer that cannot replace the real program

Build as usual, then compile the installer once more with another name and identity. Quote each option: in PowerShell the
curly brackets are lost without the quotes.

```powershell
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" packaging\windows\StockFlow.iss `
  "/DAppVersion=0.2.0" "/DAppName=StockFlowTest" `
  "/DAppGuid={9D1E5B7A-7E57-4C2E-9A11-5A2E7D1F0C99}" "/DAppMutex=StockFlowTestRunning"
```

The result is `StockFlowTest-Setup-0.2.0.exe`. It installs in its own folder.

!!! danger "The test program still uses the real data folder"
    Only the program folder is separate. Set `STOCKFLOW_HOME` before **every** start of the test program, and untick
    "Start StockFlow" at the end of its installation:

    ```powershell
    $env:STOCKFLOW_HOME = "$env:USERPROFILE\StockFlowTestData"
    & "$env:LOCALAPPDATA\Programs\StockFlowTest\StockFlow.exe"
    ```

    Without it, a newer test program upgrades the real database, and the real, older program can then no longer open it.
    When you uninstall the test program, answer **No** to deleting data: that question is about the real data folder.

## Source and verification

- `packaging/windows/build.ps1`, `packaging/windows/StockFlow.iss`, `packaging/pyinstaller/stockflow.spec`,
  `packaging/linux/build.sh`, `.github/workflows/ci.yml`, `tools/release_config.py`: read in full, not run
- PowerShell's handling of unquoted `{ }` was checked with a harmless command
- `public/README.md` (branding), `src/stockflow/app.py` (log line)
- `docs/qa/Production_Readiness_2026-12-29.md`: the overwritten installation
