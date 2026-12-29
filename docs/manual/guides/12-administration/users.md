# Users

A user is one person who may sign in. Only the Owner manages users. The screen needs internet and an online sign-in. Without them it says: "This screen needs internet and a signed-in server session."

![The Users screen](screenshots/admin_users_0.png)

## The columns

| Column | Meaning |
| --- | --- |
| User Name | Short sign-in name |
| Full Name | Shown as author of entries |
| Email | The real sign-in address |
| Role | Exactly one role |
| Active | "No" means the person cannot sign in |
| Last Login | Last sign-in the server knows about |
| Linked Employee | The employee record of this person, if any |
| Language | How field labels and help are shown to this person |

## Add a user

1. Find the box **New user** on the screen.
2. Fill it in.

    | Field | Required | Note |
    | --- | --- | --- |
    | Email | Yes | Must be a real address of the person |
    | Full Name | Yes | |
    | User Name | Yes | 2 to 40 characters, no spaces and no @ |
    | Phone | No | |
    | Role | Yes | Starts at Viewer |
    | Temporary password | Yes | The person must change it at the first sign-in |

3. Type a reason and press **Add user**.
4. Give the person the user name and the temporary password. Tell them in person, not in a group chat.

Tick **The sign-in already exists (made in the Supabase dashboard)** only when the email was already created there. StockFlow then links it and does not make a new one.

!!! note "Check the spelling"

    This screen cannot change the email, full name, user name or phone later.

## Change a role

Select the person, choose the role, type a reason, and press **Change role**. The server uses the new role at once. The person must sign in again to see the right menus.

## Deactivate or activate

Users are never deleted, because their name must stay on old entries.

When you deactivate a user:

- Sign-in is refused, also offline once that PC has contacted the server.
- A person who is signed in is signed out at the next sync.
- Their entries that are still waiting on a PC are held. An Owner approves or cancels them in [Sync Conflicts](sync-conflicts.md).

!!! warning "An offline PC does not know yet"

    A PC without internet cannot learn that a user was deactivated. That person can still work on it until the offline days end (default 3). Take the PC back or connect it to the internet.

The last active Owner cannot be deactivated or given another role.

## Reset a password

Select the person, type a **Temporary password** and a reason, and press **Reset password**. At the next sign-in the person must choose a new one. Until then the server gives them no access to business data.

## Employee, language and help order

Choose **Linked Employee**, the labels language (Default, English, Urdu or Both) and the help order. Then press **Save employee and language**. "Default" follows the factory setting. The person sees the change at the next sign-in.

Most field labels exist only in English today. Eleven field names have an Urdu label.

## Problems

| Message or sign | Do |
| --- | --- |
| "This screen needs internet…" | Connect, sign out, and sign in online |
| Reason is asked | Type one. Every change here needs it. |
| The new person cannot sign in by user name | Try the email. Name sign-in needs a server function that must be installed. See [Troubleshooting](../troubleshooting/index.md). |

## Source and verification

- **Verified** by reading: `ui/pages/users.py`, `services/user_admin_service.py`, `services/auth_service.py`, `supabase/functions/admin-users/`; migrations 20261218, 20261219, 20270201.
- **Not verified**: adding a real user on a live server.
