# Acceptance checklist

Complete this for each client before real work starts. Tick a line only when you have **seen** it. Write "not done" where it
was not done. The developer's own list is `RELEASE_CHECKLIST.md`.

Do every trial with invented entries. Agree with the client beforehand how they are removed: entries can be cancelled, not
deleted. The cleanest way is to rehearse on a separate test project.

## 1. Server

- [ ] New Supabase project, owned and paid for by the client
- [ ] Project reference checked before every command
- [ ] All migrations applied; count and last number match the source
- [ ] No table without Row Level Security
- [ ] Bucket `attachments` exists and is private; both file rules exist
- [ ] `admin-users` and `name-sign-in` deployed and tried
- [ ] Public sign-up off, anonymous sign-in off, minimum password length set
- [ ] Nightly Integrity Check scheduled, or a person named to run it
- [ ] First backup made, **restored in a drill**, and stored in a second place
- [ ] Attached files have their own backup plan

## 2. Installer

- [ ] Built from a committed, tagged version with all tests passing
- [ ] Packed address and publishable key belong to this client
- [ ] No secret key, `.env` file or database inside
- [ ] Branding belongs to this client
- [ ] SHA-256 recorded and compared on the client's PC
- [ ] Signed, or the client knows about the SmartScreen warning
- [ ] Previous installer kept (for an upgrade)

## 3. Clean PC

- [ ] Installed on a PC that never had StockFlow or Python
- [ ] First start, first Owner sign-in, role questions answered
- [ ] PC code set, different on every PC
- [ ] Backup folder on another disk; **Back up now** tried; the file exists
- [ ] A backup restored on a spare PC or test folder
- [ ] Disk encryption and Windows password on
- [ ] Program closed and started again without errors in the log

## 4. People and rights

- [ ] Each person has their own user; nobody shares the Owner's
- [ ] At least two people can act as Owner, or a recovery plan is written down
- [ ] Signed in once as Owner, Manager, Accountant and Viewer; each sees only what is agreed
- [ ] Money visibility confirmed by the client: by the present temporary policy a Manager sees entry amounts
- [ ] A deactivated test user can no longer work
- [ ] Temporary passwords were changed by their users

## 5. Working offline and with two PCs

- [ ] Entry with photo on PC 1 appears on PC 2, photo opens
- [ ] Entry saved offline uploads after reconnecting, once only
- [ ] Offline sign-in works for a person who signed in before
- [ ] The same record edited on two PCs shows a conflict, and the Owner can settle it
- [ ] Credit limit and stock checks tried from both PCs

## 6. Business check

- [ ] Factory settings, number prefixes, masters and rates checked by the client
- [ ] Opening stock, party balances, account balances and worker balances agreed **in writing** and match the program
- [ ] The complete [Training](../training/index.md) scenario done on a test project, with the expected figures
- [ ] Integrity Check on the server: all lines pass
- [ ] One print of each paper the factory uses, on its own printer
- [ ] Slowest screens tried on the factory's slowest PC
- [ ] Open business questions read and accepted by the client

## 7. Handover

- [ ] Client has: installer, checksum, this documentation, backup location, restore steps
- [ ] Client controls: Supabase account, database password, Owner sign-in
- [ ] Two people were trained in sync status, Sync conflicts and backups
- [ ] Support contact agreed, and what to send (see [Troubleshooting](../troubleshooting/index.md#what-to-send-to-support))
- [ ] Monthly restore drill has a date and a name ([Maintenance](../maintenance/index.md))

## Decision

| | Name | Date | Version | Result |
| --- | --- | --- | --- | --- |
| Deployer | | | | |
| Client's owner | | | | |

Go live only if parts 1 to 6 are complete. Any line that is "not done" needs the client's written acceptance of that risk.

## Source and verification

- `RELEASE_CHECKLIST.md`, `docs/DEPLOYMENT.md` section 9, `docs/qa/Final_Verification_2026-12-29.md`, adapted
- `PERMISSIONS_REFERENCE.md` section 7 and `docs/plan/STATUS.md` (temporary money policy, PD-91)
- On 29 December 2026 this list has not been completed for any client
