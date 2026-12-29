# Deployment and client handover

Written 29 December 2026 for version 0.2.0. Companion files: `RELEASE_CHECKLIST.md` (sign-off list),
`docs/ROLLBACK.md` (going back), `supabase/README.md` (server and first Owner).

## 1. One Supabase project per client

| Use | Supabase project | Local data |
| --- | --- | --- |
| Client (production) | A new project used by nobody else | `%LOCALAPPDATA%\StockFlow` on the client's PCs |
| Development and testing | The development project | A `STOCKFLOW_HOME` folder |
| Demonstration | A separate project, or none (offline-only build) | A `STOCKFLOW_HOME` folder |

A client installer never points at the development project.

## 2. Prepare the production project

1. Create the project. Apply every file of `supabase/migrations/` in order (`supabase db push`).
2. Deploy the Edge Functions `admin-users` and `name-sign-in`.
3. In Authentication: switch **public sign-up off**, and set the minimum password length.
4. Create the first Owner (`supabase/README.md`, "First admin").
5. Enable `pg_cron` if the nightly integrity check should run.
6. Plan server backups (`tools/server_backup.sh`; Storage files are not in the dump).

## 3. Build the installer

Put the production URL and **publishable** key in `.env.production` (ignored by git), then on a Windows build PC:

```powershell
packaging\windows\build.ps1 -EnvFile .env.production
```

The script runs the tests, builds, and writes `packaging\windows\Output\StockFlow-Setup-<version>.exe` with a
`.sha256` file. It refuses to run without `-EnvFile` when a `.env` exists, so a development address cannot slip into a
client installer. Only the address and the publishable key are packaged. A secret or service_role key is refused.

The installer is unsigned: Windows shows a SmartScreen warning until it is signed with a code-signing certificate.

For a test installer that cannot touch a real installation, compile with another identity:

```powershell
iscc packaging\windows\StockFlow.iss /DAppVersion=0.2.0 /DAppName=StockFlowTest /DAppGuid={9D1E5B7A-7E57-4C2E-9A11-5A2E7D1F0C99} /DAppMutex=StockFlowTestRunning
```

A test installation still uses the normal data folder unless `STOCKFLOW_HOME` is set. **Set it before every start.**
`/DAppMutex` lets the test installer run while the real program is open; leave it out to test that an installer waits.

## 4. Install on a client PC

1. Require a Windows password and, preferably, BitLocker: the local database is not encrypted.
2. Run the installer. It installs for the current user and needs no administrator rights.
3. Start StockFlow. The first sign-in of each person needs internet.
4. In Settings: set the PC code (a different one on every PC), the backup folder (not on the same disk if possible) and
   the number of days to keep.
5. Make one entry, check that it uploads, then check it on the second PC.

## 5. Daily use and backups

- A backup is written to the backup folder automatically. Settings > Backup shows where and can back up now.
- Entries made offline upload when the internet returns. Sync Conflicts shows anything the server refused.
- Server data and local backups are separate: keep both.

## 6. Restore a backup

Close StockFlow, then run `StockFlow.exe --restore "<backup file>"`. The file may be a `.zip` backup or the `.sqlite3` copy an
upgrade wrote. Add `--force` only for a damaged database.
What was there before is kept in the `backups` folder. Entries not yet uploaded and not in the backup are lost, so
let the PC sync first whenever it still can.

## 7. Upgrade

1. Sync, check that nothing is waiting, close StockFlow.
2. Run the newer installer over the existing installation. Program files are replaced; data is not touched.
3. The first start upgrades the database and writes a backup before it.

Upgrade the server first when a release has new migrations. An older program cannot open a newer database: to go back,
follow `docs/ROLLBACK.md`. Do not install an older version over a newer one.

## 8. Uninstall

Uninstalling keeps the data. It is deleted only if the person answers Yes twice; backups need a third Yes. A silent
uninstall always keeps everything.

## 9. Handover checklist

| Item | Given to the client |
| --- | --- |
| Installer and its SHA-256 | |
| Owner account (password set by the client, never written down by us) | |
| Supabase project ownership and billing | |
| Backup folder location and restore steps (section 6) | |
| Who to call, and what to send: the `logs` folder, never the database without agreement | |
| User manual (`docs/manual/`) in the needed language | |
