# Uninstaller audit, 29 December 2026

Read-only review of another session's uncommitted `services/uninstall.py`, `StockFlow.iss` and `test_uninstall.py`.
Those files were not edited and no uninstall was run. Its unit tests run in the full suite, on temporary folders only.

## What it does

| Question | Answer (from code) |
| --- | --- |
| Deletes business databases? | Only after two Yes answers, both defaulting to No. Every server's database |
| Deletes backups? | Yes, those matching StockFlow's names in the data folder, including pre-upgrade copies. A backup folder chosen in Settings elsewhere is kept |
| Deletes configuration, logs, photos, sign-ins? | Yes, same condition. Other files in the folder are kept |
| Silent uninstall, upgrade | Keeps everything |
| Unsent work | Counted first; a database that cannot be read gives a warning |
| Supabase | Not contacted |

## Findings

| ID | Severity | Finding | Suggestion |
| --- | --- | --- | --- |
| UN-1 | Medium | "Delete data" also deletes the default backups, so one decision removes every local way back. Without a server, or with unsent entries, the data is gone | Keep backups unless a third choice is made, or offer to save a backup elsewhere first |
| UN-2 | Low | `StockFlow.exe --purge-data` deletes with no question asked; the confirmations exist only in the installer | Require a second argument that only the uninstaller passes, or confirm in the program |
| UN-3 | Low | With an "all users" install the data folder is that of whoever runs the uninstaller; other users' data stays, and "No entries are waiting" speaks only for that one (not tested) | Say "for this Windows user", or offer per-user install only |
| UN-4 | Low | The whole `attachments` folder is removed, including any file a person put there | Accept |
| UN-5 | Low | No test covers `command()`, a linked or junction folder, or the dialogs | Add them |

The person can tell uninstalling from deleting data: the program is removed either way, and data needs two explicit
answers. Accidental loss needs two deliberate clicks on a non-default button.

Not verified by me: the other session's recorded 20 of 20 install, upgrade and uninstall checks; a clean Windows PC.


## Update: same day

- UN-1 fixed: backups are kept unless a third question, default No, is answered Yes (`--with-backups`).
- UN-2 fixed: `--purge-data` does nothing without `--confirmed`, which the installer passes.
- Tests: `tests/test_uninstall.py`. The script compiles with Inno Setup 6 (dummy payload, test name). The dialogs and
  an uninstall of this version were not run.
