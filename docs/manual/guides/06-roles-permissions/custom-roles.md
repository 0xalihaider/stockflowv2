# Custom roles

A custom role is your own role, for example "Store Keeper". You make one by copying an existing role and then changing the ticks.

!!! info "Before you start"

    You must be an Owner, online and signed in. Roles are kept on the server, so this work cannot be done offline.

## Make a custom role

1. Open **Admin > Roles and Permissions**.
2. In **Role**, choose the role that is nearest to what you need. Viewer is the safest start.
3. Type the name in **Name of the new role**. Use 2 to 40 characters and start with a letter.
4. Type a **Reason**. It is kept in the Audit Log.
5. Press **Copy this role**. The new role has the same ticks and flags.
6. Change the ticks and flags.
7. Type a reason again and press **Save permissions**.
8. Open **Admin > Users**, choose the person, press **Change role** and give the new role.
9. Ask the person to sign out and sign in again.
10. Sign in as a test user with that role and try the work once.

## Example: Store Keeper (DEMO DATA)

| Line | View | Add | Edit | Cancel |
| --- | --- | --- | --- | --- |
| Bora Entry | yes | yes | no | no |
| Sizing Input, Sizing Output | yes | yes | no | no |
| Inventory views | yes | — | — | — |
| Dispatch Gatepass | yes | yes | no | no |
| Everything else | no | no | no | no |

Flags: none. This person receives yarn, sends it for sizing and sends goods out. They see no payments and no pay.

## What a copy does not get

Some rules look at the **name** of the built-in role and not at the ticks. A copy loses them.

| Rule | Belongs to | A copied role |
| --- | --- | --- |
| Edit own entries the same day (setting) | Manager | Does not get it. Give Edit instead, which covers all entries. |
| Make an earning adjustment | Owner, Accountant | Cannot |
| Money amounts are never hidden (temporary rule) | Manager, Accountant | Normal hiding applies |
| Everything reserved for the Owner | Owner | Cannot, even as a full copy of Owner. See [Built-in roles](roles.md). |

The opposite happens once. A role copied from **Accountant** still carries the accountant's limits on [payment authorization](approvals.md#payment-authorization). The server remembers where the copy came from.

!!! warning "The two sides differ for copies of Accountant"

    For payment authorization the PC looks only for the role named Accountant. A person with a copied role may therefore see the button **Approve Payment**, press it, and be refused by the server. No payment is approved.

## Limits of the Roles screen

- The Owner role cannot be changed.
- There is no button to rename, delete or retire a custom role. To stop using one, move its users to another role.
- The screen does not warn about useless combinations, such as Add without View.
- `finance.payables` has two lines. Set both the same.

## When a change takes effect

| Where | When |
| --- | --- |
| Server | At once |
| The person's PC, saved rights | At its next sync |
| Screens that are already open, and the menu | At the next sign-in |

Until the next sign-in a person may still see a button that is no longer allowed. The server refuses the entry, and it goes to Sync Conflicts.

## Source and verification

- **Verified** by reading: `ui/pages/roles.py`, `services/user_admin_service.py`, `services/auth_service.py`, `services/ops/service.py`; migrations 20261219 (`sf_admin_copy_role`), 20270150, 20270197 (`private.is_accountant`), 20270203.
- **Not verified**: the steps were not carried out against a live server.
