# StockFlow Release Checklist

Use this checklist for every build given to the client. Requirements come from PRD v3 (`docs/prd/StockFlow-PRD-v3.md`), and the procedures are in `.claude/skills/stockflow-release-engineer/`.

## 1. Before building

- [ ] `PRODUCTION_QA_CHECKLIST.md` signed off for this commit.
- [ ] Version number bumped (app, installer, local schema version); CHANGELOG written in plain words for the client.
- [ ] The Supabase and local migrations for this release are new numbered files, never edits to old ones. They have been reviewed and applied to staging.
- [ ] A v2 feature that v3 retires is switched off, not dropped (ADR-0004):
  - No table, column or saved record is removed.
  - A widened CHECK or a new place or source type comes in a new migration.
  - Old records still open and print.
- [ ] No secrets in the repo or build inputs: no `service_role` key, no `.env` with real values, no test passwords.
- [ ] Dependencies pinned (lock file / hashes); licences of bundled libraries recorded (PySide6 is LGPL if used).
- [ ] **Field Help check passes:** every field has English and Urdu help text, and the build fails if any is missing (PRD Part 4 §4.4 rule 1, §10.5, CC-73). Run `uv run python -I tools/check_help_text.py`; no CI job runs it, so run it by hand.
- [ ] A translator has reviewed the shipped Urdu help texts (Admin → Field Help → Excel, then Import).
- [ ] The Urdu font used for help and labels (Nastaliq) is bundled, and its licence is recorded.
- [ ] Feature Control defaults for this client are written in the release notes: which of the 16 switches (PRD Part 4 §4.3) are on, and which retired v2 features, if any, are switched back on.

## 2. Build

- [ ] Built on clean CI runners (Windows and Linux), not a developer machine.
- [ ] Build output contains the Python runtime, Qt/Tk libraries, Pillow codecs, SQLite and certificates; no dependency on a system Python.
- [ ] Windows binaries code-signed if a certificate is available; SHA-256 checksums published.

## 3. Installer verification (clean machines)

- [ ] Fresh Windows VM with no Python: install, first run, login, create masters, Bora Entry with photo, open its Detail View, press F1 on a field (English and Urdu help shown), sync, uninstall.
- [ ] Fresh Linux VM (agreed distro): same steps.
- [ ] App writes data only to the per-user data folder, never to the install folder.
- [ ] Works behind a slow or no network (offline start after first login, if EQ-06 allows).

## 4. Upgrade

- [ ] Upgrade from the previous released version with **unsynced outbox rows** present: rows survive and sync afterwards.
- [ ] Automatic backup of the local SQLite file taken before the local schema migration; backup restores.
- [ ] Local migration is transactional; a failed migration leaves the old database untouched and the app tells the user.
- [ ] The server migration stays compatible with the previous client version until every client is upgraded. This includes entries that an older client queued for a document type v3 retires: they are accepted or refused into Sync Conflicts, and never lost.
- [ ] Feature switches, Field Visibility rules, Field Help edits and Settings keep their values through the upgrade.

## 5. Backup and restore

- [ ] Supabase backup (PITR or `pg_dump`) taken before the server migration; restore tested on a scratch project this release cycle.
- [ ] Local backup and restore tested from the app (and by script), including Storage images.
- [ ] After restore, the Integrity Check passes every PRD Part 18 check (INV-R, FIN-E4 and the worker and processing balances).

## 6. Rollback

- [ ] Previous installer kept and tested for reinstall.
- [ ] Rollback plan written: client reinstall + restore local backup; server: forward-fix migration or restore from backup (no destructive down-migrations on financial tables).

## 7. Release

- [ ] Release notes, checksums, installer, and backup instructions delivered.
- [ ] Owner account verified; at least one active Owner.
- [ ] Post-install smoke on the client PC: login works, dashboard numbers equal the pre-upgrade numbers (including Owed to Workers and Cloth Where-Is), Integrity Check is all Pass, and sync is green.

## Sign-off

| Step | Who | Date | Version | Result |
| --- | --- | --- | --- | --- |
| | | | | |
