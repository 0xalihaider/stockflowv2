# Screen chapter audit

This page shows what was missing in the screen chapters (sections 3 to 12 of the English manual) and what was done on
29-12-2026. It is for the person who maintains this documentation.

## How the check was made

A program built all 74 screens of the menu on an empty test database, without showing them. It read every box, line column, list
column, button, tab and tick box. A second program looked for each name in the chapter of that screen. The check was run before
and after the change.

The check proves that each **name** is in the chapter. The text beside it was written from the source code. It was not tested by
entering data on every screen.

## Result for each screen

"Missing names" counts names on the running screen that the old chapter did not contain.

| No | Screen | Missing before | Missing names before | Now | Missing names now |
| --- | --- | --- | --- | --- | --- |
| 3.1 | Dashboard | purpose, when to use, prerequisites, example, steps, mistakes, related modules | none | Short chapter with a link to the guide | none |
| 4.1 | Bora Entry | when to use, common mistakes, one table of all boxes | 2 boxes, 1 buttons or groups | Added; old findings updated | none |
| 4.2 | Yarn Purchase Return | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 4.3 | Sizing Input | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 4.4 | Sizing Output | when to use, common mistakes, one table of all boxes | 1 boxes | Added; old findings updated | none |
| 4.5 | Direct Beam Receipt | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 4.6 | Beam Loading | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 4.7 | Daily Production | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 4.8 | Doffing | when to use, common mistakes, one table of all boxes | 1 list columns, 1 buttons or groups | Added; old findings updated | none |
| 4.9 | Loom Status Board | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 4.10 | Job Work Orders | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 5.1 | Send for Processing | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 5.2 | Receive from Processing | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 5.3 | In-house Packing | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 5.4 | Unpack / Re-process | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 5.5 | Stock at Processors and Reconciliation | when to use, common mistakes | 2 list columns | Added; old findings updated | none |
| 6.1 | Stock Summary | when to use, common mistakes | none | Added; old findings updated | none |
| 6.2 | Yarn Stock | when to use, common mistakes | 1 list columns | Added; old findings updated | none |
| 6.3 | Beam Stock | when to use, common mistakes | none | Added; old findings updated | none |
| 6.4 | Cloth Stock | when to use, common mistakes | 4 list columns | Added; old findings updated | none |
| 6.5 | Waste Stock and Waste Disposal | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 6.6 | Than Tools | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 6.7 | Yarn Use Change | when to use, common mistakes, one table of all boxes | none | Added; old findings updated | none |
| 6.8 | Stock Adjustment | when to use, common mistakes, one table of all boxes | 1 list columns | Added; old findings updated | none |
| 6.9 | Opening Stock | when to use, common mistakes, one table of all boxes | 2 tab names | Added; old findings updated | none |
| 6.10 | Stock Movement History | when to use, common mistakes | none | Added; old findings updated | none |
| 7.1 | Sales Invoice | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 6 boxes, 1 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 7.2 | Dispatch Gatepass | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 7 boxes, 2 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 7.3 | Gatepass Register | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | none | Full chapter, 16 sections | none |
| 7.4 | Sales Return | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 5 boxes, 1 list columns | Full chapter, 16 sections | none |
| 7.5 | Job Work Delivery and Conversion Bill | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 3 boxes, 1 list columns | Full chapter, 16 sections | none |
| 7.6 | Other Sales | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 6 boxes, 1 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 8.1 | Payables | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 boxes, 3 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 8.2 | Payment Invoices | example, box table, common mistakes, 16 sections | none | Full chapter, 16 sections | none |
| 8.3 | Payment Approval | example, box table, common mistakes, 16 sections | none | Full chapter, 16 sections | none |
| 8.4 | Make Payment | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 4 boxes, 1 list columns | Full chapter, 16 sections | none |
| 8.5 | Receivables | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 4 list columns | Full chapter, 16 sections | none |
| 8.6 | Receive Payment | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 7 boxes, 1 list columns | Full chapter, 16 sections | none |
| 8.7 | Party Ledger | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 1 boxes, 2 list columns | Full chapter, 16 sections | none |
| 8.8 | Cheque Register | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 boxes, 3 list columns | Full chapter, 16 sections | none |
| 8.9 | Cash and Bank Book | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 3 boxes, 6 list columns | Full chapter, 16 sections | none |
| 8.10 | Daily Expenses | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 4 boxes, 1 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 8.11 | Monthly Cost Sheet | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 3 list columns | Full chapter, 16 sections | none |
| 9.1 | Employees | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 12 boxes, 4 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 9.2 | Contract Rate Card | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 6 boxes, 3 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 9.3 | Attendance | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 boxes, 2 list columns | Full chapter, 16 sections | none |
| 9.4 | Contract Earnings | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 1 boxes, 6 list columns | Full chapter, 16 sections | none |
| 9.5 | Advances and Loans | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 3 boxes, 2 list columns | Full chapter, 16 sections | none |
| 9.6 | Salary Sheet | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 3 boxes, 2 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 9.7 | Contract Pay Sheet | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 7 boxes, 2 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 9.8 | Pay Worker | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 4 boxes, 2 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 9.9 | Worker Ledger | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 list columns | Full chapter, 16 sections | none |
| 10.1 | Parties | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 17 boxes, 7 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 10.2 | Quality Master | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 19 boxes, 4 list columns, 3 buttons or groups | Full chapter, 16 sections | none |
| 10.3 | Looms | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 9 boxes, 5 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 10.4 | Process Types and Designs | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 14 boxes, 13 list columns, 4 buttons or groups | Full chapter, 16 sections | none |
| 10.5 | Expense Heads | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 1 boxes, 1 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 10.6 | Cash and Bank Accounts | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 boxes, 2 list columns, 2 buttons or groups | Full chapter, 16 sections | none |
| 10.7 | Lists | purpose, when to use, prerequisites, example, box meanings, steps, edit and cancel, mistakes, related modules | 2 boxes, 3 list columns, 1 buttons or groups | Full chapter, 16 sections | none |
| 11.1 | Production | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 8 list columns | Short chapter with a link to the guide | none |
| 11.2 | Stock | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 9 list columns | Short chapter with a link to the guide | none |
| 11.3 | Wastage | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 7 list columns | Short chapter with a link to the guide | none |
| 11.4 | Processing | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 12 list columns | Short chapter with a link to the guide | none |
| 11.5 | Finance | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 6 list columns | Short chapter with a link to the guide | none |
| 11.6 | Payroll | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 6 list columns | Short chapter with a link to the guide | none |
| 11.7 | Cost and Profit | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 4 list columns | Short chapter with a link to the guide | none |
| 12.1 | Users | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 5 list columns | Short chapter with a link to the guide | none |
| 12.2 | Roles and Permissions | purpose, when to use, prerequisites, example, steps, mistakes, related modules | none | Short chapter with a link to the guide | none |
| 12.3 | Field Visibility | purpose, when to use, prerequisites, example, steps, mistakes, related modules | none | Short chapter with a link to the guide | none |
| 12.4 | Feature Control | purpose, when to use, prerequisites, example, steps, mistakes, related modules | none | Short chapter with a link to the guide | none |
| 12.5 | Field Help | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 9 list columns | Short chapter with a link to the guide | none |
| 12.6 | Audit Log | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 7 list columns | Short chapter with a link to the guide | none |
| 12.7 | Integrity Check | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 3 list columns | Short chapter with a link to the guide | none |
| 12.8 | Settings | purpose, when to use, prerequisites, example, steps, mistakes, related modules | 1 buttons or groups | Short chapter with a link to the guide | none |

## Boxes that no chapter mentioned

Before the change, these boxes and line columns were on a form, but the chapter of their screen did not name them. All of them are
now described.

| No | Screen | Boxes and line columns |
| --- | --- | --- |
| 4.1 | Bora Entry | Total Pounds, Rate per Bag |
| 4.4 | Sizing Output | Job Work Client |
| 7.1 | Sales Invoice | Delivery Address, Received Now, Into Account, Credit Override Reason, Vehicle No, Quantity (empty = all) |
| 7.2 | Dispatch Gatepass | Vehicle No, Bilty / LR No, Loaded By, Checked By, Left at (HH:MM), Item Waiting, Quantity (empty = all) |
| 7.4 | Sales Return | If already paid, Refund From, Invoice Item, Quantity (empty = all), Return Grade |
| 7.5 | Job Work Delivery and Conversion Bill | Processing Charges, Vehicle No, Than or Lot |
| 7.6 | Other Sales | Delivery Address, Received Now, Into Account, Credit Override Reason, Vehicle No, Quantity (empty = all) |
| 8.1 | Payables | For Month (YYYY-MM), Supplier Invoice No |
| 8.4 | Make Payment | Amount Paying, From Account, Cheque No, Cheque Date |
| 8.6 | Receive Payment | Amount Received, Into Account, Cheque No, Cheque Date, Cheque Bank, Invoice No, Invoice Date |
| 8.7 | Party Ledger | Debit or Credit |
| 8.8 | Cheque Register | New Status, Bounce Charge |
| 8.9 | Cash and Bank Book | From Account, To Account, Counted Cash |
| 8.10 | Daily Expenses | For Month (YYYY-MM), Paid To, Paid From (blank = on credit), Party (on credit) |
| 9.1 | Employees | Working Days per Month, Overtime Rate Factor, Contract Basis, Personal Rate Override, Pay Cycle, Change Effective From, Joining Date, Leaving Date, Opening Balance (+ payable, - receivable), Opening As Of, Reason for Change, Linked App User |
| 9.2 | Contract Rate Card | Quality (blank = all), Grade (blank = all), Loom Type (blank = all), Rate (Rs), Effective From, Effective To |
| 9.3 | Attendance | In (HH:MM), Out (HH:MM) |
| 9.4 | Contract Earnings | Linked entry |
| 9.5 | Advances and Loans | Paid From, Recovery Plan (blank = by type), Reason / Notes |
| 9.6 | Salary Sheet | Overtime Amount, Advances Outstanding, Deduction Reason |
| 9.7 | Contract Pay Sheet | Meters / Pieces, Earlier Balance, Advances Outstanding, Suggested Deduction, Other Deduction, Deduction Reason, Carry Forward |
| 9.8 | Pay Worker | From Account, Pay Amount (blank = net payable), Other Deduction, Deduction Reason |
| 10.1 | Parties | Party Name, Party Type, Contact Person, Delivery Addresses, Opening Balance Side, Opening As Of, Reason for Change, Credit Limit (Rs), Credit Days, Over-limit Action, Block if overdue more than (days), Grey Sale Rate per Meter, Printed Sale Rate per Meter, Packed Sale Rate per Meter, Printing Rate per Meter, Packing Rate per Piece, Conversion Rate per Pick |
| 10.2 | Quality Master | Quality Name, Tana Yarn Type, Bana Yarn Type, Reed Count, Ends per Dent, Selvedge Ends, Standard Than Length (m), Standard Sale Rate Grey (per m), Standard Sale Rate Printed (per m), Standard Sale Rate Packed (per pc), Conversion Rate (per pick), Total Ends, Reed Width (in), Tana Pounds per meter, Bana Pounds per meter, Yarn per meter incl. wastage, Expected Meters per Day (24h), Contract Rates, Latest Cost per Meter |
| 10.3 | Looms | Loom No, Loom Type, Loom Width (in), Double Beam?, Hall / Shed, Efficiency Target %, Speed for Quality, Max Meters per Hour, Expected Meters per Day (shift hours) |
| 10.4 | Process Types and Designs | Input Stages, Output Stage, Output Unit, Allowed Loss %, Normal Days, Charge Basis, Bill per, Design No, Colour Ways (one per line), Standard Rate, Piece Length (m), Pieces per Pack, Packs per Carton, Material Cost per Piece |
| 10.5 | Expense Heads | Include in Cost per Meter |
| 10.6 | Cash and Bank Accounts | Account No, Opening Date |
| 10.7 | Lists | Sale Rate % of A, Default Disposal Action |

## Corrections to old text

| Where | Old text | Now |
| --- | --- | --- |
| Bora Entry | A repeated supplier invoice is saved without a warning | StockFlow warns, and you decide (PD-98) |
| Yarn Stock | Opening yarn has no column | It has the column Opening. Yarn that was sold still has no column |
| Waste | Waste sold through Sell is not in Sold Pounds | It is counted |
| Cloth Stock, Than Tools | A split, fent or processed than shows Adjusted out | It shows Split, Marked fent or Sent for processing |
| Cloth Stock | Where-Is contains sold waste | It does not |
| Opening Stock | Opening waste of a client is saved as own waste. Two tabs have the number 3 | It is refused. The tabs are 3a and 3b |
| Stock Adjustment | Nothing about At processor locks | Edit and cancel are refused after a later receipt. A closed issue takes no new adjustment |
| Stock Adjustment | Editing an old entry changes stock without a warning | StockFlow warns. The rule itself is still open (PD-99) |
| Detail Views | Internal IDs are shown for processed lots and after a cancel | The numbers are shown |
| Sizing Input | Message with "lbs" | Message with "Pounds" |
| Doffing, Beam Loading | Failing tests and an uncommitted migration | Removed. The tests pass and the migration file is in the repository |
| Payment Invoices, Payment Approval | Short notes | Full chapters |
| Field tables | Input type, source, required and editable unknown, and Date shown as not editable | Filled where the running form proves it |
| Button tables | 65 rows without a meaning | Filled |

## Corrections the Hinglish manual still needs

`Complete_Software_Documentation_Hinglish.md` was not changed. It still needs:

- all rows of the table above, in the chapters, the Inventory defect register and `*.hi.md` source files
- the full chapters for Sales, Finance, Workers and Payroll, and Masters
- the short chapters for Dashboard, Reports and Admin
- the tables "Every box at a glance" and the part "When to use it, before you start and common mistakes" for Operations,
  Processing and Inventory
- the filled field and button tables
- the version line (0.2.0, 29-12-2026), the table of contents entry for part O and the new row in the revision history

## Limits found in the program

These are facts about the program that a reader may not expect. The chapters state them.

| Screen | Limit |
| --- | --- |
| Parties | The printed, packed, printing, packing and conversion rates of a party are stored, but no entry form reads them. Only the grey rate and the default rate are suggested |
| Lists | Sale Rate % of A and Default Disposal Action are stored only |
| Qualities | Reed Count and Ends per Dent are stored only. Latest Cost per Meter is one figure for the whole factory |
| Cost Sheet | Unlocking a month does not ask for a reason |
| Yarn Stock | Yarn sold lowers the balance but has no column |
| Roles and Permissions | The rights Lock a month, Manage Feature Control, Manage Field Visibility and Edit Field Help can be ticked for other roles, but the program accepts only the Owner |

## Still open

- **Not verified:** the database mapping of 534 fields, and some other cells of the field tables, still say "Needs Verification".
- **Not verified:** the pictures were not taken again. Pictures from before 29-12-2026 show the older form layout.
- **Not verified:** the behaviour on a server. Nothing was sent to a server for this check.
- `tools/gen_docs.py` builds the manual again from its sources. It would remove the filled field and button tables and the parts N and O,
  which exist only in the manual. Do not run it before it is changed.

## Source and verification

- Verified: the names on all 74 screens, read from the running widgets on a test database (29-12-2026).
- Verified: 61 tests about these corrections passed on 29-12-2026: `test_open_bug_fixes.py`, `test_stock_status_bugs.py`,
  `test_duplicates.py`, `test_bug13_processor_adjustment.py`, `test_closed_issue_adjustment.py`, `test_bora_rates.py`,
  `test_doffing_v3.py` and `test_quality_contract_rates.py`.
- Verified: the example figures of quality Q-01, calculated with the program's own formulas.
- Inferred: the meaning of boxes and buttons, read from `src/stockflow/domain/field_help.py`, `src/stockflow/services/` and
  `src/stockflow/ui/pages/`.
