# Security

This section explains how StockFlow protects your data, and where its protection ends. Read [Known limits](known-limits.md) before you trust it with real work.

## In short

| Question | Answer |
| --- | --- |
| Who can get in? | Only people whom the Owner added, with their own password |
| Does it work without internet? | Yes, for a few days, on a PC where the person signed in online before |
| Who decides what a person may do? | The server. The PC only gives quick answers. |
| Can somebody delete a record to hide something? | Not from the program. Entries are cancelled, never deleted, and the Audit Log keeps the history. |
| Is the data on the PC encrypted? | **No.** Protect the PC itself. |
| Are backups encrypted? | **No.** Keep them private. |

## Pages

| Page | Contents |
| --- | --- |
| [Signing in](sign-in.md) | Passwords, user names, offline sign-in, locks |
| [Authorization and keys](authorization-and-keys.md) | How the server decides, and which key goes where |
| [Data protection](data-protection.md) | What is stored where, and what is encrypted |
| [Known limits](known-limits.md) | Open points from the security audit |

See also [Roles and permissions](../roles-permissions/index.md), [Where rules are enforced](../roles-permissions/enforcement.md) and the [Audit Log](../administration/audit-log.md).

## Security checklist for the Owner

- Each person has their own StockFlow user **and** their own Windows or Linux user.
- Every PC has disk encryption switched on, for example BitLocker.
- Every PC locks its screen after a few minutes.
- A minimum password length is set in the Supabase project.
- Only one or two people can open the Supabase dashboard, and they use two-step sign-in there.
- Backups are on another disk in a private place.
- People who left are deactivated.
- "Failed login" in the Audit Log is looked at every week.
- Nobody has the secret key on a factory PC.

## When something goes wrong

| Event | Do at once |
| --- | --- |
| A person leaves in anger | Deactivate the user. Connect their PC to the internet, or take it back. |
| A PC is stolen | Deactivate its users, or reset their passwords. Then read the Audit Log. Treat everything on that PC as seen, unless the disk was encrypted. |
| A password was shared | Reset it |
| A secret key was seen by others | Replace it in the Supabase dashboard. Then read the Audit Log. |
| Entries look strange | Make a backup first. Then use the Audit Log and the [Integrity Check](../administration/integrity-check.md). |

## Source and verification

- **Verified** by reading the code named on each page, and `docs/qa/Security_Audit_2026-12-29.md`, which was compared with the code.
- The checklist is advice, not something StockFlow checks.
