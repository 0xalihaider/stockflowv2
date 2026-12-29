# Troubleshooting

Find your problem by what you **see**. Each entry gives the symptoms, the cause, how to find out, a safe repair, what not to
do, and who is needed.

## First, always

1. **Read the whole message** and take a photo of it.
2. **Look at the status bar** at the bottom of the window: online or offline, and how many entries wait.
3. **Check the list before you enter something again.** The entry may have been saved.
4. **Do not delete** the folder `%LOCALAPPDATA%\StockFlow`, and do not uninstall with "delete data". Unsent entries exist
   only there.
5. Close and start the program once. This is safe: saved entries stay.

## Find your problem

| You see | Go to |
| --- | --- |
| "Wrong user name or password", "No internet. The first sign-in on this PC needs internet.", any trouble before the main window | [Sign-in problems](sign-in.md) |
| "Server not reachable, will retry", "Sign in to sync", "Sync conflicts (2)", another PC's entry is missing | [Sync problems](sync.md) |
| "another PC already used this entry number …" | [Sync problems](sync.md#number-already-used) |
| "1 photo(s) could not be uploaded", a receipt does not open | [Photos and receipts](photos.md) |
| "Your role cannot …", a missing menu item, an empty field | [Permissions and missing things](permissions.md) |
| "StockFlow cannot open its database and has changed nothing.", "StockFlow is already open on this PC.", the program does not start | [The program or database does not open](startup-database.md) |
| SmartScreen warning, installer waits, wrong server after installation, slow screens | [Installer and speed](installer-performance.md) |
| Migration errors, Edge Function errors | [Server problems](server.md) |
| "Something went wrong and the last action may not be saved. …" | [Unexpected error](#unexpected-error) below |

## Read the status bar

| Text | Meaning | Worry? |
| --- | --- | --- |
| `Online` and `Synced` | Everything was sent and received | No |
| `Offline` and `Not yet synced: 5` | Five entries wait on this PC | Not for a short time. Entries are safe on the PC |
| `Local only` | No server is set for this program, or the first sync has not finished | Yes, on a normal client PC |
| `Needs attention: 1 rejected, 0 conflicts` | The server refused an entry | Yes. The Owner must act |
| `Sync error (see log)` | An unexpected fault | Yes, if it stays for some minutes |

A photo that waits is not counted in "Not yet synced".

## Unexpected error

> Something went wrong and the last action may not be saved. Check the list before entering it again.
> Details are in the log file. (…)

- **Cause:** a fault in the program that it did not expect.
- **Do:** open the list and look for your entry. If it is there, do not enter it again. If it is not, enter it once more. If
  the message comes back, stop and send the log to support.
- **Do not:** press Save again and again.
- **Who:** support or the developer, if it happens twice.

## The log file

Windows: `%LOCALAPPDATA%\StockFlow\Logs\stockflow.log`. Paste this path into the address bar of File Explorer.

The log keeps the latest files (`stockflow.log`, `stockflow.log.1` to `.5`, about 2 MB each). It is made to hold no
passwords. It can show the server address, folder names, record numbers and error texts, so treat it as private.

Useful lines: the start line with the version and data folder, the line `server=… settings_from=… database=…`, and lines with
`WARNING` or `ERROR`.

For more detail support can start the program once with `--debug`.

## What to send to support

- [ ] Photo of the message and of the status bar
- [ ] What you did just before, and the time
- [ ] Your role and the PC's name or PC code
- [ ] StockFlow version (Windows Settings > Apps)
- [ ] The `Logs` folder
- [ ] For an entry: its type and number

Never send your password. Do not send the database or a backup unless the Owner agrees: they contain wages and balances.

## Things that are never a repair

| Action | Consequence |
| --- | --- |
| Deleting `stockflow.sqlite3` or the data folder | Every entry that was not uploaded is lost for good |
| Deleting only the `-wal` or `-shm` file beside the database | The latest saved entries can be lost, or the database damaged |
| Answering Yes to "delete all StockFlow data" when uninstalling | Same as deleting the data folder |
| Copying the database file while the program runs | The copy can be incomplete. Use **Back up now** |
| Two PCs opening one database on a shared drive | Not supported; damage is possible |
| Changing rows by hand in the local or server database | Stock, ledger and audit log stop agreeing |
| Cancelling a refused entry just to make the warning go away | The entry never reaches the server; the work is missing |
| Installing an older version over a newer one | An old program works on a database it does not understand |

## Source and verification

- `src/stockflow/ui/main_window.py`: `on_sync_status`; `src/stockflow/sync/worker.py`: `run_now`
- `src/stockflow/app.py`: `show_unexpected_error`, `run`; `src/stockflow/logging_setup.py`
- All messages in this part are quoted from the source code of 29 December 2026
