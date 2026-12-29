#### 1. Business Purpose

The Worker Ledger (khata) is the account book of one worker: earned, given, paid and the balance after each line.

##### When to use it

- A worker wants to see the account.
- Before a Final Settlement.

##### Before you start

- Your role may see the Worker Ledger and pay.

##### Example (DEMO DATA)

Demo Weaver 1: earned +5,000, advance −2,000, paid −2,500. Balance 500, "Payable to worker".

#### 2. UI Overview

At the top are the boxes Worker and language, the balance and the button Print khata. Workers who left are listed too, marked "inactive".

List columns (Worker Ledger):

| Column | What it shows |
|---|---|
| **Date** | Day of the line |
| **Type** | Opening, Earned, Adjustment, Advance, Loan, Paid, Deduction or Write-off |
| **Reference** | Number of the entry |
| **Description** | Short text about it |
| **Earned (+)** | Amount that you owe the worker more |
| **Given / Paid (−)** | Amount given or taken off |
| **Balance** | Balance after the line |
| **Dr / Cr** | "Payable to worker" or "Receivable from worker" |

Tools above the list: search box, From and To dates, filters Type, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Print khata** | Prints the lines on the screen in English or Urdu, for the worker to sign |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Worker Ledger** and choose the **Worker**.
2. Set dates or a **Type** to shorten the list.
3. Click a line to open its entry.
4. Choose the language and press **Print khata**.

##### Change, cancel or delete

Nothing is entered here. Correct the entry behind a line, or make an Earning Adjustment.

##### Common mistakes

- Adding up the visible lines when a filter is on. The balance column always counts all lines.

#### 6. Business Logic

- Plus means payable to the worker, minus means receivable from the worker.
- A cancelled entry is shown with its reversing line.

#### 7. Calculations and Validations

- Balance = earned + adjustments − advances − paid − deductions, starting with the opening balance.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| All books | No change. The screen only reads |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.worker_ledger` |
| Rules | `src/stockflow/services/ops/worker_ledger.py` |
| Screen | `src/stockflow/ui/pages/worker_ledger.py` |
| Reads | `worker_line`, `employee` |
| Tests that use it | `tests/test_worker_ledger.py` |

#### 10. Module Dependencies

- **Needs:** Employees.
- **Gets lines from:** Contract Earnings, Doffing, Salary Sheet, Contract Pay Sheet, Advances and Loans, Pay Worker.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `The printer could not be used` | Check the printer, or use the PDF button of the list |

#### 12. Edge Cases

- The ledger of an inactive worker stays readable and printable.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Pay a worker, then open the ledger | A Paid line appears and the balance falls |
| Print with a date range | Only these lines are printed, with the balances of the whole ledger |

#### 14. Known Issues

- The Urdu text still needs a check by a native reader.

#### 15. Change-Impact Analysis

Every payroll screen writes here. The balance must equal the Worker Balances report.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
