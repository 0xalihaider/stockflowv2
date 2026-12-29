# Administration

Administration means looking after StockFlow itself: users, rights, features, settings and checks. It is mostly the Owner's work.

## The Admin screens

| Screen | Use it to | Offline? | Guide |
| --- | --- | --- | --- |
| [Users](../../admin/12-1-users.md) | Add people, change roles, reset passwords | No | [Users](users.md) |
| [Roles and Permissions](../../admin/12-2-roles-and-permissions.md) | Decide what each role may do | No | [Roles screen](roles-screen.md) |
| [Field Visibility](../../admin/12-3-field-visibility.md) | Hide or lock single fields | Yes | [Field Visibility](../roles-permissions/field-visibility.md) |
| [Feature Control](../../admin/12-4-feature-control.md) | Switch features on or off | On: yes. Off: no. | [Feature Control](feature-control.md) |
| [Field Help](../../admin/12-5-field-help.md) | Edit the help text of each field | Yes | [Field Help](field-help.md) |
| [Audit Log](../../admin/12-6-audit-log.md) | See who did what | Only this PC's part | [Audit Log](audit-log.md) |
| [Integrity Check](../../admin/12-7-integrity-check.md) | Check that the books agree | Yes, for this PC's copy | [Integrity Check](integrity-check.md) |
| [Settings](../../admin/12-8-settings.md) | Set limits, names, numbers and backup | Yes | [Every setting explained](settings.md) |
| Sync Conflicts (status bar) | Settle entries the server refused | Yes | [Sync Conflicts](sync-conflicts.md) |
| Approvals (status bar) | Decide unusual entries | Yes | [Approvals](../roles-permissions/approvals.md) |

There is no "Backup" screen of its own. It is a tab in Settings.

Outside the program there is also a small settings file on each PC. See [Configuration file and start options](config-and-environment.md). The generated list of [switches and shipped defaults](switches-and-settings.md) is taken from the program itself.

## First day checklist

1. Sign in as Owner while online. Answer the questions about what each role may do.
2. In Settings, fill in the factory name, address, NTN and logo.
3. Go through [every setting](settings.md) once. Change the percentages and limits that differ in your factory.
4. Give each PC its own **PC code** in Settings, tab This PC. Do this before the PC works offline.
5. In Feature Control, switch off what you do not use.
6. Add the users. Give each person their own role.
7. Choose a backup folder on another disk.
8. Enter Opening Stock. When it is complete, tick **Opening Stock is closed**.

## Routine

| When | Do |
| --- | --- |
| Every day | Look at the status bar: Approvals and Sync conflicts should be empty |
| Every week | Run the Integrity Check on the server. Check that a new backup file exists. |
| Every month | Finish the Cost Sheet, then lock the month. Review the users list. |
| When a person leaves | Deactivate the user the same day |

## Source and verification

- **Verified** by reading: `domain/menu.py`, `ui/main_window.py`, `ui/pages/` (users, roles, field_visibility, feature_control, field_help, audit_log, integrity_check, settings, conflicts, approvals).
