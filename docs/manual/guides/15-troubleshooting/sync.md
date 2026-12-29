# Sync problems

**Sync** sends your entries to the server and brings what others entered. How it works is in
[Offline and Sync](../offline-sync/index.md). An entry you saved is safe on your PC, also when sync does not work.

## Server not reachable

- **Symptom:** `Offline`, "Server not reachable, will retry".
- **Causes:** no internet; the server is stopped or busy; a firewall blocks it.
- **Diagnose:** open a website. Are other StockFlow PCs online? If websites work and all PCs are offline, look at the
  Supabase dashboard: is the project running, or paused?
- **Safe repair:** go on working. The program tries again by itself, first after some seconds, then less often, at most about
  every ten minutes. When the server is back, it sends at once.
- **Do not:** enter things twice or reinstall.
- **Who:** nobody at first; the internet provider, or the technical person if only StockFlow fails.

## Sign in to sync

- **Symptom:** "Sign in to sync" or "Sign out and sign in again to upload".
- **Cause:** the saved sign-in has ended, or you signed in offline and it cannot be renewed.
- **Safe repair:** sign out and sign in again while online. The waiting entries stay and then go up.
- **Who:** the user.

## Entries wait for another person

- **Symptom:** "2 waiting for the person who saved it to sign in".
- **Cause:** on a shared PC each entry goes up only in the name of the person who saved it.
- **Safe repair:** that person signs in on **this** PC, online, for a minute.
- **Who:** that person.

## Entries of a person who has left

- **Symptom:** in **Sync conflicts** the status "Needs approval" with "Saved by a user who is no longer active" or "No record
  of who saved it".
- **Safe repair:** the Owner checks the entry, types a reason and presses **Approve and send**. The server records both names.
  If the entry is wrong, **Cancel entry**.
- **Who:** the Owner, on the PC where the entry waits.

## Entries were refused

- **Symptom:** "Needs attention: 1 rejected, 0 conflicts" and, for the Owner, a button **Sync conflicts (1)** in the status bar.
- **Cause:** when the entry reached the server, a rule was broken. For example, another PC had sold the stock first, the month
  is locked, or the person's rights had changed.
- **Diagnose:** the Owner opens **Sync conflicts** on **that PC**. Refused entries are listed only on the PC where they were
  saved. Read **Reason**, and compare "This entry" with "On the server".

```mermaid
flowchart TD
    A[Refused entry] --> B{Is the entry right?}
    B -- "Yes, the reason can be removed" --> C[Remove the reason: unlock the month, add stock, give the right]
    C --> D["Send again, with a reason"]
    B -- "Partly" --> E[Correct the entry on its own screen first]
    E --> D
    B -- "No, or already entered on another PC" --> F["Cancel entry, with a reason"]
```

- **What not to do:** do not press **Cancel entry** because the warning disturbs you. "Cancel this entry? It will not be
  uploaded." means exactly that. The factory's books then lack this work. Later entries that depend on it show "Waiting for …"
  and cannot go either.
- **Who:** only the signed-in Owner: "Only the signed-in Owner resolves refused entries".

### Common reasons

| Reason shown | Meaning | Usual repair |
| --- | --- | --- |
| "this entry was changed on another PC" | Two people edited the same entry | Compare both. Keep the server's (Cancel entry), or correct and **Send again** |
| "PERM: your role cannot do this", "PERM: your role cannot use this screen" | The person's rights do not allow it, or were changed | Decide if the entry is right. The Owner can send it again in their name |
| "the month … is locked" | The month was closed on the server | The Owner unlocks it, sends again, and locks it again |
| "not signed in or inactive user" | The person was deactivated | See "Entries of a person who has left" |
| "choose a new password first" | A temporary password was in use | The person changes the password; then send again |
| "PERM: only the Owner approves entries" | Someone else tried to approve | The Owner does it |
| "the server failed 5 times: …" | A fault on the server with this entry | Send the full text to support, then **Send again** after the repair |
| "unexpected server answer: …" | The program and the server do not match | Support: check versions and migrations |

Messages about stock, credit or amounts are explained in the chapter of the screen where the entry was made.

## Number already used

- **Symptom:** "another PC already used this entry number. Give each PC its own PC code in Settings."
- **Cause:** two PCs without a PC code, or with the **same** code, worked offline and took the same next number. This also
  happens after a backup of one PC was restored on another.
- **Diagnose:** Settings > This PC on both PCs.
- **Safe repair:**
    1. The Owner gives each PC a different code. Only later entries use it; saved numbers do not change.
    2. Compare the refused entry with the one that has this number on the server. They are normally two **different** real
       events, so both are needed.
    3. Enter the refused one again as a new entry: it gets a new number. Check that it is in the list, then cancel the refused
       one in **Sync conflicts**. If others depend on it, ask support first.
- **Do not:** press **Send again** without a change. It sends the same number, so it is refused again (**Inferred** from
  the code). Do not cancel first and forget to enter it again.
- **Who:** the Owner.

If a PC code is refused: "1 to 4 letters or digits, starting with a letter, or blank".

## Another PC's entry does not appear

1. On the PC where it was saved: is `Not yet synced: 0`? If not, the problem is there.
2. On your PC: is it `Online` and `Synced`? Wait a minute.
3. Search the list without filters and without a date limit.
4. Are both PCs connected to the same server? Compare the `server=` line in both logs.
5. May your role see this screen? Ask the Owner.

## Could not download

- **Symptom:** "Could not download … (see log)" or "Could not download changes (see log)".
- **Cause:** one kind of data was refused or could not be stored. Other kinds go on. Typical: the program and the server have
  different versions.
- **Safe repair:** wait for the next run. If it stays, send the log.
- **Do not:** trust stock and balances on this PC until it says `Synced` again.
- **Who:** support.

## Lines were corrected from the server

- **Symptom:** "Synced. 3 line(s) on this PC were corrected from the server."
- **Meaning:** this PC had calculated something from incomplete data, and the server's result replaced it. No action is needed.
  If it appears every day, tell support.

## Entries for another server

- **Symptom:** at the start: "… entries saved on this PC for another server are not uploaded yet."
- **Cause:** this PC was connected to another server before. Its data is kept apart.
- **Safe repair:** if that data matters, go back to the program for that server and let it sync. If it was only a test, support
  can decide to leave it.
- **Do not:** delete the file named in the message before you know what it holds.
- **Who:** support.

## Sync error

- **Symptom:** "Sync error (see log)".
- **Safe repair:** close and start once. If it stays, make a backup (Settings > Backup > **Back up now**) and send the log.
- **Who:** support.

## Source and verification

- `src/stockflow/sync/worker.py`, `sync/engine.py` (`backoff_seconds`, `SERVER_FAULT_TRIES`), `sync/outbox.py`
- `src/stockflow/services/conflict_service.py`, `ui/pages/conflicts.py`
- `src/stockflow/infrastructure/supabase_gateway.py` (`_NUMBER_USED`), `services/number_series.py`
- Server reasons: searched in `supabase/migrations/`
