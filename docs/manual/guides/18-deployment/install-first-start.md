# Install and first start

## Before you begin

1. Is StockFlow already installed on this PC (Windows Settings > Apps)? Then this is an **upgrade**: go to
   [Upgrade](upgrade-rollback-uninstall.md).
2. Sign in to Windows as the person who will use StockFlow. Data belongs to that Windows account.
3. Compare the installer's checksum with the one you were given:

    ```powershell
    Get-FileHash .\StockFlow-Setup-0.2.0.exe -Algorithm SHA256
    ```

4. Check the PC's date, time and internet.

## Install (Windows)

1. Double-click the installer.
2. Windows may show "Windows protected your PC" (SmartScreen), because the installer is not signed. If the checksum
   matched, choose **More info > Run anyway**. If it did not match, stop.
3. Choose the installation for you only (the normal choice, no administrator needed) or for all users.
4. Tick **Create a desktop shortcut** if wanted.
5. Leave **Start StockFlow** ticked and finish.

| What | Where |
| --- | --- |
| Program | `%LOCALAPPDATA%\Programs\StockFlow` (or Program Files for all users) |
| Database | `%LOCALAPPDATA%\StockFlow\stockflow.sqlite3` |
| Photos | `%LOCALAPPDATA%\StockFlow\attachments` |
| Backups | `%LOCALAPPDATA%\StockFlow\backups`, until you choose another folder |
| Logs | `%LOCALAPPDATA%\StockFlow\Logs\stockflow.log` |
| Optional settings file | `%LOCALAPPDATA%\StockFlow\config.toml` |
| Saved sign-ins | Windows Credential Manager, entries with `StockFlow` |

Even with "all users", each Windows account has its **own** data, backups and sign-ins.

## Install (Linux)

**Not verified** with the current version.

1. Check the archive: `sha256sum -c StockFlow-<version>-linux-x86_64.tar.gz.sha256`
2. Unpack it into a folder of your choice: `tar -xzf StockFlow-<version>-linux-x86_64.tar.gz -C ~/apps`
3. Start `~/apps/StockFlow/StockFlow`.

A running password store (Secret Service, for example GNOME Keyring or KWallet) is needed for saved sign-ins and offline
sign-in.

## First start

1. The program creates its folders and an empty database.
2. The sign-in screen appears with "The first sign-in on this PC needs internet."
3. The first Owner signs in with the email or User Name from [Supabase project setup](supabase-setup.md#6-create-the-first-owner).
4. Once per factory the window **Choose what each role may do** opens for the Owner. Everything unticked stays off. The
   answers can be changed later in [Roles and Permissions](../../admin/12-2-roles-and-permissions.md).
5. Look at the status bar at the bottom. It should say `Online | Not yet synced: 0`.

A user added by the Owner gets a temporary password and must choose a new one before anything else opens.

## Set up the PC

In [Settings](../../admin/12-8-settings.md):

1. **This PC**: give the PC its own **PC code**, for example `A`. Every PC needs a different one. Only the Owner can.
   Do this **before the first entry**: without codes, two PCs working offline can use the same number.
2. **Backup**: choose a folder that is not on the same disk, choose the days to keep, press **Save backup settings**, then
   **Back up now**. Wait for "Saved …" and look in the folder.

Then, once per factory, complete the settings, masters and opening balances:
[Administration](../administration/index.md) and [Getting Started](../getting-started/index.md).

## Prove that it works

| Step | Expected |
| --- | --- |
| Save one small agreed entry with a photo | The entry is in the list |
| Wait about a minute | `Not yet synced: 0` |
| Open the same entry on a second PC and open its photo | Entry and photo appear |
| Unplug the internet, save another entry | Saved; the status says `Offline` and counts it |
| Close the program, start it, sign in offline | Works, because this person signed in here before |
| Reconnect | The entry uploads by itself; the count returns to 0 |
| Cancel the test entries | Entries are cancelled with a reason, never deleted |

Offline sign-in works for 3 days after the last online sign-in by default. The Owner can change this in Settings.

## Source and verification

- `packaging/windows/StockFlow.iss`; `src/stockflow/config.py` (`AppPaths`); `src/stockflow/app.py` (`run`)
- `src/stockflow/ui/sign_in.py`, `ui/controller.py`, `ui/setup_dialog.py`, `ui/pages/settings.py`
- `src/stockflow/domain/settings.py`: `offline_login_days` = 3
- Installation with a test identity is reported in `docs/qa/Final_Verification_2026-12-29.md`. It was not repeated here
