# Verification plan: staging and clean Windows (29 December 2026)

Nothing here has been run. Record the result and evidence beside each line.

## A. Staging project (needed first)

Setup, each step after the owner's approval:

1. A new Supabase project that is **not** `pxaylcnpmfnvkeajyaiu`, with its own credentials file (not the development
   `.env`). Check the project reference in the URL before every command.
2. Apply all migrations, then deploy `admin-users` and `name-sign-in --no-verify-jwt`.
3. Create one Owner, then one Manager, Accountant and Viewer from the app.

| ID | Check | Expected |
| --- | --- | --- |
| S1 | Sign in by email and by User Name, each role | Menu matches the role |
| S2 | Six wrong passwords, also in parallel | Locked out as designed |
| S3 | Owner resets a password | Forced change before anything can be saved |
| S4 | Save one entry of each module on PC 1, download on PC 2 | Same figures on both; Integrity Check clean |
| S5 | Work offline on two PCs, then connect | No duplicates; conflicts appear in Sync Conflicts |
| S6 | Attach a photo offline, then connect | Stored once as WebP |
| S7 | Set a money rule for Manager | Refused with the policy message |
| S8 | Hide a non-money field for Manager | Field gone after sync |
| S9 | Manager and Accountant compare party, cash and bill balances with the Owner | Equal where the role has the screen |
| S10 | Deactivate a user while their PC has unsent entries | Signed out; entries wait for the Owner |
| S11 | Payment authorization on, approve one invoice | Only the approved payment posts |
| S12 | Server backup, then restore into an empty project | Row counts match |

## B. Clean Windows PC or VM (no Python)

Build first, after approval: commit is not needed, but run `uv sync`, then
`packaging\windows\build.ps1 -EnvFile <staging credentials file>`. Without `-EnvFile` it takes `.env`.

| ID | Check | Expected |
| --- | --- | --- |
| W1 | Install as a normal user | No administrator prompt; starts |
| W2 | First sign-in, create masters, Bora Entry with a photo | Saved and uploaded |
| W3 | Start a second copy | Message that it is already open |
| W4 | Install the previous build, enter offline entries, upgrade | Entries kept and then uploaded; backup written |
| W5 | `--backup`, then `--restore` with the app open and closed | Refused while open; restored when closed |
| W6 | Damage the database copy and start | Message names the newest backup |
| W7 | Uninstall with default answers, reinstall | Data and backups kept |
| W8 | Silent uninstall | Data kept |
| W9 | Screens at 1366x768 and at 125% and 150% scaling | Save and messages visible; no clipped fields |
| W10 | Urdu labels and slip print; than label and challan print | Readable |
