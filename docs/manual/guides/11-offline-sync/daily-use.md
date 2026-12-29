# Working day to day

## What works without internet

| Task | Offline? | Notes |
| --- | --- | --- |
| Sign in | Yes, with limits | Only a person who has signed in online on this PC, and only for a number of days (3 unless the Owner changes it) |
| First sign-in on a PC | **No** | Needs internet once |
| New entries on every Operations, Processing, Sales, Finance and Payroll screen | Yes | Saved here, sent later. A [PC duty](#one-pc-for-one-kind-of-entry) can stop you |
| Editing and cancelling entries, where your role allows it | Yes | The server checks again later |
| Parties, qualities, looms, employees and other masters | Yes | A new party's code is given by the server, so it appears after sync |
| Stock, ledgers, dashboard and reports | Yes | They show what is on this PC, as old as the last download |
| Attaching a photo or PDF | Yes | Uploaded after its entry |
| Opening a photo added on another PC | **First time needs internet** | After that it opens offline on this PC |
| Approving entries from the **Approvals** button | Yes | The decision waits in the queue |
| Payment Approval (approve, reject, scan again) | **No** | The decision is made on the server at once |
| Users, Roles, password change | **No** | These screens say "This screen needs internet and a signed-in server session." |
| Switching a feature **off** | Not after an offline sign-in | The server must check for open records |
| Audit Log | In part | Offline it lists only what was done on this PC |
| Integrity Check | In part | The check of this PC works; the server check needs internet |

## Reading the status bar

The text at the bottom left of the main window has up to four parts, for example
`Offline | Not yet synced: 4 | Server not reachable, will retry`.

| First word | Meaning |
| --- | --- |
| **Online** | The server answered at the last sync. It does not promise that everything was sent: read the rest of the line |
| **Offline** | The server did not answer |
| **Local only** | No server is set up on this PC, or the last run stopped with an error |

| Message | What it means | What to do |
| --- | --- | --- |
| Synced | Everything was sent and everything was downloaded | Nothing |
| *N* waiting to upload | *N* entries are still in the queue | Wait. If the number stays the same for long, see [Problems](recovery.md) |
| Server not reachable, will retry | No connection, or the server is not answering properly | Keep working. Check the internet |
| Sign in to sync | There is no valid server sign-in | Sign out, then sign in while online |
| Sign out and sign in again to upload | The same, and entries are waiting | Do it soon: nothing is sent until then |
| *N* waiting for the person who saved it to sign in | Another person's entries are on this PC | That person signs in here while online |
| Needs attention: *N* rejected, *N* conflicts | The server refused an entry | Tell the Owner. See [Sync conflicts](sync-conflicts.md) |
| Could not download ... (see log) | One or more lists were not refreshed | Your entries were sent. Figures may be old. Tell the Owner if it stays |
| *N* photo(s) could not be uploaded | The server or this PC could not handle a file | See [Photos](photos.md) |
| Synced. *N* line(s) on this PC were corrected from the server | This PC had worked out figures that differ from the server's | The server's figures are used now. Check the stock or balance you were working with |
| Change your password: sign out and sign in | You are still on a temporary password | Do that. Nothing is sent before |
| This user is no longer active | The Owner deactivated you | You are signed out |
| Sync error (see log) | An unexpected fault | Tell support and keep the log file |

**Offline sign-in** at the right means you signed in without the server.

## The state of one entry

Lists have a sync column, and each entry shows its state in its detail window.

| State | Meaning |
| --- | --- |
| Not yet synced | Saved on this PC, waiting in the queue |
| Synced | The server has it |
| Refused | The server did not accept it. A refused new entry **no longer counts** in stock, ledgers and cash on this PC |
| Conflict | Someone changed the same record first |

Master lists show the same state in small letters: `pending`, `synced`, `rejected`, `conflict`.

## When does it sync?

- About one second after you save.
- Every 30 seconds while the program is open and someone has signed in. The interval can be changed in the settings file.
- There is no "Sync now" button.
- Nothing is sent while the sign-in window is showing after a start, or while the program is closed.

At the end of the day, wait until **Not yet synced** is 0 before you close the program. If there is no internet, close
it normally; the entries stay in the queue.

!!! warning "Signing out while offline"

    **Sign out** removes your saved server sign-in from this PC. You can sign in again offline, but nothing is uploaded
    until you sign in once with internet. If you will be offline for a while, close the program instead of signing out,
    unless another person uses the PC.

## Numbers on paper, and the PC code

Entry numbers are given by the PC, not by the server, so a number is ready without internet. Two PCs that are both offline
can therefore give the same number. The server accepts the first and refuses the second with this message:

> another PC already used this entry number. Give each PC its own PC code in Settings.

Prevent it: the Owner opens [Settings](../../admin/12-8-settings.md), tab **This PC**, and gives every PC its own code (1 to
4 letters or digits, starting with a letter). With code `A`, a Bora Entry is numbered `BE-A-0045` instead of `BE-0045`.
Do this before the second PC is used.

## One PC for one kind of entry

The Owner can say that one kind of document is entered on one PC only. This is a **PC duty**. The setting *PC duties apply*
has three values: **Never**, **When offline** (the default) and **Always**. With no document assigned, nothing is blocked.

"When offline" means that you **signed in** without the server. If you signed in online and the internet failed later,
the duty is not applied. To be strict, choose **Always**.

## Source and verification

- `src/stockflow/ui/main_window.py`: `MainWindow.on_sync_status`
- `src/stockflow/sync/worker.py`: `SyncWorker.run_now`, `SyncWorker.nudge`
- `src/stockflow/services/offline_login.py`: `OfflineLogin.verify`; `src/stockflow/domain/settings.py` (3 days)
- `src/stockflow/services/user_admin_service.py`, `src/stockflow/services/payment_auth.py`,
  `src/stockflow/services/feature_service.py`, `src/stockflow/services/audit_log.py`,
  `src/stockflow/services/reconciliation.py`: what needs the server
- `src/stockflow/services/number_series.py`: `LocalSeries`, `set_device_code()`
- `src/stockflow/services/pc_duties.py`: `check_pc_duty()`
- `src/stockflow/infrastructure/supabase_gateway.py`: `SupabaseGateway.sign_out`
- **Verified by running**: `tests/test_offline_login.py`, `tests/test_pc_duties.py`. Every other statement was read in the
  code. **Not verified**: the wording on screen was not checked by eye.
