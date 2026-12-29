# How sync works in detail

For support staff and developers. Everyday users do not need this page.

## Where the data lives

| What | Windows | Linux |
| --- | --- | --- |
| Database | `%LOCALAPPDATA%\StockFlow\stockflow.sqlite3` | `~/.local/share/StockFlow/stockflow.sqlite3` |
| Photos and PDFs | `%LOCALAPPDATA%\StockFlow\attachments\` | `~/.local/share/StockFlow/attachments/` |
| Backups (default) | `%LOCALAPPDATA%\StockFlow\backups\` | `~/.local/share/StockFlow/backups/` |
| Settings file | `%LOCALAPPDATA%\StockFlow\config.toml` | `~/.config/StockFlow/config.toml` |
| Log files | `%LOCALAPPDATA%\StockFlow\Logs\stockflow.log` | `~/.local/state/StockFlow/log/stockflow.log` |
| Sign-in tokens and offline password checks | Windows Credential Manager | The desktop keyring (Secret Service) |

The Windows paths were printed on a Windows PC. The Linux paths are the defaults of the `platformdirs` library and were
**not verified** on a Linux PC. For a second server, the first three are under `projects/<server name>/`.
From source, `uv run stockflow --paths` prints the paths in use.

Photos are stored by content: `attachments/<first two characters>/<fingerprint>.webp`. The *fingerprint* (SHA-256) is a
number worked out from the file, so the same picture is stored once.

## The queue (table `outbox`)

Each save adds one row, in the same database transaction as the entry itself. A *transaction* is a group of changes that
happen all together or not at all.

```mermaid
stateDiagram-v2
    [*] --> pending: Save
    pending --> done: accepted
    pending --> retry: no clear answer
    retry --> done: accepted
    retry --> retry: still no answer
    pending --> rejected: a rule refused it
    pending --> conflict: record changed elsewhere
    retry --> rejected
    retry --> conflict
    rejected --> cancelled: Owner cancels, or resends as a new row
    conflict --> cancelled: Owner cancels, or resends as a new row
    done --> [*]
    cancelled --> [*]
```

| State | Meaning | Sent again by itself? |
| --- | --- | --- |
| `pending` | Never tried | Yes |
| `retry` | Tried; the result is unknown or the server had a fault | Yes, at `next_attempt_at` |
| `rejected` | Refused by a rule | No |
| `conflict` | Based on an old version | No |
| `done` | On the server | Finished |
| `cancelled` | Given up, or replaced by a new row (`replaced_by`) | Finished. The row is kept |

Other useful columns: `client_doc_id` (the hidden number), `rpc` (server function), `payload` (what is sent), `author_id`,
`depends_on`, `attempts`, `last_error`, `server_result`, `approved_by`.

## One sync run

```mermaid
sequenceDiagram
    participant W as Sync worker (own thread)
    participant L as Local database
    participant S as Server
    W->>S: Is this user still active? (sf_my_profile)
    loop queue, oldest first, up to 200
        W->>S: one entry (one function call)
        S-->>W: applied, duplicate, conflict or rejected
        W->>L: mark the queue row and the record together
    end
    W->>S: Which fields are hidden from me? (sf_hidden_fields)
    loop each list
        W->>S: changes after my bookmark
        S-->>W: up to 500 rows
        W->>L: save the rows and the new bookmark together
    end
    W->>S: Compare book lines the server never sent back
    W->>S: photos whose entry is on the server
```

It runs every 30 seconds (`sync_interval_seconds`), and within about a second of a new save.

### Order of sending

- Oldest first, but an entry waits for the entries it needs (`depends_on`). A Sizing Output waits for its Sizing Input.
- One stuck record does not stop unrelated records.
- A row is sent only by the person who saved it, or by the Owner who approved it.

### Retries

| Answer | What the program does |
| --- | --- |
| No connection, timeout, too many requests, database not reachable, function missing | Marks this entry `retry` and stops the run; the rest of the queue is not tried |
| Fault inside the server (PostgreSQL code `XX...`) | Tries this entry up to 5 times, then marks it `rejected`. The rest of the queue continues |
| Sign-in not valid | Stops. Nothing is changed in the queue |
| Rule refusal | Marks `rejected`. Never retried by itself |

The waiting time starts at up to 5 seconds and doubles to a maximum of 10 minutes. Half of it is random, so that many PCs do
not call at the same moment. When the server becomes reachable again, all waiting times are cleared and sending
starts at once.

### No duplicates

1. The number `client_doc_id` is fixed when the entry form opens, so pressing Save twice gives one entry.
2. The server keeps every number it has handled, with its answer, in `applied_doc`.
3. If the same number arrives again, the server changes nothing and returns `duplicate` with the first answer.
4. The PC treats a duplicate as saved **only if the first answer was `applied`**.

This stops technical doubles. It cannot stop two people typing the same bill. For that the program shows a
possible-duplicate warning on some entries.

## Downloads

Each list on the server gives its rows a rising change number. The PC remembers the last number it has (table
`sync_cursor`) and asks only for later ones. PC clocks are not used.

- A record that you changed and have not sent is not overwritten. The server's version is put aside in `server_copy` for the
  comparison in Sync conflicts.
- If one list fails, the others still download. "Last synced" moves only when all of them succeeded.
- When the Owner changes which fields you may see, the PC removes the values that are now hidden, and downloads
  everything again.
- Nothing is ever deleted. A cancelled entry stays in the list as cancelled.

### When the server's figures differ

Both the PC and the server work out stock and ledger lines. If they differ, for example because another PC came first, the
server's line counts. The local line is kept and marked in `superseded_line`. It no longer counts in any total.

## Accounts and queue on an offline PC

After an online sign-in the PC keeps a one-way code of the password (scrypt with a random salt) in the system keyring, never
the password. Offline, the typed password is checked against it. When the Owner deactivates someone, each PC
removes that code the next time another person syncs there.

## Difference from the rule file

`OFFLINE_SYNC_RULES.md` rule SYNC-15 describes deleting the local photo after upload. The program keeps it.

## Source and verification

- `src/stockflow/config.py`: `AppPaths.default`, `AppConfig.load`
- `src/stockflow/infrastructure/db/migrations/0001_foundation.sql` to `0007_approvals.sql`: the queue table
- `src/stockflow/sync/outbox.py`: `enqueue()`, `rebase_pending()`
- `src/stockflow/sync/engine.py`: `SyncEngine.run_once`, `backoff_seconds()`, `SERVER_FAULT_TRIES`
- `src/stockflow/sync/pull.py`: `pull_stream()`, `PAGE`
- `src/stockflow/services/book_sync.py`: `differences()`
- `src/stockflow/services/field_scrub.py`: `refresh()`
- `src/stockflow/services/auth_service.py`: `AuthService.check_current_user`
- `supabase/migrations/20270107000000_posting.sql`: `claim_doc()`; `supabase/migrations/20261228000000_pull_cursor.sql`
- **Verified by running**: `tests/test_offline_sync.py`, `tests/test_pull.py`, `tests/test_sync_server_differences.py`,
  `tests/test_outbox_author.py`; the table columns were read from a new empty database (schema version 59).
