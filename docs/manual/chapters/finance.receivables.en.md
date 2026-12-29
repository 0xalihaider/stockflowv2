#### 1. Business Purpose

Receivables shows every invoice that buyers and clients still have to pay you.

##### When to use it

- To see who owes money, who is late and who is near the credit limit.

##### Before you start

- Sales or job work deliveries were saved.

##### Example (DEMO DATA)

Demo Buyer A has SI-0001 with a total of Rs 25,500, received 10,000 and a balance of 15,500. The credit limit is Rs 100,000, so "% of Limit" is 15.5.

#### 2. UI Overview

The line above the list shows Total Receivable, Due in 7 days and Overdue. Filters: Party and Status.

List columns (Receivables):

| Column | What it shows |
|---|---|
| **Invoice No** | Number of the sale or delivery |
| **Party** | The buyer or client |
| **Date** | Invoice date |
| **Due Date** | Date + credit days |
| **Total** | Full amount of the invoice |
| **Received** | Receipts, advances and returns already set against it |
| **Balance** | Total − Received |
| **Days Overdue** | Days since the due date |
| **Status** | Unpaid, Partly Paid, Paid or Overdue |
| **Credit Limit** | Credit limit of the party |
| **% of Limit** | Balance of the party as a part of its limit. "OVER LIMIT" is shown when it is above |

Tools above the list: search box, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Receive** | Opens Receive Payment for the selected invoice with the party filled in and this invoice first |

#### 5. Step-by-Step Workflow

1. Open **Finance > Receivables**.
2. Choose a party or a status to shorten the list.
3. Double-click an invoice to see it, or press **Receive** when the money comes.

##### Change, cancel or delete

Nothing is entered here. Correct the sale or the receipt instead.

##### Common mistakes

- Adding up only this list to find what a party owes. Its opening balance and unused advances are in the Party Ledger.

#### 6. Business Logic

- One row for each receivable bill made by Sales Invoice, Other Sales or Job Work Delivery.

#### 7. Calculations and Validations

- Balance = total − allocations.
- % of Limit = balance of the party ÷ credit limit × 100.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| All books | No change. The screen only reads |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.receivables` |
| Rules | `src/stockflow/services/ops/finance_queries.py` |
| Screen | `src/stockflow/ui/pages/finance.py` (`ReceivablesList`) |
| Reads | `bill`, `allocation`, `party` |
| Tests that use it | `tests/test_open_bug_fixes.py`, `tests/test_money_visible.py` |

#### 10. Module Dependencies

- **Needs:** Sales Invoice, Other Sales, Job Work Delivery and Conversion Bill.
- **Feeds:** Receive Payment. See also Reports > Finance (Receivable Aging).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `(no messages)` | The screen only reads |

#### 12. Edge Cases

- A bounced cheque opens the balance of its invoices again.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Receive a part of an invoice | Received goes up and Balance goes down |
| Bounce a cheque | The balance returns |

#### 14. Known Issues

- If a money field is hidden from a role, that role's totals can be incomplete.

#### 15. Change-Impact Analysis

The list depends on the bills and allocations made by the sales and receipt screens.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
