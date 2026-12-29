# Audit Log

The Audit Log is the diary of StockFlow. It shows who did what, when, and the values before and after. Nobody can change it from the program, not even the Owner.

By default the Owner and the Accountant may read it.

![The Audit Log](screenshots/admin_audit_log_0.png)

## What it shows

| You are | You see |
| --- | --- |
| Online | The server's log of **all** users and PCs |
| Offline | Only what was done on **this PC**. The screen says so. |

The columns are Date and Time, User, Action, Module, Entry, Old, New and Reason.

| Action | Meaning |
| --- | --- |
| Created, Edited, Cancelled | Work on entries and masters |
| Approved, Rejected | Decisions on requests |
| Refused | The server did not accept something |
| Login, Failed login | Sign-ins |
| Permission change | A role, tick, flag or user was changed |
| Field visibility change, Feature switch, Help text change | Admin changes |
| Viewed sensitive | Somebody opened a Salary Sheet, Contract Pay Sheet or Cost Sheet, while the setting for it is on |

## Search

1. Choose **From** and **To**. The screen starts with the last 30 days.
2. Choose an action if you want only one kind.
3. Press **Show**.
4. Use the filters for user and module, or the search box.

The server sends at most the newest 2,000 lines. If the screen says that only the newest are shown, choose shorter dates.

Long values are cut after 500 characters. Open the entry itself to see everything.

## Answer common questions

| Question | How |
| --- | --- |
| Who changed this invoice? | Action Edited, then search for its number. Read Old and New. |
| Who looked at the salaries? | Action Viewed sensitive |
| Is somebody guessing passwords? | Action Failed login. Look for many lines in a short time. |
| Who gave this person more rights? | Action Permission change |

## Limits

- Offline sign-ins are not in the server log. Entries made offline arrive after the sync.
- If **any** field is hidden from your role, the server refuses the full log and you see only this PC's part.
- A field rule can remove a hidden value from the log kept on the PC. The line itself stays. The server's log is not changed.
- A person with full access to the Supabase project is outside this protection. Give that access to as few people as possible.

## Source and verification

- **Verified** by reading: `ui/pages/audit_log.py`, `services/audit_log.py`, `services/view_log.py`; server migrations 20261222 (append-only triggers) and 20270174; local migration `0059`.
