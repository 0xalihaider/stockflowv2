# Backup and Restore

A **backup** is a copy you can go back to. **Restoring** is putting that copy in use again. StockFlow has two places with
data, and each needs its own backup.

```mermaid
flowchart LR
    P[(Database and photos<br/>on each PC)] -->|every day, by the program| B1[Backup folder<br/>zip file]
    P <-->|sync| S[(Server database<br/>and stored files)]
    S -->|by a person or a schedule| B2[Server dump]
    S -->|separately| B3[Copy of the stored files]
    B1 -->|you arrange this| O[Second disk or place]
    B2 --> O
    B3 --> O
```

| Page | For |
| --- | --- |
| [Backup of a PC](pc-backup.md) | Everyone who looks after a PC |
| [Restore a PC](restore.md) | Support, or the Owner with support |
| [Server backup](server-backup.md) | The technical person |

## What is covered

| Data | In the PC backup | In the dumps of `server_backup.sh` |
| --- | --- | --- |
| Entries, masters and books downloaded to this PC | Yes | Yes, all of them |
| Entries not uploaded yet | **Yes, and only here** | No |
| Data this user may not see | No, it is not on the PC | Yes |
| Photos saved or opened on this PC | Yes | No |
| All photos of the factory | No | **No**: copy the storage separately |
| User accounts and roles | Only what this PC needs | Yes |
| Passwords and saved sign-ins | No | Password hashes, in the `-users` file |
| Settings of this PC: PC code, backup folder, days | Yes | No |
| `config.toml` | No | No |
| Program and installer | No | No |
| Edge Functions, sign-in settings, nightly job | No | No |

## Is sync a backup?

No. Sync copies mistakes too. A wrong entry or a wrong cancellation reaches every PC. The PC's copy holds only what its
user may see, and the server cannot give back entries that never left a broken PC.

## A simple plan

| How often | What | Who |
| --- | --- | --- |
| Every day | The program writes a backup on each PC by itself | Automatic, while the program is open |
| Every week | Check that a new file is in each backup folder, and that it is on another disk | Named person |
| Every week, and before every server change | Server dump and copy of the stored files | Technical person |
| Every month | Restore one PC backup and one server dump in a test place | Technical person |
| Before an upgrade | **Back up now** on each PC, and a server dump | Whoever upgrades |

Keep one copy away from the building.

!!! danger "Backups are confidential"
    PC backups and server dumps are **not encrypted**. They contain wages, prices, customers and balances; the
    server's `-users` file also holds password hashes. Keep them on an encrypted disk that only trusted people can reach.
    Do not send them by email or chat.

## Source and verification

- `src/stockflow/services/backup.py`, `tools/server_backup.sh`
- Backup, restore, refusal of a wrong file, and restore over a damaged database were run for this page from the source
  code in an empty temporary folder on 29 December 2026
