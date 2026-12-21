---
name: stockflow-release-engineer
description: Building, packaging, installing, configuring, migrating, backing up, upgrading and rolling back the StockFlow desktop app on Windows and Linux with Supabase. Use for PyInstaller/installer work, release configs, SQL or SQLite migrations, backup/restore, clean-install and upgrade testing, or preparing a client release.
---

# StockFlow Release Engineer

A release reaches a factory office PC that may have no Python, a slow connection, unsynced work in the local queue, and months of financial data. This skill makes sure a release installs cleanly, upgrades without losing a single entry, can be backed up and restored, and can be rolled back.

## When to use

- Creating or changing the build (PyInstaller or alternative), installer (Windows) or package (Linux).
- Adding a Supabase migration or a local SQLite schema change.
- Designing configuration (URLs, keys, per-user folders, Settings) for production.
- Backup and restore procedures (local and Supabase, including receipt images).
- Clean-install, upgrade and rollback testing; preparing release notes and checksums.

## Required reading

1. `RELEASE_CHECKLIST.md`.
2. `references/build-and-installers.md`: build tooling, bundle contents, Windows/Linux packaging, signing, verification.
3. `references/migrations-backup-rollback.md`: server and local migrations, backups, upgrade with pending outbox, rollback.
4. `references/configuration.md`: config layers, secrets, per-user paths, environment separation.
5. `OFFLINE_SYNC_RULES.md` SYNC-17 and `stockflow-security-engineer` (no secrets in builds).
6. `OPEN_QUESTIONS.md`: a release must not ship a schema or feature for an unanswered item (e.g. PD-09 For Month, OQ-08 GST).

## Mandatory rules

1. **Build on clean CI runners** for each OS from a tagged commit; never ship a developer-machine build.
2. **The bundle is self-contained**: Python runtime, UI toolkit libraries, Pillow codecs, SQLite, CA certificates. A machine without Python or development tools must run it.
3. **No secrets in builds**: no service_role key, no developer `.env`, no test credentials (PERM-E4). Grep the build output before release.
4. **Data lives outside the install folder** (per-user data/config via `platformdirs`), so reinstall/upgrade never touches data.
5. **Server migrations are new numbered files**; old files are never edited (brief rule 7). Migrations are reviewed, applied to staging first, and are backward compatible with the previous client version until every client upgrades.
6. **Local migrations run only after a verified backup** of the SQLite file and only inside a transaction; on failure the old file stays untouched (SYNC-17).
7. **Never drop or rewrite financial or stock history** in a migration (BR-06, INV-E3, FIN-E2). Schema changes add columns/tables; data fixes are audited documents, not UPDATEs.
8. **An upgrade must preserve unsynced outbox rows and images** and sync them after upgrade.
9. **Backups are proven by restores**: every release cycle restores a Supabase backup to a scratch project and a local backup to a clean VM, then runs reconciliation.
10. **Rollback = reinstall previous version + restore backup taken before upgrade**; server-side rollback is a forward-fix migration or a restore, never a destructive down-migration on financial tables.
11. **Version everything together**: app version, local schema version (`PRAGMA user_version`), minimum server schema version; the app refuses to run against an incompatible server schema with a clear message.
12. **Release notes are written for the client** in plain words, including any open question that affects them.
13. **Field Help is complete before release** (PRD v3 Part 4 §4.4 rule 1, Part 14 §10.5, CC-73): the build fails if any field key lacks English **or** Urdu help text; the Field Help "Missing help" filter must be empty (`RELEASE_CHECKLIST.md`).
14. **v3 schema changes are additive** (ADR-0004): new stock places, source types, pay types, waste types and number prefixes widen CHECKs in new migrations; retired v2 features are switched off, their tables and saved rows kept.
15. **Owner-controlled admin data survives upgrades and is in backups**: Settings, feature switches, Field Visibility rules (role and per-user), edited Field Help text with its versions, rate cards and approval requests. An upgrade never resets them to shipped defaults; new shipped help text fills only fields still at "Default".

## Procedure: cutting a release

1. Confirm `PRODUCTION_QA_CHECKLIST.md` is signed for the commit.
2. Bump versions; write CHANGELOG; tag.
3. Apply server migrations to staging; run the full suite against staging.
4. CI builds Windows and Linux artifacts; compute SHA-256; sign Windows binaries if a certificate is available.
5. Scan artifacts for secrets; check bundle contents list.
6. Clean-install test on fresh Windows and Linux VMs (`references/build-and-installers.md` script).
7. Upgrade test from the previous release with pending outbox rows, images and a locked month present.
8. Backup/restore test; reconciliation passes after restore.
9. Take production Supabase backup; apply production migrations; verify.
10. Publish installers, checksums, notes; client-site smoke test; record sign-off in `RELEASE_CHECKLIST.md`.

## Validation checklist

- [ ] Installer runs on a clean VM with no Python; app starts, logs in, saves, syncs.
- [ ] Upgrade preserves data, outbox and images; dashboard numbers identical before and after.
- [ ] Failed local migration leaves the previous DB usable.
- [ ] Restore from backup reconciles (INV-R, FIN-E4).
- [ ] No secrets in artifacts.
- [ ] Previous version installer available for rollback.
- [ ] Missing-help check passes (English and Urdu for every field key).
- [ ] Switches, field rules and edited help identical before and after upgrade.
- [ ] Part 15 golden scenario and Part 18 Integrity Check pass after upgrade.

## Failure prevention

| Risk | Prevention |
| --- | --- |
| App writes DB into `Program Files` (no permission) or install dir (wiped on upgrade) | per-user data dir |
| Missing Qt platform plugin / Tk DLL / Pillow codec at runtime | clean-VM test; explicit hidden imports |
| Antivirus flags one-file EXE | prefer one-folder build; sign binaries |
| Server migration breaks old clients | expand-then-contract migrations |
| Upgrade deletes outbox | backup + migration test with pending rows |
| Backup never tested | restore each cycle |

## Definition of Done

- Signed-off QA, reproducible CI build for both OSes, clean-install and upgrade tests passed with evidence, backups restored and reconciled, rollback path tested, no secrets shipped, client notes delivered.

## PRD and brief references

PRD v3: Part 3 §3.3 (suggested folders incl. `sql/`), Part 4 §4.3–4.4 (switches, Field Help release check), Part 14 §10.3–10.5 and §10.8 (field rules, switches, help text and Settings that must survive upgrades), Part 15 (post-upgrade smoke numbers), Part 17 CC-73, Part 18 (Integrity Check after restore). Project brief §2.1 (Supabase project, keys, `.env`), §2.3 (requirements), §4 rule 7 (numbered SQL files), §3 security note.
