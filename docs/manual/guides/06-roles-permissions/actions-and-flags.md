# Actions and flags

## The four actions

| Action | What it allows | Without it |
| --- | --- | --- |
| **View** | Open the screen, search the list, open a saved entry, and print or export what is shown | The menu line is hidden. If a whole module has no visible line, the module is hidden too. |
| **Add** | Make a new entry | The screen opens as a list only |
| **Edit** | Change a saved entry. A reason is required for documents. | Saved entries can only be read |
| **Cancel** | Undo a saved entry. The entry stays in the list, marked cancelled. A reason is required. | The entry can only be read |

These rights are separate. "Edit" does not include "Add", and "Cancel" does not include "Edit".

!!! warning "Always tick View as well"

    Add, edit or cancel without view is useless. The menu is hidden, and the server also asks for view. The Roles screen does not stop you from saving such a combination.

## Five things people confuse

| You want the person to | Give |
| --- | --- |
| Open the module | View on at least one screen inside it |
| Read one saved record | View on that record's screen. Links to another screen's record need view on **that** screen. |
| Make a record | View and Add |
| Correct a record | View and Edit |
| See the money on it | View, and also the field must not be hidden. Cost and pay fields need a flag. |

## Rights that do not exist

Do not look for these. StockFlow has no such permission.

| Right | What happens instead |
| --- | --- |
| Delete | Nothing is ever deleted. Use Cancel. Masters are made inactive. |
| Print | Anyone who can view can print. Hidden fields are left out. |
| Export to Excel | Anyone who can view a list can export it. Hidden columns are left out. |
| Post | Saving posts the entry at once. There is no separate posting step. The exception is an entry that waits for [approval](approvals.md). |
| Import | There is no general import right. Field Help has an Import button, for the Owner. |
| Rights per party, loom or location | A role applies to all records of a screen |
| Approve, as a tick on each screen | Approval uses flags, or the edit right of Payment Approval |

!!! note "Because export follows view"

    A person who may view a customer list may also take it away as a file. Think about this when you give View.

## The nine flags

"Default" shows the built-in roles that have the flag.

| Flag | What it allows | When off | Default |
| --- | --- | --- | --- |
| `override_credit_limit` | Save a sale that the credit rules block, after typing a reason | The sale waits for approval | Owner |
| `view_costs_profit` | See cost and profit fields | Those fields are not on the screen, unless a field rule allows them | Owner, Accountant |
| `view_salaries` | See pay rates and all pay entries | Pay fields are hidden, and pay entries cannot be opened or saved, even if the screen is ticked | Owner, Accountant |
| `approve_large_expense` | Save an expense above the limit without waiting | The expense waits for approval | Owner |
| `approve_advance` | Give a worker an advance above the limit without waiting | The advance waits for approval | Owner |
| `lock_month` | **Nothing today.** See the warning below. | No change | Owner |
| `manage_features` | Change feature switches, **only together with the Owner role** | No change for other roles | Owner |
| `manage_fields` | Change field rules, **only together with the Owner role** | No change for other roles | Owner |
| `edit_field_help` | Change help texts, **only together with the Owner role** | No change for other roles | Owner |

!!! warning "Four flags have no effect on a custom role"

    `lock_month` is stored and shown on the Roles screen, but no program rule reads it. Locking a month is decided by the Owner role itself. The three `manage` and `edit` flags are read, but the program also demands the Owner role. Ticking any of these four for another role changes nothing.

## Extra permission lines

A few lines on the Roles screen are not screens of their own.

| Line | What it controls |
| --- | --- |
| `dashboard.money_cards` | Money cards on the Dashboard |
| `dashboard.cost_cards` | Cost, salary and worker cards on the Dashboard. The salary cards also need `view_salaries`. |
| `finance.manual_ledger` | Manual party ledger entries, and typing an opening balance on a party |
| `masters.credit_limits` | Changing credit limits and rates in the masters |

`finance.payables` appears **twice** on the Roles screen: once for the Payables list and once for Purchase Bill. Both lines are the same stored right.

!!! tip

    Set both `finance.payables` lines the same. If they differ, one overwrites the other.

## Rights that depend on other rights

| To do this | You also need |
| --- | --- |
| Type "Paid Now" on a purchase | Add on Make Payment, while the setting **Paid Now needs the payment right** is on (the default) |
| Enter a party's opening balance | Add on `finance.manual_ledger` |
| Change a credit limit or master rate | Edit on `masters.credit_limits`, unless a field rule makes that field Editable for you |
| Open or save any pay entry | `view_salaries` |
| Change how an employee is paid | `view_salaries` |
| Add a photo or PDF | Add or edit on the screen the record belongs to |
| Open a photo or PDF | View on that screen |
| See an employee's payment invoice | `view_salaries`, unless you prepared the invoice |
| Open the Dashboard | View on `dashboard` |

## Source and verification

- **Verified** by reading: `domain/permissions.py`, `services/ops/service.py`, `ui/main_window.py`, `ui/pages/roles.py`, `ui/list_export.py`, `services/feature_service.py`, `services/field_service.py`, `services/field_help_service.py`.
- `lock_month` was searched for in `src/` and `supabase/`. It is only stored, listed and shown.
- Server helpers: `private.has_perm` and `private.has_flag` in migrations 20261217 and 20270115; `private.may_attach` in 20270101.
- **Conflict found:** `PERMISSIONS_REFERENCE.md` describes `lock_month` as a working right. The code does not use it.
