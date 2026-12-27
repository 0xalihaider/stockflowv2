# StockFlow pre-production fix plan

Date: 27-12-2026. Bug details: `Software_Bug_Register.md`. No fix has been applied: every item touching stock, money,
ownership or history needs your authorisation.

## Group 1: critical, before client delivery

| Order | Item | Work | Needs |
|---|---|---|---|
| 1 | Real server round trip (not a bug: never tested) | On a staging project: upload every entry type and photos, approvals, deactivation, User Name sign-in, compare books | Staging project, your agreement |
| 2 | BUG-13 | **Fixed and committed 28-12-2026** (with the closed-issue hole). Left: apply migrations 20270194 and 20270195 | Your agreement |
| 3 | BUG-02 | Apply the chosen behaviour | DEC-01 |
| 4 | BUG-01 | Duplicate invoice check, app and server | DEC-02 |
| 5 | BUG-03 | Store or remove client opening waste; review saved data | DEC-03 |
| 6 | Supplier advance used twice offline | Write a two-PC test; refuse on the server if confirmed | Authorisation |
| 7 | Windows installer | Build in CI, install on a clean Windows PC, upgrade, uninstall, confirm data is kept | BUG-17, BUG-22 first |

## Group 2: important, before production use

BUG-12 (server migration), BUG-07 (error hook), BUG-06 (limits), BUG-14, BUG-15 with the 4 failing and 1 hanging test,
BUG-17, BUG-22, BUG-04, BUG-05, BUG-08, BUG-10, PD-91 decision (DEC-04).

## Group 3: minor, can be scheduled

BUG-09, BUG-11, BUG-16, BUG-18, BUG-19, BUG-20, BUG-21.

## Group 4: client or business decisions

The expected behaviour is not decided. Nothing below was changed.

| ID | Question |
|---|---|
| DEC-01 (PD-99) | Editing an old Stock Adjustment: keep the original difference, warn and recalculate, or block? |
| DEC-02 (PD-98) | Same supplier and Invoice No: warn, block or allow? |
| DEC-03 (F6) | Can opening waste belong to a client? |
| DEC-04 (PD-91) | May a role receive whole ledger lines when a money field is hidden from it? |
| DEC-05 (F3, F4, F5) | Columns for opening yarn, status words for processed thans, where sold waste shows |
| DEC-06 (PD-82, PD-83) | Double-beam loom: one cloth or two? Last than across a beam change |
| DEC-07 | Should future dates, or very old dates, be refused or warned? Year 2099 and 1900 are accepted today |
| DEC-08 | May an entry be dated before the stock it uses arrived? A Sizing Input dated a month earlier was accepted |
| DEC-09 | Two parties with the same name are accepted, also differing only in case. Warn or block? |
| DEC-10 | Maximum values for percent and quantity fields |
| DEC-11 | New uncommitted rule: until a month is locked, a than takes the last locked month's cost, so gross profit appears on provisional cost. Confirm |
| DEC-12 | `help_urdu: false` hides Urdu help for English users; the PRD asks for English and Urdu help. Confirm |
| Others | PD-83, PD-87, OQ-01, 02, 03, 10, 11, 15, 16, 17 (`docs/manual/Client_Business_Decisions.md`), PD-97 |

## Gate before delivery

1. Group 1 closed and group 2 closed or accepted in writing.
2. Full suite passes with no deselected test; server SQL and Edge tests pass in CI on the committed code.
3. Staging round trip done, Integrity Check clean afterwards.
4. Installer tested on clean Windows; printing tested on the client's printers.
5. Client signs the decisions of group 4 that change behaviour.
