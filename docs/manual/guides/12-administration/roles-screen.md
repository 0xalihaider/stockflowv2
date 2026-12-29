# Roles screen

**Admin > Roles and Permissions** shows one role at a time as a table of lines and ticks. Only the Owner can use it, online.

![The Roles screen](screenshots/admin_roles_0.png)

## Parts of the screen

| Part | Use |
| --- | --- |
| Role | Choose which role to show |
| Table | One line per permission, with View, Add, Edit and Cancel |
| Flags | Special rights below the table |
| Reason | Required for every change |
| Save permissions | Saves the ticks and flags of this role |
| Name of the new role, Copy this role | Makes a custom role |

A cell without a box means the action does not exist for that line. The Owner role is shown but cannot be changed.

## Change a role safely

1. Write down what the role has now, or take a screenshot. There is no undo button.
2. Change as little as possible.
3. If you tick Add, Edit or Cancel, also tick View.
4. Keep both `finance.payables` lines the same.
5. Type a reason and save.
6. Ask one person with that role to sign in again and test.

The old and new values are in the [Audit Log](audit-log.md) under "Permission change". Use them if you must go back.

## Learn more

- [Actions and flags](../roles-permissions/actions-and-flags.md)
- [Custom roles](../roles-permissions/custom-roles.md)
- [Permission matrix](../roles-permissions/matrix.md)

## Source and verification

- **Verified** by reading: `ui/pages/roles.py`, `services/user_admin_service.py`, `domain/permissions.py`; migrations 20261218 and 20261219.
