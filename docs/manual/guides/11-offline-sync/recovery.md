# Problems, recovery and limits

## How to spot a problem

Look at these four things once a day on every PC:

1. **Not yet synced** should be 0 at some moment every day.
2. **Needs attention** should not appear. If it does, see [Sync conflicts](sync-conflicts.md).
3. Open any entry: its window says "Last synced: ..." with a date and time. It should be from today.
4. The Owner runs the [Integrity Check](../../admin/12-7-integrity-check.md) and gets no differences.

Hold the mouse over a list used for picking a record, for example a party. It says when this PC last had a full download. If
the list is empty it says "None as of ..." or "Nothing downloaded yet". A record that is missing here may exist on another PC.

## What to do

| Sign | Likely cause | Do this |
| --- | --- | --- |
| Offline, but websites open | The server is down or paused, a firewall blocks it, or the PC has a wrong server address | Keep working. If other PCs are online, check this PC's firewall and settings file. If all are offline, tell support |
| The number of waiting entries never falls, and the message says "Sign out and sign in again to upload" | No valid server sign-in | Sign out and sign in with internet |
| It never falls, and it says "waiting for the person who saved it" | Another person's entries | That person signs in on this PC while online |
| The connection works but it stays "Server not reachable, will retry" | The server is older than the program: a function is missing | Support must bring the server up to date. The entries stay in the queue and go up afterwards |
| "Needs attention" | Refused or clashing entry | The Owner uses Sync conflicts |
| Everything is synced but an entry of another PC is missing | That PC has not sent it yet | Look at the status bar of **that** PC |
| "... entries saved on this PC for another server are not uploaded yet" at start | The program was pointed at another server | See [Another server](#another-server) |
| "Offline sign-in ran out after ... days" | Too long without an online sign-in | Connect to the internet and sign in |
| "this PC's date is earlier than the last sign-in" | Wrong Windows date | Correct the date and time |

More cases are in [Troubleshooting](../troubleshooting/index.md).

## Recovering from an interruption

You normally do **nothing**. This is what the program does by itself:

| What happened | Result |
| --- | --- |
| Power cut or crash during Save | The whole entry is there, or none of it. Look in the list before you type it again |
| Power cut after Save, before the upload | The entry is in the queue and goes up after the next sign-in |
| The connection broke while sending | The program does not know if the server got it. It sends the same entry again with the same hidden number, and the server recognises it. No double entry |
| The connection broke during a download | The download continues from the last completed part |
| The program was closed for days | The queue is kept. There is no time limit |

### Steps when you are not sure

1. Do **not** type the entry again.
2. Start StockFlow and sign in with internet.
3. Find the entry in its list. *Synced*: finished. *Not yet synced*: wait one minute.
4. Not in the list: it was not saved. Enter it now.
5. If the queue still does not move after some minutes, note the exact status bar text and give it to support with the
   log file. Do not delete anything.

### Things you must not do

- Do not delete `stockflow.sqlite3` or the files next to it (`-wal`, `-shm`). They hold entries that exist nowhere else.
- Do not copy the database to another PC. Two PCs would then send the same queue and give the same numbers.
- Do not put the data folder on a network drive. The program refuses to use a database there when the drive does not
  support the safe writing mode (WAL).
- Do not restore a backup while entries wait. The program refuses unless it is forced. Send first, then restore.
- Do not uninstall while entries wait.

Restoring an older backup on a PC is safe for the server: entries it already has are recognised, not doubled. Entries that
were saved after the backup and not sent are lost from the working database; the program first makes a safety copy.

## Shared PCs

Several people can use one PC, one after the other, each with their own sign-in.

- An entry is always sent in the name of the person who saved it. If Ali saved it offline and Sara signs in, Ali's entry
  waits until Ali signs in on that PC while online. (Demo names.)
- Everyone on the PC uses the same local database. Screens hide what a role may not see, but the file itself is **not
  encrypted**. Use a separate Windows account per person if that matters.
- If the person was deactivated, the entry appears for the Owner in Sync conflicts as *Needs approval*.
- Each person needs one online sign-in on that PC before they can sign in offline there. Five wrong passwords in a row lock
  the offline sign-in for 15 minutes.
- Sign out before the next person sits down.

## Another server

Each server has its own local database, so test data and real data never mix. The first server's data is in the main data
folder. Data of any other server is in `projects/<server name>` inside it. If the program is pointed back to the first server,
its entries are there again and are sent. Never copy entries from one to the other.

## Known limits

| Limit | Effect |
| --- | --- |
| Two offline PCs without PC codes give the same number | The second entry is refused. Set PC codes |
| Two offline PCs can sell or use the same stock | The first to arrive wins. The other is refused |
| Two offline PCs can use the same supplier advance on a new bill | Recorded in the project status as not refused by the server. **Not verified** here |
| Refused entries can be settled only on the PC that made them | The Owner has to sign in there |
| A decision made while offline is based on old figures | Check the last download time before a large sale on credit |
| No "Sync now" button, and no list of waiting entries for ordinary users | Only the count and each entry's own state are shown |
| The reason for a failed photo is not shown | Support must look in the database |
| If the server is out of date, one entry that needs a new function holds back the whole queue and all downloads | The status looks like a network fault |
| The local database is not encrypted | Protect the PC and the Windows account |

## Source and verification

- `src/stockflow/sync/engine.py`: `SyncEngine.run_once`, `TransientError`
- `src/stockflow/infrastructure/supabase_gateway.py`: `SupabaseGateway._execute` (missing function = `PGRST202`)
- `src/stockflow/ui/freshness.py`: `note()`, `mark()`
- `src/stockflow/services/server_scope.py`: `paths_for_server()`, `unsent_elsewhere()`
- `src/stockflow/services/backup.py`: `restore()`
- `src/stockflow/services/offline_login.py`: `TRIES`, `OfflineLogin.verify`
- `src/stockflow/infrastructure/db/connection.py`: `connect()`
- **Verified by running**: `tests/test_fault_kill.py`, `tests/test_upload_author.py`, `tests/test_server_scope.py`,
  `tests/test_startup_safety.py`. **Inferred**: the likely causes in the first table.
