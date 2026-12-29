# Permissions and missing things

What each role may do is in [Roles and Permissions](../roles-permissions/index.md).

## Why is something missing?

| What is missing | Possible reason | Who can change it | Where |
| --- | --- | --- | --- |
| A whole menu item | No *view* right | Owner | [Roles and Permissions](../../admin/12-2-roles-and-permissions.md) |
| A menu item for everyone, also the Owner | The feature is switched off | Owner | [Feature Control](../../admin/12-4-feature-control.md) |
| One field or column | A Field Visibility rule, or a cost, pay or money field your role does not see | Owner | [Field Visibility](../../admin/12-3-field-visibility.md) |
| A button (Add, Edit, Cancel) | No right for this action | Owner | Roles and Permissions |
| Entries of another PC | Sync | See [Sync problems](sync.md) | |
| **Sync conflicts** or **Approvals** button | You are not the signed-in Owner, or nothing waits | | |

Changed rights and switches appear **after signing out and in again**.

## Your role cannot do this

- **Symptom:** for example "Your role cannot add here", "Your role does not see salaries", "Only the Owner locks and unlocks a
  month", "Only the Owner enters opening stock", or a reason that starts with "PERM:".
- **Cause:** the rules work as set. The server checks again, so another PC does not help.
- **Safe repair:** ask the Owner. The Owner decides whether you get the right or does the task personally. Then sign out and in.
- **Do not:** borrow the Owner's sign-in. The audit log then names the wrong person. Do not make everybody an Owner.
- **Who:** the Owner.

## Approvals

| Message | Meaning |
| --- | --- |
| "Someone else has to decide your own request" | You cannot approve what you asked for |
| "Your role cannot decide this request" | Another role decides |
| "An accountant cannot approve this; a Manager or the Owner decides" | Payment authorization |
| "Your role does not see all of this entry; it cannot approve it" | A field is hidden from you. Someone who sees everything decides |
| "this request was changed or decided on another PC" | Already done elsewhere. Wait for the sync and look again |

## This PC may not enter this document

- **Symptom:** "Bora entry is entered on PC A only. This PC is B."
- **Cause:** the Owner has given this kind of document to one PC (Settings > Display, access and PCs, "PC duties apply").
- **Safe repair:** enter it on the named PC, or the Owner changes the setting.
- **Do not:** give this PC the other PC's code. Numbers would then clash.

## The month is locked

- **Symptom:** "date: … is locked; the Owner must unlock it first".
- **Cause:** the month was closed, so that finished figures do not change.
- **Safe repair:** check the date first: a wrong date is the usual reason. If the entry really belongs there, the Owner unlocks
  the month, you save, and the Owner locks it again.
- **Do not:** use a date in the open month only to be able to save. Costs then fall in the wrong month.

## The Users page does not work

| Message | Cause | Repair |
| --- | --- | --- |
| "This screen needs internet and a signed-in server session." | Offline, or signed in offline | Go online, sign out and in |
| "the server function admin-users is not installed" | Not deployed | Technical person: [Supabase project setup](../deployment/supabase-setup.md#4-edge-functions) |
| "PERM: only the Owner manages users" | You are not an active Owner on the server | Sign in as Owner |
| "Type a temporary password for the new user", "Type the temporary password and a reason", "Email, full name and user name are required" | A box is empty | Fill it in |

## Two people see different totals

This is not always a fault. A PC holds only what its user may see. Someone with hidden amounts or without the right to a book
can see lower totals. Compare signed in as the **Owner**, on a PC that says `Synced`, before you search further. Then run the
[Integrity Check](../../admin/12-7-integrity-check.md).

## Source and verification

- `src/stockflow/domain/permissions.py`, `services/approvals.py`, `services/payment_auth.py`, `services/pc_duties.py`,
  `services/month_lock.py`, `services/user_admin_service.py`, `services/ops/*.py` (searched for `PermissionDenied`)
- `supabase/functions/admin-users/handler.ts`; `docs/plan/STATUS.md` (rights apply at the next sign-in)
