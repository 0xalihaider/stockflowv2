# StockFlow PRD v2: Modules, Finance and User Roles

**Weaving (power loom) factory management software**
Version 2.0 · 15 December 2026 · Owner: Muhammad Saadullah
Replaces v1 ([StockFlow-PRD.md](StockFlow-PRD.md)). The business background (what tana, bana, sizing and beams are) is repeated briefly in Part 1; v1 Part 1 to 3 has the longer explanation.

---

## What changed from v1

| Area | v1 | v2 |
| --- | --- | --- |
| Menu layout | Flat list of 10 menus | **9 modules**, each with sub-menus (Part 3) |
| Money | One Ledger screen | Full **Finance** module: bills, partial payments, receipts, credit limits, cheques, cash and bank, daily expenses, salaries, monthly cost per meter (Part 7) |
| Users | Not covered | **Users and roles**: Owner, Manager (add only), Accountant, Viewer (read only), with a permission table and audit log (Part 10) |
| Field tables | What it is, source, formula | Adds **Input type** and **Where it goes after Submit** for every field |
| Research | Weaving software | Adds accounting software (ERPNext, Zoho, QuickBooks, Odoo) for payments, credit limits and roles (Part 2) |

## How to read the field tables

Every sub-menu in this document has the same layout:

1. **Purpose**: what the screen is for, in one or two sentences.
2. **Who uses it**: which role normally fills it.
3. **Field table** with these columns:

| Column | Meaning |
| --- | --- |
| Field | Name shown on screen |
| Type | How the value gets there (see the list below) |
| What it means | Plain-language explanation |
| Formula / example | For calculated fields: the exact formula and a small worked example. For input fields: a sample value |
| After Submit, goes to | Which table, stock, ledger, report or dashboard card this value feeds |

**Types of field**

| Type | Meaning | Can the user change it? |
| --- | --- | --- |
| **Input** | Typed by the user | Yes |
| **Date** | Date picker, defaults to today | Yes |
| **Dropdown** | Picked from a list kept in a master (named in brackets) | Yes, only from the list |
| **Auto-no.** | Next number in a series, e.g. BE-0046 | No |
| **Linked** | Copied from a record the user picked earlier (e.g. Count comes from the chosen Lot) | No |
| **Default** | Pre-filled from Settings or a master, but editable | Yes |
| **Calc** | Calculated by a formula | No |
| **Photo** | Image or PDF attachment | Yes |
| **System** | Filled by the software: user, time, status | No |

4. **After Submit**: a numbered list of everything the software does when Save is pressed (stock movements, ledger entries, gatepass, status changes, dashboard updates).
5. **Checks**: what stops the save (blocks) and what only shows a warning.

**About the numbers.** All examples use the same sample cloth, **Q-01 = 30×30 / 76×68 / 63"** (30s tana and bana, 76 ends per inch, 68 picks per inch, 63 inches wide), so numbers carry from one screen to the next. Prices and wage rates are made-up round numbers, not market rates. Yarn is in **lbs**, cloth in **meters**, money in **Rs**.

## Contents

- Part 1. The business in one page
- Part 2. What similar software does (research)
- Part 3. Module and sub-menu structure
- Part 4. Dashboard
- Part 5. Operations module
- Part 6. Inventory module
- Part 7. Sales module
- Part 8. Finance module
- Part 9. Gate module
- Part 10. Masters module
- Part 11. Reports module
- Part 12. Admin module: users, roles, audit log, settings
- Part 13. How it all connects: one lot from purchase to payment
- Part 14. Formula reference
- Part 15. Glossary
- Part 16. Open questions
- Sources

---

# Part 1. The business in one page

A weaving factory buys **yarn** (dhaga) from a spinning mill and turns it into **grey cloth** (kora kapra), which it sells by the meter.

Yarn is used in two ways:

- **Tana (warp)**: the long threads along the cloth. Tana must first go to a **sizing** unit, where it is coated with starch and wound onto a big roller called a **beam**. The beam is then fitted on a loom.
- **Bana (weft)**: the threads that go across. Bana needs no sizing. It waits in the store and is given to the loom as needed.

The loom weaves tana and bana together into cloth. The cloth is cut off in rolls called **thans**, stored, and sold.

```
Supplier ─► Bora Entry ─┬─ Tana ─► Sizing Input ─► Sizing Output (beam) ─► Beam Loading ─┐
                        │                                                                  ├─► Daily Production ─► Doffing (thans) ─► Grey Cloth Stock ─► Sales Invoice ─► Buyer
                        └─ Bana ─► Bana Store ─────────────────────────────────────────────┘
Money:  Bora Entry ─► Supplier Bill (we owe) ─► Make Payment (full or part)
        Sizing Output ─► Sizing Bill (we owe) ─► Make Payment
        Sales Invoice ─► Buyer owes us ─► Receive Payment (full or part)
        Daily Expenses, Salaries, Weaver Wages ─► Monthly Cost Sheet ─► cost per meter
Gate:   a gatepass at every point where goods cross the factory gate
```

The factory can work in two ways, and StockFlow supports both:

- **Own production**: the factory buys its own yarn and sells the cloth.
- **Job work (conversion)**: a client owns the yarn; the factory weaves it and charges a fee per pick. Every stock record has an **Owner** field (Own or the client) so the same screens serve both.

Loom types supported: **Normal Power Loom** (shuttle, about 144 RPM), **Automatic Loom** (auto shuttle, about 144 to 210 RPM) and **Air Jet** (up to about 1,000 RPM) ([Fibre2Fashion](https://static.fibre2fashion.com/articleresources/PdfFiles/70/6916.pdf)).

---

# Part 2. What similar software does (research)

## 2.1 Weaving software

| Product | Features relevant to StockFlow |
| --- | --- |
| [Chandni Soft](https://chandnisoft.com/weaving-software.html) | Yarn purchase by count and lot; warp beam register with status; daily meters per loom with downtime and efficiency; job-work challans; grey fabric stock in meters and kg; weaver wages; production costing; outstanding management; 50+ reports |
| [Weaving ERP](https://weavingerp.com/) | Own and customer yarn kept apart; bana auto-deducted from production; beam planning; mobile doffing entry; barcode on each roll scanned at the gate; wastage flags; loom-wise profitability |
| [NexaEx](https://nexaex.in/blog/job-work-tracking-software-erode-powerloom) | Yarn and beam inward per party; meters per loom per shift; input weight vs output meters with wastage tolerance; per-quality rates per party; party-wise outstanding |
| [HysabOne](https://blog.hysabone.com/?p=69) (Pakistan, general textile) | Cost per meter; shift efficiency reports; inventory in weight, length and pieces; dashboards; offline-capable options |

## 2.2 Accounting software: payments, credit and roles

| Idea | How others do it | What StockFlow will do |
| --- | --- | --- |
| **Partial payments** | One payment can be split across several invoices, and several payments can settle one invoice; the balance drops with each payment; the invoice becomes Paid when fully covered; extra money is kept as an unused amount for later ([Zoho](https://www.zoho.com/en-in/erp/help/sales/payments-received/understanding-payments-received.html)) | Every bill and invoice has Paid and Balance; payments are allocated to bills, oldest first by default; status Unpaid → Partly Paid → Paid; extra money is saved as an **advance** |
| **Credit limit** | The credit limit is the most credit a business will give a customer. When reached, the software can stop new sales orders or invoices until the balance is reduced or an authorized role approves ([ERPNext](https://docs.frappe.io/erpnext/credit-limit)). Add-ons for Odoo show a warning with the due amount or block the sale ([Odoo app store](https://www.odoo.com/apps/modules/15.0/sales_credit_limit)) | Each buyer has a **credit limit** and **credit days**. A new sales invoice that would take the buyer over the limit shows a warning, or is blocked (per party setting). Only the Owner can override, and the override is logged |
| **Aging** | An aging report puts unpaid bills into time buckets: 0–30, 31–60, 61–90 and over 90 days, to spot overdue bills and plan cash ([AccountingTools](https://www.accountingtools.com/articles/the-accounts-payable-aging-report.html)) | Receivable aging (buyers) and Payable aging (suppliers, sizing units) reports, with the same buckets |
| **User roles** | QuickBooks has admins who can do everything including changing permissions; standard users who handle sales and purchases; limited users who cannot see account totals; and a reports-only user who can see reports but not transactions or payroll ([QuickBooks](https://quickbooks.intuit.com/learn-support/en-us/manage-subscription-and-users/learn-about-user-types-and-permissions-in-quickbooks-online/00/262328)) | Four roles: **Owner**, **Manager** (add only), **Accountant** (finance), **Viewer** (read only). Salary and profit figures hidden from Manager and Viewer unless the Owner allows |

---

# Part 3. Module and sub-menu structure

## 3.1 The menu tree

```
StockFlow
│
├── 1. Dashboard
│
├── 2. Operations
│   ├── 2.1 Bora Entry (Yarn Receipt)
│   ├── 2.2 Sizing Input (Tana to Sizing)
│   ├── 2.3 Sizing Output (Beams Received)
│   ├── 2.4 Beam Loading
│   ├── 2.5 Daily Production
│   ├── 2.6 Doffing (Than Entry)
│   ├── 2.7 Loom Status Board
│   └── 2.8 Job Work Orders
│
├── 3. Inventory
│   ├── 3.1 Stock Summary
│   ├── 3.2 Yarn Stock (Tana / Bana)
│   ├── 3.3 Beam Stock
│   ├── 3.4 Grey Cloth Stock
│   ├── 3.5 Waste Stock and Waste Sale
│   ├── 3.6 Stock Adjustment
│   └── 3.7 Stock Movement History
│
├── 4. Sales
│   ├── 4.1 Sales Invoice
│   ├── 4.2 Sales Return
│   └── 4.3 Job Work Delivery and Conversion Bill
│
├── 5. Finance
│   ├── 5.1 Payables (What We Owe)
│   ├── 5.2 Make Payment
│   ├── 5.3 Receivables (What They Owe Us)
│   ├── 5.4 Receive Payment
│   ├── 5.5 Party Ledger
│   ├── 5.6 Cheque Register
│   ├── 5.7 Cash and Bank Book
│   ├── 5.8 Daily Expenses
│   ├── 5.9 Staff Salaries
│   ├── 5.10 Weaver Wages
│   ├── 5.11 Advances (Loans to Workers)
│   └── 5.12 Monthly Cost Sheet (Cost per Meter)
│
├── 6. Gate
│   ├── 6.1 Gatepass Inward
│   ├── 6.2 Gatepass Outward
│   └── 6.3 Gatepass Register
│
├── 7. Masters
│   ├── 7.1 Parties (with Credit Limits)
│   ├── 7.2 Quality Master
│   ├── 7.3 Looms
│   ├── 7.4 Employees (Weavers and Staff)
│   ├── 7.5 Expense Heads
│   └── 7.6 Cash and Bank Accounts
│
├── 8. Reports
│   ├── 8.1 Production Reports
│   ├── 8.2 Stock Reports
│   ├── 8.3 Wastage Reports
│   ├── 8.4 Finance Reports
│   └── 8.5 Cost and Profit Reports
│
└── 9. Admin
    ├── 9.1 Users
    ├── 9.2 Roles and Permissions
    ├── 9.3 Audit Log
    └── 9.4 Settings
```

## 3.2 Mapping from the current sidebar

| Current menu | New place |
| --- | --- |
| Dashboard | 1. Dashboard |
| Bora Entry | 2. Operations → 2.1 Bora Entry |
| Sizing Input | 2. Operations → 2.2 Sizing Input |
| Sizing Output | 2. Operations → 2.3 Sizing Output |
| Production | 2. Operations → 2.5 Daily Production and 2.6 Doffing |
| Looms | 7. Masters → 7.3 Looms (record) and 2. Operations → 2.7 Loom Status Board (live view) |
| Sales | 4. Sales → 4.1 Sales Invoice |
| Inventory | 3. Inventory (whole module) |
| Gatepass | 6. Gate (whole module) |
| Ledger | 5. Finance → 5.5 Party Ledger |

## 3.3 Suggested code folders

The project brief already splits code into folders. Matching the folders to the modules keeps each developer inside one area.

```
stockflow/
├── main.py                    # window, sidebar, login
├── core/                      # db.py, auth.py (login, roles), audit.py, ui_helpers.py, numbering.py
├── dashboard/
├── operations/                # bora_entry, sizing_input, sizing_output, beam_loading, production, doffing, loom_board, job_work
├── inventory/                 # stock_summary, yarn_stock, beam_stock, cloth_stock, waste, adjustment, movements
├── sales/                     # sales_invoice, sales_return, job_work_delivery
├── finance/                   # payables, make_payment, receivables, receive_payment, ledger, cheques, cash_bank, expenses, salaries, wages, advances, cost_sheet
├── gate/                      # gatepass_in, gatepass_out, register
├── masters/                   # parties, qualities, looms, employees, expense_heads, accounts
├── reports/
├── admin/                     # users, roles, audit_log, settings
└── sql/                       # 001_schema.sql, 002_finance.sql, 003_users_roles.sql ...
```

## 3.4 Three engines behind every screen

Every module writes to the same three "books". Understanding these three makes the rest of the document easy.

| Engine | What it records | Rule |
| --- | --- | --- |
| **Stock movements** | Every change in stock: + or −, at a place (tana store, at sizing, bana store, beams ready, on loom, grey cloth, waste), with lot, quality, owner and source entry | Stock is never typed. It is always the sum of movements |
| **Party ledger** | Every amount owed between the factory and a party: bills, invoices, payments, returns | Balance = Σ Debit − Σ Credit. Positive = **they owe us**. Negative = **we owe them** |
| **Cash and bank book** | Every rupee that comes in or goes out of cash in hand or a bank account | Account balance = opening + Σ money in − Σ money out |

A single Save can touch all three. Example: paying a supplier Rs 2,500 in cash writes a ledger Debit to the supplier (we owe less) and a cash book "money out" of Rs 2,500.

---

# Part 4. Dashboard

**Purpose.** One screen that answers: how much money is owed, how much cash do we have, what is the factory doing today, and what needs attention.
**Who sees it.** Everyone. Money cards are hidden for roles without finance view permission.

| Card | What it means | Formula | Updates when |
| --- | --- | --- | --- |
| They Owe Us | Total buyers owe the factory | Σ of party balances that are > 0 | Sales invoice, receive payment, sales return |
| We Owe | Total the factory owes suppliers and sizing units | Σ of party balances that are < 0, shown as a positive number | Bora entry (own), sizing bill, make payment |
| Due This Week | Bills we must pay in the next 7 days | Σ Balance of payable bills with Due Date ≤ today + 7 | Bills and payments |
| Overdue From Buyers | Invoices past their due date | Σ Balance of sales invoices with Due Date < today | Invoices and receipts |
| Cash in Hand | Money in the cash box | Cash account balance (5.7) | Every cash payment, receipt, expense |
| Bank Balance | Money in all bank accounts | Σ bank account balances | Every bank transaction |
| Sales This Month | Sales billed this month | Σ Sales Invoice Total where date in current month − returns | Sales invoice, sales return |
| Expenses This Month | Running costs so far | Σ Daily Expenses + salaries + wages posted this month | Expenses, salaries, wages |
| Meters This Month | Cloth produced | Σ Daily Production meters in current month | Daily production |
| Cost per Meter (month to date) | Rough cost so far | From 5.12, using month-to-date figures | Nightly, or on refresh |
| Pending Cheques | Cheques received but not cleared | Σ amount of received cheques with status Pending | Cheque register |
| Buyers Over Credit Limit | Buyers who have crossed their limit | count of buyers where Balance > Credit Limit | Invoices, receipts, party edits |
| Pending Boras | Yarn lots still in the store | count of lots with balance > 0 | Bora entry, sizing input, bana issue |
| Pending Sizings | Sizing orders not yet fully back | count of Sizing Inputs with status Open or Partly received | Sizing input and output |
| Looms Running / Stopped / Idle | Loom status | count by status (2.7) | Production, beam loading |
| Pending Sales | Thans in stock for more than 30 days | count of unsold thans older than 30 days | Doffing, sales |
| Today's Gatepasses | Gate movements today | count of gatepasses dated today | Gatepass |
| Pending Exits | Outward gatepasses not yet marked as left | count where Left Gate = No | Gatepass |

**Who-owes-us / who-we-owe lists:** two tables on the dashboard listing parties with their balances and a **Pay / Receive** button that opens 5.2 Make Payment or 5.4 Receive Payment with the party already chosen.

---

# Part 5. Operations module

Operations records what physically happens to yarn, beams and cloth inside and around the factory. Operations screens move **stock**. Some also create **bills** in Finance and **gatepasses** in Gate.

```
2. Operations
├── 2.1 Bora Entry ............ yarn in          → stock + supplier bill + gatepass in
├── 2.2 Sizing Input .......... tana out          → stock + gatepass out
├── 2.3 Sizing Output ......... beams in          → stock + sizing bill + gatepass in
├── 2.4 Beam Loading .......... beam onto loom    → stock + loom status
├── 2.5 Daily Production ...... meters, bana      → stock + efficiency + wages
├── 2.6 Doffing ............... thans             → grey cloth stock
├── 2.7 Loom Status Board ..... live view         (read only)
└── 2.8 Job Work Orders ....... client orders     → links client yarn, cloth and bills
```

## 2.1 Bora Entry (Yarn Receipt)

**Purpose.** Record yarn bags arriving from a supplier (own production) or a client (job work). One entry = one bill; several lines if the bill has different counts or uses.
**Who uses it.** Store keeper or Manager.

### Screen layout

```
┌ Bora Entry ───────────────────────────────────────────────────────────────┐
│ Entry No: BE-0045   Date: [01-12-2026]   Supplier: [Example Cotton Mills ▼]│
│ Owner: [Own ▼]   Invoice No: [INV-7781]   Vehicle No: [LES-4521]           │
│ Due Date: 31-12-2026 (credit 30 days)     Gatepass: GP-IN-101 (auto)       │
├ Lines ─────────────────────────────────────────────────────────────────────┤
│ Yarn Type │ Count │ Use  │ Lot No │ Bags │ lbs/Bag │ Total lbs │ Rate/10lbs │ Amount │
│ Cotton    │ 30    │ Tana │ T-031  │ 5    │ 100     │ 500       │ 3,000      │150,000 │
│ Cotton    │ 30    │ Bana │ B-032  │ 5    │ 100     │ 500       │ 3,000      │150,000 │
├────────────────────────────────────────────────────────────────────────────┤
│ Total Bags: 10   Total Weight: 1,000 lbs   Bill Amount: Rs 300,000         │
│ Paid Now: [0]   Paid From: [Cash ▼]   Balance: Rs 300,000                  │
│ Receipt: [Attach photo]   Notes: [...]                    [Save] [Clear]   │
└────────────────────────────────────────────────────────────────────────────┘
```

### Header fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Entry No | Auto-no. | Unique number of this entry | BE-0045 | Bora table; shown on the supplier bill and gatepass |
| Date | Date | Day the yarn arrived | 01-12-2026 | Bora table; ledger date; stock movement date |
| Supplier | Dropdown (Parties: Supplier or Job Work Client) | Who sent the yarn | Example Cotton Mills | Supplier bill; party ledger; gatepass party |
| Owner | Default: Own | Who owns the yarn. Set to the client for job work | Own | Every stock movement; decides if a bill is made |
| Invoice No | Input | Supplier's own bill number | INV-7781 | Supplier bill (for matching with their bill) |
| Vehicle No | Input | Truck number | LES-4521 | Gatepass Inward |
| Credit Days | Linked (Party) | Days the supplier gave us to pay | 30 | Used for Due Date |
| Due Date | Calc | Last day to pay this bill | **Date + Credit Days** = 01-12 + 30 = 31-12-2026 | Supplier bill; Payables; "Due This Week" card |
| Gatepass No | Auto-no. | Inward gatepass created with this entry | GP-IN-101 | Gate → Gatepass Inward |
| Receipt | Photo | Picture of the supplier's bill | bill.jpg | Storage; opened from bill, ledger and reports |
| Notes | Input | Anything unusual (short weight, wet bags) | | Bora table |

### Line fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Yarn Type | Dropdown (Cotton, PC, Polyester, Other) | Material of the yarn | Cotton | Yarn lot |
| Count | Input / Dropdown | Thickness of yarn (higher = finer) | 30 | Yarn lot; checked against Quality later |
| Use | Dropdown (Tana / Bana) | **Required.** Decides where the yarn goes next | Tana | Tana store or Bana store |
| Lot No | Input (Auto if blank) | Batch number from the bag label | T-031 | Yarn lot; every later movement of this yarn |
| Bags | Input | Number of bags (boriyan) | 5 | Yarn lot; gatepass |
| lbs per Bag | Default (Settings: 100) | Weight of one bag | 100 | Used for Total lbs |
| Total lbs | Calc (editable if scale differs) | Total weight of this line | **Bags × lbs per Bag** = 5 × 100 = 500 | **+500 lbs** to Tana store, lot T-031 |
| Rate per 10 lbs | Input (0 for job work) | Market price, quoted per 10 lbs | 3,000 | Yarn lot cost; stock value |
| Rate per lb | Calc | Cost of one pound | **Rate per 10 lbs ÷ 10** = 300 | Stock value; cost sheet |
| Amount | Calc | Value of this line | **Total lbs ÷ 10 × Rate per 10 lbs** = 500 ÷ 10 × 3,000 = 150,000 | Bill amount |

### Footer fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Total Bags | Calc | All bags on the bill | Σ Bags = 10 | Gatepass |
| Total Weight | Calc | All yarn on the bill | Σ Total lbs = 1,000 | Gatepass |
| Bill Amount | Calc | What we owe the supplier for this bill | Σ Amount = 300,000 | **Supplier bill** in Payables; ledger **Credit** |
| Paid Now | Input (optional) | Money paid on the spot | 0 (or e.g. 50,000) | Creates a **Make Payment** record |
| Paid From | Dropdown (Cash and Bank Accounts) | Where the on-the-spot money came from | Cash | Cash and Bank Book |
| Balance | Calc | Still owed on this bill | **Bill Amount − Paid Now** = 300,000 | Payables; "We Owe" card |
| Bill Status | System | Payment state of the bill | Unpaid / Partly Paid / Paid | Payables list |
| Created By, Created At | System | Who saved it and when | manager1, 01-12 10:12 | Audit Log |

### After Submit

1. Creates a **yarn lot** per line (lot no., type, count, use, owner, lbs, rate per lb).
2. **Stock:** + Total lbs to **Tana store** or **Bana store** for each line.
3. **Gatepass Inward** GP-IN-101 is created (party, vehicle, bags, lbs, link to BE-0045).
4. If Owner = Own: creates a **Supplier Bill** (Finance 5.1) for Rs 300,000 with Due Date, and a ledger **Credit** of 300,000 to the supplier (we owe them). Dashboard "We Owe" goes up by 300,000.
5. If Paid Now > 0: creates a **payment** (5.2) allocated to this bill, a ledger **Debit** for the paid amount and a **money out** in the Cash and Bank Book.
6. Dashboard: Pending Boras +2 lots; Today's Gatepasses +1.
7. Audit Log: "manager1 created BE-0045".

### Checks

- Block: no supplier; no lines; a line without Use; Bags ≤ 0; Lot No already used; Paid Now > Bill Amount.
- Block if Owner = Own and Rate = 0 (a free purchase is almost always a typing mistake). Rate 0 is allowed only for job work.
- Warn: supplier has an unusually high balance (we owe a lot already).

## 2.2 Sizing Input (Tana to Sizing)

**Purpose.** Record tana yarn leaving the factory for a sizing unit, with the order: which cloth, how many threads, how long each beam.
**Who uses it.** Manager.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sizing Input No | Auto-no. | Unique number | SI-012 | Sizing table; gatepass |
| Date | Date | Day yarn was sent | 02-12-2026 | Movement date |
| Sizing Party | Dropdown (Parties: Sizing Unit) | Who will size the yarn | Example Sizing | Gatepass party; later sizing bill |
| Yarn Lot | Dropdown (lots with Use = Tana and balance > 0) | Which tana lot is sent | T-031 | Stock movement |
| Owner, Yarn Count, Yarn Type | Linked (Lot) | Copied from the lot | Own, 30, Cotton | Stock movement |
| Bags Sent | Input | Bags loaded | 5 | Gatepass |
| Total Weight (lbs) | Calc (editable for part bags) | Weight sent | **Bags Sent × lbs per Bag of the lot** = 500 | **−500** Tana store; **+500** At sizing |
| Quality | Dropdown (Quality Master) | Cloth these beams are for | Q-01 | Beams created later |
| Total Ends | Linked (Quality), editable | Tana threads across the beam | **EPI × Width** = 76 × 63 = 4,788 | Beams |
| Beam Length (m) | Input | Meters of tana wanted on each beam | 1,080 | Beams |
| Number of Beams | Input | Beams ordered | 2 | Sizing order status |
| Expected Cloth per Beam (m) | Calc | Cloth one beam will make | **Beam Length ÷ (1 + Tana Crimp)** = 1,080 ÷ 1.08 = 1,000 | Planning, Beam report |
| Yarn Needed (lbs) | Calc | Tana the beams will use | **Ends × Beam Length × 1.0936 × Beams ÷ (840 × Count)** = 4,788 × 1,080 × 1.0936 × 2 ÷ 25,200 = 448.8 | Shown; used to check Sizing Output |
| Spare Yarn (lbs) | Calc | Extra yarn sent; should come back or be explained | **Total Weight − Yarn Needed** = 51.2 | Shown |
| Sizing Rate | Default (party's last rate) | Agreed charge | 20,000 | Expected bill |
| Rate Basis | Dropdown (Per beam / Per lb) | How the sizing unit charges | Per beam | Expected bill |
| Expected Sizing Bill | Calc | What the bill should be | **Rate × Beams** (or **Rate × Total Weight** if per lb) = 20,000 × 2 = 40,000 | Compared at Sizing Output |
| Gatepass No | Auto-no. | Outward gatepass (returnable) | GP-OUT-201 | Gate → Gatepass Outward |
| Vehicle No, Driver | Input | | | Gatepass |
| Status | System | Open / Partly received / Closed | Open | Dashboard "Pending Sizings" |

**After Submit:** stock −500 lbs Tana store (lot T-031), +500 lbs At sizing (party Example Sizing); Gatepass Outward GP-OUT-201 marked **Returnable**; Pending Sizings +1.
**Checks:** block if Total Weight > lot balance; warn if Yarn Needed > Total Weight ("the sizing unit will run short").

## 2.3 Sizing Output (Beams Received)

**Purpose.** Record sized beams coming back. Each beam gets its own number, because it will be traced to a loom and to every than it makes.
**Who uses it.** Manager.

### Header

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sizing Output No | Auto-no. | Unique number | SO-012 | Sizing table |
| Date | Date | Day the beams arrived | 06-12-2026 | Movement date; bill date |
| Sizing Input Reference | Dropdown (open Sizing Inputs) | Which order these beams belong to | SI-012 | Links everything below |
| Sizing Party, Lot, Count, Quality, Owner | Linked (Sizing Input) | | Example Sizing, T-031, 30, Q-01, Own | Beams; bill |
| Gatepass No | Auto-no. | Inward gatepass | GP-IN-102 | Gate; closes returnable GP-OUT-201 |

### Beam rows

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Beam Number | Input | Number painted or tagged on the beam | BM-0101 | Beam Stock (Beams ready) |
| Ends | Default (Sizing Input) | Threads on this beam | 4,788 | Beam record |
| Beam Length (m) | Input | Meters of tana on the beam | 1,080 | Beam record |
| Beam Weight (lbs) | Input | Net weight of sized yarn (scale weight − empty beam) | 238 | Beam record |
| Yarn in Beam (lbs) | Calc | Raw yarn on this beam | **Ends × Beam Length × 1.0936 ÷ (840 × Count)** = 224.4 | Wastage calc; beam value |
| Size Pick-up % | Calc | Starch added (about 6% is normal for cotton, [Fibre2Fashion](https://static.fibre2fashion.com/articleresources/PdfFiles/72/7114.pdf)) | **(Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100** = (238 − 224.4) ÷ 224.4 = 6.1% | Sizing Wastage report |
| Expected Cloth (m) | Calc | | **Beam Length ÷ (1 + Tana Crimp)** = 1,000 | Beam report |
| Beam Cost (Rs) | Calc | Value of this beam | **Yarn in Beam × lot rate per lb + this beam's share of the sizing bill** = 224.4 × 300 + 20,000 = 87,320 | Stock value; Cost Sheet |

### Footer

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Total Yarn in Beams | Calc | | Σ Yarn in Beam = 448.8 | Wastage |
| Remaining Yarn Returned (lbs) | Input | Unused tana sent back | 38 | **+38** Tana store, lot T-031 |
| Wastage (lbs) | Calc | Yarn lost at sizing | **Yarn Sent − Total Yarn in Beams − Returned** = 500 − 448.8 − 38 = 13.2 | **+13.2** Waste stock |
| Wastage % | Calc | | **Wastage ÷ Yarn Sent × 100** = 2.6% (warn if above Settings limit, 3%) | Sizing Wastage report |
| Sizing Bill (Rs) | Default (Expected Sizing Bill) | Amount on the sizing unit's bill | 40,000 | **Sizing bill** in Payables; ledger **Credit** |
| Bill Difference | Calc | | **Sizing Bill − Expected Sizing Bill** = 0 | Warning if not 0 |
| Due Date | Calc | | **Date + party Credit Days** | Payables |
| Bill Photo | Photo | | | Storage |

**After Submit:**
1. Stock: −500 lbs At sizing; +2 beams to **Beams ready**; +38 lbs Tana store; +13.2 lbs Waste.
2. Finance: **Sizing bill** Rs 40,000 in Payables; ledger **Credit** 40,000 to Example Sizing. "We Owe" +40,000.
3. Gate: Gatepass Inward GP-IN-102; returnable GP-OUT-201 marked **Returned**.
4. Sizing Input SI-012 status → Closed (all beams received).
5. Dashboard: Pending Sizings −1.

**Checks:** block if Total Yarn in Beams + Returned > Yarn Sent (negative wastage means a wrong length or count); block duplicate Beam Number; warn on wastage % or pick-up % outside limits.

## 2.4 Beam Loading

**Purpose.** Record a beam being fitted on a loom. From this moment, every production entry on that loom uses this beam.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Load No | Auto-no. | | BL-0033 | Beam history |
| Date | Date | | 07-12-2026 | |
| Loom | Dropdown (looms that are Idle or in Beam change) | | L-07 | Loom: Current Beam, Status = Running |
| Beam | Dropdown (Beams ready) | | BM-0101 | **−1** Beams ready; **+1,080 m** On loom |
| Quality, Lot, Owner, Beam Length | Linked (Beam) | | Q-01, T-031, Own, 1,080 | Loom: Current Quality |
| Fitter | Dropdown (Employees) | Who knotted the beam | Rafiq | Beam history |
| Expected Finish Date | Calc | | **Date + Expected Cloth ÷ (loom's expected meters per day)** = 07-12 + 1,000 ÷ 60 ≈ 24-12-2026 | Loom Status Board |

**Beam Finished** (button on the loom or beam): marks the beam finished, frees the loom (Status = Beam change), and moves any unwoven tana to Waste: **lbs = meters left × Yarn in Beam ÷ Beam Length**.

## 2.5 Daily Production

**Purpose.** The most important daily screen: one row per loom per shift. It records cloth made, bana given and stops, and feeds efficiency, wages, stock and the monthly cost sheet.
**Who uses it.** Supervisor or Manager. A grid layout lets one person enter all looms for a shift quickly.

```
┌ Daily Production ─ Date [08-12-2026]  Shift [Morning ▼]  Hours [12] ─────────────────────────────┐
│ Loom │ Weaver │ Beam    │ Quality │ Meters │ Bana Lot │ Bana lbs │ Stop min │ Reason    │ Eff % │
│ L-07 │ Akram  │ BM-0101 │ Q-01    │ 30.0   │ B-032    │ 6.2      │ 60       │ Power cut │ 79.7  │
│ L-08 │ Nadeem │ BM-0097 │ Q-01    │ 32.5   │ B-030    │ 6.6      │ 20       │ Warp break│ 86.3  │
└──────────────────────────────────────────────────────────────────────────────────────── [Save] ┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Entry No | Auto-no. | | PR-2201 | Production table |
| Date | Date | Production date | 08-12-2026 | Month totals; Cost Sheet |
| Shift | Dropdown (Morning / Evening / Night) | | Morning | |
| Shift Hours | Default (Settings) | Length of the shift | 12 | Efficiency |
| Loom | Dropdown (looms with a beam) | | L-07 | Loom report |
| Weaver | Default (loom's weaver) | Operator | Akram | **Weaver Wages** (5.10) |
| Beam, Quality, Owner | Linked (loom's current beam) | | BM-0101, Q-01, Own | Beam meters; job-work order |
| Pick Counter | Input (optional) | Picks shown on the loom counter for the shift | 80,315 | Meters (if used) |
| Meters | Input, or Calc from counter | Cloth made | **Picks ÷ (PPI × 39.37)** = 80,315 ÷ 2,677 = 30.0 | Meters This Month; wages; cost sheet; beam meters left |
| Bana Lot | Dropdown (Bana lots, same count and owner) | Where the bana came from | B-032 | Stock movement |
| Bana Issued (lbs) | Input | Bana given to the loom this shift | 6.2 | **−6.2 lbs** Bana store |
| Bana Expected (lbs) | Calc | Bana that should be in the cloth | **Meters × Bana lbs per meter (Quality)** = 30 × 0.1952 = 5.86 | Bana Wastage report |
| Stop Minutes | Input | Time the loom stood still | 60 | Efficiency; stop report |
| Stop Reason | Dropdown (Warp break, Weft break, Beam change, Power cut, No weaver, Mechanical, Air pressure, Other) | | Power cut | Stop analysis report |
| Max Meters (shift) | Calc | Most the loom could make | **RPM × 60 × Shift Hours ÷ (PPI × 39.37)** = 140 × 60 × 12 ÷ 2,677 = 37.65 | Efficiency |
| Efficiency % | Calc | Real vs maximum | **Meters ÷ Max Meters × 100** = 30 ÷ 37.65 = 79.7% | Loom and weaver reports; dashboard |
| Running Efficiency % | Calc | Same, excluding stop time | **Meters ÷ (RPM × (Shift Hours × 60 − Stop Min) ÷ (PPI × 39.37)) × 100** = 30 ÷ 34.51 = 86.9% | Reports |
| Picks for Pay | Calc | Used for wages and job-work bills | **Meters × PPI** = 30 × 68 = 2,040 | Weaver Wages; Conversion Bill |
| Tana Used (m) | Calc | Tana consumed from the beam | **Meters × (1 + Tana Crimp)** = 32.4 | **−32.4 m** from beam on loom |

**After Submit:** Bana store −6.2 lbs (lot B-032); beam BM-0101 −32.4 m; meters added to the loom, weaver (for wages), month (for cost sheet) and job-work order (if Owner is a client); dashboard Meters This Month +30.
**Checks:** block a second entry for the same loom, date and shift; block Meters > Max Meters; block Bana Issued > lot balance; warn if bana issued for this beam is more than expected + bana wastage limit.

## 2.6 Doffing (Than Entry)

**Purpose.** Record a roll of cloth cut off the loom, measured and graded. This is the moment cloth becomes sellable stock.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Than No | Auto-no. (printed on a label) | Roll ID | TH-0501 | Grey Cloth Stock |
| Date | Date | | 11-12-2026 | |
| Loom | Dropdown | | L-07 | |
| Beam, Quality, Owner, Tana Lot | Linked (loom's beam) | Traceability | BM-0101, Q-01, Own, T-031 | Than record |
| Bana Lots | Linked (lots issued on this beam since the last doff) | Traceability | B-032 | Than record |
| Meters | Input | Measured length | 100 | **+100 m** Grey cloth (Q-01, grade A) |
| Grade | Dropdown (A / B / Rag) | A = good; B = faults | A | Stock by grade; sale price |
| Fault Notes | Input | | | Quality report |
| Weight (kg) | Input (optional) | Roll weight | 19.0 | GSM check |
| Measured GSM | Calc | | **Weight (g) ÷ (Meters × Width m)** = 19,040 ÷ (100 × 1.6) = 119 | Warn if more than 5% off Quality GSM |
| Than Cost (Rs) | Calc | Cost of this roll | **Meters × cost per meter of the quality (latest Cost Sheet)** | Stock value; profit on sale |

**After Submit:** Grey cloth +100 m; than is "In stock"; Pending Sales counter starts its 30-day clock.

## 2.7 Loom Status Board (read only)

A live grid, one tile per loom: loom no., type, status (Running / Stopped / Beam change / Repair / Idle), weaver, quality, beam, **beam meters left** (**Beam Length − Σ Meters × (1 + Tana Crimp)**), today's meters, last shift efficiency, expected beam finish date. Tiles turn amber below the efficiency target and red when stopped. Nothing is typed here; it reads from Beam Loading and Daily Production.

## 2.8 Job Work Orders

**Purpose.** Weaving someone else's yarn for a fee. The order links the client's yarn, the production and the conversion bill.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Order No | Auto-no. | | JW-007 | Job work table |
| Date | Date | | | |
| Client | Dropdown (Parties: Job Work Client) | | Example Traders | Bora entries and beams with this owner |
| Quality | Dropdown (Quality Master) | | Q-01 | |
| Meters Ordered | Input | | 2,000 | Order progress |
| Conversion Rate | Input | Fee per pick per meter | 0.30 (30 paisa) | Conversion Bill |
| Allowed Wastage % | Default (Settings) | Agreed with client | 3 | Yarn reconciliation |
| Yarn Received (lbs) | Calc | Client yarn and beams received for this order | Σ Bora entries + beams with Owner = client and this order | Reconciliation |
| Meters Woven / Delivered | Calc | | Σ Production / Σ Job Work Delivery | Progress |
| Status | System | Open / Partly delivered / Closed | | |

**Yarn reconciliation (shown on the order):**
**Yarn Received = Yarn in Cloth Delivered + Yarn Returned + Yarn Still Held + Wastage**.
Example: received 660 lbs; delivered 1,000 m holding 419.6 lbs; returned 0; still held 220 lbs; wastage = 660 − 419.6 − 0 − 220 = 20.4 lbs = 20.4 ÷ 440 used = 4.6%. Above 3% allowed, so the order is flagged.

---

# Part 6. Inventory module

Inventory is **never typed in**. Every figure is the sum of stock movements written by Operations, Sales and Stock Adjustment. Each screen can be filtered by Owner (Own / a client), lot, count, quality and date, and every number can be clicked to open the movements behind it.

```
3. Inventory
├── 3.1 Stock Summary ............ one card per stock place
├── 3.2 Yarn Stock ............... tana and bana, by lot and count
├── 3.3 Beam Stock ............... ready, on loom, finished
├── 3.4 Grey Cloth Stock ......... by quality, grade, than
├── 3.5 Waste Stock and Sale ..... waste lbs, waste sold
├── 3.6 Stock Adjustment ......... corrections with reason (Owner only)
└── 3.7 Stock Movement History ... every + and − with its source
```

## 3.1 Stock Summary

| Card | Unit | Formula (sum of movements at that place) | Example |
| --- | --- | --- | --- |
| Tana Yarn Stock | lbs | Σ Bora (Use = Tana) − Σ Sizing Input + Σ returned from sizing ± adjustments | T-031: 500 − 500 + 38 = 38 |
| Yarn at Sizing | lbs | Σ Sizing Input − Σ closed by Sizing Output | 0 |
| Bana Yarn Stock | lbs | Σ Bora (Use = Bana) − Σ Bana Issued ± adjustments | B-032: 500 − 205 = 295 |
| Ready Beams | beams, meters | Σ beams received − Σ loaded | 1 beam, 1,080 m |
| Beams on Looms | meters of tana left | Σ loaded − Σ tana used − Σ finished | 0 |
| Grey Cloth | meters | Σ doffed − Σ sold − Σ delivered + Σ sales returns | 100 m |
| Waste | lbs | Σ sizing wastage + Σ bana wastage + Σ beam ends − Σ waste sold | 23.0 |
| Stock Value (Own) | Rs | Σ yarn lbs × lot rate per lb + Σ beam cost + Σ cloth meters × cost per meter | |

## 3.2 Yarn Stock

Columns: Lot No · Owner · Yarn Type · Count · Use · Received lbs · Sent to sizing · Returned · Issued to looms · Adjusted · **Balance lbs** (**Received − Sent + Returned − Issued ± Adjusted**) · Rate per lb · **Value** (**Balance × Rate per lb**) · Days in stock (**Today − Bora date**). Red row if Balance < 0.

## 3.3 Beam Stock

Columns: Beam No · Owner · Quality · Lot · Sizing Output · Beam Length · Status (Ready / On loom L-07 / Finished) · Meters of tana left (**Beam Length − Σ Tana Used**) · Expected cloth left (**meters left ÷ (1 + Tana Crimp)**) · Beam Cost.

## 3.4 Grey Cloth Stock

Two views. **By quality:** Quality · Grade · Owner · Thans · Meters · Value. **By than:** Than No · Quality · Grade · Meters · Loom · Beam · Doffed On · Days in stock · Status (In stock / Sold / Delivered / Returned).

## 3.5 Waste Stock and Waste Sale

Waste stock shows lbs by source (sizing, bana, beam ends). A **Waste Sale** entry sells waste to a kabari or waste dealer:

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Waste Sale No | Auto-no. | | WS-004 | |
| Date | Date | | | |
| Buyer | Dropdown (Parties) | | Example Waste Dealer | Ledger Debit (or cash) |
| Weight (lbs) | Input | | 23 | **−23 lbs** Waste |
| Rate per lb | Input | | 40 | |
| Amount | Calc | **Weight × Rate** = 23 × 40 = 920 | Ledger Debit; or Cash in if Paid Now; "Other income" in Cost Sheet |
| Gatepass No | Auto-no. | | GP-OUT-230 | Gate |

## 3.6 Stock Adjustment (Owner only)

For counting differences found during a physical check. Every adjustment needs a reason and is logged.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Adjustment No | Auto-no. | | ADJ-003 | |
| Date | Date | | | |
| Stock Place | Dropdown (Tana store, Bana store, Grey cloth, Waste) | | Bana store | |
| Lot / Quality / Than | Dropdown (by place) | | B-032 | |
| System Quantity | Calc | Current balance | 295 lbs | |
| Counted Quantity | Input | Found by physical count | 292 | |
| Difference | Calc | **Counted − System** = −3 lbs | Stock movement (source = adjustment) |
| Reason | Input (required) | | "Bag weight short" | Audit Log |
| Approved By | System | Must be Owner | owner | Audit Log |

## 3.7 Stock Movement History

Read-only list of every movement: Date · Place · Lot / Beam / Than · Quality · Owner · + / − Quantity · Unit · Source (Bora, Sizing In, Sizing Out, Beam Load, Production, Doffing, Sale, Return, Delivery, Waste Sale, Adjustment) · Reference No · User. Clicking the reference opens the source entry.

---

# Part 7. Sales module

```
4. Sales
├── 4.1 Sales Invoice ................ cloth sold → stock − , buyer owes us
├── 4.2 Sales Return ................. cloth back → stock + , buyer owes less
└── 4.3 Job Work Delivery & Bill ..... client cloth back + conversion fee
```

Payments from buyers are recorded in **Finance → 5.4 Receive Payment**, so one payment can cover several invoices.

## 4.1 Sales Invoice

**Purpose.** Sell grey cloth to a buyer and record what the buyer owes.
**Who uses it.** Manager or Owner.

```
┌ Sales Invoice ─────────────────────────────────────────────────────────────┐
│ Invoice No: SA-0033  Date: [20-12-2026]  Buyer: [Example Textiles ▼]       │
│ Credit Limit: 300,000   Current Balance: 0   Available: 300,000            │
│ Quality: [Q-01 ▼]  Grade: [A ▼]  Thans: [TH-0501 ... TH-0509] (9)          │
│ Total Meters: 900   Rate/m: [200]   Amount: 180,000                        │
│ Discount: [0]  Freight: [0]  Invoice Total: 180,000                        │
│ Received Now: [0]  Into: [Cash ▼]  Balance Due: 180,000  Due: 19-01-2027   │
│ Notes / Folding: [...]   Receipt: [Attach]                 [Save] [Print]  │
└────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Invoice No | Auto-no. | | SA-0033 | Sales table; ledger reference; gatepass |
| Date | Date | | 20-12-2026 | Sales This Month |
| Buyer | Dropdown (Parties: Buyer) | | Example Textiles | Ledger; receivables |
| Credit Limit | Linked (Party) | Most the buyer may owe us | 300,000 | Credit check |
| Current Balance | Calc | What the buyer already owes | **Σ Debit − Σ Credit** of the party = 0 | Credit check |
| Available Credit | Calc | Room left under the limit | **Credit Limit − Current Balance** = 300,000 | Credit check |
| Quality | Dropdown (qualities in stock) | | Q-01 | |
| Grade | Dropdown (A / B / Rag) | | A | |
| Than Numbers | Multi-select (thans in stock: this quality, grade, Owner = Own) | Rolls being sold | TH-0501…0509 | Thans marked **Sold** |
| Total Meters | Calc | | **Σ meters of selected thans** = 900 | **−900 m** Grey cloth |
| Rate per Meter | Default (Quality: Standard Sale Rate) | | 200 | |
| Amount | Calc | | **Total Meters × Rate** = 180,000 | |
| Discount | Input | Money off | 0 | |
| Freight / Other Charges | Input | Added to the bill | 0 | |
| Invoice Total | Calc | What the buyer owes for this invoice | **Amount − Discount + Freight** = 180,000 | Ledger **Debit**; Receivables; Sales This Month |
| Credit Days | Linked (Party) | | 30 | |
| Due Date | Calc | | **Date + Credit Days** = 19-01-2027 | Receivables; overdue alerts |
| Received Now | Input (optional) | Payment taken on the spot | 0 | Creates a Receive Payment record |
| Into Account | Dropdown (Cash and Bank Accounts) | | Cash | Cash and Bank Book |
| Balance Due | Calc | | **Invoice Total − Received Now** = 180,000 | Receivables; "They Owe Us" |
| Invoice Status | System | Unpaid / Partly Paid / Paid / Overdue | Unpaid | Receivables list |
| Cost of Cloth | Calc (hidden from Manager and Viewer) | | **Σ than cost** = 900 × 180.06 = 162,054 | Profit report |
| Gross Profit | Calc (hidden from Manager and Viewer) | | **Invoice Total − Cost of Cloth** = 17,946 | Profit report |
| Folding / Inspection Notes | Input | | | |
| Gatepass No | Auto-no. | Outward, non-returnable | GP-OUT-205 | Gate |
| Vehicle No, Driver | Input | | | Gatepass |
| Receipt | Photo | Signed bill or delivery slip | | Storage |

### Credit limit check (runs before Save)

**New Balance = Current Balance + Invoice Total − Received Now**

| Situation | Result |
| --- | --- |
| New Balance ≤ Credit Limit | Save normally |
| New Balance > Credit Limit and party setting = **Warn** | Yellow message: "Example Textiles will owe Rs 330,000, which is Rs 30,000 over the limit of Rs 300,000. Save anyway?" |
| New Balance > Credit Limit and party setting = **Block** | Red message, Save disabled. Only a user with **Override Credit Limit** permission (Owner) can approve, with a reason. The override is written to the Audit Log |
| Buyer has an invoice overdue by more than N days (Settings) | Same Warn / Block rule, even if under the limit |
| Credit Limit = 0 | Means "no credit": cash sales only (Received Now must equal Invoice Total) |

Example: limit 300,000, current balance 180,000, new invoice 150,000 → new balance 330,000 → over by 30,000.

### After Submit

1. Stock: −900 m Grey cloth; thans TH-0501…0509 status **Sold**, linked to SA-0033.
2. Finance: ledger **Debit** 180,000 to Example Textiles (they owe us); invoice added to Receivables with Due Date. "They Owe Us" +180,000; Sales This Month +180,000.
3. If Received Now > 0: a **Receive Payment** is created and allocated to this invoice; Cash/Bank **money in**.
4. Gate: Gatepass Outward GP-OUT-205.
5. Audit Log entry.

**Checks:** block if no thans; block if a than is not In stock; block Rate ≤ 0; credit check as above.

## 4.2 Sales Return

**Purpose.** A buyer sends back thans (faults, wrong quality). Reverses part of an invoice.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Return No | Auto-no. | | SR-002 | |
| Date | Date | | | |
| Against Invoice | Dropdown (buyer's invoices) | | SA-0033 | |
| Buyer, Rate | Linked (Invoice) | | Example Textiles, 200 | |
| Thans Returned | Multi-select (thans on that invoice) | | TH-0509 | Than status **Returned**, back In stock |
| Meters Returned | Calc | **Σ meters** = 100 | **+100 m** Grey cloth |
| Return Grade | Dropdown | Grade after re-check | B | Stock by grade |
| Return Amount | Calc | **Meters Returned × Rate** = 20,000 | Ledger **Credit** 20,000 to buyer (owes less); invoice Balance −20,000 |
| Reason | Input (required) | | Weaving faults | Quality report |
| Gatepass No | Auto-no. | Inward | GP-IN-140 | Gate |

## 4.3 Job Work Delivery and Conversion Bill

**Purpose.** Send a client's cloth back and bill the conversion fee.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Delivery No | Auto-no. | | JD-015 | |
| Date | Date | | | |
| Job Work Order | Dropdown (open orders) | | JW-007 | Order progress |
| Client, Quality, Conversion Rate | Linked (Order) | | Example Traders, Q-01, 0.30 | |
| Thans | Multi-select (thans with Owner = this client) | | 10 thans | Than status **Delivered** |
| Total Meters | Calc | **Σ meters** = 1,000 | **−1,000 m** client grey cloth |
| Picks | Calc | **Total Meters × PPI** = 68,000 | |
| Conversion Amount | Calc | **Picks × Conversion Rate** = 68,000 × 0.30 = 20,400 | Ledger **Debit** 20,400 to client; Receivables; "Conversion income" in Cost Sheet |
| Due Date | Calc | **Date + Credit Days** | Receivables |
| Gatepass No | Auto-no. | Outward | GP-OUT-220 | Gate |

---

# Part 8. Finance module

```
5. Finance
├── 5.1 Payables (What We Owe) ........ every unpaid supplier and sizing bill
├── 5.2 Make Payment .................. pay a party, full or part
├── 5.3 Receivables (What They Owe) ... every unpaid sales invoice and conversion bill
├── 5.4 Receive Payment ............... money from a buyer, full or part
├── 5.5 Party Ledger .................. full statement of one party
├── 5.6 Cheque Register ............... cheques given and received, with status
├── 5.7 Cash and Bank Book ............ money in and out of each account
├── 5.8 Daily Expenses ................ electricity, tea, diesel, repairs ...
├── 5.9 Staff Salaries ................ monthly salary sheet
├── 5.10 Weaver Wages ................. pay from production (per pick / per meter)
├── 5.11 Advances ..................... loans to workers, cut from pay
└── 5.12 Monthly Cost Sheet ........... "this month you made 3,000 m at Rs X per meter"
```

## 8.0 Finance in plain words

Before the screens, six ideas that everything in Finance is built on.

**1. A bill is a promise to pay; a payment is the money moving.** When yarn arrives on credit, StockFlow makes a **bill**: "we owe Example Cotton Mills Rs 300,000 by 31 December". No money has moved yet. When money is paid, StockFlow records a **payment**, and the bill's balance goes down.

**2. Partial payment.** A bill does not have to be paid in one go. Your example:

| Step | What happens | Bill balance | "We Owe" card | Cash in hand |
| --- | --- | --- | --- | --- |
| Buy goods on credit for Rs 5,000 | Bill created, status **Unpaid** | 5,000 | +5,000 | no change |
| Pay Rs 2,500 now | Payment allocated to the bill, status **Partly Paid** | 2,500 | −2,500 | −2,500 |
| Pay Rs 2,500 later | Status **Paid** | 0 | −2,500 | −2,500 |

Every screen, card and report updates the moment the payment is saved. The same works in the other direction: a buyer who owes Rs 180,000 can pay Rs 100,000 now and the rest later.

**3. Allocation.** When a party has several unpaid bills and pays one amount, the payment is split across bills. Default: **oldest bill first**. The user can also tick bills and type amounts by hand. Money left over after all bills are covered is kept as an **advance** and used against the next bill automatically ([Zoho](https://www.zoho.com/en-in/erp/help/sales/payments-received/understanding-payments-received.html) works the same way).

**4. Bill status.**

| Status | Rule |
| --- | --- |
| Unpaid | Paid = 0 |
| Partly Paid | 0 < Paid < Total |
| Paid | Paid = Total |
| Overdue | Balance > 0 and today > Due Date (shown as a red tag next to Unpaid or Partly Paid) |

**5. Credit limit and credit days.** For **buyers**, the credit limit is the most they may owe us at one time; credit days is how long they get to pay each invoice. StockFlow warns or blocks a sale that would push a buyer over the limit (Part 7, 4.1). For **suppliers**, the same two fields record the limit **they** gave **us**, so StockFlow can warn before we buy more than the supplier allows. ERPNext follows the same idea: when the limit is reached, new invoices are stopped until the balance comes down or an authorized role approves ([ERPNext](https://docs.frappe.io/erpnext/credit-limit)).

**6. Debit and credit in StockFlow.** Every party has one running balance.

| Event | Ledger | Effect |
| --- | --- | --- |
| We sell to a buyer | **Debit** the buyer | They owe us more |
| Buyer pays us | **Credit** the buyer | They owe us less |
| We buy on credit / sizing bill | **Credit** the supplier | We owe them more |
| We pay a supplier | **Debit** the supplier | We owe them less |

**Balance = Σ Debit − Σ Credit.** Positive = **they owe us**. Negative = **we owe them**.

## 5.1 Payables (What We Owe)

**Purpose.** One list of every bill the factory has to pay, so nothing is forgotten.
**Who uses it.** Owner, Accountant. Manager can view if allowed.

Bills come in automatically from **Bora Entry** (yarn), **Sizing Output** (sizing bills) and **Purchase Bills** for other goods bought on credit (spare parts, starch, diesel on credit). Other credit purchases are entered with the small form below.

### List columns

| Column | Type | Meaning | Formula / example |
| --- | --- | --- | --- |
| Bill No | Linked | Source entry | BE-0045 |
| Party | Linked | | Example Cotton Mills |
| Bill Date | Linked | | 01-12-2026 |
| Due Date | Calc | **Bill Date + Credit Days** | 31-12-2026 |
| Bill Total | Linked | | 300,000 |
| Paid | Calc | **Σ payments allocated to this bill** | 200,000 |
| Balance | Calc | **Bill Total − Paid** | 100,000 |
| Days Overdue | Calc | **Today − Due Date** (if positive) | 0 |
| Status | Calc | Unpaid / Partly Paid / Paid / Overdue | Partly Paid |
| Pay | Button | Opens 5.2 with this party and bill ticked | |

Totals at the top: **Total We Owe** (Σ Balance), **Due in 7 days**, **Overdue**. Filters: party, status, due date range.

### Purchase Bill (other credit purchases)

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Bill No | Auto-no. | | PB-0021 | Payables |
| Date | Date | | | |
| Supplier | Dropdown (Parties) | | Example Hardware | Ledger |
| Supplier Invoice No | Input | | | |
| Expense Head | Dropdown (Expense Heads) | What it was for | Repairs | Monthly Cost Sheet |
| Description | Input | | Loom shuttle x 4 | |
| Amount | Input | | 5,000 | Ledger **Credit** 5,000; Payables; "We Owe" |
| Due Date | Calc | **Date + Credit Days** | | Payables |
| Bill Photo | Photo | | | |

## 5.2 Make Payment

**Purpose.** Pay money to a supplier, sizing unit or any party: full or part, against one or many bills.
**Who uses it.** Owner, Accountant (Manager only if allowed).

```
┌ Make Payment ──────────────────────────────────────────────────────────────┐
│ Payment No: PAY-0090   Date: [30-12-2026]   Party: [Example Cotton Mills ▼]│
│ We owe this party: Rs 300,000                                              │
│ Amount Paying: [200,000]   From: [Meezan Bank ▼]   Mode: [Bank transfer ▼] │
│ Cheque No: [ ]  Cheque Date: [ ]  Reference: [IBFT 55412]                  │
├ Allocate to bills (oldest first) ──────────────────────────────────────────┤
│ ☑ BE-0045  01-12  Total 300,000  Balance 300,000  Pay [200,000]  → 100,000 │
├────────────────────────────────────────────────────────────────────────────┤
│ Allocated: 200,000   Unallocated (advance): 0   Balance after: 100,000     │
│ Notes [...]  Receipt [Attach]                                     [Save]   │
└────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Payment No | Auto-no. | | PAY-0090 | Payments table; ledger reference |
| Date | Date | | 30-12-2026 | Cash/Bank Book date |
| Party | Dropdown (Parties) | Who we are paying | Example Cotton Mills | Ledger |
| We Owe This Party | Calc | Current amount owed | **−(Σ Debit − Σ Credit)** = 300,000 | Shown |
| Amount Paying | Input | Money going out now; can be less than owed (partial) | 200,000 | Ledger **Debit** 200,000; Cash/Bank **money out** |
| From Account | Dropdown (Cash and Bank Accounts) | Where the money comes from | Meezan Bank | Cash and Bank Book |
| Mode | Dropdown (Cash, Bank transfer, Cheque, Online) | | Bank transfer | |
| Cheque No, Cheque Date | Input (if Mode = Cheque) | Our cheque given | | **Cheque Register** as "Issued", status Pending |
| Reference | Input | Transfer ID, slip no. | IBFT 55412 | |
| Bill rows: Pay | Input (pre-filled oldest first) | Amount set against each bill | 200,000 to BE-0045 | Each bill's Paid and Status |
| Allocated | Calc | **Σ Pay on bill rows** | 200,000 | |
| Unallocated (Advance) | Calc | **Amount Paying − Allocated** | 0 | If > 0: kept as **advance to party**, used on the next bill |
| Balance After | Calc | **We Owe This Party − Amount Paying** | 100,000 | Shown; "We Owe" card |
| Notes, Receipt | Input, Photo | | | |

**After Submit:**
1. Ledger: **Debit** Example Cotton Mills 200,000 → balance −100,000 (we still owe 100,000).
2. Bill BE-0045: Paid 200,000, Balance 100,000, status **Partly Paid**.
3. Cash and Bank Book: Meezan Bank **money out** 200,000.
4. If cheque: Cheque Register entry (issued, Pending until it clears the bank).
5. Dashboard: We Owe −200,000; Bank Balance −200,000.
6. Audit Log.

**Checks:** block Amount ≤ 0; block Allocated > Amount; warn if From Account balance would go below 0; warn if paying more than owed (the extra becomes an advance).

## 5.3 Receivables (What They Owe Us)

Mirror of Payables for buyers and job-work clients. Bills come from **Sales Invoices**, **Conversion Bills** and **Waste Sales**.

Columns: Invoice No · Party · Date · Due Date · Invoice Total · Received (**Σ receipts allocated**) · Balance (**Total − Received**) · Days Overdue · Status · Credit Limit · **Party Balance vs Limit** (**Party Balance ÷ Credit Limit × 100**, red above 100%) · Receive button.

Totals: **Total They Owe Us**, **Overdue**, **Buyers over limit**.

## 5.4 Receive Payment

**Purpose.** Record money received from a buyer or client, full or part, against one or many invoices.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Receipt No | Auto-no. | | RCV-0051 | Ledger reference |
| Date | Date | | 28-12-2026 | |
| Party | Dropdown (Parties: Buyer, Job Work Client) | | Example Textiles | Ledger |
| They Owe Us | Calc | **Σ Debit − Σ Credit** | 180,000 | Shown |
| Amount Received | Input (part payment allowed) | | 100,000 | Ledger **Credit** 100,000 |
| Into Account | Dropdown (Cash and Bank Accounts) | | Cash (cheque in hand) | Cash and Bank Book (when cleared, for cheques) |
| Mode | Dropdown (Cash, Bank transfer, Cheque, Online) | | Cheque | |
| Cheque No, Cheque Date, Bank Name | Input (if Cheque) | | 004512, 30-12-2026, HBL | **Cheque Register** "Received", status Pending |
| Invoice rows: Receive | Input (oldest first) | | 100,000 to SA-0033 | Each invoice's Received, Balance, Status |
| Allocated | Calc | **Σ invoice rows** | 100,000 | |
| Advance from Party | Calc | **Amount − Allocated** | 0 | Kept as party advance, used on next invoice |
| Balance After | Calc | **They Owe Us − Amount Received** | 80,000 | "They Owe Us" card |

**After Submit:** ledger **Credit** 100,000 → Example Textiles balance 80,000; SA-0033 status **Partly Paid**; for cash/transfer, money in to the account now; for a cheque, the money goes in only when the cheque is marked **Cleared** in 5.6, and until then it appears in **Pending Cheques**.

## 5.5 Party Ledger

**Purpose.** A full statement (khata) of one party for any date range, printable or shareable as PDF.

| Column | Type | Meaning | Formula / example |
| --- | --- | --- | --- |
| Date | Linked | | 20-12-2026 |
| Type | Linked | Opening, Yarn bill, Sizing bill, Purchase bill, Sales invoice, Return, Conversion bill, Payment made, Payment received, Cheque bounced, Adjustment | Sales invoice |
| Reference | Linked | Source entry (click to open) | SA-0033 |
| Description | Linked | | Q-01, 900 m @ 200 |
| Debit | Linked | | 180,000 |
| Credit | Linked | | |
| Balance | Calc | **Previous Balance + Debit − Credit** | 180,000 |
| Dr / Cr | Calc | "They owe us" if Balance > 0, "We owe" if < 0 | They owe us |

Header shows: Opening Balance, Credit Limit, Credit Days, Available Credit (**Limit − Balance**), Advance held. Footer: Closing Balance.

**Manual ledger entry (Owner/Accountant only):** for opening balances and corrections. Fields: Date, Party, Debit or Credit, Amount, Reason (required). Logged in Audit Log.

## 5.6 Cheque Register

**Purpose.** Pakistani businesses use many post-dated cheques. This screen tracks every cheque given and received until it clears.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Cheque No | Linked (from payment/receipt) | | 004512 | |
| Direction | Linked | Received / Issued | Received | |
| Party | Linked | | Example Textiles | |
| Bank | Linked | | HBL | |
| Amount | Linked | | 100,000 | |
| Cheque Date | Linked | Date written on the cheque | 30-12-2026 | Reminder on that date |
| Status | Dropdown (Pending, Deposited, Cleared, Bounced, Cancelled) | | Pending | See below |
| Status Date | Date | | | |
| Deposited To | Dropdown (Bank Accounts) | For received cheques | Meezan Bank | Cash and Bank Book |
| Days to Cheque Date | Calc | **Cheque Date − Today** | 2 | Dashboard reminder |

**Status effects:**
- **Cleared** (received): bank **money in**; Pending Cheques card goes down.
- **Cleared** (issued): bank **money out**.
- **Bounced** (received): the software adds a ledger **Debit** back to the party (they owe it again), the invoice balance goes back up, and an optional bounce charge can be added.
- **Bounced** (issued): ledger **Credit** back to the supplier (we owe again).

## 5.7 Cash and Bank Book

**Purpose.** Know exactly how much money is in the cash box and each bank account, and why it changed.

Accounts are set up in **Masters → 7.6** (Cash in Hand, Meezan Bank, HBL ...).

| Column | Type | Meaning | Formula / example |
| --- | --- | --- | --- |
| Date | Linked | | 30-12-2026 |
| Account | Linked | | Meezan Bank |
| Source | Linked | Payment, Receipt, Expense, Salary, Wages, Advance, Transfer, Cheque cleared | Payment |
| Reference | Linked | | PAY-0090 |
| Party / Head | Linked | | Example Cotton Mills |
| Money In | Linked | | |
| Money Out | Linked | | 200,000 |
| Balance | Calc | **Previous Balance + In − Out** | 350,000 |

**Account Transfer** (small form): From Account, To Account, Amount, Date, Note. Example: deposit Rs 100,000 cash into the bank → Cash out 100,000, Bank in 100,000.

**Daily Cash Closing** (optional): Opening cash + cash in − cash out = **expected closing**; user types **counted cash**; difference is shown and logged.

## 5.8 Daily Expenses

**Purpose.** Record every running cost the day it happens, so the month's cost per meter is real.
**Who uses it.** Manager (add), Accountant, Owner.

```
┌ Daily Expenses ─ Date [15-12-2026] ────────────────────────────────────────┐
│ Head          │ Description          │ Paid To        │ Amount │ From   │ Bill │
│ Electricity   │ FESCO bill Nov       │ FESCO          │120,000 │ Bank   │ 📎   │
│ Tea / Mess    │ Staff tea            │ —              │    600 │ Cash   │      │
│ Diesel        │ Generator, 20 L      │ Example Pump   │  5,600 │ Cash   │ 📎   │
│ Repairs       │ Loom L-07 belt       │ Example Hardw. │  1,200 │ Cash   │      │
│                                   Today's total: 127,400          [Save]    │
└────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Expense No | Auto-no. | | EX-0120 | Expenses table |
| Date | Date | Day of the expense | 15-12-2026 | Cash/Bank Book; month |
| For Month | Default (month of Date) | Month the cost belongs to (e.g. a November bill paid in December) | Nov 2026 | **Monthly Cost Sheet of that month** |
| Head | Dropdown (Expense Heads) | Type of cost | Electricity | Cost Sheet line; Expense report |
| Description | Input | | FESCO bill Nov | |
| Paid To | Dropdown (Parties) or Input | | FESCO | Party ledger only if On Credit |
| Amount | Input | | 120,000 | Cost Sheet; Expenses This Month |
| Paid From | Dropdown (Cash and Bank Accounts, or "On credit") | | Meezan Bank | Cash/Bank **money out**; or a Payables bill if On credit |
| Loom (optional) | Dropdown (Looms) | For repairs linked to one loom | L-07 | Loom cost report |
| Bill Photo | Photo | | | Storage |
| Day Total | Calc | **Σ Amount on the screen** | 127,400 | Shown |

**After Submit:** Cash/Bank money out (or a Payables bill if on credit); the amount is added to the Cost Sheet of **For Month** under its head; dashboard Expenses This Month goes up.
**Checks:** block Amount ≤ 0; warn if a single expense is above a limit set by the Owner (e.g. Rs 50,000) and the user is a Manager; the Owner can require approval for those.

### Suggested expense heads (Masters → 7.5)

Electricity · Gas · Generator diesel · Rent · Repairs and spare parts · Starch / chemicals · Transport and freight · Loading / unloading labour · Tea and mess · Telephone and internet · Office and stationery · Bank charges · Taxes and fees · Staff salaries (posted by 5.9) · Weaver wages (posted by 5.10) · Other.

## 5.9 Staff Salaries

**Purpose.** Monthly salary sheet for staff paid a fixed salary (manager, supervisor, guard, store keeper, fitter, accountant).

The software makes one row per active monthly-paid employee (Masters → 7.4) when the user clicks **Create Salary Sheet** for a month.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sheet No | Auto-no. | | SAL-2026-12 | |
| Month | Dropdown | | Dec 2026 | Cost Sheet month |
| Employee | Linked (Employees) | | Rafiq (Fitter) | |
| Monthly Salary | Linked (Employee) | | 40,000 | |
| Working Days in Month | Default (Settings: 30) | | 30 | |
| Days Present | Input | | 28 | |
| Earned Salary | Calc | **Monthly Salary × Days Present ÷ Working Days** = 40,000 × 28 ÷ 30 = 37,333 | |
| Overtime Hours | Input | | 10 | |
| Overtime Amount | Calc | **Overtime Hours × (Monthly Salary ÷ Working Days ÷ 8) × OT factor** = 10 × (40,000 ÷ 30 ÷ 8) × 1 = 1,667 | |
| Bonus | Input | | 0 | |
| Advance Deduction | Default (from 5.11: instalment due) | | 5,000 | Advance balance −5,000 |
| Other Deduction | Input (with reason) | | 0 | |
| Net Salary | Calc | **Earned + Overtime + Bonus − Advance − Other** = 37,333 + 1,667 − 5,000 = 34,000 | Salary payable |
| Paid | Input / button "Pay all" | | 34,000 | Cash/Bank **money out** |
| Paid From | Dropdown (Accounts) | | Cash | Cash and Bank Book |
| Status | System | Unpaid / Paid | Paid | |

**After Submit (Post Sheet):** total **Earned + Overtime + Bonus** of all rows goes to the Cost Sheet of the month under "Staff salaries"; each payment writes money out of the chosen account; advances are reduced.
**Privacy:** salary sheets are visible only to roles with **View Salaries** (Owner, Accountant by default).

## 5.10 Weaver Wages

**Purpose.** Weavers are usually paid by work done. StockFlow works out pay from Daily Production, so nobody adds up slips.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Wage Sheet No | Auto-no. | | WG-2026-12-A | |
| Period From / To | Date | Pay period (weekly, fortnightly) | 01-12 to 15-12 | |
| Weaver | Linked (Employees: Weaver) | | Akram | |
| Wage Basis, Rate | Linked (Employee) | Per pick per meter, per meter, or daily | Per pick, Rs 0.12 | |
| Shifts Worked | Calc | **count of Production rows** | 12 | |
| Meters Woven | Calc | **Σ Meters** | 360 | |
| Picks for Pay | Calc | **Σ (Meters × PPI of the quality)** = 360 × 68 = 24,480 | |
| Gross Wage | Calc | per pick: **Picks × Rate** = 24,480 × 0.12 = 2,937.60; per meter: **Meters × Rate**; daily: **Shifts × Rate** | Cost Sheet "Weaver wages" |
| B-Grade Deduction | Calc (if enabled) | **B-grade meters × penalty per meter** | 0 | |
| Advance Deduction | Default (5.11) | | 500 | Advance balance −500 |
| Net Wage | Calc | **Gross − Deductions − Advance** = 2,437.60 | Payment |
| Paid From, Paid | Dropdown, Input | | Cash | Cash/Bank money out |

Note: the rate is an example. Set the real rate per weaver. If rates are per pick **per yard**, set that in Settings and picks become **Meters × 1.0936 × PPI**.

## 5.11 Advances (Loans to Workers)

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Advance No | Auto-no. | | ADV-017 | |
| Date | Date | | | |
| Employee | Dropdown (Employees) | | Rafiq | |
| Amount | Input | | 20,000 | Cash/Bank money out |
| Paid From | Dropdown (Accounts) | | Cash | |
| Instalment | Input | Cut per salary or wage sheet | 5,000 | Default deduction in 5.9 / 5.10 |
| Balance | Calc | **Amount − Σ deductions** | 15,000 after first cut | Employee record |

An advance is **not** an expense (the money comes back through deductions), so it does not go to the Cost Sheet.

## 5.12 Monthly Cost Sheet (Cost per Meter)

**Purpose.** Answer the owner's question: "This month we made 3,000 meters. What did each meter cost us?" It is built **automatically** from every other module; the user only picks the month and can add notes.

### Example: December 2026, 3,000 meters of Q-01

| Line | Comes from | How it is worked out | Rs |
| --- | --- | --- | --- |
| **Meters produced** | Daily Production | Σ meters in the month | **3,000 m** |
| Tana yarn used | Production + lot rates | Σ (tana used in lbs × lot rate per lb) = 693.4 lbs × 300 | 208,020 |
| Bana yarn used | Production + lot rates | Σ (bana issued in lbs × lot rate per lb) = 603.2 lbs × 300 | 180,960 |
| Sizing | Sizing Output bills, spread by beam meters used | Σ (tana meters used × sizing cost per beam meter) = 3 beams' worth × 20,000 | 60,000 |
| Weaver wages | 5.10 | Σ gross wages for production in the month = 3,000 × 68 × 0.12 | 24,480 |
| Staff salaries | 5.9 | Σ earned salaries of the month | 90,000 |
| Electricity | 5.8, head Electricity | Σ expenses with For Month = Dec | 120,000 |
| Rent | 5.8 | | 50,000 |
| Other daily expenses | 5.8, all other heads | | 21,000 |
| **Total cost** | | Σ of lines above | **754,460** |
| **Cost per meter** | | **Total cost ÷ Meters produced** = 754,460 ÷ 3,000 | **251.49** |
| Yarn cost per meter | | (208,020 + 180,960) ÷ 3,000 | 129.66 |
| Conversion cost per meter | | (Total − yarn) ÷ meters = 365,480 ÷ 3,000 | 121.83 |

Note the yarn cost per meter (Rs 129.66) is the same as in the single-order example in v1, because the recipe is the same. The other costs are higher here because they include fixed monthly costs (salaries, rent) spread over only 3,000 meters. Making more meters in the same month lowers the cost per meter.

### What the screen shows

```
┌ Monthly Cost Sheet ─ [December 2026 ▼] ────────────────────────────────────┐
│ This month you made 3,000 meters of cloth.                                  │
│ Total cost: Rs 754,460     Cost per meter: Rs 251.49                        │
│ Last month: Rs 238.10 per meter (▲ Rs 13.39)                                │
│                                                                             │
│ Where the money went                Rs        per meter    share            │
│ Yarn (tana + bana)             388,980         129.66       52%             │
│ Electricity                    120,000          40.00       16%             │
│ Staff salaries                  90,000          30.00       12%             │
│ Sizing                          60,000          20.00        8%             │
│ Rent                            50,000          16.67        7%             │
│ Weaver wages                    24,480           8.16        3%             │
│ Other expenses                  21,000           7.00        3%             │
│                                                                             │
│ Sales this month: 600,000 (2,800 m @ avg 214.29)                            │
│ Profit estimate: (214.29 − 251.49) × 2,800 = −104,160  ◄ selling below cost │
└─────────────────────────────────────────────────────────────────────────────┘
```

(The "last month" and sales figures in the picture are illustrative.)

### Fields and formulas

| Field | Type | Formula |
| --- | --- | --- |
| Month | Dropdown | |
| Meters Produced | Calc | Σ Daily Production meters (own production only; job-work meters shown separately) |
| Yarn Cost | Calc | Σ tana used × rate + Σ bana issued × rate |
| Sizing Cost | Calc | Σ over beams used in the month: **tana meters used ÷ Beam Length × beam's sizing charge** |
| Each Expense Head | Calc | Σ Daily Expenses and Purchase Bills with For Month = this month, by head |
| Salaries, Wages | Calc | From posted salary and wage sheets |
| Total Cost | Calc | Σ all lines |
| Cost per Meter | Calc | **Total Cost ÷ Meters Produced** |
| Cost per Meter by Quality | Calc | Yarn and sizing per quality from its own production; other costs shared by meters (or by picks, set in Settings, because a high-pick cloth takes more loom time) |
| Other Income | Calc | Conversion income (job work) + waste sales |
| Sales | Calc | Σ invoice totals − returns |
| Cost of Cloth Sold | Calc | **Meters sold × cost per meter** |
| Profit Estimate | Calc | **Sales − Cost of Cloth Sold + Other Income** |
| Lock Month | Button (Owner) | Freezes the month so later edits need Owner approval; cost per meter is copied to thans made that month |

---

# Part 9. Gate module

```
6. Gate
├── 6.1 Gatepass Inward ..... goods coming in
├── 6.2 Gatepass Outward .... goods going out
└── 6.3 Gatepass Register ... all passes, returnables still out
```

Most gatepasses are created automatically by Operations and Sales. The guard can also make one by hand (a loom part sent for repair, a returned empty beam). A hand-made gatepass is a gate record only; it does not move stock.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Gatepass No | Auto-no. (separate series IN / OUT) | | GP-OUT-201 | Register |
| Date, Time | System (editable date) | | 02-12-2026 10:40 | |
| Direction | Linked or Dropdown (Inward / Outward) | | Outward | |
| Party | Linked or Dropdown (Parties) | | Example Sizing | |
| Linked Entry | Linked | Source entry | SI-012 | Click to open |
| Items | Linked or Input | What is moving | Cotton 30s tana, lot T-031 | |
| Bags / Beams / Thans | Linked or Input | Count | 5 bags | |
| Weight / Meters | Linked or Input | | 500 lbs | |
| Vehicle No | Input | | LES-4521 | |
| Driver Name, Phone | Input | | | |
| Returnable | Default (Yes for Sizing Input and repairs; No for sales) | Are the goods expected back? | Yes | Register "still out" list |
| Return Status | Calc | Pending until the linked return is saved (e.g. Sizing Output) | Pending → Returned | Register |
| Left Gate / Entered | Checkbox + time (Guard) | Guard confirms the vehicle passed | Yes, 10:55 | Dashboard "Pending Exits" |
| Checked By | System (guard user) | | guard1 | Audit Log |

**Register filters:** date, direction, party, returnable still pending, not yet left gate.

---

# Part 10. Masters module

Masters are lists filled once and then picked from dropdowns everywhere. They must be set up before daily work starts.

```
7. Masters
├── 7.1 Parties (with credit limits)
├── 7.2 Quality Master (cloth recipes)
├── 7.3 Looms
├── 7.4 Employees (weavers and staff)
├── 7.5 Expense Heads
└── 7.6 Cash and Bank Accounts
```

## 7.1 Parties

| Field | Type | What it means | Formula / example | Used by |
| --- | --- | --- | --- | --- |
| Party Code | Auto-no. | | P-0012 | Everywhere |
| Party Name | Input | | Example Textiles | |
| Party Type | Dropdown (Company / Person) | | Company | |
| Roles | Multi-select (Supplier, Buyer, Sizing Unit, Job Work Client, Transporter, Waste Buyer, Other) | Decides which dropdowns show this party | Buyer | All party dropdowns |
| Contact Person, Phone, Address, City | Input | | Faisalabad | Printouts |
| NTN / STRN / CNIC | Input | | | Invoices |
| Opening Balance | Input + "They owe us / We owe them" | Amount owed on the day StockFlow starts | 50,000 we owe | Ledger opening entry |
| **Credit Limit (Rs)** | Input | Buyers: most they may owe us. Suppliers: most they let us owe them. 0 = no credit | 300,000 | Sales Invoice check; Purchases warning; Receivables |
| **Credit Days** | Input | Days to pay each bill | 30 | Due Dates |
| **Over-limit Action** | Dropdown (Warn / Block) | What happens when a sale crosses the limit | Block | Sales Invoice |
| **Block if overdue more than (days)** | Input (optional) | Stop sales to buyers with old unpaid invoices | 60 | Sales Invoice |
| Default Rate | Input (optional) | Last agreed rate (sizing per beam, sale per meter, conversion per pick) | 20,000 | Defaults on entry screens |
| Current Balance | Calc | **Σ Debit − Σ Credit** | 80,000 | Shown |
| Available Credit | Calc | **Credit Limit − Current Balance** (buyers) | 220,000 | Shown |
| Active | Checkbox | Inactive parties disappear from dropdowns; never deleted | Yes | |

## 7.2 Quality Master

The cloth recipe, written **tana count × bana count / EPI × PPI / width**, e.g. **30×30 / 76×68 / 63"**.

| Field | Type | What it means | Formula / example |
| --- | --- | --- | --- |
| Quality Code | Auto-no. | | Q-01 |
| Quality Name | Calc (editable) | | 30×30 / 76×68 / 63" |
| Tana Count, Tana Yarn Type | Input, Dropdown | | 30, Cotton |
| Bana Count, Bana Yarn Type | Input, Dropdown | | 30, Cotton |
| EPI | Input | Tana threads per inch | 76 |
| PPI | Input | Bana picks per inch | 68 |
| Width (Pana) | Input | Inches | 63 |
| Weave | Dropdown | Plain, Twill, Satin | Plain |
| Tana Crimp %, Bana Crimp %, Wastage % | Default (Settings: 8, 5, 3) | | 8, 5, 3 |
| Total Ends | Calc | **EPI × Width** | 4,788 |
| Reed Width (in) | Calc | **Width × (1 + Bana Crimp)** | 66.15 |
| Tana lbs per meter | Calc | **Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count)** | 0.2244 |
| Bana lbs per meter | Calc | **PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count)** | 0.1952 |
| Yarn per meter incl. wastage | Calc | **(Tana + Bana lbs per meter) × (1 + Wastage)** | 0.4322 |
| GSM | Calc | **(Tana + Bana lbs per meter) × 453.59 ÷ (Width × 0.0254)** | 119 |
| Standard Sale Rate | Input | Default price per meter | 200 |
| Latest Cost per Meter | Calc (from 5.12) | | 251.49 |
| Active | Checkbox | | Yes |

Formulas follow [My Textile Notes](https://mytextilenotes.blogspot.com/2011/01/how-to-calculate-weight-of-fabric.html) and [Textile School](https://www.textileschool.com/?p=242).

## 7.3 Looms

| Field | Type | What it means | Formula / example |
| --- | --- | --- | --- |
| Loom No | Input | Number painted on the loom | L-07 |
| Loom Type | Dropdown (Normal Power Loom, Automatic Loom, Air Jet) | | Normal Power Loom |
| Loom Width (in) | Input | Widest cloth possible | 72 |
| RPM | Default (by type: 144 / 144–210 / up to 1,000) | Speed | 140 |
| Hall / Shed | Input | | Hall 1 |
| Default Weaver | Dropdown (Employees: Weaver) | | Akram |
| Efficiency Target % | Default (Settings by loom type) | | 80 |
| Max Meters per Hour | Calc (for current quality) | **RPM × 60 ÷ (PPI × 39.37)** | 3.14 |
| Expected Meters per Day | Calc | **Max Meters per Hour × hours per day × Efficiency Target** = 3.14 × 24 × 0.8 | 60.2 |
| Status, Current Beam, Current Quality | Calc (from Beam Loading and Production) | | Running, BM-0101, Q-01 |
| Active | Checkbox | | Yes |

## 7.4 Employees

| Field | Type | What it means | Example |
| --- | --- | --- | --- |
| Employee Code | Auto-no. | | E-007 |
| Name, Father's Name, CNIC, Phone, Address | Input | | Akram |
| Job | Dropdown (Weaver, Fitter, Supervisor, Guard, Store Keeper, Manager, Accountant, Helper, Other) | | Weaver |
| Pay Type | Dropdown (Monthly salary / Per pick / Per meter / Daily) | Decides 5.9 or 5.10 | Per pick |
| Rate or Monthly Salary | Input | | 0.12 per pick |
| Joining Date, Leaving Date | Date | | |
| Advance Balance | Calc (5.11) | | 0 |
| Linked App User | Dropdown (Users) | If this employee also logs in | |
| Active | Checkbox | | Yes |

## 7.5 Expense Heads

Fields: Head Name · Group (Fixed: rent, salaries / Variable: electricity, diesel, repairs) · Include in Cost per Meter (Yes/No) · Active. The list in Part 8, 5.8 is the starting set.

## 7.6 Cash and Bank Accounts

| Field | Type | What it means | Example |
| --- | --- | --- | --- |
| Account Name | Input | | Meezan Bank – Current |
| Type | Dropdown (Cash / Bank / Mobile wallet) | | Bank |
| Bank, Account No, IBAN | Input | | |
| Opening Balance, Opening Date | Input, Date | | 550,000 on 01-12-2026 |
| Current Balance | Calc | **Opening + Σ In − Σ Out** | 350,000 |
| Active | Checkbox | | Yes |

---

# Part 11. Reports module

```
8. Reports
├── 8.1 Production ....... daily production, loom efficiency, weaver performance, stop analysis, beam report
├── 8.2 Stock ............ yarn stock and ageing, beam stock, grey cloth stock and ageing, stock value, movements
├── 8.3 Wastage .......... sizing wastage, bana wastage, job-work yarn reconciliation
├── 8.4 Finance .......... party balances, receivable aging, payable aging, cheques, cash and bank, expenses by head, salaries, wages
└── 8.5 Cost and Profit .. monthly cost sheet, cost per meter by quality, sales by buyer/quality, profit by month
```

| Report | Shows | Key formula |
| --- | --- | --- |
| Daily Production | Meters per loom, shift, weaver; efficiency | **Meters ÷ Max Meters × 100** |
| Loom Efficiency | Average per loom and loom type vs target | **Σ Meters ÷ Σ Max Meters** |
| Weaver Performance | Meters, efficiency, B-grade %, wages | **B-grade % = B meters ÷ doffed meters** |
| Stop Analysis | Minutes stopped by reason, by loom | **Σ Stop Minutes** grouped |
| Beam Report | Per beam: lot, sizing, loom, meters woven, thans, tana used vs expected | **Cloth expected = Beam Length ÷ (1 + crimp)** |
| Yarn Stock and Ageing | Lbs per lot; days since received | **Today − Bora date** |
| Grey Cloth Ageing | Unsold thans by age | **Today − Doff date** |
| Sizing Wastage | Per sizing party: sent, in beams, returned, wastage %, pick-up % | Part 5, 2.3 |
| Bana Wastage | Per loom/quality: issued vs expected | **(Issued − Expected) ÷ Issued × 100** |
| Job Work Reconciliation | Per client order | **Received = In cloth + Returned + Held + Wastage** |
| Receivable Aging | Unpaid invoices by buyer in 0–30, 31–60, 61–90, 90+ days ([AccountingTools](https://www.accountingtools.com/articles/the-accounts-payable-aging-report.html)) | **Days = Today − Invoice Date** (or Due Date) |
| Payable Aging | Unpaid bills by supplier in the same buckets | same |
| Party Balances | They owe us / we owe, with credit limit and % used | **Balance ÷ Credit Limit × 100** |
| Cheque Report | Pending, cleared, bounced by date | |
| Cash and Bank | Daily and monthly in/out per account | |
| Expenses by Head | Month by month | **Σ Amount by Head and For Month** |
| Monthly Cost Sheet | Part 8, 5.12 | **Total Cost ÷ Meters** |
| Sales Report | By buyer, quality, month; average rate | **Σ Amount ÷ Σ Meters** |
| Profit by Month | Sales, cost of cloth sold, other income, profit | **Sales − Meters sold × cost per meter + Other income** |

Every report: date range, filters, totals, export to PDF and Excel, print. Reports containing salaries, costs or profit follow the **View Salaries** and **View Costs and Profit** permissions.

---

# Part 12. Admin module: users, roles, audit log, settings

```
9. Admin
├── 9.1 Users ................ who can log in
├── 9.2 Roles and Permissions  what each role can see and do
├── 9.3 Audit Log ............ who did what, when
└── 9.4 Settings ............. defaults and limits
```

## 9.1 Users

| Field | Type | What it means | Example |
| --- | --- | --- | --- |
| User Name | Input | Login name | manager1 |
| Full Name | Input | | Imran |
| Email / Phone | Input | For password reset | |
| Password | Input (hidden) | Set by Owner; user changes on first login | |
| Role | Dropdown (Owner, Manager, Accountant, Viewer, or a custom role) | | Manager |
| Linked Employee | Dropdown (Employees) | Optional | E-002 |
| Active | Checkbox | Inactive users cannot log in; never deleted, so their history stays | Yes |
| Last Login | System | | 15-12-2026 09:02 |

Only the **Owner** can create users, change roles or reset passwords. There must always be at least one active Owner.

## 9.2 Roles and Permissions

Four built-in roles, matching the client's request (a **Manager who can only add**, and a **read-only user**), plus an Accountant for money work. This follows the same pattern as QuickBooks' admin, standard, limited and reports-only users ([QuickBooks](https://quickbooks.intuit.com/learn-support/en-us/manage-subscription-and-users/learn-about-user-types-and-permissions-in-quickbooks-online/00/262328)).

| Role | In plain words |
| --- | --- |
| **Owner** | Can do everything: add, edit, delete (cancel), approve, see costs, profit and salaries, manage users and settings |
| **Manager** | Can **add** new entries and **view** them. Cannot edit or cancel saved entries (asks the Owner), cannot see salaries, costs or profit, cannot manage users |
| **Accountant** | Can add and edit finance entries (payments, receipts, expenses, salaries, cheques); can view everything else; cannot change stock entries or users |
| **Viewer** | **Read only.** Can open screens and reports allowed to the role. Cannot add, edit or delete anything |

### Permission table

A = Add · V = View · E = Edit · C = Cancel/Delete · — = no access. "Own day" = may edit their own entry only on the same day (setting, off by default).

| Module / sub-menu | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Dashboard: operations cards | V | V | V | V |
| Dashboard: money cards | V | V | V | V (setting) |
| Operations: all sub-menus | A V E C | A V | V | V |
| Inventory: views | V | V | V | V |
| Inventory: Stock Adjustment | A V E C | — | V | — |
| Inventory: Waste Sale | A V E C | A V | A V E | V |
| Sales: Sales Invoice, Return, Job Work Delivery | A V E C | A V | V | V |
| Sales: override credit limit | Yes | No | No | No |
| Finance: Payables, Receivables, Ledger (view) | V | V (setting) | V | V (setting) |
| Finance: Make / Receive Payment | A V E C | A V (setting) | A V E | — |
| Finance: Cheque Register status | A V E | V | A V E | V |
| Finance: Cash and Bank Book | V | — | V | — |
| Finance: Daily Expenses | A V E C | A V | A V E | V |
| Finance: Salaries, Wages, Advances | A V E C | — | A V E | — |
| Finance: Monthly Cost Sheet | V, Lock | — | V | — |
| Finance: Manual ledger entry | A V E C | — | A V | — |
| Gate | A V E C | A V | V | V |
| Masters: Parties, Qualities, Looms | A V E | A V | V | V |
| Masters: Credit limits (edit) | E | — | — | — |
| Masters: Employees | A V E | V (no pay rates) | A V E | — |
| Masters: Expense Heads, Accounts | A V E | — | A V E | — |
| Reports: production, stock, wastage | V | V | V | V |
| Reports: finance | V | — (setting) | V | — (setting) |
| Reports: cost and profit | V | — | V | — |
| Admin: Users, Roles, Settings | A V E | — | — | — |
| Admin: Audit Log | V | — | V | — |

**Custom roles.** The Owner can copy a role and tick or untick each permission (for example, a "Guard" role that can only add gatepasses and mark Left Gate). Permissions are stored per role as: module, sub-menu, can_view, can_add, can_edit, can_cancel, plus special flags: override_credit_limit, view_costs_profit, view_salaries, approve_large_expense, lock_month.

**How it works on screen.** Menus a role cannot view are hidden. Buttons it cannot use (Edit, Cancel, Pay) are not shown. Cost, profit and salary columns are hidden in tables and reports. The check is also enforced in the database (Supabase row-level security), not only on screen, so a hidden button cannot be bypassed.

### Editing and cancelling saved entries

Entries are never deleted. A saved entry can be:
- **Edited** (Owner, or Accountant for finance entries): the software reverses the old stock and ledger effects and writes the new ones; the Audit Log keeps both versions.
- **Cancelled**: all its effects are reversed and it is marked Cancelled with a reason; it stays visible in history.
- **Locked**: entries in a month locked by the Owner (5.12) cannot be edited without the Owner unlocking the month.

## 9.3 Audit Log

| Column | Meaning | Example |
| --- | --- | --- |
| Date and Time | When | 20-12-2026 14:05 |
| User | Who | manager1 |
| Action | Created / Edited / Cancelled / Approved override / Login / Failed login / Permission change | Created |
| Module, Entry | Where | Sales, SA-0033 |
| Old Value → New Value | For edits | Rate 190 → 200 |
| Reason | Required for edits, cancels, overrides, adjustments | |

Read-only for everyone. Cannot be edited or deleted.

## 9.4 Settings

| Setting | Default | Used by |
| --- | --- | --- |
| Factory name, address, NTN, logo | | Printouts |
| Weight per bag | 100 lbs | Bora Entry |
| Tana crimp %, Bana crimp %, Wastage % | 8, 5, 3 | Quality Master |
| Sizing wastage alert | 3% | Sizing Output |
| Bana wastage alert | 5% | Production |
| Shifts and hours | Morning / Night, 12 h each | Production |
| Efficiency target by loom type | Set by Owner | Looms, reports |
| Pick rate unit | Per pick per meter | Wages, conversion |
| Working days per month | 30 | Salaries |
| Overdue block days | 60 | Sales |
| Large expense approval above | Rs 50,000 | Daily Expenses |
| Manager can edit own entries same day | Off | Permissions |
| Overhead sharing for cost by quality | By meters | Cost Sheet |
| Number series prefixes | BE-, SI-, SO-, BL-, PR-, TH-, SA-, SR-, JW-, JD-, PB-, PAY-, RCV-, EX-, SAL-, WG-, ADV-, GP-IN-, GP-OUT- | All modules |

---

# Part 13. How it all connects: one lot from purchase to payment

The same story as v1, now with the Finance and Admin steps. Every record stores the number of the record before it, so the chain can be followed both ways.

```
Example Cotton Mills
 └ GP-IN-101 ─ BE-0045 (manager1) ─ Supplier bill 300,000 (we owe) ─┬ PAY-0090 200,000 bank (Partly Paid, 100,000 left)
     ├ Lot T-031 Tana 500 lbs                                        └ (next payment clears it)
     │   └ SI-012 ─ GP-OUT-201 (returnable)
     │       └ SO-012 ─ GP-IN-102 ─ Sizing bill 40,000 (we owe Example Sizing)
     │           ├ BM-0101 ─ BL-0033 on L-07 ─ PR-2201…PR-2234 (1,000 m, wages to Akram)
     │           │                                └ TH-0501…TH-0510
     │           │                                    └ SA-0033 900 m × 200 = 180,000 ─ GP-OUT-205
     │           │                                         └ Example Textiles owes 180,000 (limit 300,000 OK)
     │           │                                              └ RCV-0051 cheque 004512 100,000 (Pending → Cleared)
     │           │                                                   balance 80,000, invoice Partly Paid
     │           └ BM-0102 ready
     └ Lot B-032 Bana 500 lbs ─ issued 205 lbs in PR-2201…PR-2234
Month end: EX-… expenses, SAL-2026-12, WG-… → Monthly Cost Sheet → cost per meter → than cost → profit on SA-0033
```

| Step | Entry | Stock effect | Money effect | Dashboard |
| --- | --- | --- | --- | --- |
| 1 | BE-0045 | Tana +500 (T-031), Bana +500 (B-032) | Bill 300,000; supplier Credit | We Owe +300,000 |
| 2 | SI-012 | Tana −500, At sizing +500 | — | Pending Sizings +1 |
| 3 | SO-012 | At sizing −500; Beams +2; Tana +38; Waste +13.2 | Sizing bill 40,000; Credit | We Owe +40,000 |
| 4 | BL-0033 | Beams ready −1; On loom +1,080 m | — | Looms Running +1 |
| 5 | PR-2201…2234 | Bana −205; beam −1,080 m; Waste +9.8 | Wages accrue to Akram | Meters This Month +1,000 |
| 6 | TH-0501…0510 | Grey cloth +1,000 m | — | |
| 7 | SA-0033 | Grey cloth −900 m | Buyer Debit 180,000 | They Owe Us +180,000; Sales This Month +180,000 |
| 8 | RCV-0051 (cheque) | — | Buyer Credit 100,000; cheque Pending | They Owe Us −100,000; Pending Cheques +100,000 |
| 9 | Cheque cleared | — | Bank +100,000 | Pending Cheques −100,000; Bank +100,000 |
| 10 | PAY-0090 | — | Supplier Debit 200,000; Bank −200,000 | We Owe −200,000 |

**Balances check:** lot T-031: 500 = 448.8 in beams + 38 returned + 13.2 wasted. Lot B-032: 500 = 195.2 in cloth + 9.8 wasted + 295 in store. Example Cotton Mills: −300,000 + 200,000 = −100,000 (we owe 100,000). Example Textiles: 180,000 − 100,000 = 80,000 (they owe us).

**Backward trace from one roll (TH-0505):** loom L-07, weaver Akram → beam BM-0101 → SO-012 (pick-up 6.1%, wastage 2.6%) → SI-012 → lot T-031 → BE-0045, invoice INV-7781 → Example Cotton Mills; sold on SA-0033 to Example Textiles, gatepass GP-OUT-205; payment RCV-0051; every step shows which user saved it.

---

# Part 14. Formula reference

Constants: 840 yards per hank · 1.0936 yards per meter · 39.37 inches per meter · 36 inches per yard · 453.59 g per lb · 0.0254 m per inch.

| No. | Formula | Example |
| --- | --- | --- |
| F-01 | Total Ends = EPI × Width | 76 × 63 = 4,788 |
| F-02 | Reed Width = Width × (1 + Bana Crimp) | 66.15 in |
| F-03 | Tana lbs/m = Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Count) | 0.2244 |
| F-04 | Bana lbs/m = PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Count) | 0.1952 |
| F-05 | Yarn for an order = (F-03 + F-04) × meters × (1 + Wastage) | 432.2 lbs per 1,000 m |
| F-06 | GSM = (F-03 + F-04) × 453.59 ÷ (Width × 0.0254) | 119 |
| F-07 | Yarn in beam = Ends × Beam Length × 1.0936 ÷ (840 × Count) | 224.4 lbs |
| F-08 | Sizing wastage = Sent − In beams − Returned | 13.2 lbs (2.6%) |
| F-09 | Size pick-up % = (Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100 | 6.1% |
| F-10 | Cloth from beam = Beam Length ÷ (1 + Tana Crimp) | 1,000 m |
| F-11 | Bora Total lbs = Bags × lbs per Bag | 500 |
| F-12 | Bora Amount = Total lbs ÷ 10 × Rate per 10 lbs | 150,000 |
| F-13 | Meters from picks = Picks ÷ (PPI × 39.37) | 30.0 |
| F-14 | Max meters per hour = RPM × 60 ÷ (PPI × 39.37) | 3.14 |
| F-15 | Efficiency % = Meters ÷ (F-14 × Shift Hours) × 100 | 79.7% |
| F-16 | Running efficiency % = Meters ÷ (RPM × (Shift min − Stop min) ÷ (PPI × 39.37)) × 100 | 86.9% |
| F-17 | Beam meters left = Beam Length − Σ Meters × (1 + Tana Crimp) | 756 after 300 m |
| F-18 | Bana wastage % = (Issued − Meters × F-04) ÷ Issued × 100 | 4.8% |
| F-19 | Picks for pay = Meters × PPI | 2,040 per 30 m |
| F-20 | Weaver wage = Picks for pay × Rate | 24,480 × 0.12 = 2,937.60 |
| F-21 | Conversion bill = Meters × PPI × Conversion Rate | 20,400 |
| F-22 | Sale Amount = Meters × Rate; Invoice Total = Amount − Discount + Freight | 180,000 |
| F-23 | Due Date = Bill Date + Credit Days | 31-12-2026 |
| F-24 | Bill Balance = Total − Σ allocated payments | 300,000 − 200,000 = 100,000 |
| F-25 | Party Balance = Σ Debit − Σ Credit (positive = they owe us) | 80,000 |
| F-26 | Available Credit = Credit Limit − Party Balance | 220,000 |
| F-27 | Credit check: Party Balance + Invoice Total − Received Now ≤ Credit Limit | 180,000 + 150,000 = 330,000 > 300,000 → warn/block |
| F-28 | Advance = Payment − Σ allocated | 0 |
| F-29 | Account Balance = Opening + Σ In − Σ Out | 350,000 |
| F-30 | Earned Salary = Monthly Salary × Days Present ÷ Working Days | 37,333 |
| F-31 | Net Salary = Earned + Overtime + Bonus − Advance − Other | 34,000 |
| F-32 | Cost per Meter (month) = Total monthly cost ÷ Meters produced | 754,460 ÷ 3,000 = 251.49 |
| F-33 | Profit estimate = Sales − Meters sold × Cost per meter + Other income | |
| F-34 | Aging bucket = Today − Invoice (or Due) Date → 0–30 / 31–60 / 61–90 / 90+ | |
| F-35 | Job-work yarn: Received = In cloth + Returned + Held + Wastage | 660 = 419.6 + 0 + 220 + 20.4 |

---

# Part 15. Glossary

| Word | Meaning |
| --- | --- |
| Tana (warp) | Threads along the cloth; must be sized and put on a beam |
| Bana (weft) | Threads across the cloth; goes straight to the loom |
| Bora / bori | Yarn bag, usually 100 lbs ([ICAP](https://www.icap.org.pk/paib/pdf/guidelines/textileindustry.pdf)) |
| Count (20s, 30s) | Yarn thickness; higher = finer |
| Lot | One batch of yarn from one bill |
| Sizing | Starch coating of tana at a sizing unit |
| Beam | Roller holding sized tana |
| Ends, EPI | Tana threads; tana threads per inch |
| Pick, PPI | One line of bana; picks per inch |
| Pana | Cloth width |
| Than | Roll of grey cloth |
| Doffing | Cutting a roll off the loom |
| GSM | Grams per square meter |
| RPM | Loom speed |
| Efficiency | Real meters ÷ possible meters |
| Conversion / job work | Weaving someone else's yarn for a fee per pick |
| Bill | A record that we owe a party money |
| Invoice | A record that a party owes us money |
| Payment / Receipt | Money going out / coming in |
| Partial payment | Paying part of a bill; the rest stays as balance |
| Allocation | Deciding which bills a payment pays |
| Advance | Money paid or received before a bill exists |
| Credit limit | Most a party may owe at one time |
| Credit days | Days allowed to pay a bill |
| Due date | Bill date + credit days |
| Overdue | Unpaid after the due date |
| Aging | Unpaid bills grouped by how old they are |
| Ledger / khata | Running statement of one party |
| Debit / Credit | In StockFlow: debit = they owe us more or we paid them; credit = we owe them more or they paid us |
| Post-dated cheque | Cheque with a future date; tracked in the Cheque Register |
| Cost per meter | Total monthly cost ÷ meters made |
| Role / permission | What a user is allowed to see and do |
| Audit log | Permanent record of who did what |

---

# Part 16. Open questions for the client

1. Is sizing charged **per beam** or **per lb**?
2. Are per-pick rates (wages and conversion) quoted **per meter** or **per yard**?
3. How many shifts, and how many hours each?
4. Should a **Manager** be able to record payments and receipts, or only the Owner and Accountant?
5. Should the Viewer see money cards and finance reports?
6. Over-limit buyers: **warn** or **block** by default?
7. Should overheads be shared across qualities **by meters** or **by picks**?
8. Is sales tax (GST) charged on invoices? If yes, tax fields and a tax report are needed.
9. Will the factory need more than one company or location in the same software?

---

# Sources

Weaving and textile:
- [ICAP: Textile industry guidelines](https://www.icap.org.pk/paib/pdf/guidelines/textileindustry.pdf)
- [Dawn: Faisalabad yarn market (prices per 10 lbs, conversion per pick)](https://www.dawn.com/news/120228/faisalabad-yarn-market-in-grip-of-speculation)
- [Fibre2Fashion: Loom speeds by type](https://static.fibre2fashion.com/articleresources/PdfFiles/70/6916.pdf)
- [Fibre2Fashion: Size pick-up](https://static.fibre2fashion.com/articleresources/PdfFiles/72/7114.pdf)
- [My Textile Notes: Warp and weft calculation](https://mytextilenotes.blogspot.com/2011/01/how-to-calculate-weight-of-fabric.html)
- [Textile School: Weaving calculations](https://www.textileschool.com/?p=242)

Weaving software:
- [Chandni Soft](https://chandnisoft.com/weaving-software.html) · [Weaving ERP](https://weavingerp.com/) · [NexaEx](https://nexaex.in/blog/job-work-tracking-software-erode-powerloom) · [HysabOne](https://blog.hysabone.com/?p=69)

Accounting, payments, credit and roles:
- [ERPNext: Credit limit](https://docs.frappe.io/erpnext/credit-limit)
- [Odoo app: Customer credit limit with due amount warning](https://www.odoo.com/apps/modules/15.0/sales_credit_limit)
- [Zoho: Payments received (split and partial payments, excess payments)](https://www.zoho.com/en-in/erp/help/sales/payments-received/understanding-payments-received.html)
- [QuickBooks: User types and permissions](https://quickbooks.intuit.com/learn-support/en-us/manage-subscription-and-users/learn-about-user-types-and-permissions-in-quickbooks-online/00/262328)
- [AccountingTools: Aging report buckets](https://www.accountingtools.com/articles/the-accounts-payable-aging-report.html)

Earlier documents: [StockFlow-PRD.md (v1)](StockFlow-PRD.md) · [StockFlow loom guide](https://claude.ai/artifact/4e5AuuhgFe1hYSdRvaAVzj)
