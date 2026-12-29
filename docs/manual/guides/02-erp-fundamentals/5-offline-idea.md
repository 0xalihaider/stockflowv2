# The offline idea

StockFlow is **offline-first**: it always saves on your own PC. The internet is needed only to share records.

```mermaid
flowchart LR
    A["You press Save"] --> B[("Database<br/>on this PC")]
    B --> C["Upload queue"]
    C -- "when there is internet" --> D[("Server")]
    D -- "download" --> E[("Database on<br/>another PC")]
```

## What this means for you

- Saving takes the same time with or without internet.
- **Not yet synced: 4** in the status bar means that four saves are safe on this PC but not yet on the server.
- Other people see your entry only after your PC has uploaded it **and** their PC has downloaded it.
- When the internet returns, the upload starts by itself. You press nothing.
- Each upload carries its own identity. If the connection breaks and it is sent twice, the server counts it once.

## The server checks again

The server repeats the important checks, because two PCs may have worked on the same thing while offline.

| Result | Status in the list | What happens |
| --- | --- | --- |
| Accepted | Synced | Nothing to do |
| Refused by a rule | Refused | The entry leaves all totals. The Owner settles it. |
| Clashes with another PC's change | Conflict | The same |

Example: two PCs are offline, and each sells the last 100 metres of one quality. The first upload is accepted. The second is
refused, because the cloth is gone. The Owner sees **Sync conflicts (1)** and decides with the sales person.

The Owner has these choices: **Send again** (after correcting the record), **Cancel entry**, or **Approve and send** for entries
of a person who can no longer sign in.

## What needs a connection

| Works offline | Needs internet |
| --- | --- |
| New entries, edits, cancels | The first sign-in on a PC |
| All lists, balances and reports, from this PC's copy | Managing users and passwords |
| Attaching photos (sent later) | Switching a feature off |
| Printing and exporting | Deciding on a payment invoice |
| Offline sign-in for a few days | Opening a photo that was added on another PC, the first time |

## Good habits

1. Look at the status bar before you go home. Let the number reach 0 if you can.
2. Do not lend your sign-in. Your waiting entries are sent only when **you** are signed in.
3. Do not switch off or reinstall a PC that still has entries waiting.
4. Do not enter the same event again because a colleague cannot see it yet.

More: [Offline and sync](../offline-sync/index.md).

## Source and verification

- **Verified** (source read): `src/stockflow/sync/engine.py`, `src/stockflow/sync/outbox.py`,
  `src/stockflow/services/conflict_service.py`, `src/stockflow/services/auth_service.py`,
  `src/stockflow/services/payment_auth.py`, `src/stockflow/services/feature_service.py`.
- **Not verified** here: uploading to a real server. The verification reports in `docs/qa/` describe such tests.
