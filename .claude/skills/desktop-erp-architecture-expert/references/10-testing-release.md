# 10. Testing, QA and release

## Test types [REC]

| Type | What | Tooling |
| --- | --- | --- |
| Unit | Domain rules, calculations (Decimal), validators | pytest |
| Integration | Services + real SQLite (temp file, WAL, FKs on), migrations | pytest fixtures |
| Database | Constraints, triggers, `PRAGMA foreign_key_check`, integrity after migration | pytest |
| UI | Widgets/presenters with pytest-qt (`qtbot`), offscreen platform in CI | pytest-qt |
| Sync | Outbox/apply idempotency, ordering, conflicts, rejection (see `scripts/outbox_sync_demo.py`) | pytest + fake server or staging Supabase |
| Offline | Full workflows with network disabled; badge states | pytest + network fault injection |
| Network interruption | Drop connection mid-push, mid-pull, mid-upload; kill app during sync | fault-injecting HTTP client |
| Cross-platform | Windows + Linux CI runners | CI matrix |
| Migration | Upgrade from every released schema version with production-size data | stored fixture DBs |
| Performance | Benchmarks for start-up, list load, save, sync batch | pytest-benchmark, timing logs |
| Packaging/installation | Install, start, upgrade, uninstall on clean VMs | manual + scripted smoke tests |
| Regression | Every bug gets a test | — |
| Server | RLS policies per role (allowed and denied cases), RPC validation | SQL tests against staging |

## Deployment checklist
- [ ] Version number and changelog updated; build id embedded
- [ ] `uv.lock` committed; dependencies scanned; licences recorded (PySide6 LGPL notices)
- [ ] No secret keys in the build (scan); production publishable key and URL
- [ ] Server migrations applied to staging, then production, before releasing clients that need them
- [ ] Client migrations tested from each previous version
- [ ] Packaged build produced on clean CI runners (Windows, Linux)
- [ ] Executables and installer code-signed
- [ ] Backups verified (server and sample client)

## Release-readiness checklist
- [ ] All tests green on Windows and Linux CI
- [ ] Installed-build smoke test on clean Windows VM: first run online, offline launch, create/edit/post offline, reconnect and sync, conflict path, rejected path, image upload, report print
- [ ] Upgrade test with real-size anonymised database; rollback procedure rehearsed
- [ ] Performance targets met on the slowest supported PC
- [ ] RLS denied-access tests pass for each role
- [ ] Support runbook updated (logs location, backup restore, re-sync)
- [ ] Release notes for users (what changed, any action needed)
