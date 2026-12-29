# Where rules are enforced

StockFlow checks rules in two places. This page says which place checks what, and where the two differ.

## Two checks

| | On the PC (client) | On the server |
| --- | --- | --- |
| Works offline | Yes | No |
| Purpose | Quick answers, clear screens | The real protection |
| Can a changed program avoid it? | Yes | No |
| How | Menus, buttons, checks before saving | RLS and server functions |

- **RLS** (Row Level Security) means that the database itself decides which rows a user may read.
- An **RPC** is a function on the server that the program calls. All writing goes through such functions. A signed-in user has no right to write to a table directly.

An entry that passes on the PC and fails on the server is not lost. It goes to [Sync Conflicts](../administration/sync-conflicts.md).

## What the server repeats

| Rule | PC | Server | Migration |
| --- | --- | --- | --- |
| View a list or record | Menu, page and detail checks | RLS on each table; documents only through a download function | 20261217 to 20270115; direct document reading removed in 20270112 |
| Add, edit, cancel | Before saving | `sf_save_document` and the master functions ask for View **and** the action | 20270111 and later |
| Reason for edit and cancel | Yes | Yes | 20270111 and later |
| Feature switches | Menu and save | Trigger on documents | 20270121, 20270122 |
| Field hidden or view only | Forms, lists, prints | Hidden values are not sent; typed changes are refused | 20270130, 20270137, 20270205 |
| Pay entries need `view_salaries` | Yes | Extra RLS rule | 20270152 to 20270155 |
| Approval requests | Yes | Yes, `sf_decide_approval` | 20270140, 20270142, 20270172 |
| Payment authorization | Yes | Trigger on documents | 20270197, 20270206, 20270208 |
| Month lock | Yes | Yes | 20270108, 20270172 |
| Owner-only entries | Yes | Yes | See [Built-in roles](roles.md) |
| Users and roles | Page only | Owner checked in every function | 20261218, 20261219 |
| Settings, switches, field rules, help | Yes | Owner checked in every function | 20270102, 20270122, 20270130, 20270138 |
| Photos and PDFs | Buttons | Storage rules for reading and adding; no rule allows changing or deleting | 20270101, 20270191 |
| Must change a temporary password | Only that screen opens | The server treats the user as having no role | 20270201 |

## What only the PC checks

These rules are real on the screen, but the server does not repeat them. A person with a changed program, or an old version, could pass them.

| Rule | What it means for you |
| --- | --- |
| All **warnings** | Over-limit "Warn", weight tolerance, GSM, duplicate supplier invoice, weaving checks, minimum wage, advance limit per worker, supplier limit, and account below zero. They ask a question. They never block on the server. |
| **PC duties**, when set to "When offline" | The server checks the PC code only when the setting is "Always". |
| **Offline over-limit sale: Block** | It is checked only on the PC that is offline. |
| **Offline sign-in days** and the lock after wrong passwords | They live on each PC, because no server is present. |
| **Day start hour** | The PC proposes the date. The server accepts the date it gets. |
| **Backup settings and PC code** | They belong to one PC. The server does not know the backup settings. |
| **Password strength** | StockFlow only asks for a password typed twice. The Supabase project decides the minimum length. |
| **Who opened a pay sheet or cost sheet** | The PC reports the viewing. If the PC does not report it, the server does not know. |

## Where the two sides differ

| Difference | Effect |
| --- | --- |
| A money-hide rule for Manager or Accountant | The PC refuses it. The server function would store it but then ignore it. |
| Copy of the Accountant role | Only the server applies the accountant's limits on payment approval. The PC shows the button; the server refuses. |
| Audit Log | The server refuses a role that has **any** hidden field. The PC opens the page, and then shows only this PC's own log. |
| The flag `lock_month` | Neither side reads it. Both ask for the Owner role. |
| Same supplier advance used on two offline PCs | The server does not refuse the second. Check the supplier's ledger. |
| Payment invoice of a person who is no longer active | It was found by reading that the server's "approve and send" does not accept payment invoices. Cancel it in Sync Conflicts and make it again. **Not verified** by running. |

!!! note "What a gap does and does not mean"

    None of the gaps above lets a person read data that their role may not see, or write without the right to add. They concern warnings, dates, local habits and convenience.

## How to check for yourself

1. Make a test user with the role in question.
2. Sign in on a second PC and try the action.
3. Look in the Audit Log for the entry, or for "Refused".
4. Open the same record as Owner and compare.

## Source and verification

- **Verified** by reading the SQL in `supabase/migrations/` and the matching checks in `src/stockflow/services/`.
- `supabase/tests/rpc_test.sql` tests many of these rules on a local PostgreSQL. It was **not run** for this page, because no PostgreSQL was available on this PC.
- Whether every migration is applied on **your** server must be checked there. See [Deployment](../deployment/index.md).
