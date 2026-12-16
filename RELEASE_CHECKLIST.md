# StockFlow Release Checklist

For every build given to the client. Procedures: `.claude/skills/stockflow-release-engineer/`.

## 1. Before building

- [ ] `PRODUCTION_QA_CHECKLIST.md` signed off for this commit.
- [ ] Version number bumped (app, installer, local schema version); CHANGELOG written in plain words for the client.
- [ ] Supabase migrations for this release are new numbered files (never edits to old ones), reviewed, and applied to staging.
- [ ] No secrets in the repo or build inputs: no `service_role` key, no `.env` with real values, no test passwords.
- [ ] Dependencies pinned (lock file / hashes); licences of bundled libraries recorded (PySide6 is LGPL if used).

## 2. Build

- [ ] Built on clean CI runners (Windows and Linux), not a developer machine.
- [ ] Build output contains the Python runtime, Qt/Tk libraries, Pillow codecs, SQLite and certificates; no dependency on a system Python.
- [ ] Windows binaries code-signed if a certificate is available; SHA-256 checksums published.

## 3. Installer verification (clean machines)

- [ ] Fresh Windows VM with no Python: install, first run, login, create masters, Bora Entry with photo, sync, uninstall.
- [ ] Fresh Linux VM (agreed distro): same steps.
- [ ] App writes data only to the per-user data folder, never to the install folder.
- [ ] Works behind a slow or no network (offline start after first login, if EQ-06 allows).

## 4. Upgrade

- [ ] Upgrade from the previous released version with **unsynced outbox rows** present: rows survive and sync afterwards.
- [ ] Automatic backup of the local SQLite file taken before the local schema migration; backup restores.
- [ ] Local migration is transactional; a failed migration leaves the old database untouched and the app tells the user.
- [ ] Server migration is backward compatible with the previous client version until all clients are upgraded.

## 5. Backup and restore

- [ ] Supabase backup (PITR or `pg_dump`) taken before the server migration; restore tested on a scratch project this release cycle.
- [ ] Local backup and restore tested from the app (and by script), including Storage images.
- [ ] After restore, reconciliation (INV-R, FIN-E4) passes.

## 6. Rollback

- [ ] Previous installer kept and tested for reinstall.
- [ ] Rollback plan written: client reinstall + restore local backup; server: forward-fix migration or restore from backup (no destructive down-migrations on financial tables).

## 7. Release

- [ ] Release notes, checksums, installer, and backup instructions delivered.
- [ ] Owner account verified; at least one active Owner.
- [ ] Post-install smoke on the client PC: login, dashboard numbers equal pre-upgrade numbers, sync green.

## Sign-off

| Step | Who | Date | Version | Result |
| --- | --- | --- | --- | --- |
| | | | | |
