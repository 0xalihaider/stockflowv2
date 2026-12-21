# StockFlow PRD v3: Payroll, Printing and Packing, Admin Control

**Weaving (power loom) factory management software**
Version 3.0 · 21 December 2026 · Owner: Muhammad Saadullah
Replaces PRD v2 (15 December 2026) and goes with the StockFlow High-Level Field Guide v2.0 ([StockFlow-FieldGuide-v2.md](StockFlow-FieldGuide-v2.md)). Everything in v2 that is not changed here still applies, and is repeated in this document so that v3 can be read on its own.

> **About this Markdown copy.** Made on 21 December 2026 from `StockFlow-PRD-v3.pdf` (67 pages), which stays the client-facing version; if the two ever differ, the PDF wins. The text was taken with `pdftotext -layout` and checked against page images where a table's layout was unclear. Nothing was summarised or dropped. Page footers are left out. Links are the PDF's own hyperlinks. A few `###` sub-headings ("Screen layout", "What the screen shows", "Fields and formulas") were added for navigation only; the screen sketches in the PDF are copied as code blocks, and the ⓘ pop-up picture in 4.4 is copied as a small table.
> - **Urdu text** could not be extracted cleanly from the PDF (the Nastaliq glyphs come out split and out of order), so every Urdu string in Parts 4.4, 12 (8.2) and 19 was typed in from the page images.
> - **Lines clipped in the PDF.** Some wide diagram and code-block lines are cut off at the right edge in the PDF itself (the text is missing in the PDF, not only in extraction). They are copied as they appear, ending in `…`, and the missing ending is **not** filled in. They are: the Part 1 flow diagram ("Contract worker earns (meters × rate…"), the 3.3 code-folder comments (`posting eng…`, `beam_loading, …`, `open…`, `jobwork_deliv…`, `expen…`, `contra…`), the 4.1 Detail View sketch (`[Can…`, `Due Date 31…`), the 7.0 stage diagram ("(packed lots, piec…", "in-house (3.…"), the Part 9 sub-menu tree ("Sold, awaiting disp…") and the Part 15 month-end line ("→ packe…").

---

## What changed from v2

| # | Client request | What v3 does | Where |
| --- | --- | --- | --- |
| 1 | Gatepass only for sales | Gatepass removed from Bora Entry and from every non-sales screen. A gatepass is made only when a vehicle is loaded with goods we have sold and is ready to leave for the client. The Gate module is folded into Sales as **Dispatch Gatepass** and **Gatepass Register**. Non-sales screens keep Vehicle No and Driver as plain fields, so no transport record is lost | Part 9 (Sales), 5.1 |
| 2 | Salary-based and contract-based (theke pe kaam) workers, advances, net pay | New module **Workers and Payroll**. Two pay types: **Salary** (fixed monthly, not linked to loom output) and **Contract** (earned per meter of cloth, by quality and grade, at the moment the cloth is taken off the loom and measured). Every advance, earning, deduction and payment goes into a **Worker Ledger** (khata), so "earned 10,000, advance 2,000, pay 8,000" is shown automatically | Part 11 |
| 3 | Open any entry to see all its fields | Every list in the software opens a **Detail View** of the entry: all fields, lines, attachments, linked entries, stock and money effects, and full edit history | Part 4.1 |
| 4 | Admin controls every feature and field; help icon on every field in Urdu and English | **Feature Control** (switch modules and features on or off), **Field Visibility** (hide or lock any field for a role or a single user) and an **ⓘ help icon** on every field that opens an English and Urdu explanation, editable by the Owner | Part 4.2 to 4.4, Part 14 |
| 4b | Qualities with their related fields explained | Quality Master rebuilt with every technical field explained in plain English and Urdu (what a pick, EPI, reed, crimp, GSM is), and the related fields shown automatically wherever a quality is chosen | Part 12, 8.2 |
| 5 | Flexible architecture: a feature not used must not break the software | Every optional feature has a defined **"off" behaviour**, so turning it off never loses a quantity or breaks a balance. Waste can be sold, reused, given away, written off or returned, or handled automatically when the waste feature is off | Part 4.3, Part 8.5 |
| 6 | Printed and packed cloth, three types of sales | New module **Processing** (printing, packing, and any future process such as dyeing). Grey cloth is sent to a printer, received back as printed cloth, optionally sent to packing, received back as packed pieces. Inventory shows each stage separately, including cloth sitting at a printer or packer. Sales can sell grey, printed and packed cloth | Part 7, Part 9 |
| — | Corner cases ("we must not lose anything") | A catalogue of **74 corner cases** with the rule for each, a **Cloth Balance** and **Yarn Balance** that must always add up, and an **Integrity Check** screen that flags anything that does not | Part 17, 18 |
| — | Fixes from the v2 review | Resolves the v2 gaps found while building the skills pack: bana waste timing, partial sizing receipts, client beams with no sizing order, purchase returns, opening stock, than split and regrade, sales return on paid invoices, purchase bill month, wage month split | Part 17 |

## How to read the field tables

Every sub-menu has the same layout:

1. **Purpose**: what the screen is for.
2. **Who uses it**: which role normally fills it.
3. **Field table**:

| Column | Meaning |
| --- | --- |
| Field | Name shown on screen. Every field also has an ⓘ help icon (Part 4.4) |
| Type | How the value gets there (list below) |
| What it means | Plain-language explanation |
| Formula / example | For calculated fields: the formula and a small worked example. For input fields: a sample value |
| After Submit, goes to | Which table, stock, ledger, report or card this value feeds |

**Types of field**

| Type | Meaning | Can the user change it? |
| --- | --- | --- |
| **Input** | Typed by the user | Yes |
| **Date** | Date picker, defaults to today | Yes |
| **Dropdown** | Picked from a list kept in a master (named in brackets) | Yes, only from the list |
| **Multi-select** | Several records picked at once (e.g. thans) | Yes |
| **Auto-no.** | Next number in a series, e.g. BE-0046 | No |
| **Linked** | Copied from a record picked earlier (e.g. Count comes from the chosen Lot) | No |
| **Default** | Pre-filled from Settings or a master, but editable | Yes |
| **Calc** | Calculated by a formula | No |
| **Photo** | Image or PDF attachment | Yes |
| **System** | Filled by the software: user, time, status | No |

4. **After Submit**: everything the software does when Save is pressed.
5. **Checks**: what blocks the save and what only warns.
6. **Feature switch**: if the screen or field belongs to an optional feature, the switch name and what happens when it is off (Part 4.3).

**About the numbers.** Examples use the same sample cloth as v1 and v2: **Q-01 = 30×30 / 76×68 / 63"** (30s tana and bana, 76 ends per inch, 68 picks per inch, 63 inches wide). Prices and rates are made-up round numbers, not market rates. Yarn is in **lbs**, cloth in **meters**, packed goods in **pieces**, money in **Rs**.

## Contents

- Part 1. The business in one page
- Part 2. What similar software does (research)
- Part 3. Module and sub-menu structure
- Part 4. Platform rules: Detail View, Admin control, feature switches, field help
- Part 5. Dashboard
- Part 6. Operations module
- Part 7. Processing module (printing and packing)
- Part 8. Inventory module
- Part 9. Sales module (with Dispatch Gatepass)
- Part 10. Finance module
- Part 11. Workers and Payroll module
- Part 12. Masters module
- Part 13. Reports module
- Part 14. Admin module
- Part 15. How it all connects: one lot from purchase to payment
- Part 16. Formula reference
- Part 17. Corner cases and the rule for each
- Part 18. Balances that must always add up (Integrity Check)
- Part 19. Glossary (English and Urdu)
- Part 20. Open questions for the client
- Sources

---

# Part 1. The business in one page

A weaving factory buys **yarn** (dhaga) and turns it into **grey cloth** (kora kapra). It sells the cloth as it is, or first sends it out to be **printed** and/or **packed**, and sells it in that form.

Yarn is used in two ways:

- **Tana (warp)**: the long threads along the cloth. Tana goes to a **sizing** unit, where it is coated with starch and wound onto a **beam**. The beam is fitted on a loom.
- **Bana (weft)**: the threads that go across. Bana needs no sizing; it is issued from the store to the loom.

The loom weaves tana and bana into cloth. The cloth is cut off in rolls called **thans** (doffing), measured, graded and stored as **grey cloth**.

```
Supplier ─► Bora Entry ─┬─ Tana ─► Sizing Input ─► Sizing Output (beam) ─► Beam Loading ─┐
                        └─ Bana ─► Bana Store ──────────────────────────────────────────┤
                                                                                         ▼
                              Daily Production ─► Doffing (than, meters, quality, grade)
                                                        │          └─► Contract worker earns (meters × rate…
                                                        ▼
                                               GREY CLOTH STOCK ──────────────────────────► Grey Sale
                                                        │
                                       Send to Printing ▼ (at printer)
                                               PRINTED STOCK ─────────────────────────────► Printed Sale
                                                        │
                                        Send to Packing ▼ (at packer, or in-house)
                                               PACKED STOCK ──────────────────────────────► Packed Sale
                                                                                              │
                                                     vehicle loaded and ready ─► Dispatch Gatepass

Money:   Bora Entry, Sizing Output, Process Receipt ─► Bills (we owe) ─► Make Payment (full or part)
         Sales Invoice ─► Buyer owes us ─► Receive Payment (full or part)
Workers: Salary workers ─► monthly Salary Sheet
         Contract workers ─► earnings from Doffing ─► Worker Ledger ─ advances ─► Pay Worker (net)
Month:   yarn + sizing + wages + salaries + expenses + processing ─► Monthly Cost Sheet ─► cost per meter
```

The factory can work in two ways, and StockFlow supports both:

- **Own production**: the factory buys its own yarn and sells the cloth.
- **Job work (conversion)**: a client owns the yarn; the factory weaves it and charges a fee per pick. Every stock record has an **Owner** field (Own or the client) so the same screens serve both.

Loom types supported: **Normal Power Loom** (shuttle, about 144 RPM), **Automatic Loom** (about 144 to 210 RPM) and **Air Jet** (up to about 1,000 RPM) ([Fibre2Fashion](https://static.fibre2fashion.com/articleresources/PdfFiles/70/6916.pdf)).

**The promise of the software.** Every pound of yarn, every meter of cloth, every piece, every rupee and every worker's balance can be traced from where it came from to where it went. If any quantity cannot be explained, the Integrity Check (Part 18) shows it in red.

---

# Part 2. What similar software does (research)

## 2.1 Weaving software

| Product | Features relevant to StockFlow |
| --- | --- |
| [Chandni Soft](https://chandnisoft.com/weaving-software.html) | Yarn purchase by count and lot; warp beam register; daily meters per loom with downtime and efficiency; job-work challans; grey fabric stock; weaver wages; production costing; outstanding management |
| [Weaving ERP](https://weavingerp.com/) | Own and customer yarn kept apart; bana auto-deducted; beam planning; mobile doffing entry; barcode on each roll; wastage flags; loom-wise profitability |
| [NexaEx](https://nexaex.in/blog/job-work-tracking-software-erode-powerloom) | Yarn and beam inward per party; meters per loom per shift; input weight vs output meters with wastage tolerance; per-quality rates per party |
| [HysabOne](https://blog.hysabone.com/?p=69) (Pakistan) | Cost per meter; shift efficiency; inventory in weight, length and pieces; offline options |

## 2.2 Processing (printing, dyeing) in textile ERPs

| Idea | How others do it | What StockFlow will do |
| --- | --- | --- |
| Cloth at a processor | [LogicERP](https://kb.logicerp.com/logic-erp-in-action-a-feature-overview/manufacturing/mill-process-flows) sets up each processing mill as a separate stock location ("godown"): sending grey fabric is a stock transfer to the mill, so it leaves the factory store but stays in the company's stock | Each printer and packer is a stock place. Sending cloth moves it from Grey Stock to **At Processor (party)**; it is still ours and still counted |
| Issue vs receipt | LogicERP receives finished fabric against the original issue and calculates waste as the difference; reports show fabric sent, received and still pending, by lot and by mill | Every Process Receipt is made against a Process Issue. The issue stays open until every meter is accounted for: received good, received rejected, returned unprocessed, or length loss |
| Length loss | Cotton fabric shrinks in wet processing; the amount depends on construction and finishing ([Cotton Incorporated](https://www.cottoninc.com/wp-content/uploads/2017/12/ISP-1009-Guide-to-Improved-Shrinkage-Performance-of-Cotton-Fabrics.pdf)) | Each process type has an **allowed loss %** (set by the Owner). Loss inside the allowance is normal; loss above it is flagged and can be claimed from the processor |

## 2.3 Worker pay in power looms

| Idea | Source | What StockFlow will do |
| --- | --- | --- |
| Piece-rate pay | Faisalabad power loom owners largely pay piece rate on production rather than fixed wages ([Express Tribune](https://tribune.com.pk/story/2577642/powerloom-wage-standoff-hits-200000-workers), 2026) | Contract pay type: earnings per meter of cloth, by quality and grade, from a Rate Card with effective dates |
| Minimum wage | Punjab's minimum wage for unskilled workers was raised to Rs 40,000 per month from 1 July 2025 (same source) | Optional minimum wage check: warns when a contract worker's month earnings fall below the minimum set in Settings. It does not change pay by itself |
| Fixed staff | Supervisors, guards, store keepers, fitters are usually on a monthly salary | Salary pay type: monthly salary, attendance, overtime, deductions; not linked to loom output |

## 2.4 Accounting software: payments, credit and roles

| Idea | How others do it | What StockFlow will do |
| --- | --- | --- |
| Partial payments | One payment split across invoices; several payments settle one invoice; extra money kept for later ([Zoho](https://www.zoho.com/en-in/erp/help/sales/payments-received/understanding-payments-received.html)) | Every bill has Paid and Balance; allocation oldest first; extra money kept as an advance |
| Credit limit | New invoices stopped when a customer crosses the limit unless an authorised role approves ([ERPNext](https://docs.frappe.io/erpnext/credit-limit)) | Per-buyer credit limit and credit days; warn or block; Owner override is logged |
| Aging | Unpaid bills in 0–30, 31–60, 61–90, 90+ day buckets ([AccountingTools](https://www.accountingtools.com/articles/the-accounts-payable-aging-report.html)) | Receivable and payable aging reports |
| User roles | Admin, standard, limited and reports-only users ([QuickBooks](https://quickbooks.intuit.com/learn-support/en-us/manage-subscription-and-users/learn-about-user-types-and-permissions-in-quickbooks-online/00/262328)) | Owner, Manager, Accountant, Viewer, plus custom roles |

## 2.5 Switching features and fields on and off

| Idea | How others do it | What StockFlow will do |
| --- | --- | --- |
| Turn modules on or off | Zoho ERP lets the admin enable only the modules the business uses; the rest are hidden from the menu ([Zoho: Enable modules](https://www.zoho.com/en-in/erp/help/set-up-erp/enable-modules.html)) | **Feature Control** screen (Admin): every module and optional feature has a switch |
| Field-level permissions | Zoho lets the admin set each field to hidden, read-only or editable per profile ([Zoho: Field level permissions](https://help.zoho.com/portal/en/kb/fsm/customize-field-services/articles/field-level-permissions)) | **Field Visibility** screen: each field can be Hidden, View only or Editable per role, with per-user exceptions |
| Right-to-left languages | Qt mirrors layouts for right-to-left languages when the layout direction is set ([Qt docs](https://doc.qt.io/qt-6/qtquick-positioning-righttoleft.html)) | Urdu help text is shown right-to-left in a Nastaliq font inside the help pop-up |

---

# Part 3. Module and sub-menu structure

## 3.1 The menu tree

Items marked **(switch)** belong to an optional feature that the Owner can turn off in Admin → Feature Control (Part 4.3). Items marked **NEW** are new in v3.

```
StockFlow
│
├── 1. Dashboard
│
├── 2. Operations
│   ├── 2.1 Bora Entry (Yarn Receipt) ............ no gatepass any more
│   ├── 2.2 Yarn Purchase Return ................. NEW
│   ├── 2.3 Sizing Input (Tana to Sizing)
│   ├── 2.4 Sizing Output (Beams Received)
│   ├── 2.5 Direct Beam Receipt .................. NEW (client or bought beams, no sizing order)     (switch)
│   ├── 2.6 Beam Loading, Transfer and Finish
│   ├── 2.7 Daily Production
│   ├── 2.8 Doffing (Than Entry) ................. now also creates contract earnings
│   ├── 2.9 Loom Status Board (read only)
│   └── 2.10 Job Work Orders ...................... (switch)
│
├── 3. Processing (Printing and Packing) .......... NEW module (switch)
│   ├── 3.1 Send for Processing (Process Issue)
│   ├── 3.2 Receive from Processing (Process Receipt)
│   ├── 3.3 In-house Packing ..................... (switch)
│   ├── 3.4 Unpack / Re-process
│   └── 3.5 Stock at Processors and Reconciliation
│
├── 4. Inventory
│   ├── 4.1 Stock Summary
│   ├── 4.2 Yarn Stock (Tana / Bana)
│   ├── 4.3 Beam Stock
│   ├── 4.4 Cloth Stock (Grey / Printed / Packed tabs)
│   ├── 4.5 Waste Stock and Waste Disposal ....... (switch)
│   ├── 4.6 Than Tools: Regrade, Split, Fent ..... NEW
│   ├── 4.7 Yarn Use Change (Tana ↔ Bana) ........ NEW
│   ├── 4.8 Stock Adjustment
│   ├── 4.9 Opening Stock (go-live) .............. NEW
│   └── 4.10 Stock Movement History
│
├── 5. Sales
│   ├── 5.1 Sales Invoice (Grey / Printed / Packed)
│   ├── 5.2 Dispatch Gatepass .................... the only gatepass in StockFlow (switch)
│   ├── 5.3 Gatepass Register
│   ├── 5.4 Sales Return
│   ├── 5.5 Job Work Delivery and Conversion Bill (switch, with Job Work)
│   └── 5.6 Other Sales (waste, surplus yarn)
│
├── 6. Finance
│   ├── 6.1 Payables (What We Owe)
│   ├── 6.2 Make Payment
│   ├── 6.3 Receivables (What They Owe Us)
│   ├── 6.4 Receive Payment
│   ├── 6.5 Party Ledger
│   ├── 6.6 Cheque Register ...................... (switch)
│   ├── 6.7 Cash and Bank Book
│   ├── 6.8 Daily Expenses
│   └── 6.9 Monthly Cost Sheet (Cost per Meter)
│
├── 7. Workers and Payroll ........................ NEW module
│   ├── 7.1 Employees (Salary and Contract)
│   ├── 7.2 Contract Rate Card ................... (switch, with Contract pay)
│   ├── 7.3 Attendance ........................... (switch)
│   ├── 7.4 Contract Earnings (from Doffing)
│   ├── 7.5 Advances and Loans
│   ├── 7.6 Salary Sheet (monthly)
│   ├── 7.7 Contract Pay Sheet (weekly / any period)
│   ├── 7.8 Pay Worker (settle balance)
│   └── 7.9 Worker Ledger (khata)
│
├── 8. Masters
│   ├── 8.1 Parties (with credit limits)
│   ├── 8.2 Quality Master (with field explanations)
│   ├── 8.3 Looms
│   ├── 8.4 Process Types and Designs ............ NEW
│   ├── 8.5 Expense Heads
│   ├── 8.6 Cash and Bank Accounts
│   └── 8.7 Lists: Shifts, Stop Reasons, Grades, Yarn Types, Units, Waste Types
│
├── 9. Reports
│   ├── 9.1 Production    ├── 9.2 Stock   ├── 9.3 Wastage   ├── 9.4 Processing (NEW)
│   ├── 9.5 Finance       ├── 9.6 Payroll (NEW)   └── 9.7 Cost and Profit
│
└── 10. Admin
    ├── 10.1 Users
    ├── 10.2 Roles and Permissions
    ├── 10.3 Field Visibility ..................... NEW
    ├── 10.4 Feature Control ...................... NEW
    ├── 10.5 Field Help (English / Urdu) .......... NEW
    ├── 10.6 Audit Log
    ├── 10.7 Integrity Check ...................... NEW
    └── 10.8 Settings
```

## 3.2 Mapping from v2

| v2 | v3 |
| --- | --- |
| 2.1 Bora Entry with inward gatepass | 2.1 Bora Entry, no gatepass |
| 3.4 Grey Cloth Stock | 4.4 Cloth Stock with Grey, Printed and Packed tabs |
| 3.5 Waste Stock and Waste Sale | 4.5 Waste Stock and Waste Disposal (sell, reuse, give, write off, return); the sale itself moved to 5.6 Other Sales |
| 4.1 Sales Invoice (grey only) | 5.1 Sales Invoice with Grey, Printed and Packed lines |
| 5.9 Staff Salaries, 5.10 Weaver Wages, 5.11 Advances | Module 7 Workers and Payroll |
| 6. Gate module (inward, outward, register) | 5.2 Dispatch Gatepass and 5.3 Gatepass Register inside Sales; inward and non-sales outward gatepasses removed |
| 7.4 Employees (in Masters) | 7.1 Employees (in Workers and Payroll) |
| — | New: Processing module, Purchase Return, Direct Beam Receipt, Than Tools, Yarn Use Change, Opening Stock, Field Visibility, Feature Control, Field Help, Integrity Check |

## 3.3 Suggested code folders

```
stockflow/
├── app/                              # window, sidebar, login, detail_view, help_popup
├── core/                             # db, auth, permissions, features, field_help, audit, numbering, posting eng…
├── dashboard/
├── operations/                       # bora, purchase_return, sizing_in, sizing_out, beam_receipt, beam_loading, …
├── processing/                       # process_issue, process_receipt, inhouse_packing, unpack, processor_stock
├── inventory/                        # summary, yarn, beams, cloth, waste, than_tools, yarn_use, adjustment, open…
├── sales/                            # invoice, dispatch_gatepass, gatepass_register, sales_return, jobwork_deliv…
├── finance/                          # payables, payment, receivables, receipt, ledger, cheques, cash_bank, expen…
├── payroll/                          # employees, rate_card, attendance, earnings, advances, salary_sheet, contra…
├── masters/                          # parties, qualities, looms, process_types, expense_heads, accounts, lists
├── reports/
├── admin/                            # users, roles, field_visibility, features, field_help, audit_log, integrity
└── sql/
```

## 3.4 Four books behind every screen

v2 had three books. v3 adds the **Worker Ledger**.

| Book | What it records | Rule |
| --- | --- | --- |
| **Stock movements** | Every change in stock: + or −, at a place (tana store, at sizing, bana store, beams ready, on loom, grey cloth, at processor, printed, packed, sold awaiting dispatch, waste), with lot / beam / than / processed lot, quality, owner, unit and source entry | Stock is never typed. It is always the sum of movements |
| **Party ledger** | Every amount owed between the factory and a party (supplier, sizing unit, printer, packer, buyer, client) | Balance = Σ Debit − Σ Credit. Positive = they owe us. Negative = we owe them |
| **Cash and bank book** | Every rupee in or out of cash or a bank account | Balance = opening + Σ in − Σ out |
| **Worker ledger (khata)** | Every rupee earned by, advanced to, deducted from or paid to a worker | Balance = Σ earned − Σ advances − Σ paid − Σ deductions. Positive = we owe the worker. Negative = the worker owes us (advance not yet recovered) |

One Save can touch all four. Example: paying a contract weaver Rs 8,000 cash writes a Worker Ledger "paid" line and a cash book "money out" line.

---

# Part 4. Platform rules (apply to every screen)

## 4.1 Detail View: click any entry to see everything

**Problem.** Once an entry is saved, it appears as one line in a list. A Bora Entry with 6 yarn lines, a payment and a photo cannot fit in one line, so details are hidden.

**Rule.** Every row in every list (entries, stock lists, ledgers, reports, dashboard lists) can be opened. Clicking a row, or pressing Enter on it, opens the **Detail View** of that record.

```
┌ BE-0045 · Bora Entry · Posted ─────────────────────────────── [◄ Prev] [Next ►] [Print] [PDF] [Edit] [Can…
│ Summary │ Lines (2) │ Effects │ Linked entries │ Attachments (1) │ History (3)
├──────────────────────────────────────────────────────────────────────────────────────────────────────────
│ Entry No BE-0045 ⓘ          Date 01-12-2026 ⓘ         Supplier Example Cotton Mills ⓘ       Owner Own ⓘ
│ Invoice No INV-7781 ⓘ       Vehicle No LES-4521 ⓘ    Driver Aslam ⓘ      Credit Days 30 ⓘ     Due Date 31…
│ Bill Amount 300,000 ⓘ       Paid Now 0 ⓘ              Balance 300,000 ⓘ     Bill Status Unpaid ⓘ
│ Created by manager1, 01-12-2026 10:12
└──────────────────────────────────────────────────────────────────────────────────────────────────────────
```

| Tab | Shows |
| --- | --- |
| Summary | Every header and footer field of the entry, in the same groups and order as the entry form, each with its ⓘ help icon. Empty optional fields are shown as "—" so the user knows they were left blank |
| Lines | Every line row with all its columns (not only the columns shown in the list) |
| Effects | What the entry did: stock movements (place, item, + / − quantity), ledger lines, cash and bank lines, worker ledger lines, gatepass, status changes. Each line opens its own Detail View |
| Linked entries | The chain before and after this entry, e.g. a than shows its loom, beam, sizing output, yarn lot, bora entry, and after it the process issue, sale and gatepass. Every link opens |
| Attachments | Photos and PDFs, with a viewer |
| History | Created, edited, cancelled, approved: who, when, reason, and every old value → new value |

**Rules.**

- The Detail View obeys **Field Visibility** (4.2): a field hidden for the user's role is not shown here either, and does not appear in print or PDF.
- Buttons (Edit, Cancel, Pay, Receive, Print) appear only if the role has that permission and the entry's month is not locked.
- A cancelled entry opens with a red **CANCELLED** band, the cancel reason and who cancelled it. It never disappears.
- Prev / Next moves through the list the user came from, with the same filters.
- Opening a Detail View is read-only and does not write to the Audit Log, except for screens marked sensitive (salary sheets, cost sheet), where "viewed by" is logged (setting).
- Works offline from the local copy; a small "last synced" note is shown.

## 4.2 Field Visibility: Admin decides who sees which field

The Owner can control access at three levels. A lower level can only narrow what the higher level allows.

| Level | Example | Screen |
| --- | --- | --- |
| Feature (whole company) | Processing module off; Cheques off | 10.4 Feature Control |
| Screen and action (per role) | Manager can Add and View Sales Invoices but not Edit or Cancel | 10.2 Roles and Permissions |
| Field (per role, with per-user exceptions) | Manager cannot see Rate per Meter on Sales Invoice; user "manager2" can see it | 10.3 Field Visibility |

Each field can be set to:

| Setting | Meaning |
| --- | --- |
| **Editable** | Seen and can be typed or changed (if the screen permission allows editing) |
| **View only** | Seen but locked |
| **Hidden** | Not shown on the form, Detail View, lists, reports, prints, exports or dashboard cards |

Rules that keep data safe when fields are hidden:

1. **Calculations still run.** A hidden field is still calculated and saved. Hiding Gross Profit from a Manager does not stop the software from working it out for the Owner.
2. **Required fields cannot be hidden without a default.** If an Input field is required (e.g. Rate per Meter on a sale) and the Owner hides it for a role, the Owner must choose a default (e.g. "Quality's standard sale rate"). If there is no safe default, the switch is disabled with the reason shown.
3. **Some fields can never be hidden from the Owner**, and system fields (Entry No, Date, Status, Created By) cannot be hidden from anyone who can open the screen.
4. **Totals that reveal a hidden value are also hidden.** If Rate is hidden, Amount and Invoice Total are hidden too, unless the Owner explicitly allows them.
5. **Per-user exceptions** override the role for one person (e.g. a trusted manager sees costs). Every change is written to the Audit Log.
6. **The database enforces the same rule** (Supabase row-level security and column-safe views), so a hidden field cannot be read by going around the screen.

## 4.3 Feature switches: flexible by design

**Rule.** Every optional feature has a switch in **Admin → Feature Control**. Turning a feature off hides its screens, menus, fields and dashboard cards. It never deletes data, and it never leaves a quantity unexplained, because each feature has a defined **"off behaviour"**.

| Feature switch | When ON | When OFF (automatic behaviour) | Can it be turned off while records are open? |
| --- | --- | --- | --- |
| **Waste tracking** | Waste goes into Waste Stock; user decides to sell, reuse, give away, write off or return it | Wastage is still calculated and recorded (balances need it), then **written off automatically** at the same moment with reason "Waste tracking off". No waste stock builds up | Yes. Existing waste stock stays visible in a read-only list until disposed |
| **Dispatch Gatepass** | Sold goods stay "Sold, awaiting dispatch" until a gatepass marks the vehicle as left | Goods are treated as dispatched when the invoice is saved | Only when no invoice is awaiting dispatch |
| **Processing (printing / packing)** | Processing module and Printed / Packed stock and sales | Only grey cloth sales | Only when no cloth is at a processor and Printed / Packed stock is zero |
| **In-house Packing** | One-step packing entry without a party | Packing only through Send / Receive with a packing party | Yes |
| **Job work** | Owner field, Job Work Orders, Conversion Bills | Owner hidden and always "Own" | Only when no client stock exists |
| **Direct Beam Receipt** | Beams received without a Sizing Input | Beams only from Sizing Output | Yes |
| **Contract pay** | Rate Card, Contract Earnings, Contract Pay Sheet | Only salary workers | Only when no contract worker has a non-zero balance |
| **Attendance register** | Daily present / absent for salary workers | Days Present typed on the Salary Sheet | Yes |
| **Daily Production entry** | One row per loom per shift; efficiency; bana issue per shift | Doffing becomes the only production entry; bana is issued with **Bana Issue to Loom** (simple form) and efficiency reports are hidden; contract earnings split between shift weavers by manual % at doffing | Yes |
| **Pick counter** | Meters can be calculated from the loom counter | Meters typed | Yes |
| **Than weight / GSM check** | Weight and GSM fields at doffing | Hidden | Yes |
| **Cheques** | Cheque mode, Cheque Register, post-dated cheque tracking | Cheque mode hidden | Only when no cheque is Pending |
| **Credit limits** | Warn / block on sales | No credit check | Yes |
| **Month lock** | Owner can lock months | Months stay open (edits still audited) | Yes |
| **Minimum wage check** | Warns on low contract earnings | No warning | Yes |
| **Multi-unit packed goods** | Pieces, packs, cartons, bales | Packed goods counted in pieces only | Only when packed stock is zero |

How switches are built (so one feature never breaks another):

- Each feature is a separate code package that registers its screens, fields, stock places and postings with the core. The core does not import feature code.
- Each posting (stock, ledger, worker ledger) is written by the core posting engine, not by screens. A switched-off feature simply stops registering its screens; the core balances still hold.
- Before a switch is turned off, the software runs a check (last column above) and lists the open records that stop it, each one clickable.
- Switch changes are Owner-only and audited. Turning a feature back on shows its old data again, untouched.
- Reports adapt: a report whose feature is off is hidden; combined reports (e.g. Stock Summary) drop the column.

## 4.4 Field Help icon (ⓘ) in English and Urdu

**Rule.** Every field on every screen (forms, Detail Views, list column headers, report filters, dashboard cards, Settings) has a small **ⓘ** icon next to its label. Clicking it, or pressing **F1** while in the field, opens a help pop-up.

Example pop-up (shown in the PDF as a picture; the Urdu is copied from it):

| Part | Text |
| --- | --- |
| Title | ⓘ PPI (Picks per Inch) · پی پی آئی (فی انچ پک) |
| English | How many bana (weft) threads are packed into one inch of cloth along its length. More picks = heavier, closer cloth, and the loom takes longer to weave a meter. Example: 68. Used in: picks for pay, meters from counter, bana per meter. |
| اردو | کپڑے کی لمبائی میں ایک انچ کے اندر بانا کے کتنے دھاگے (پک) بُنے گئے ہیں۔ زیادہ پک کا مطلب ہے بھاری اور گھنا کپڑا، اور ایک میٹر بُننے میں زیادہ وقت۔ مثال: 68 |
| Footer | Formula: — · Type: Input · Who can edit: Owner, Manager |

| Part of the pop-up | Content |
| --- | --- |
| Title | Field name in English and Urdu |
| English text | What the field means, in plain words, 1 to 3 sentences |
| Urdu text | Same meaning in Urdu, right-to-left, Nastaliq font |
| Example | A sample value |
| Formula | For Calc fields, the formula in words (from Part 16) |
| Used in / goes to | Where the value goes after Save |
| Type and access | Input / Calc / Linked etc., and whether the user can edit it |

**Rules.**

1. Every field must have both English and Urdu text before release. An automated check in the build lists any field without help text and fails the release (see Release Checklist).
2. The Owner can edit help text in **Admin → Field Help** (10.5). Edited text is versioned; "Reset to default" restores the shipped text.
3. A user can choose the order in the pop-up (English first or Urdu first) in their profile. Field labels on screens can also be shown in English, Urdu or both (Settings, per user).
4. Help text is stored with the app and in the database, so it works offline.
5. Help for a field hidden by Field Visibility is never shown, because the field is not shown.
6. Tooltips on hover show the first English sentence only; the full English and Urdu text is in the pop-up.

Part 12 (Quality Master) and Part 19 (Glossary) contain the English and Urdu help text for the technical weaving fields. The remaining help texts are written during build using the "What it means" column of each field table as the English source.

## 4.5 Common list behaviour

Every list screen has: search, date range, filters, column chooser (columns the role may see), sort, totals row, export to Excel and PDF, print, and row click → Detail View. Lists load in pages so large data stays fast.

## 4.6 Entries are never deleted

A saved entry can be **Edited** (old effects reversed, new effects written, both versions kept), **Cancelled** (all effects reversed, entry kept and marked Cancelled with a reason) or **Locked** (in a locked month). An edit or cancel that would make a later entry impossible is blocked, with the later entry named (e.g. "TH-0501 cannot be cancelled: it is on Sales Invoice SA-0033"). Undo the later entry first.

---

# Part 5. Dashboard

**Purpose.** One screen: how much money is owed, how much cash we have, what the factory is doing today, where our cloth is, and what needs attention. **Who sees it.** Everyone; each card follows Field Visibility and Feature Control.

| Card | What it means | Formula | Feature |
| --- | --- | --- | --- |
| They Owe Us | Total buyers owe | Σ party balances > 0 | — |
| We Owe | Total we owe suppliers, sizing units, printers, packers | Σ party balances < 0, shown positive | — |
| Due This Week | Bills to pay in 7 days | Σ Balance of bills with Due Date ≤ today + 7 | — |
| Overdue From Buyers | Invoices past due | Σ Balance of invoices with Due Date < today | — |
| Cash in Hand / Bank Balance | Money in cash and banks | Account balances | — |
| Sales This Month | By type: Grey / Printed / Packed | Σ invoice totals − returns, per type | — |
| Expenses This Month | Running costs | Σ expenses + salaries + contract earnings | view_salaries |
| Meters This Month | Cloth produced | Σ doffed meters this month | — |
| Cost per Meter (month to date) | Rough cost | From 6.9 | view_costs_profit |
| **Cloth Where-Is (NEW)** | Meters and pieces at each stage | Grey in factory · Grey at printers · Printed in factory · Printed at packers · Packed (pieces) · Sold awaiting dispatch | Processing |
| **At Processor Too Long (NEW)** | Issues open longer than the alert days | count of Process Issues open > N days (Settings: 15) | Processing |
| **Owed to Workers (NEW)** | Net we owe all workers | Σ worker balances > 0 | view_salaries |
| **Advances Outstanding (NEW)** | Money workers still owe us | Σ worker balances < 0, shown positive | view_salaries |
| Pending Cheques | Received cheques not cleared | Σ Pending received cheques | Cheques |
| Buyers Over Credit Limit | Count | Balance > Credit Limit | Credit limits |
| Pending Boras | Yarn lots with stock | count of lots with balance > 0 | — |
| Pending Sizings | Sizing orders not fully back | count Open / Partly received | — |
| Looms Running / Stopped / Idle | Loom status | count by status | — |
| Unsold Stock > 30 days | Old cloth | count of thans / lots older than 30 days, per stage | — |
| **Awaiting Dispatch (NEW)** | Sold, not yet left | count of invoices with dispatch status Not dispatched / Partly dispatched | Dispatch Gatepass |
| **Integrity Alerts (NEW)** | Balances that do not add up | count of failed checks (Part 18) | Owner only |

Every card opens the list behind it; every list row opens its Detail View.

---

# Part 6. Operations module

Operations records what physically happens to yarn, beams and cloth. Operations screens move **stock**; some also create **bills** in Finance; Doffing also creates **contract earnings** in Payroll. **No Operations screen creates a gatepass** (change 1). Where a vehicle is involved, Vehicle No and Driver are kept as plain fields on the entry and printed on its challan.

```
2. Operations
├── 2.1 Bora Entry ............ yarn in            → stock + supplier bill
├── 2.2 Yarn Purchase Return .. yarn back          → stock − + supplier owes us / we owe less
├── 2.3 Sizing Input .......... tana out           → stock (at sizing)
├── 2.4 Sizing Output ......... beams in           → stock + sizing bill
├── 2.5 Direct Beam Receipt ... beams in, no order → stock (+ bill if bought)
├── 2.6 Beam Loading .......... beam onto loom     → stock + loom status; also Transfer and Finish
├── 2.7 Daily Production ...... meters, bana       → stock + efficiency
├── 2.8 Doffing ............... thans              → grey cloth stock + contract earnings
├── 2.9 Loom Status Board ..... live view          (read only)
└── 2.10 Job Work Orders ...... client orders      → links client yarn, cloth and bills
```

## 2.1 Bora Entry (Yarn Receipt)

**Purpose.** Record yarn bags arriving from a supplier (own production) or a client (job work). One entry = one bill. **Who uses it.** Store keeper or Manager. **Change in v3.** The inward gatepass is removed. Vehicle No and Driver stay as fields on the entry. Bill weight and actual weighed weight are both recorded so a short delivery is never lost.

### Screen layout

```
┌ Bora Entry ───────────────────────────────────────────────────────────────┐
│ Entry No: BE-0045   Date: [01-12-2026]   Supplier: [Example Cotton Mills ▼]│
│ Owner: [Own ▼]   Invoice No: [INV-7781]   Vehicle No: [LES-4521] Driver: [Aslam] │
│ Due Date: 31-12-2026 (credit 30 days)                                      │
├ Lines ─────────────────────────────────────────────────────────────────────┤
│ Yarn │ Count │ Use │ Lot │ Bags │ lbs/Bag │ Bill lbs │ Weighed lbs │ Rate/10lbs │ Amount │
│ Cotton│ 30   │ Tana │ T-031│ 5    │ 100     │ 500      │ 500         │ 3,000     │150,000 │
│ Cotton│ 30   │ Bana │ B-032│ 5    │ 100     │ 500      │ 500         │ 3,000     │150,000 │
├────────────────────────────────────────────────────────────────────────────┤
│ Total Bags: 10   Total Weight: 1,000 lbs   Bill Amount: Rs 300,000         │
│ Paid Now: [0]   Paid From: [Cash ▼]   Balance: Rs 300,000                  │
│ Receipt: [Attach photo]   Notes: [...]                    [Save] [Clear]   │
└────────────────────────────────────────────────────────────────────────────┘
```

### Header fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Entry No | Auto-no. | Unique number | BE-0045 | Bora table; supplier bill |
| Date | Date | Day the yarn arrived | 01-12-2026 | Ledger date; movement date |
| Supplier | Dropdown (Parties: Supplier or Job Work Client) | Who sent the yarn | Example Cotton Mills | Supplier bill; party ledger |
| Owner | Default: Own (switch: Job work) | Who owns the yarn | Own | Every stock movement; decides if a bill is made |
| Job Work Order | Dropdown (open orders of this client; shown if Owner ≠ Own) | Links client yarn to an order | JW-007 | Order reconciliation |
| Invoice No | Input | Supplier's own bill number | INV-7781 | Supplier bill |
| Vehicle No | Input (optional) | Truck number, kept for record | LES-4521 | Bora table; challan print |
| Driver Name / Phone | Input (optional) | | Aslam | Bora table |
| Credit Days | Linked (Party) | Days to pay | 30 | Due Date |
| Due Date | Calc | Date + Credit Days | 31-12-2026 | Payables; Due This Week |
| Receipt | Photo | Supplier bill picture | bill.jpg | Storage |
| Notes | Input | Short weight, wet bags | | Bora table |

### Line fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Yarn Type | Dropdown (Yarn Types) | Material | Cotton | Yarn lot |
| Count | Dropdown / Input | Thickness (higher = finer) | 30 | Yarn lot |
| Use | Dropdown (Tana / Bana) | **Required.** Where the yarn goes next | Tana | Tana or Bana store |
| Lot No | Input (Auto if blank) | Batch number from bag label | T-031 | Yarn lot |
| Bags | Input | Number of bags | 5 | Yarn lot |
| lbs per Bag | Default (Settings: 100) | Weight of one bag on the bill | 100 | Bill lbs |
| Bill lbs | Calc | Weight the supplier billed | Bags × lbs per Bag = 500 | Bill amount |
| Weighed lbs | Input (Default = Bill lbs) | Weight on our own scale | 500 | **Stock is added at Weighed lbs** |
| Short / Excess lbs | Calc | | Weighed − Bill = 0 | If short: warning; optional claim to supplier (debit note) |
| Rate per 10 lbs | Input (0 for job work) | Price quoted per 10 lbs | 3,000 | Lot cost |
| Rate per lb | Calc | Rate per 10 lbs ÷ 10 | 300 | Stock value |
| Amount | Calc | Bill lbs ÷ 10 × Rate per 10 lbs | 150,000 | Bill amount |

### Footer fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Total Bags / Total Weight | Calc | Σ Bags; Σ Weighed lbs | 10; 1,000 | Shown |
| Bill Amount | Calc | Σ Amount | 300,000 | Supplier bill; ledger Credit |
| Paid Now | Input (optional; needs payment permission) | Paid on the spot | 0 | Creates a payment (6.2) |
| Paid From | Dropdown (Accounts) | | Cash | Cash and Bank Book |
| Balance | Calc | Bill Amount − Paid Now | 300,000 | Payables |
| Bill Status | System | Unpaid / Partly Paid / Paid | Unpaid | Payables |
| Created By / At | System | | manager1, 01-12 10:12 | Audit Log |

### After Submit

1. A **yarn lot** per line (lot, type, count, use, owner, weighed lbs, rate per lb, cost per lb = bill amount ÷ weighed lbs if weights differ).
2. Stock: + Weighed lbs to Tana or Bana store.
3. If Owner = Own: **Supplier Bill** Rs 300,000 with Due Date; ledger Credit 300,000. "We Owe" +300,000.
4. If Paid Now > 0: payment allocated to this bill; ledger Debit; cash/bank money out.
5. If Short lbs > 0 and the user ticks "Claim from supplier": a **debit note** for Short lbs × rate (ledger Debit to supplier).
6. Dashboard: Pending Boras +2. Audit Log.
7. **No gatepass is created.**

### Checks

- **Block:** no supplier; no lines; a line without Use; Bags ≤ 0; Lot No already used; Paid Now > Bill Amount; Owner = Own and Rate = 0.
- **Warn:** Weighed lbs differ from Bill lbs by more than 1% (Settings); supplier balance would exceed the supplier's credit limit.

## 2.2 Yarn Purchase Return (NEW)

**Purpose.** Send yarn back to the supplier (wrong count, bad quality, excess). v2 had no way to do this, so returned yarn would have stayed in stock on paper.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Return No | Auto-no. | | YR-003 | |
| Date | Date | | 05-12-2026 | |
| Against Bora Entry | Dropdown (this supplier's entries) | | BE-0045 | Links bill |
| Lot | Dropdown (lots of that entry with balance) | | B-032 | |
| Bags / lbs Returned | Input | | 1 bag, 100 lbs | −100 lbs Bana store |
| Rate per lb | Linked (Lot) | | 300 | |
| Return Amount | Calc | lbs × Rate per lb = 30,000 | Ledger Debit to supplier (we owe less); bill balance −30,000 | |
| Reason | Input (required) | | Count mismatch | Audit |
| Vehicle No / Driver | Input (optional) | | | Challan print |

> Layout note: the Return Amount row is copied cell by cell as the PDF prints it. The PDF puts the formula in "What it means" and the posting ("Ledger Debit … −30,000") in "Formula / example", leaving "After Submit" empty; it looks shifted one column to the left.

**Checks:** block lbs > lot balance; block if the lot is job-work (client) yarn: use Job Work yarn return (2.10) instead. If the bill is already fully paid, the return amount becomes an **advance from supplier** (they owe us) used on the next bill, or refunded through Receive Payment.

## 2.3 Sizing Input (Tana to Sizing)

**Purpose.** Record tana yarn sent to a sizing unit, with the order: which cloth, how many ends, how long each beam. **Change in v3.** No outward gatepass. Vehicle and Driver are plain fields and the entry prints as a **Sizing Challan**.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sizing Input No | Auto-no. | | SI-012 | Sizing table |
| Date | Date | | 02-12-2026 | Movement date |
| Sizing Party | Dropdown (Parties: Sizing Unit) | | Example Sizing | Later sizing bill |
| Yarn Lot(s) | Dropdown (Tana lots with balance), several allowed | One beam set can use more than one lot of the same count and owner | T-031 | Stock movement |
| Owner, Count, Yarn Type | Linked (Lot) | Must be the same across lots | Own, 30, Cotton | |
| Bags Sent | Input | | 5 | |
| Total Weight (lbs) | Calc (editable for part bags) | Bags × lbs per bag of the lot | 500 | −500 Tana store; +500 At sizing (party) |
| Quality | Dropdown (Quality Master) | | Q-01 | Beams |
| Total Ends | Linked (Quality), editable | EPI × Width | 4,788 | Beams |
| Beam Length (m) | Input | | 1,080 | Beams |
| Number of Beams | Input | | 2 | Status |
| Expected Cloth per Beam (m) | Calc | Beam Length ÷ (1 + Tana Crimp) | 1,000 | Planning |
| Yarn Needed (lbs) | Calc | Ends × Beam Length × 1.0936 × Beams ÷ (840 × Count) | 448.8 | Check at output |
| Spare Yarn (lbs) | Calc | Total Weight − Yarn Needed | 51.2 | Shown |
| Sizing Rate / Rate Basis | Default (party) / Dropdown (Per beam / Per lb) | | 20,000 per beam | Expected bill |
| Expected Sizing Bill | Calc | Rate × Beams (or × lbs) | 40,000 | Compared at output |
| Vehicle No, Driver | Input (optional) | | | Challan |
| Status | System | Open / Partly received / Closed | Open | Pending Sizings |

**After Submit:** stock −500 lbs Tana store, +500 lbs At sizing (Example Sizing); Pending Sizings +1. **Checks:** block weight > lot balance; warn if Yarn Needed > Total Weight.

## 2.4 Sizing Output (Beams Received)

**Purpose.** Record sized beams coming back. Each beam gets its own number for tracing. **Change in v3.** No inward gatepass. Partial receipts are now fully defined: beams can come back in several Sizing Outputs; wastage is worked out **only when the Sizing Input is closed**.

### Header

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sizing Output No | Auto-no. | | SO-012 | |
| Date | Date | | 06-12-2026 | Bill date |
| Sizing Input Reference | Dropdown (open Sizing Inputs) | | SI-012 | |
| Sizing Party, Lot, Count, Quality, Owner | Linked | | | |
| Close Sizing Input? | Checkbox (default ticked when all ordered beams are received) | "Nothing more will come back from this order" | Yes | Triggers wastage |

### Beam rows

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Beam Number | Input | Number on the beam | BM-0101 | Beam Stock |
| Ends | Default (Sizing Input) | | 4,788 | |
| Beam Length (m) | Input | | 1,080 | |
| Beam Weight (lbs) | Input | Net sized yarn weight | 238 | |
| Yarn in Beam (lbs) | Calc | Ends × Length × 1.0936 ÷ (840 × Count) | 224.4 | Wastage; beam value |
| Size Pick-up % | Calc | (Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100 | 6.1% | Sizing report |
| Expected Cloth (m) | Calc | Length ÷ (1 + Tana Crimp) | 1,000 | |
| Beam Cost (Rs) | Calc | Yarn in Beam × lot cost per lb + beam's share of sizing bill | 224.4 × 300 + 20,000 = 87,320 | Stock value |

### Footer

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Total Yarn in Beams (this receipt) | Calc | | 448.8 | |
| Remaining Yarn Returned (lbs) | Input | Unused tana back | 38 | +38 Tana store |
| Wastage (lbs) | Calc (only when closing) | Yarn Sent − Σ Yarn in all beams of the order − Σ Returned | 500 − 448.8 − 38 = 13.2 | Waste (sizing) or auto write-off (Part 4.3) |
| Wastage % | Calc | Wastage ÷ Yarn Sent × 100 | 2.6% | Warn above 3% |
| Sizing Bill (Rs) | Default (Expected) | | 40,000 | Payables; ledger Credit |
| Bill Difference | Calc | Bill − Expected | 0 | Warning if not 0 |
| Due Date | Calc | Date + Credit Days | | Payables |
| Bill Photo | Photo | | | |

**After Submit:** At sizing −(yarn in beams + returned + wastage when closing); Beams ready +2; Tana store +38; Waste +13.2 (sizing); sizing bill Rs 40,000; SI-012 → Closed (or Partly received). Pending Sizings −1 when closed. **Checks:** block if Yarn in Beams + Returned > Yarn still at sizing; block duplicate Beam Number; warn on wastage or pick-up % outside limits; warn if an order is open more than 15 days (Settings).

## 2.5 Direct Beam Receipt (NEW, switch)

**Purpose.** Receive beams that did not come through our Sizing Input: a job-work client sends ready beams, or beams are bought ready-made. v2 had no screen for this (PD-15).

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Receipt No | Auto-no. | | DB-004 | |
| Date | Date | | | |
| From Party | Dropdown (Job Work Client, Supplier, Sizing Unit) | | Example Traders | |
| Owner | Default (client if From Party is a client) | | Example Traders | |
| Job Work Order | Dropdown (if Owner is a client) | | JW-007 | Reconciliation |
| Quality | Dropdown | | Q-01 | |
| Beam rows: Beam Number, Ends, Length, Count, Weight | Input | | BM-C-01, 4,788, 1,080, 30, 238 | Beam Stock |
| Yarn in Beam | Calc | as 2.4 | 224.4 | Reconciliation |
| Rate per beam / Amount | Input (only if bought) | | | Supplier bill |
| Vehicle No, Driver | Input (optional) | | | |

**After Submit:** Beams ready + n with Owner and order; bill if bought. **Checks:** block duplicate beam numbers.

## 2.6 Beam Loading, Transfer and Finish

**Purpose.** Record a beam fitted on a loom; move a beam to another loom; finish a beam.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Load No | Auto-no. | | BL-0033 | Beam history |
| Date | Date | | 07-12-2026 | |
| Loom | Dropdown (looms Idle or in Beam change) | | L-07 | Loom: Running |
| Beam | Dropdown (Beams ready) | | BM-0101 | −1 Beams ready; +1,080 m On loom |
| Quality, Lot, Owner, Beam Length | Linked (Beam) | | | |
| Fitter (Knotter) | Dropdown (Employees) | Who fitted / knotted the beam | Rafiq | Beam history; contract earning if the fitter is paid per beam |
| Weaver(s) by shift | Default (loom's weavers) | Who will run this loom on each shift | Morning: Akram · Night: Nadeem | Doffing split |
| Expected Finish Date | Calc | Date + Expected Cloth ÷ loom's expected meters per day | ≈ 24-12-2026 | Loom Status Board |

**Beam Transfer** (button): moves a partly woven beam from one loom to another (e.g. loom breakdown). Records from-loom, to-loom, meters of tana left, date, reason. No stock leaves "On loom"; the beam's loom link changes.

**Beam Finished** (button): marks the beam finished, frees the loom (Beam change). Unwoven tana (meters left × Yarn in Beam ÷ Beam Length lbs) is posted as **beam-end yarn**: user chooses **Waste** or **Reusable beam-end yarn** (kept in Tana store as a "BE-yarn" lot, can be sold or used). At the same moment the **bana reconciliation** for the beam is run: bana issued on this beam − bana expected in the cloth doffed = bana wastage, posted to Waste (bana) or auto write-off.

**Checks:** a loom can carry one beam (two only for looms marked double-beam); block Beam Finished while thans woven on it are not yet doffed (a last-than doffing is prompted first).

## 2.7 Daily Production (switch)

**Purpose.** One row per loom per shift: meters made, bana issued, stops. Feeds efficiency, bana stock, beam meters and the shift split for contract pay.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Entry No | Auto-no. | | PR-2201 | |
| Date, Shift, Shift Hours | Date, Dropdown (Shifts), Default | | 08-12, Morning, 12 | |
| Loom | Dropdown (looms with a beam) | | L-07 | |
| Weaver | Default (loom's weaver for this shift) | Operator this shift | Akram | Doffing split |
| Beam, Quality, Owner | Linked | | BM-0101, Q-01, Own | |
| Pick Counter | Input (switch) | | 80,315 | Meters |
| Meters | Input, or Calc from counter | Picks ÷ (PPI × 39.37) | 30.0 | Beam meters left; shift split |
| Bana Lot | Dropdown (Bana lots, same count and owner) | | B-032 | |
| Bana Issued (lbs) | Input | | 6.2 | −6.2 Bana store, +6.2 On loom (bana) |
| Bana Expected (lbs) | Calc | Meters × Bana lbs per meter | 5.86 | Information |
| Stop Minutes, Stop Reason | Input, Dropdown | | 60, Power cut | Stop report |
| Max Meters | Calc | RPM × 60 × Hours ÷ (PPI × 39.37) | 37.65 | Efficiency |
| Efficiency % | Calc | Meters ÷ Max Meters × 100 | 79.7% | Reports |
| Running Efficiency % | Calc | Meters ÷ (RPM × (Hours × 60 − Stop) ÷ (PPI × 39.37)) × 100 | 86.9% | Reports |
| Picks | Calc | Meters × PPI | 2,040 | Conversion bills |
| Tana Used (m) | Calc | Meters × (1 + Tana Crimp) | 32.4 | −32.4 m from beam |

**After Submit:** bana moves from Bana store to **On loom (bana)** (it becomes cloth or waste at doffing / beam finish, so it is never lost); beam meters reduce; production meters stored per loom, shift and weaver. **Daily production does not pay contract workers.** Pay is earned at Doffing (2.8), when the cloth is measured and graded. Daily meters are used only to split a than between shift weavers. **Checks:** block a second row for the same loom, date and shift; block Meters > Max Meters; block bana issued > lot balance. **When the switch is off:** bana is issued with a simple **Bana Issue to Loom** form (date, loom, lot, lbs), and efficiency is not calculated.

## 2.8 Doffing (Than Entry)

**Purpose.** The loom is stopped, the cloth is cut off, measured and graded. This is the moment cloth becomes stock **and the moment contract workers earn** (change 2).

```
┌ Doffing ─ TH-0501 ───────────────────────────────────────────────────────────┐
│ Date [11-12-2026] Loom [L-07 ▼] Beam BM-0101 Quality Q-01 Owner Own          │
│ Meters [100] Grade [A ▼] Fault notes [ ] Weight kg [19.0] GSM 119            │
├ Contract earnings for this than ─────────────────────────────────────────────┤
│ Worker │ Pay type │ Basis           │ Share     │ Meters │ Rate/m │ Earning   │
│ Akram   │ Contract │ Weaver, Q-01 A │ 55% (55 m)│ 55.0   │ 20.00 │ 1,100.00 │
│ Nadeem │ Contract │ Weaver, Q-01 A │ 45% (45 m)│ 45.0    │ 20.00 │    900.00 │
│ Split method: By shift meters since last doff (Akram 55 m, Nadeem 45 m logged)                      │
└──────────────────────────────────────────────────────────────────── [Save] ──┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Than No | Auto-no. (printed on a label / barcode) | Roll ID | TH-0501 | Grey cloth stock |
| Date | Date | Doffing date; **earning date for contract pay** | 11-12-2026 | Pay period; cost month |
| Loom | Dropdown | | L-07 | |
| Beam(s), Quality, Owner, Tana Lot | Linked | A than that crosses a beam change links to both beams | BM-0101, Q-01, Own, T-031 | Than record |
| Bana Lots | Linked (lots issued on this beam since last doff) | | B-032 | Than record |
| Meters | Input | Measured length | 100 | +100 m Grey cloth (Q-01, A) |
| Grade | Dropdown (Grades: A / B / Rag / Fent) | | A | Stock by grade; contract rate |
| Fault Notes | Input | | | Quality report |
| Weight (kg), Measured GSM | Input, Calc (switch) | Weight g ÷ (Meters × Width m) | 19.0 → 119 | Warn if > 5% off |
| Than Cost (Rs) | Calc | Provisional: Meters × latest cost per meter; final at month lock | | Stock value |
| Contract earning rows | Calc (editable split) | One row per contract worker who worked on this than | see table above | Worker Ledger earnings (7.4) |
| Split Method | Default (Settings: by shift meters) | How the than's meters are shared between weavers | By shift meters / Equal / Manual % | Earnings |

**How contract earnings are worked out** (change 2):

1. Find the contract workers linked to this loom whose basis is **per meter of cloth** (weavers, and any helper on a per-meter rate).
2. Find each worker's **share** of the than: by default from Daily Production meters on this loom since the last doff (Akram 55 m, Nadeem 45 m of 100 m logged = 55% / 45%; if logged meters differ from the measured than, the shares are still taken as percentages). If Daily Production is off, or no rows exist, the loom's default weaver gets 100% unless the user types a split.
3. **Earning = Than Meters × Share × Rate**, where Rate comes from the **Contract Rate Card** (7.2) for the than's quality, grade, loom type and the worker's job, valid on the doffing date. Example: 100 × 55% × Rs 20 = Rs 1,100.
4. The earning is written to the **Worker Ledger** as "Earned" with a link to the than. It is now payable, whenever the factory pays.

**After Submit:** Grey cloth +100 m; than In stock; bana for this than moves from On loom (bana) into the cloth; contract earnings posted; Unsold-stock clock starts.

**Checks:**

- Block Meters ≤ 0. Warn if Meters is more than the beam's expected cloth left + 3%.
- **Block** if a contract worker has no rate for this quality and grade on this date ("Add a rate in Contract Rate Card or mark the worker's share 0 with a reason").
- Block shares that do not add up to 100% (when any contract worker is on the loom).
- Editing or cancelling a than **after its earning was paid** does not change the payment: the difference is written as an **earning adjustment** in the worker's ledger (it reduces or increases the next payment) and shown on the worker's next pay sheet.

## 2.9 Loom Status Board (read only)

One tile per loom: loom no., type, status (Running / Stopped / Beam change / Repair / Idle), weavers per shift, quality, beam, beam meters left, **cloth on loom since last doff** (meters woven not yet doffed), today's meters, last shift efficiency, expected beam finish date. Amber below efficiency target; red when stopped. A tile opens the loom's Detail View with its history. Status changes (Stopped, Repair) are recorded with a small **Loom Status** form (date, time, status, reason) by Manager or Owner, and are audited.

## 2.10 Job Work Orders (switch)

**Purpose.** Weaving someone else's yarn for a fee.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Order No | Auto-no. | | JW-007 | |
| Date | Date | | | |
| Client | Dropdown (Parties: Job Work Client) | | Example Traders | |
| Quality | Dropdown | | Q-01 | |
| Meters Ordered | Input | | 2,000 | Progress |
| Conversion Rate and Basis | Input, Dropdown (per pick per meter / per pick per yard / per meter) | | 0.30 per pick per meter | Conversion Bill |
| Allowed Wastage % | Default (Settings) | | 3 | Reconciliation |
| Processing by us allowed? | Checkbox | Client allows us to print / pack their cloth (billed separately) | No | Blocks Process Issue of client cloth if No |
| Yarn Received (lbs) | Calc | Σ Bora entries + direct beams for this order | 660 | Reconciliation |
| Meters Woven / Delivered | Calc | | | Progress |
| Yarn Returned to Client | Button → Client Yarn Return form (lot, lbs, vehicle, reason) | | | −lbs client stock |
| Status | System | Open / Partly delivered / Closed | | |

**Yarn reconciliation:** Yarn Received = Yarn in Cloth Delivered + Yarn Returned + Yarn Still Held + Wastage. Example: 660 = 419.6 + 0 + 220 + 20.4 → wastage 20.4 ÷ 440 used = 4.6%, above 3% allowed, flagged. An order cannot be Closed until Yarn Still Held is 0 (returned, delivered as cloth, or written off with the client's agreement and a reason).

---

# Part 7. Processing module: printing and packing (NEW, switch)

**Why.** Some buyers want **printed** cloth or **packed** cloth, not grey. The factory sends grey cloth to a printing service, gets printed cloth back, may send printed (or grey) cloth to a packing service, and gets packed pieces back. Each of the three forms can be sold. The software must know at every moment how much is grey in the factory, grey at the printer, printed in the factory, printed at the packer, and packed.

## 7.0 The stages and stock places

```
              Send for Printing                     Send for Packing
GREY STOCK ───────────────────► AT PRINTER ──┐   PRINTED STOCK ──────────────► AT PACKER ──┐
 (thans, meters)                (by party)   │   (printed lots, meters)        (by party) │
     ▲                                       │        ▲                                    │
     │ unprinted cloth returned              ▼        │                                    ▼
     └──────────────────────── Receive from Printing ─┘          Receive from Packing ─► PACKED STOCK
                                 = printed good + printed B + returned grey + loss       (packed lots, piec…
                                                                                    + fents + loss
Grey can also go straight to packing (packed grey). Packing can be done by a packer (party) or in-house (3.…
```

**Process Types** are a master list (8.4). StockFlow ships with **Printing** and **Packing**. The Owner can add more (Dyeing, Finishing, Embroidery) without new code: each type defines its input stage, output stage, output unit, allowed loss %, and charge basis.

| Process type | Input from | Output to | Output unit | Allowed loss % (default) | Charge basis (default) |
| --- | --- | --- | --- | --- | --- |
| Printing | Grey stock | Printed stock | meters | 6% | per meter received |
| Packing | Printed or Grey stock | Packed stock | pieces (or packs, cartons, bales) | 1% | per piece |

**Identity of processed goods.** Grey cloth is tracked by **than**. Printed cloth is tracked by **printed lot** (PL-0001), with optional roll numbers inside it. Packed goods are tracked by **packed lot** (PK-0001), with optional carton or bale numbers. Every processed lot keeps links to the thans or lots it came from, so a packed piece can be traced back to its loom and yarn lot.

**Owner.** Processing keeps the Owner. Job-work client cloth can be sent only if the Job Work Order allows it (2.10); otherwise it is blocked.

## 3.1 Send for Processing (Process Issue)

**Purpose.** Record cloth leaving our stock for a printer or packer. The cloth stays **our** stock, moved to the place **At Processor (party)**. **Who uses it.** Manager. **Gatepass.** None (change 1). The entry prints as a **Processing Challan** with vehicle and driver, signed by the processor's receiver.

```
┌ Send for Processing ─ PI-0007 ───────────────────────────────────────────────┐
│ Date [12-12-2026] Process [Printing ▼] Processor [Example Printers ▼]         │
│ Design [D-214 Floral ▼] Colour way [Blue] Expected back [22-12-2026]          │
├ Cloth sent (from Grey stock, Q-01) ──────────────────────────────────────────┤
│ ☑ TH-0501 100 m A   ☑ TH-0502 100 m A   ☑ TH-0503 100 m A                    │
│ ☑ TH-0504 100 m A   ☑ TH-0505 100 m A        Thans: 5   Meters: 500           │
│ Grey stock before: 50 thans · after: 45 thans                                │
├──────────────────────────────────────────────────────────────────────────────┤
│ Rate [30] per [meter received ▼] Expected charge 14,400–15,000                │
│ Vehicle [LES-7788] Driver [Javed] Notes [...]                       [Save]   │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Issue No | Auto-no. | | PI-0007 | Processing table |
| Date | Date | Day the cloth left | 12-12-2026 | Movement date |
| Process Type | Dropdown (Process Types) | | Printing | Decides input and output stage |
| Processor | Dropdown (Parties: Printer / Packer / Processor) | | Example Printers | Stock place; later bill |
| Owner | Default (Own) | | Own | |
| Design / Print No. | Dropdown (Designs, 8.4) or Input | What to print | D-214 Floral | Printed lot |
| Colour Way | Input | | Blue | Printed lot |
| Output Spec (packing) | Input | Piece length, pieces per pack, packing type | 2.5 m per piece, poly bag | Packed lot |
| Source Stage | Linked (Process Type) | | Grey | |
| Items Sent | Multi-select (thans in Grey stock; or printed lots / rolls for packing) | | TH-0501…0505 | Status At processor |
| Quality, Grade | Linked | | Q-01, A | |
| Thans / Lots Sent | Calc | | 5 | |
| Meters Sent | Calc | Σ meters of items (a part of a than can be sent: the than is split first, 4.6) | 500 | −500 m Grey; +500 m At processor (Example Printers) |
| Cost Sent (Rs) | Calc (hidden without view_costs_profit) | Σ item cost | 500 × 263.33 = 131,663 | Processed lot cost |
| Rate / Charge Basis | Default (party's last rate) / Dropdown (per meter sent, per meter received, per piece, lump sum) | | 30 per meter received | Expected bill |
| Expected Back Date | Calc (editable) | Date + process type's normal days | 22-12-2026 | "At processor too long" alert |
| Vehicle No, Driver | Input (optional) | | | Challan |
| Status | System | Open / Partly received / Closed | Open | |

**Checks:** block items not In stock or not of the source stage; block client cloth without permission; warn if the processor already holds cloth older than the alert days.

## 3.2 Receive from Processing (Process Receipt)

**Purpose.** Record what comes back against an issue. One issue can be received in several parts. Every meter sent must end up in one of four buckets: **good output**, **rejected output**, **returned unprocessed**, or **loss**.

```
┌ Receive from Processing ─ PR-P-0011 ─ against PI-0007 (Printing, Example Printers) ┐
│ Sent 500 m · Received before 300 m · Still at printer 200 m                          │
├ Received now ───────────────────────────────────────────────────────────────────────┤
│ Printed good (A)     [174] m   → new printed lot PL-0002 D-214 Blue                   │
│ Printed rejected (B) [ 6] m    → PL-0002-B (sell as B / re-process)                     │
│ Returned unprinted   [ 0] m    → back to Grey stock                                   │
│ ☑ Close this issue (nothing more will come) → Length loss = 20 m (4.0%, allowed 6%) │
                                                                                    📎
├─────────────────────────────────────────────────────────────────────────────────────┤
│ Processor bill [14,400] (480 m × 30)    Bill No [EP-889] Photo [ ]         [Save]      │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Receipt No | Auto-no. | | PR-P-0011 | |
| Date | Date | | 20-12-2026 | |
| Against Issue | Dropdown (open issues) | | PI-0007 | |
| Process, Processor, Design, Quality, Owner | Linked (Issue) | | | |
| Meters Sent | Linked | | 500 | |
| Received Before | Calc | Σ earlier receipts (all buckets) | 300 | |
| Still at Processor (before this receipt) | Calc | Sent − Received Before | 200 | |
| Good Output | Input | Meters (printing) or pieces (packing) received in good condition | 174 m | +174 m Printed stock, lot PL-0002 (grade A) |
| Rejected Output | Input | Processed but faulty (misprint, stain) | 6 m | +6 m Printed stock grade B (or Re-process) |
| Returned Unprocessed | Input | Cloth sent back untouched | 0 | +m Grey stock (back to original thans where possible) |
| Fents / Cut Pieces (packing) | Input | Short leftover lengths from cutting | 4 m | +4 m Fent stock (sellable) |
| Meters Used (packing) | Calc | Pieces × meters per piece | 78 × 2.5 = 195 | |
| Close Issue? | Checkbox | "Nothing more will come back" | Yes | Calculates loss |
| Length Loss | Calc (when closing) | Meters Sent − Σ good − Σ rejected − Σ returned − Σ fents (all receipts, in meters) | 500 − 474 − 6 − 0 = 20 m | Loss (process) movement; written off from At processor |
| Loss % | Calc | Loss ÷ Meters Sent × 100 | 4.0% | Warn if above allowed % |
| Claim from Processor? | Checkbox (shown if Loss % > allowed) | Charge the processor for loss above the allowance | | Debit note to processor (ledger Debit) |
| Processor Bill Amount | Default (rate × basis quantity) | | 480 × 30 = 14,400 | Payables; ledger Credit |
| Bill No / Bill Photo | Input / Photo | | EP-889 | |
| Processed Lot No | Auto-no. | New lot per receipt (or add to an open lot of the same issue) | PL-0002 | Printed / Packed stock |
| Lot Cost per Unit | Calc (hidden without view_costs_profit) | see formula below | 304.30 per m | Stock value; profit |

**Cost of processed goods (F-46):** Output cost per unit = (cost of cloth consumed + processing charge + freight on this issue) ÷ units of good + rejected output (+ fents in meters). Cost of cloth consumed = cost of meters sent − cost of meters returned unprocessed. Normal loss within the allowance is absorbed into the output cost; loss claimed from the processor reduces it. Example (printing, whole issue): (131,663 + 14,400) ÷ 480 m = **Rs 304.30 per printed meter**.

**After Submit:** At processor −(good + rejected + returned + fents + loss when closing); Printed / Packed / Grey / Fent stock + as entered; processor bill (once per issue, or per receipt: setting); issue status Partly received / Closed.

**Checks:**

- Block if this receipt's buckets total more than Still at Processor + 3% (a stretch allowance, setting). Over-receipt above that needs Owner approval.
- Block closing an issue with negative loss.
- Warn when Loss % > allowed %; offer the claim.
- Warn when the bill differs from rate × quantity.

## 3.3 In-house Packing (switch)

**Purpose.** When packing is done inside the factory (no party), one entry does both steps.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Packing No | Auto-no. | | IP-0004 | |
| Date | Date | | | |
| Source | Multi-select (printed lots / rolls, or grey thans) | | PL-0001, 200 m | −200 m Printed |
| Piece Length (m), Pieces per Pack | Input | | 2.5, 1 | |
| Pieces Packed | Input | | 78 | +78 pcs Packed lot PK-0001 |
| Fents (m) | Input | | 4 | +4 m Fent stock |
| Loss (m) | Calc | Source meters − Pieces × Piece Length − Fents | 200 − 195 − 4 = 1 | Loss |
| Packing Material Cost | Input (optional) | Poly bags, cartons, labels | | Lot cost; expense head "Packing material" |
| Packers | Dropdown (Employees), with pieces each | Workers paid per piece (contract) | Bilal 78 pcs | Contract earnings (rate card: per piece of packing) |
| Packed Lot No, Carton / Bale Nos | Auto-no., Input | | PK-0001 | |

## 3.4 Unpack / Re-process

**Purpose.** Reverse or redo processing without losing quantity.

- **Unpack:** packed pieces opened back to printed (or grey) meters: pieces × piece length goes back; packing cost already spent stays in the cost of the cloth.
- **Re-process:** rejected printed cloth sent again for printing: a new Process Issue whose source is the B-grade printed lot.
- **Repack:** unpack + in-house packing in one step (e.g. change of pack size for a buyer). Each is a normal entry with Detail View, audit and reason.

## 3.5 Stock at Processors and Reconciliation

A read-only list per processor: open issues, meters sent, received good, rejected, returned, loss, **still at processor**, days out, expected back date. **Processor Statement** (printable) to agree balances with the printer each month. Clicking an issue opens its Detail View with all receipts.

**Reconciliation rule** (Part 18): for every issue, Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor. A closed issue must have Still at Processor = 0.

---

# Part 8. Inventory module

Inventory is **never typed in**. Every figure is the sum of stock movements. Each screen can be filtered by Owner, lot, count, quality, stage, place and date, and every number opens the movements behind it.

## 4.1 Stock Summary

| Card | Unit | Formula (sum of movements at that place) | Example |
| --- | --- | --- | --- |
| Tana Yarn Stock | lbs | Σ Bora (Tana) − Σ Sizing Input + Σ returned from sizing − Σ purchase returns ± use changes ± adjustments | T-031: 500 − 500 + 38 = 38 |
| Yarn at Sizing | lbs | Σ Sizing Input − Σ closed by Sizing Output | 0 |
| Bana Yarn Stock | lbs | Σ Bora (Bana) − Σ issued to looms − Σ returns ± use changes ± adjustments | B-032: 500 − 205 = 295 |
| Bana on Looms | lbs | Σ issued − Σ consumed in doffed cloth − Σ bana wastage at beam finish | 0 after beam finish |
| Ready Beams | beams, meters | Σ received − Σ loaded | 1 beam, 1,080 m |
| Beams on Looms | meters of tana left | Σ loaded − Σ tana used − Σ finished | 0 |
| Grey Cloth | meters, thans | Σ doffed − Σ sent to processing + Σ returned unprocessed − Σ sold − Σ delivered + Σ sales returns ± regrade/split | |
| Grey at Processors | meters | Σ sent (grey) − Σ received back (all buckets) − Σ loss | |
| Printed Cloth | meters | Σ printed received − Σ sent to packing − Σ sold + Σ returns ± unpack | |
| Printed at Packers | meters | as above for packing issues | |
| Packed Goods | pieces (and packs / cartons) | Σ packed received − Σ sold + Σ returns − Σ unpacked | |
| Fents | meters | Σ fents − Σ sold | |
| Sold, Awaiting Dispatch | meters / pieces | Σ invoiced − Σ dispatched on gatepass | |
| Waste | lbs, by type | Σ wastage − Σ disposed | |
| Stock Value (Own) | Rs | Σ quantity × unit cost at every place | |

## 4.2 Yarn Stock

Columns: Lot · Owner · Yarn Type · Count · Use · Received lbs · Sent to sizing · Returned from sizing · Issued to looms · Purchase return · Use change · Adjusted · Balance · Cost per lb · Value · Days in stock. Red row if Balance < 0 (should never happen; also an Integrity alert).

## 4.3 Beam Stock

Columns: Beam No · Owner · Quality · Lot · Source (Sizing Output / Direct Receipt) · Length · Status (Ready / On loom L-07 / Finished) · Meters of tana left · Expected cloth left · Beam Cost.

## 4.4 Cloth Stock (Grey / Printed / Packed / Fents)

Four tabs, same layout: **by quality / design** (Quality · Design · Grade · Owner · Units · Meters or Pieces · Value) and **by item** (Than / Lot / Carton · Quality · Grade · Meters or Pieces · Source · Date · Days in stock · Status: In stock / At processor / Sold awaiting dispatch / Dispatched / Returned). A fifth tab, **Where-Is**, shows one row per quality with a column for each stage, so the owner sees the whole picture on one line:

| Quality | Grey in factory | Grey at printers | Printed in factory | Printed at packers | Packed (pcs) | Fents | Sold awaiting dispatch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Q-01 | 4,500 m (45 thans) | 0 | 280 m (PL-0001 100 m, PL-0002 174 m A + 6 m B) | 0 | 78 pcs (195 m) | 4 m | 0 |

## 4.5 Waste Stock and Waste Disposal (switch)

**Purpose (change 5).** Waste is always recorded, but the factory decides what happens to it. Not every factory sells waste: some reuse it, give it away, throw it away or return it to the job-work client.

**Waste types** (list in 8.7): Sizing waste · Bana waste · Beam-end yarn · Loom sweep (jhoot) · Processing loss (non-physical) · Cloth cut / rag. Each type has a default action set by the Owner.

### Waste Disposal entry

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Disposal No | Auto-no. | | WD-006 | |
| Date | Date | | | |
| Waste Type | Dropdown (Waste Types) | | Bana waste | |
| Owner | Default (Own) | Client waste can only be **Returned to client** or written off with a reason | Own | |
| Quantity (lbs) | Input | | 23 | **−23 lbs** Waste |
| Action | Dropdown: **Sell** · **Reuse** · **Give away (free)** · **Write off (thrown)** · **Return to client** | | Sell | see below |
| Buyer / Receiver | Dropdown (Parties) | For Sell, Give away, Return | Example Waste Dealer | |
| Rate / Amount | Input / Calc | Only for Sell | 40 → 920 | Creates an **Other Sale** (5.6) with Dispatch Gatepass |
| Reuse into | Dropdown (Bana store lot / Other) | For Reuse (e.g. clean beam-end yarn used as bana) | | + lbs to that lot |
| Reason | Input (required for Give away and Write off) | | | Audit |

**When the switch is off:** every wastage is calculated as normal and immediately written off with reason "Waste tracking off" (one automatic Disposal entry per source entry). Reports still show how much waste was made; balances still add up.

## 4.6 Than Tools: Regrade, Split, Fent (NEW)

| Tool | What it does | Rule |
| --- | --- | --- |
| **Regrade** | Changes a than's grade after re-inspection (A → B) | Reason required; contract earnings adjust if the rate card pays by grade (adjustment line in the Worker Ledger) |
| **Split** | Cuts one than into two or more (e.g. sell 60 m of a 100 m than, or send 40 m to printing) | New than numbers TH-0501-1, TH-0501-2; meters must add up to the original (a cut loss can be typed) |
| **Mark as Fent / Rag** | Moves a short or damaged piece to Fent stock | Meters move, cost moves with them |

## 4.7 Yarn Use Change (NEW)

Moves yarn between Tana store and Bana store (e.g. a bana lot is good enough to send for sizing). Fields: date, lot, lbs, from use, to use, reason. Stock moves; lot keeps its cost and history.

## 4.8 Stock Adjustment (Owner only)

For counting differences found in a physical check, at any place: Tana, Bana, Grey, Printed, Packed, Fents, Waste, At processor (after agreeing a statement with the processor). Fields: place, item, system quantity, counted quantity, difference (counted − system), reason (required), approved by (Owner). Every adjustment is a movement with source "Adjustment" and appears in the Integrity Check as an explained difference.

## 4.9 Opening Stock (go-live) (NEW)

**Purpose.** On the day StockFlow starts, the factory already has yarn, beams on looms, cloth, cloth at printers, waste, money owed, and worker advances. v2 had no way to enter these.

One **Opening Balances wizard**, Owner only, used once (and re-openable until the first month is locked):

1. Yarn lots (lot, count, use, owner, lbs, cost per lb).
2. Beams (ready and on loom, with meters left and loom).
3. Cloth by stage: grey thans, printed lots, packed lots, fents, cloth at each processor (as open issues).
4. Waste by type.
5. Party opening balances (already in Parties) and open bills / invoices with their dates and due dates.
6. Cash and bank opening balances.
7. Worker opening balances (advance outstanding or wages owed), per worker. Every line is a movement with source "Opening" dated the go-live date.

## 4.10 Stock Movement History

Read-only list of every movement: Date · Place · Item (lot / beam / than / processed lot) · Quality · Owner · + / − · Unit · Source · Reference · User. Sources: Bora, Purchase Return, Sizing In, Sizing Out, Beam Receipt, Beam Load, Beam Transfer, Beam Finish, Production, Bana Issue, Doffing, Process Issue, Process Receipt, In-house Packing, Unpack, Regrade, Split, Use Change, Sale, Dispatch, Return, Delivery, Waste Disposal, Adjustment, Opening. Clicking a reference opens its Detail View.

---

# Part 9. Sales module (with Dispatch Gatepass)

```
5. Sales
├── 5.1 Sales Invoice ............ grey / printed / packed sold → buyer owes us; goods "Sold, awaiting disp…
├── 5.2 Dispatch Gatepass ........ vehicle loaded and ready to leave → goods leave stock; THE ONLY GATEPASS
├── 5.3 Gatepass Register ........ every dispatch gatepass, still-to-leave list
├── 5.4 Sales Return ............. goods back → stock + to the right stage, buyer owes less
├── 5.5 Job Work Delivery & Bill . client cloth back + conversion fee (with gatepass)
└── 5.6 Other Sales .............. waste, surplus yarn, fents (with gatepass)
```

Payments from buyers are recorded in Finance → 6.4 Receive Payment.

## 5.1 Sales Invoice (Grey / Printed / Packed)

**Purpose.** Sell cloth in any of its three forms and record what the buyer owes. One invoice can have lines of different forms (e.g. 900 m grey and 78 packed pieces). **Who uses it.** Manager or Owner.

### Screen layout

```
┌ Sales Invoice ──────────────────────────────────────────────────────────────────────┐
│ Invoice No: SA-0033 Date: [20-12-2026] Buyer: [Example Textiles ▼]                   │
│ Credit Limit: 300,000   Current Balance: 0   Available: 300,000                      │
├ Lines ──────────────────────────────────────────────────────────────────────────────┤
│ Type    │ Quality / Design │ Grade │ Items                │ Qty     │ Unit │ Rate │ Amount                           │
│ Grey    │ Q-01             │ A     │ TH-0506…0510, 0511… │ 900      │ m    │ 200 │ 180,000                           │
│ Packed │ Q-01 D-214 Blue │ A       │ PK-0001 (78 pcs)     │ 78      │ pcs │ 950 │ 74,100                             │
├──────────────────────────────────────────────────────────────────────────────────────┤
│ Discount [0] Freight [0] Invoice Total: 254,100                                       │
│ Received Now [0] Into [Cash ▼] Balance Due 254,100 Due 19-01-2027                      │
│ Dispatch: [● Later, on Dispatch Gatepass] [○ Buyer collects now]      [Save] [Print] │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### Header fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Invoice No | Auto-no. | | SA-0033 | Ledger reference |
| Date | Date | | 20-12-2026 | Sales This Month |
| Buyer | Dropdown (Parties: Buyer) | | Example Textiles | Ledger; receivables |
| Credit Limit / Current Balance / Available Credit | Linked / Calc | Limit − Balance | 300,000 / 0 / 300,000 | Credit check (switch) |
| Delivery Address | Default (Party), editable | Where the goods go | | Gatepass |

### Line fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sale Type | Dropdown (Grey / Printed / Packed / Fent) | Which stock the line sells from. Printed and Packed need the Processing switch | Grey | Stock place |
| Quality | Dropdown (qualities in stock of that type) | | Q-01 | |
| Design / Colour | Dropdown (Printed / Packed only) | | D-214 Blue | |
| Grade | Dropdown | | A | |
| Items | Multi-select: thans (grey), printed lots / rolls (printed, part of a lot allowed), packed lots / cartons (packed, part allowed), fent lots | Exactly what is being sold | TH-0506…0514 | Items status Sold |
| Quantity | Calc (Σ items) or Input (for part lots) | | 900 | |
| Unit | Linked | m for grey and printed; pcs / packs / cartons for packed | m | |
| Rate | Default (Quality / Design: standard rate for that type) | | 200 | |
| Amount | Calc | Quantity × Rate | 180,000 | |

### Footer fields

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Discount / Freight / Other Charges | Input | | 0 | |
| Invoice Total | Calc | Σ Amount − Discount + Freight + Other | 254,100 | Ledger Debit; Receivables |
| Credit Days / Due Date | Linked / Calc | Date + Credit Days | 30 / 19-01-2027 | Receivables |
| Received Now / Into Account | Input / Dropdown | | 0 | Receive Payment |
| Balance Due | Calc | Invoice Total − Received Now | 254,100 | They Owe Us |
| Invoice Status | System | Unpaid / Partly Paid / Paid / Overdue | Unpaid | |
| **Dispatch Status** | System | Not dispatched / Partly dispatched / Dispatched | Not dispatched | Awaiting Dispatch card |
| Dispatch Method | Dropdown: Later on Dispatch Gatepass (default) · Buyer collects now | "Collects now" opens the gatepass straight after save | Later | |
| Cost of Goods / Gross Profit | Calc (view_costs_profit) | Σ item cost; Total − Cost | 236,994 + 60,783 = 297,777; −43,677 | Profit report |
| Notes / Folding / Receipt | Input / Photo | | | |

### Credit limit check (switch: Credit limits)

New Balance = Current Balance + Invoice Total − Received Now. ≤ limit: save. Over limit + party setting **Warn**: yellow message, Save anyway. Over limit + **Block**: Save disabled; only a user with **Override Credit Limit** (Owner) can approve with a reason (audited). Overdue more than N days (party value; Settings value if the party has none): same rule. Credit Limit = 0 means cash only.

### After Submit

1. Items marked **Sold**, linked to SA-0033. Stock moves from Grey / Printed / Packed to **Sold, awaiting dispatch** (still physically in the factory, no longer ours to sell).
2. Ledger Debit to buyer; Receivables; They Owe Us; Sales This Month by type.
3. Received Now > 0 → Receive Payment allocated to this invoice.
4. **No gatepass yet.** The invoice appears in **Awaiting Dispatch** until a Dispatch Gatepass sends its goods out.
5. Audit Log.

**Checks:** block if no lines; an item not In stock; Rate ≤ 0; quantity more than the item holds; credit check.

## 5.2 Dispatch Gatepass (the only gatepass in StockFlow)

**Purpose (change 1).** When a vehicle has been loaded with goods a client has bought, and is ready to leave for the client, the gatepass is made. It is the factory's record of what physically left, in which vehicle, for whom, and who checked it. **Who uses it.** Manager or Guard (custom role).

```
┌ Dispatch Gatepass ─ GP-0205 ─────────────────────────────────────────────────┐
│ Date/Time [20-12-2026 16:40] Vehicle [LES-9012] Driver [Imtiaz] [0300-…]      │
│ Transporter [Example Goods Transport ▼] Bilty / LR No [BT-5531]               │
├ Loaded on this vehicle ──────────────────────────────────────────────────────┤
│ SA-0033 Example Textiles │ Grey Q-01 A     │ 9 thans │ 900 m ☑ all           │
│ SA-0033 Example Textiles │ Packed D-214    │ 1 carton │ 78 pcs ☑ all         │
│ Total: 9 thans, 1 carton, 900 m, 78 pcs        Bales/packages [10]           │
├──────────────────────────────────────────────────────────────────────────────┤
│ Loaded by [Rafiq] Checked by guard1 ☐ Left gate at [ : ]           [Save]    │
└──────────────────────────────────────────────────────────────────────────────┘
```

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Gatepass No | Auto-no. | One series | GP-0205 | Register |
| Date and Time | System (editable date) | When loading was completed | 20-12-2026 16:40 | |
| Invoices | Multi-select (invoices Not / Partly dispatched; also Job Work Deliveries and Other Sales) | One vehicle can carry several invoices, even for different buyers | SA-0033 | Dispatch status |
| Items Loaded | Multi-select per invoice (default: all undispatched items) | One invoice can go in several vehicles | 9 thans, 1 carton | Items Dispatched |
| Quantities | Calc | Σ meters, pieces, thans, cartons | 900 m, 78 pcs | Shown and printed |
| Packages / Bales | Input | Number of packages on the vehicle | 10 | Print |
| Party / Delivery Address | Linked (Invoice) | | Example Textiles | Print |
| Vehicle No | Input (required) | | LES-9012 | Register |
| Driver Name, Phone, CNIC | Input | | Imtiaz | Register |
| Transporter, Bilty / LR No | Dropdown (Parties: Transporter), Input | | BT-5531 | Freight tracking |
| Loaded By | Dropdown (Employees) | | Rafiq | |
| Checked By | System (logged-in user) | | guard1 | Audit |
| Left Gate | Checkbox + time | Guard confirms the vehicle left | 16:55 | Pending Exits |
| Photo | Photo (optional) | Loaded vehicle / signed copy | | |

**After Submit:** items move from Sold, awaiting dispatch to **Dispatched** (out of stock). Invoice dispatch status updates. When Left Gate is ticked, the gatepass is complete; until then it shows in **Pending Exits**.

**Checks:** block an item already dispatched; block a gatepass with no items; block Left Gate before Save; warn if an invoice has been awaiting dispatch more than 3 days (setting).

**Cancelling a gatepass** (vehicle did not leave, wrong items): items go back to "Sold, awaiting dispatch". Not allowed after Left Gate unless the Owner cancels with a reason (goods came back to the gate).

**When the Dispatch Gatepass switch is off:** goods are treated as dispatched when the invoice is saved; Vehicle No and Driver appear on the invoice instead.

**What no longer has a gatepass (change 1):** Bora Entry, Purchase Return, Sizing Input / Output, Direct Beam Receipt, Process Issue / Receipt, Sales Return, manual "repair part" passes. Each keeps Vehicle No and Driver fields and prints its own challan, so the transport record is not lost (see Part 20, question 1).

## 5.3 Gatepass Register

List of all dispatch gatepasses: date, time, number, vehicle, driver, party, invoices, quantities, left gate time, checked by. Filters: date, party, vehicle, not yet left gate, invoice. Row → Detail View. Printable daily gate report.

## 5.4 Sales Return

**Purpose.** A buyer sends goods back. They return to the same stage they were sold from.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Return No | Auto-no. | | SR-002 | |
| Date | Date | | | |
| Against Invoice | Dropdown (buyer's invoices with dispatched items) | | SA-0033 | |
| Buyer, Rates | Linked | | | |
| Items Returned | Multi-select (dispatched items on that invoice; part quantity allowed for lots) | | TH-0509 | Status Returned → In stock |
| Quantity / Unit | Calc | | 100 m | +100 m to the item's stage (Grey / Printed / Packed) |
| Return Grade | Dropdown | Grade after re-check | B | Stock by grade |
| Return Amount | Calc | Quantity × invoice rate (less a share of discount) | 20,000 | Ledger Credit; invoice balance −20,000 |
| Reason | Dropdown + Input (required) | Weaving fault / Print fault / Short length / Wrong item / Other | Weaving fault | Quality report |
| Charge to weaver? | Checkbox (only for weaving faults on grey, setting) | Recover from the contract weaver who made the than | | Worker Ledger deduction |
| Vehicle No / Driver | Input (optional) | | | No gatepass |

If the invoice is already paid in full, the return amount becomes an **advance from buyer** (used on the next invoice) or is **refunded** through Make Payment (user chooses). Items not yet dispatched are not "returned": the invoice is edited or cancelled instead.

## 5.5 Job Work Delivery and Conversion Bill (switch)

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Delivery No | Auto-no. | | JD-015 | |
| Date | Date | | | |
| Job Work Order | Dropdown (open orders) | | JW-007 | |
| Client, Quality, Conversion Rate, Basis | Linked | | 0.30 per pick per meter | |
| Thans | Multi-select (thans Owner = client) | | 10 thans | Sold awaiting dispatch (client) |
| Total Meters | Calc | | 1,000 | |
| Picks | Calc | Meters × PPI (× 1.0936 if per yard) | 68,000 | |
| Conversion Amount | Calc | Picks × Rate | 20,400 | Ledger Debit; Receivables |
| Processing charges | Calc (if the client's cloth was printed / packed by us) | Processor bills + margin, as agreed | | Added to bill |
| Due Date | Calc | | | |

Dispatched on a **Dispatch Gatepass**, like a sale.

## 5.6 Other Sales (waste, surplus yarn, fents)

Same layout as Sales Invoice, with Sale Type = **Waste** (lbs, by waste type), **Yarn** (lot, lbs) or **Fent** (meters). Yarn sale reduces the lot; waste sale reduces Waste stock and is created automatically by a Waste Disposal with action Sell. Dispatched on a Dispatch Gatepass.

---

# Part 10. Finance module

```
6. Finance
├── 6.1 Payables (What We Owe) ........ supplier, sizing, printer, packer and purchase bills
├── 6.2 Make Payment .................. pay a party, full or part
├── 6.3 Receivables (What They Owe) ... sales invoices, conversion bills, other sales
├── 6.4 Receive Payment ............... money from a buyer, full or part
├── 6.5 Party Ledger .................. statement (khata) of one party
├── 6.6 Cheque Register ............... cheques given and received (switch)
├── 6.7 Cash and Bank Book ............ money in and out of each account
├── 6.8 Daily Expenses ................ electricity, tea, diesel, repairs, packing material ...
└── 6.9 Monthly Cost Sheet ............ cost per meter, by stage
```

Worker salaries, contract earnings and advances moved to **Part 11, Workers and Payroll**. Their payments still go through the Cash and Bank Book.

## 10.0 Finance in plain words

1. **A bill is a promise to pay; a payment is the money moving.** Yarn on credit creates a bill; paying it later creates a payment that reduces the bill's balance.
2. **Partial payment.** Buy for Rs 5,000 on credit → bill Unpaid, balance 5,000. Pay 2,500 → Partly Paid, 2,500. Pay 2,500 → Paid. Every card and report updates on save. Same in reverse for buyers.
3. **Allocation.** One payment is split across bills, oldest first by default; the user can tick bills by hand; money left over is kept as an advance and used on the next bill.
4. **Status.** Unpaid (Paid = 0) · Partly Paid (0 < Paid < Total) · Paid · **Overdue** tag (Balance > 0 and today > Due Date).
5. **Credit limit and credit days.** Buyers: most they may owe and days to pay; warn or block (switch). Suppliers: the limit they gave us; warn before buying more.
6. **Debit and credit.** Sell → Debit buyer. Buyer pays → Credit buyer. Buy on credit (yarn, sizing, processing) → Credit supplier. Pay supplier → Debit supplier. Balance = Σ Debit − Σ Credit; positive = they owe us.

## 6.1 Payables (What We Owe)

Bills come automatically from Bora Entry, Sizing Output, Direct Beam Receipt (bought beams), **Process Receipt** (printer and packer bills), and from **Purchase Bills** for other credit purchases. Columns: Bill No · Party · Bill Date · Due Date · Total · Paid · Balance · Days Overdue · Status · Pay button. Totals: Total We Owe, Due in 7 days, Overdue.

**Purchase Bill:** Bill No (PB-), Date, **For Month** (default month of Date; fixes v2 PD-09), Supplier, Supplier Invoice No, Expense Head, Description, Amount, Due Date (Date + Credit Days), Photo. After Submit: ledger Credit; Payables; Cost Sheet of For Month.

**Debit notes** (claims against a supplier or processor for short weight, excess loss, defects) appear here as negative lines that reduce what we owe.

## 6.2 Make Payment

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Payment No | Auto-no. | | PAY-0090 | |
| Date | Date | | 30-12-2026 | |
| Party | Dropdown (Parties) | | Example Cotton Mills | Ledger |
| We Owe This Party | Calc | −(Σ Debit − Σ Credit) | 300,000 | |
| Amount Paying | Input | Can be partial | 200,000 | Ledger Debit; money out |
| From Account / Mode | Dropdown / Dropdown (Cash, Bank transfer, Cheque, Online) | | Meezan Bank, transfer | Cash and Bank Book |
| Cheque No, Cheque Date | Input (if Cheque) | | | Cheque Register, Pending |
| Reference | Input | | IBFT 55412 | |
| Bill rows: Pay | Input (oldest first) | | 200,000 → BE-0045 | Bill Paid, Status |
| Allocated / Unallocated (Advance) | Calc | Σ rows; Amount − Allocated | 200,000 / 0 | Advance to party |
| Balance After | Calc | We Owe − Amount | 100,000 | |
| Notes, Receipt | Input, Photo | | | |

**Checks:** block Amount ≤ 0; block Allocated > Amount; warn if account goes below 0; warn if paying more than owed (extra becomes advance).

## 6.3 Receivables and 6.4 Receive Payment

**Receivables:** Invoice No · Party · Date · Due Date · Total · Received · Balance · Days Overdue · Status · Credit Limit · % of limit used · Receive button. Sources: Sales Invoices (all types), Conversion Bills, Other Sales.

**Receive Payment** mirrors Make Payment: Receipt No (RCV-), Date, Party, They Owe Us, Amount Received (partial allowed), Into Account, Mode, cheque details (Cheque No, Date, Bank), invoice rows (oldest first), Allocated, Advance from Party, Balance After. Cash and transfers go into the account at once; **a cheque goes in only when marked Cleared** in 6.6, into the Deposited To account (fixes PD-18).

## 6.5 Party Ledger

Statement for any date range: Date · Type (Opening, Yarn bill, Sizing bill, Processing bill, Purchase bill, Debit note, Purchase return, Sales invoice, Sales return, Conversion bill, Other sale, Payment made, Payment received, Cheque bounced, Adjustment) · Reference (opens Detail View) · Description · Debit · Credit · Balance · Dr/Cr. Header: opening balance, credit limit, credit days, available credit, advance held. Printable / PDF / share. **Manual ledger entry** (Owner / Accountant): date, party, debit or credit, amount, reason (required), audited.

## 6.6 Cheque Register (switch)

Cheque No · Direction (Received / Issued) · Party · Bank · Amount · Cheque Date · Status (Pending, Deposited, Cleared, Bounced, Cancelled) · Status Date · Deposited To · Days to Cheque Date. Cleared received → money in to Deposited To; cleared issued → money out; bounced received → ledger Debit back to party (they owe again), optional bounce charge; bounced issued → ledger Credit back.

## 6.7 Cash and Bank Book

Per account: Date · Source (Payment, Receipt, Expense, Salary, Contract pay, Advance, Transfer, Cheque cleared) · Reference · Party / Head / Worker · Money In · Money Out · Balance (Previous + In − Out). **Account Transfer** form; **Daily Cash Closing**: expected closing vs counted cash, difference logged.

## 6.8 Daily Expenses

Grid entry per day: Expense No (EX-), Date, **For Month**, Head, Description, Paid To, Amount, Paid From (account or **On credit** → Payables), Loom (optional), Bill Photo, Day Total. After Submit: money out or bill; Cost Sheet of For Month; Expenses This Month. **Checks:** block Amount ≤ 0; large expense above Settings limit by a Manager → **Pending approval** state until the Owner approves (fixes PD-17); approved expenses post, rejected ones are cancelled with reason.

Suggested heads: Electricity · Gas · Generator diesel · Rent · Repairs and spare parts · Starch / chemicals · **Packing material** · Transport and freight · Loading / unloading labour · Tea and mess · Telephone and internet · Office · Bank charges · Taxes and fees · Other.

## 6.9 Monthly Cost Sheet (Cost per Meter)

**Purpose.** "This month we made 3,000 meters. What did each meter cost?" Built automatically. v3 adds **contract earnings** (by doffing date) and a **processing section** so printed and packed costs are known.

### Example: December 2026, 3,000 meters of Q-01

| Line | Comes from | How it is worked out | Rs |
| --- | --- | --- | --- |
| Meters produced | Doffing | Σ doffed meters in the month (own) | 3,000 m |
| Tana yarn used | Production / beam finish + lot costs | Σ tana used (lbs) × cost per lb = 693.4 × 300 | 208,020 |
| Bana yarn used | Doffing + beam finish + lot costs | Σ bana consumed and wasted (lbs) × cost per lb = 603.2 × 300 | 180,960 |
| Sizing | Sizing bills spread by beam meters used | 3 beams' worth × 20,000 | 60,000 |
| Weaving labour (contract) | 7.4 Contract Earnings by doffing date | 3,000 m × Rs 20 | 60,000 |
| Staff salaries | 7.6 earned salaries of the month | | 90,000 |
| Electricity | 6.8 | | 120,000 |
| Rent | 6.8 | | 50,000 |
| Other expenses | 6.8, all other heads | | 21,000 |
| **Total weaving cost** | | Σ lines above | **789,980** |
| **Grey cost per meter** | | 789,980 ÷ 3,000 | **263.33** |
| Yarn cost per meter | | (208,020 + 180,960) ÷ 3,000 | 129.66 |
| Conversion cost per meter | | (789,980 − 388,980) ÷ 3,000 | 133.67 |

(The tana and bana lbs in the example are recipe figures including 3% wastage; the real sheet uses actual movements, PD-03.)

**Processing section** (same month):

| Line | How it is worked out | Rs |
| --- | --- | --- |
| Grey sent to printing | 500 m × 263.33 | 131,663 |
| Printing charges | 480 m × 30 | 14,400 |
| **Printed cost per meter** | (131,663 + 14,400) ÷ 480 | **304.30** |
| Printed sent to packing | 200 m × 304.30 | 60,860 |
| Packing charges | 78 pcs × 15 | 1,170 |
| **Packed cost** | 62,030 ÷ 199 m (195 m in pieces + 4 m fents) = 311.71 per m → **779.27 per piece** (2.5 m) | |

### What the screen shows

```
┌ Monthly Cost Sheet ─ [December 2026 ▼] ────────────────────────────────────┐
│ This month you made 3,000 meters of cloth.                                  │
│ Total cost: Rs 789,980     Grey cost per meter: Rs 263.33                   │
│ Printed: Rs 304.30 per m    Packed: Rs 779.27 per piece                     │
│                                                                             │
│ Where the money went                Rs        per meter    share            │
│ Yarn (tana + bana)             388,980         129.66       49%             │
│ Electricity                    120,000          40.00       15%             │
│ Staff salaries                  90,000          30.00       11%             │
│ Sizing                          60,000          20.00        8%             │
│ Weaving labour (contract)       60,000          20.00        8%             │
│ Rent                            50,000          16.67        6%             │
│ Other expenses                  21,000           7.00        3%             │
│                                                                             │
│ Sales this month: 600,000 (2,800 m @ avg 214.29)                            │
│ Profit estimate: (214.29 − 263.33) × 2,800 = −137,312 ◄ selling below cost │
└─────────────────────────────────────────────────────────────────────────────┘
```

(Last-month and sales figures are illustrative.)

### Fields and formulas

| Field | Type | Formula |
| --- | --- | --- |
| Meters Produced | Calc | Σ doffed meters (own); job-work meters shown separately |
| Yarn Cost | Calc | Σ tana used × cost + Σ bana consumed (incl. bana wastage) × cost |
| Sizing Cost | Calc | Σ (tana meters used ÷ beam length × beam's sizing charge) |
| Weaving Labour | Calc | Σ contract earnings (all jobs on per-meter basis) with **doffing date** in the month |
| Salaries | Calc | Σ earned salaries of the month (7.6) |
| Expense Heads | Calc | Σ expenses and purchase bills with **For Month** = month |
| Grey Cost per Meter | Calc | Total weaving cost ÷ Meters produced |
| Cost per Meter by Quality | Calc | Yarn and sizing per quality; other costs shared by meters or by picks (Settings) |
| Printed / Packed Cost | Calc | F-46 per processed lot; month average shown |
| Other Income | Calc | Conversion income + waste and other sales |
| Sales by Type | Calc | Σ invoices − returns for Grey, Printed, Packed |
| Cost of Goods Sold | Calc | Σ item cost of dispatched sales |
| Profit Estimate | Calc | Sales − Cost of goods sold + Other income |
| Lock Month | Button (Owner, switch) | Freezes the month; than costs become final; processed lot costs recalculated from final grey cost |

---

# Part 11. Workers and Payroll module (NEW)

**Why (change 2).** The factory has two kinds of workers:

| | Salary-based (tankhwah dar) | Contract-based (theke pe kaam) |
| --- | --- | --- |
| Who, usually | Supervisor, guard, store keeper, fitter, accountant, manager, helper | Weavers, and any worker paid by work done (packers per piece, knotters per beam) |
| How pay is worked out | Fixed monthly salary × days present, plus overtime and bonus. **Not linked to loom output** | **Meters of cloth produced × rate for the quality (and grade) of that cloth.** Worked out when the cloth is taken off the loom and measured (Doffing) |
| When it is earned | Every working day, posted monthly on the Salary Sheet | At each Doffing (than entry), automatically |
| When it is paid | Monthly (or as advances during the month) | Any day: weekly, fortnightly, or when the worker asks; the software shows what is due |

Both kinds can take **advances**. Every advance, earning, deduction and payment is kept in the worker's **ledger (khata)**, so the software always knows how much we owe the worker, or how much the worker owes us.

```
7. Workers and Payroll
├── 7.1 Employees ................. add salary and contract workers
├── 7.2 Contract Rate Card ........ rate per meter by quality, grade, loom type, job (with dates)
├── 7.3 Attendance ................ present / absent / leave (switch)
├── 7.4 Contract Earnings ......... created automatically by Doffing; adjustments
├── 7.5 Advances and Loans ........ money given ahead of pay, with recovery plan
├── 7.6 Salary Sheet .............. monthly, for salary workers
├── 7.7 Contract Pay Sheet ........ any period, for contract workers (batch payment)
├── 7.8 Pay Worker ................ pay one worker any day: shows earned − advance = net
└── 7.9 Worker Ledger ............. full khata of one worker
```

**Privacy.** Payroll screens need the **View Salaries** permission (Owner and Accountant by default). Managers can see a worker's name, job and loom, but not pay, unless the Owner allows it in Field Visibility.

## 7.0 Worked example: advance 2,000, earned 10,000, pay 8,000

Akram is a contract weaver on looms L-07 and L-08 (morning shift). Rate for Q-01, grade A: Rs 20 per meter.

| Day | What happens | Entry | Worker Ledger line | Akram's balance |
| --- | --- | --- | --- | --- |
| Mon 14-12 | Akram asks for Rs 2,000 advance; paid in cash | Advance ADV-021 | Advance −2,000 | **−2,000** (he owes us) |
| Tue 15-12 to Fri 18-12 | Thans doffed on L-07 and L-08; Akram's share totals 500 m of Q-01 grade A | Doffing TH-0521…TH-0530 | Earned +10,000 (500 m × 20), one line per than | **+8,000** (we owe him) |
| Fri 18-12 | Akram is paid | Pay Worker PW-0102 | Paid −8,000 | **0** |

What the Pay Worker screen shows on Friday:

```
┌ Pay Worker ─ PW-0102 ─ Akram (Contract weaver, E-007) ─────────────────────────┐
│ Unpaid earnings since last payment (15-12 to 18-12)                             │
│   10 thans · 500 m · Q-01 A @ 20 ...................................... 10,000 │
│ Earning adjustments ...................................................       0 │
│ Advances outstanding (ADV-021, 14-12) ................................. −2,000 │
│ Other deductions ......................................................       0 │
│ ─────────────────────────────────────────────────────────────────────────────── │
│ NET PAYABLE NOW .......................................................   8,000 │
│ Pay [8,000]   From [Cash ▼]   ☐ Print pay slip (English / Urdu)       [Save]    │
│ If you pay less than 8,000, the rest stays as owed to Akram.                    │
│ If you pay more, the extra becomes a new advance.                               │
└─────────────────────────────────────────────────────────────────────────────────┘
```

## 7.1 Employees

**Purpose.** Add and manage every worker. The user chooses the **Pay Type**, which decides which fields show.

| Field | Type | What it means | Example | Used by |
| --- | --- | --- | --- | --- |
| Employee Code | Auto-no. | | E-007 | Everywhere |
| Name, Father's Name | Input | | Akram, s/o Bashir | |
| CNIC, Phone, Address | Input | | | Pay slip, records |
| Photo | Photo (optional) | | | Identification |
| Job | Dropdown (Weaver, Helper, Fitter / Knotter, Packer, Supervisor, Guard, Store Keeper, Manager, Accountant, Driver, Other) | | Weaver | Rate card lookup |
| **Pay Type** | Dropdown (Salary / Contract) | Required. Salary = fixed monthly; Contract = paid by output | Contract | Decides 7.6 or 7.4 / 7.7 |
| Monthly Salary | Input (Salary only) | | 40,000 | Salary Sheet |
| Working Days per Month | Default (Settings: 30) (Salary only) | | 30 | Salary Sheet |
| Overtime Rate Factor | Default (Settings: 1.0) (Salary only) | Multiplier for overtime pay (fixes PD-20) | 1.0 | Salary Sheet |
| Contract Basis | Linked (Rate Card for this job) (Contract only) | Per meter of cloth / per piece packed / per beam fitted / per day | Per meter of cloth | Earnings |
| Personal Rate Override | Input (Contract only, optional, Owner only) | A special rate for this worker instead of the rate card | — | Earnings |
| Default Looms and Shift | Multi-select (Looms), Dropdown (Shifts) (weavers) | Looms the worker runs | L-07, L-08 · Morning | Doffing split |
| Pay Cycle | Dropdown (Weekly / Fortnightly / Monthly / On demand) | When this worker is normally paid | Weekly | Pay sheet suggestions |
| Pay type history | System | Every change of pay type or salary with the effective date | Contract since 01-12-2026 | Pro-rata |
| Joining Date, Leaving Date | Date | | 01-12-2026 | Pro-rata; final settlement |
| Opening Balance | Input (go-live only) | Advance outstanding or wages owed on go-live day | −1,500 (owes us) | Worker Ledger |
| Current Balance | Calc | Σ earned − Σ advances − Σ paid − Σ deductions | 0 | Shown |
| Linked App User | Dropdown (Users) | | | |
| Active | Checkbox | Inactive workers leave dropdowns; never deleted | Yes | |

**Checks:** a worker has exactly one pay type on any date; changing pay type asks for an effective date and closes the old one (salary paid pro-rata to the day before). A worker with a non-zero balance cannot be made inactive until the **Final Settlement** (7.8) is done.

## 7.2 Contract Rate Card (switch: Contract pay)

**Purpose.** One place for all piece rates. Rates change over time, so each rate has dates; old earnings keep their old rate.

| Field | Type | What it means | Example |
| --- | --- | --- | --- |
| Rate No | Auto-no. | | RC-0004 |
| Job | Dropdown (Jobs) | Who the rate is for | Weaver |
| Basis | Dropdown (Per meter of cloth / Per piece packed / Per beam fitted / Per day) | | Per meter of cloth |
| Quality | Dropdown (Quality Master, or "All qualities") | | Q-01 |
| Grade | Dropdown (A / B / Rag / Fent, or "All grades") | Lower or zero rate for faulty cloth | A |
| Loom Type | Dropdown (or "All") | Air jet cloth is often paid differently | All |
| Rate (Rs) | Input | | 20.00 per meter |
| Effective From / To | Date | | 01-12-2026 / — |
| Notes | Input | | |

**Lookup rule:** the most specific matching row valid on the earning date wins (Quality + Grade + Loom type beats Quality + Grade, which beats Quality, which beats "All"). If no row matches, Doffing blocks and names the missing rate.

Example rows: Weaver · Q-01 · A · 20.00 · Weaver · Q-01 · B · 15.00 · Weaver · Q-01 · Rag · 0.00 · Packer · per piece · All · 15.00 · Knotter · per beam · All · 300.00. Changing a rate never rewrites old earnings. A rate correction for a past period is done by an **Earning Adjustment** (7.4) with a reason.

## 7.3 Attendance (switch)

Daily grid for salary workers (and optionally contract workers, for record only): Date · Employee · Status (Present / Absent / Leave / Half day / Holiday) · In time / Out time (optional) · Overtime hours. Feeds Days Present and Overtime on the Salary Sheet. When off, Days Present is typed on the Salary Sheet. Contract workers' pay never depends on attendance.

## 7.4 Contract Earnings

**Purpose.** A read-only list of every earning line, created automatically:

| Source | Basis | Example |
| --- | --- | --- |
| Doffing (2.8) | Per meter of cloth: than meters × share × rate | TH-0521, Akram, 55 m × 20 = 1,100 |
| In-house Packing (3.3) | Per piece packed: pieces × rate | IP-0004, Bilal, 78 × 15 = 1,170 |
| Beam Loading (2.6) | Per beam fitted: 1 × rate | BL-0033, Rafiq (if contract), 300 |
| Daily Production / Attendance | Per day: days × rate | |

Columns: Date · Worker · Source entry (opens Detail View) · Quality · Grade · Quantity · Rate · Amount · Paid? (on which payment).

**Earning Adjustment** (form): Worker, Date, Amount (+ or −), Reason (required), linked entry (optional). Created automatically when a than is edited, cancelled or regraded after its earning was posted, or when a sales return is charged to the weaver; created by hand for rate corrections or bonuses. Owner or Accountant only.

**Rule:** an earning is never edited once posted; it is corrected only by an adjustment, so paid amounts always match the history.

## 7.5 Advances and Loans

**Purpose.** Record money given to a worker before it is earned. v2 had advances only for deduction from salary; v3 makes it work for both pay types and shows it on every payment.

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Advance No | Auto-no. | | ADV-021 | |
| Date | Date | | 14-12-2026 | |
| Employee | Dropdown (Employees) | | Akram | |
| Type | Dropdown (Advance = against coming pay / Loan = larger, repaid in instalments) | | Advance | |
| Amount | Input | | 2,000 | Worker Ledger −2,000; cash money out |
| Paid From | Dropdown (Accounts) | | Cash | Cash and Bank Book |
| Recovery Plan | Dropdown (Full at next pay / Fixed instalment per pay / Manual) | Default: Full for Advance, Instalment for Loan | Full at next pay | Suggested deduction |
| Instalment | Input (if Fixed instalment) | | 5,000 | Salary Sheet / Pay Worker |
| Recovered | Calc | Σ amounts set against this advance by payments | 2,000 | |
| Outstanding | Calc | Amount − Recovered | 0 | Pay screens |
| Status | System | Open / Recovered / Written off | Recovered | |
| Reason / Notes | Input | | Family need | |
| Approved By | System (Owner approval above Settings limit, e.g. Rs 20,000 or more than X days of earnings) | | | Audit |

**Checks:** warn if the worker already has advances outstanding above a limit (Settings); warn if the advance is more than the worker's average earnings for the pay cycle; block if the worker is inactive. An advance is **not an expense** (it comes back through earnings), so it does not go to the Cost Sheet. **Write-off** (worker left owing an advance): Owner only, with reason; then it becomes an expense under "Bad debts – workers".

## 7.6 Salary Sheet (monthly, salary workers)

The software makes one row per active salary worker for the month (**Create Salary Sheet**).

| Field | Type | What it means | Formula / example | After Submit, goes to |
| --- | --- | --- | --- | --- |
| Sheet No | Auto-no. | | SAL-2026-12 | |
| Month | Dropdown | | Dec 2026 | Cost Sheet month |
| Employee | Linked | | Rafiq (Fitter) | |
| Monthly Salary | Linked (salary valid in the month; pro-rata if changed mid-month) | | 40,000 | |
| Working Days | Default | | 30 | |
| Days Present | Linked (Attendance) or Input | | 28 | |
| Earned Salary | Calc | Monthly Salary × Days Present ÷ Working Days | 37,333 | Worker Ledger Earned; Cost Sheet |
| Overtime Hours | Linked / Input | | 10 | |
| Overtime Amount | Calc | Hours × (Salary ÷ Working Days ÷ 8) × OT factor | 1,667 | Earned |
| Bonus | Input | | 0 | Earned |
| Gross | Calc | Earned + Overtime + Bonus | 39,000 | |
| Advances Outstanding | Linked (Worker Ledger) | | 20,000 | Shown |
| Advance Deduction | Default (recovery plan instalment, max = Gross) | | 5,000 | Recovers advance |
| Other Deduction | Input (with reason) | | 0 | Worker Ledger deduction |
| Net Salary | Calc | Gross − Advance Deduction − Other | 34,000 | Suggested payment |
| Paid | Input / "Pay all" | | 34,000 | Worker Ledger Paid; money out |
| Paid From | Dropdown (Accounts) | | Cash | |
| Status | System | Unpaid / Partly paid / Paid | Paid | |

**Post Sheet** writes the earnings (Gross) to each Worker Ledger and to the month's Cost Sheet. Paying can happen at once or later (e.g. part on the 1st, rest on the 5th); each payment is a ledger line.

## 7.7 Contract Pay Sheet (any period)

For paying many contract workers at once (e.g. every Saturday). **Create Pay Sheet** for a period lists every contract worker with unpaid earnings:

| Column | Formula / example |
| --- | --- |
| Worker | Akram |
| Meters / Pieces (by quality and grade) | Q-01 A 500 m |
| Earnings in period | Σ earning lines = 10,000 |
| Adjustments | 0 |
| Earlier balance owed to worker | 0 |
| Advances outstanding | 2,000 |
| Suggested deduction | per recovery plan (Full) = 2,000 |
| Other deductions | 0 |
| **Net payable** | Earnings + Adjustments + Earlier owed − Deduction − Other = **8,000** |
| Pay now | 8,000 (editable) |
| Carry forward | Net payable − Pay now = 0 |
| Signature / thumb | printed column for the pay register |

**Minimum wage check** (switch): for a monthly view, warns if a full-month contract worker's earnings are below the Settings minimum (default Rs 40,000). Information only.

## 7.8 Pay Worker (settle one worker, any day)

Shown in 7.0. Fields: Payment No (PW-), Date, Employee, unpaid earnings list, adjustments, advances outstanding, other deductions, **Net Payable** (= the worker's ledger balance, if positive), Pay amount, From account, pay slip print (English / Urdu). After Submit: Worker Ledger Paid; money out; advances marked recovered in date order (oldest first).

**Final Settlement** (button, when a worker leaves): all unpaid earnings, pro-rata salary to the leaving date, outstanding advances; result is either pay the worker or worker owes us (recover, or write off with Owner approval). The worker becomes inactive only after the balance is 0.

## 7.9 Worker Ledger (khata)

| Column | Meaning | Example |
| --- | --- | --- |
| Date | | 14-12-2026 |
| Type | Opening · Earned (than / packing / beam / salary) · Adjustment · Advance · Loan · Paid · Deduction · Write-off | Advance |
| Reference | Source entry (opens Detail View) | ADV-021 |
| Description | | Cash advance |
| Earned (+) | | |
| Given / Paid (−) | | 2,000 |
| Balance | Previous + Earned − Given/Paid | −2,000 |
| Dr / Cr | "We owe worker" if > 0; "Worker owes us" if < 0 | Worker owes us |

Printable in English or Urdu, for the worker to sign. Filters: date range, type.

---

# Part 12. Masters module

```
8. Masters
├── 8.1 Parties (with credit limits)
├── 8.2 Quality Master (cloth recipes, with explanations)
├── 8.3 Looms
├── 8.4 Process Types and Designs (NEW)
├── 8.5 Expense Heads
├── 8.6 Cash and Bank Accounts
└── 8.7 Lists (Shifts, Stop Reasons, Grades, Yarn Types, Units, Waste Types, Jobs)
```

## 8.1 Parties

| Field | Type | What it means | Example |
| --- | --- | --- | --- |
| Party Code | Auto-no. | | P-0012 |
| Party Name, Type (Company / Person) | Input, Dropdown | | Example Textiles |
| Roles | Multi-select (Supplier, Buyer, Sizing Unit, Job Work Client, Printer, Packer, Other Processor, Transporter, Waste Buyer, Other) | Decides which dropdowns show the party | Buyer |
| Contact, Phone, Address, City, NTN / STRN / CNIC | Input | | |
| Opening Balance | Input + They owe us / We owe them | | |
| Credit Limit, Credit Days, Over-limit Action, Block if overdue more than (days) | Input, Input, Dropdown, Input | Party value wins over Settings (fixes PD-12) | 300,000, 30, Block, 60 |
| Default Rates | Input (optional, per type) | Sizing per beam, sale per meter by type, printing per meter, packing per piece, conversion per pick | |
| Delivery Addresses | Input (several) | For gatepass | |
| Current Balance, Available Credit, Cloth Held (processors) | Calc | | |
| Active | Checkbox | Never deleted | Yes |

## 8.2 Quality Master (with explanations, change 4b)

**What a quality is.** A quality is the **recipe** of a cloth. It is written **tana count × bana count / EPI × PPI / width**, e.g. **30×30 / 76×68 / 63"** ("30s tana and bana, 76 ends and 68 picks per inch, 63 inch pana"). In the market it is often said as "76 by 68" or "reed-pick 76/68".

**Related fields shown automatically.** When a quality is chosen on any screen (Sizing Input, Beam Loading, Production, Doffing, Process Issue, Sales Invoice, Rate Card), a **Quality Info panel** opens beside the form with its key fields: name, counts, EPI × PPI, width, total ends, GSM, tana and bana lbs per meter, picks per meter, standard than length, standard rates (grey, printed, packed, conversion), contract rate, and stock at every stage. The user does not need to remember the recipe.

### Fields with English and Urdu help

| Field | Type | What it means (English help) | (Urdu help) اردو وضاحت | Formula / example |
| --- | --- | --- | --- | --- |
| Quality Code | Auto-no. | Short code for this cloth recipe | کپڑے کی اس قسم کا مختصر کوڈ | Q-01 |
| Quality Name | Calc (editable) | Full recipe in the market format | کپڑے کی ترکیب، مارکیٹ کے انداز میں | 30×30 / 76×68 / 63" |
| Tana Count | Input | Thickness of the warp yarn. Higher count = finer, thinner yarn | تانے کے دھاگے کی موٹائی۔ کاؤنٹ جتنا زیادہ، دھاگہ اتنا باریک | 30 |
| Tana Yarn Type | Dropdown | Material of the warp yarn | تانے کے دھاگے کی قسم | Cotton |
| Bana Count | Input | Thickness of the weft yarn | بانے کے دھاگے کی موٹائی | 30 |
| Bana Yarn Type | Dropdown | Material of the weft yarn | بانے کے دھاگے کی قسم | Cotton |
| EPI (Ends per Inch) | Input | Number of tana threads side by side in one inch of cloth width | کپڑے کی چوڑائی کے ایک انچ میں تانے کے کتنے دھاگے ہیں | 76 |
| PPI (Picks per Inch) | Input | Number of bana threads (picks) in one inch of cloth length. One **pick** = one bana thread thrown across the cloth once | کپڑے کی لمبائی کے ایک انچ میں بانے کے کتنے دھاگے (پک) ہیں۔ ایک پک = بانے کا ایک دھاگہ جو ایک بار کپڑے کے آر پار ڈالا جائے | 68 |
| Width (Pana) | Input | Width of the finished grey cloth, in inches | تیار کورے کپڑے کا پنا (چوڑائی) انچ میں | 63 |
| Weave | Dropdown (Plain, Twill, Satin, Dobby, Other) | Pattern in which tana and bana cross | بُنائی کا انداز، جس طرح تانا اور بانا ایک دوسرے کو کراس کرتے ہیں | Plain |
| Reed Count (Reed No.) | Input (optional) | Number of dents (gaps) per inch in the reed (the comb on the loom that spaces the tana) | ریڈ (کنگھی) کے ایک انچ میں کتنے خانے (ڈینٹ) ہیں | 38 |
| Ends per Dent | Input (optional) | Tana threads passed through each dent | ہر خانے میں تانے کے کتنے دھاگے ڈالے گئے ہیں | 2 |
| Selvedge Ends | Input (optional) | Extra tana threads at both edges (kinara) to make strong edges | دونوں کناروں (کنی) پر مضبوطی کے لیے اضافی دھاگے | 48 |
| Total Ends | Calc | All tana threads across the beam | بیم پر تانے کے کل دھاگے | **EPI × Width + Selvedge** = 4,788 (+ 0 in example) |
| Tana Crimp % | Default (Settings: 8) | Extra tana length used because threads go up and down in weaving; beam length is longer than cloth length | بُنائی میں دھاگہ اوپر نیچے ہونے کی وجہ سے تانے کی اضافی لمبائی۔ بیم کی لمبائی کپڑے سے زیادہ ہوتی ہے | 8% → 1,080 m beam = 1,000 m cloth |
| Bana Crimp % | Default (Settings: 5) | Extra bana length; cloth on the loom (reed width) is wider than finished cloth | بانے کی اضافی لمبائی۔ لوم پر کپڑا تیار کپڑے سے زیادہ چوڑا ہوتا ہے | 5% |
| Reed Width (in) | Calc | Width of the tana in the reed, before the cloth narrows | ریڈ پر تانے کی چوڑائی | **Width × (1 + Bana Crimp)** = 66.15 |
| Wastage % | Default (Settings: 3) | Normal yarn loss in sizing and weaving | سائزنگ اور بُنائی میں دھاگے کا عام ضیاع | 3% |
| Tana lbs per meter | Calc | Weight of tana yarn in one meter of cloth | ایک میٹر کپڑے میں تانے کا وزن (پاؤنڈ) | **Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count)** = 0.2244 |
| Bana lbs per meter | Calc | Weight of bana yarn in one meter of cloth | ایک میٹر کپڑے میں بانے کا وزن (پاؤنڈ) | **PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count)** = 0.1952 |
| Yarn per meter incl. wastage | Calc | Total yarn to buy for one meter | ایک میٹر کے لیے کل دھاگہ، ضیاع سمیت | **(Tana + Bana lbs/m) × (1 + Wastage)** = 0.4322 |
| Picks per meter | Calc | Picks in one meter; used for pick-based pay and conversion bills | ایک میٹر میں کل پک | **PPI × 39.37** = 2,677 |
| GSM | Calc | Weight of one square meter of cloth in grams | ایک مربع میٹر کپڑے کا وزن گرام میں | **(Tana + Bana lbs/m) × 453.59 ÷ (Width × 0.0254)** = 119 |
| Standard Than Length (m) | Input | Normal length of one roll | ایک تھان کی معیاری لمبائی | 100 |
| Standard Sale Rate: Grey / Printed / Packed | Input | Default price per meter (grey, printed) and per piece (packed) | کورے، پرنٹڈ اور پیکڈ مال کا معیاری ریٹ | 200 / 280 / 950 |
| Conversion Rate | Input (optional) | Default job-work fee per pick | جاب ورک (کنورژن) کی فیس فی پک | 0.30 |
| Contract Rates | Linked (Rate Card) | Weaver rate per meter for each grade | بُنکر کا فی میٹر ریٹ | A 20 · B 15 |
| Expected Meters per Day (per loom type) | Calc | **RPM × 60 × 24 × target efficiency ÷ picks per meter** | ایک لوم ایک دن میں کتنے میٹر بنا سکتی ہے | 140 rpm → 60.2 |
| Latest Cost per Meter | Calc (view_costs_profit) | From the Cost Sheet | | 263.33 |
| Active | Checkbox | | | Yes |

**Checks:** warn if EPI, PPI or counts are outside normal ranges (EPI 20–200, PPI 20–200, count 6–120); block a duplicate recipe with the same name; block deactivating a quality that has stock.

Formulas follow [My Textile Notes](https://mytextilenotes.blogspot.com/2011/01/how-to-calculate-weight-of-fabric.html) and [Textile School](https://www.textileschool.com/?p=242).

## 8.3 Looms

Loom No · Loom Type (Normal Power Loom, Automatic Loom, Air Jet) · Loom Width (in) · Double beam? · RPM (default by type) · Hall / Shed · Weavers by shift · Efficiency Target % · Max Meters per Hour (**RPM × 60 ÷ (PPI × 39.37)**) · Expected Meters per Day · Status, Current Beam, Current Quality (calc) · Active.

## 8.4 Process Types and Designs (NEW)

**Process Types:** Name (Printing, Packing, Dyeing …) · Input stages allowed (Grey, Printed) · Output stage (Printed, Packed, or a new stage name) · Output unit (m, pcs, packs, cartons, bales) · Allowed loss % · Normal days · Default charge basis · Bill per receipt or per issue · Active.

**Designs:** Design No · Name · Process Type · Colour ways · Sample photo · Standard rate · Active.

**Packing Specs:** Name · Piece length (m) · Pieces per pack · Packs per carton · Material cost per piece.

## 8.5 Expense Heads

Head Name · Group (Fixed / Variable) · Include in Cost per Meter (Yes / No) · Active.

## 8.6 Cash and Bank Accounts

Account Name · Type (Cash / Bank / Mobile wallet) · Bank, Account No, IBAN · Opening Balance and Date · Current Balance (Opening + Σ In − Σ Out) · Active.

## 8.7 Lists

Shifts (name, hours) · Stop Reasons · Grades (A, B, Rag, Fent, with sale-rate % of A) · Yarn Types · Units · Waste Types (with default disposal action) · Jobs (for employees and rate card). All lists: add, rename, deactivate; never delete a used item.

---

# Part 13. Reports module

Every report: date range, filters, totals, export to PDF and Excel, print, and row → Detail View. Reports follow Field Visibility and Feature Control.

| Group | Report | Shows | Key formula |
| --- | --- | --- | --- |
| 9.1 Production | Daily Production | Meters per loom, shift, weaver; efficiency | Meters ÷ Max Meters × 100 |
| | Loom Efficiency | Average per loom and type vs target | Σ Meters ÷ Σ Max Meters |
| | Weaver Performance | Meters, efficiency, B-grade %, earnings | B-grade % = B meters ÷ doffed meters |
| | Stop Analysis | Minutes stopped by reason and loom | Σ Stop Minutes |
| | Beam Report | Per beam: lot, sizing, loom(s), meters woven, thans, tana used vs expected, beam-end yarn | Cloth expected = Length ÷ (1 + crimp) |
| 9.2 Stock | Yarn Stock and Ageing · Beam Stock · Cloth Stock by stage · Where-Is · Stock Value · Movements | | Today − receipt date |
| 9.3 Wastage | Sizing Wastage · Bana Wastage (per beam) · Beam-end Yarn · Waste Disposal by action · Job Work Reconciliation | | (Issued − Expected) ÷ Issued × 100 |
| 9.4 Processing (NEW) | Cloth at Processors (aged) · Issue vs Receipt · Loss % by processor and design · Processor Statement · Processing Cost per Meter | | Loss % = Loss ÷ Sent × 100 |
| 9.5 Finance | Party Balances · Receivable Aging · Payable Aging (0–30, 31–60, 61–90, 90+) · Cheques · Cash and Bank · Expenses by Head · Debit Notes | | Today − Invoice / Due date |
| 9.6 Payroll (NEW) | Worker Balances (owed to / owed by) · Contract Earnings by worker, quality, grade · Salary Register · Advances Outstanding and Ageing · Pay Register (with signature column, English / Urdu) · Minimum Wage Check | | Σ earned − Σ advances − Σ paid |
| 9.7 Cost and Profit | Monthly Cost Sheet · Cost per Meter by Quality · Printed / Packed Cost · Sales by Type, Buyer, Quality · Profit by Month and by Sale Type | | Sales − COGS + Other income |
| Gate | Daily Dispatch Register · Pending Exits · Awaiting Dispatch | | |

---

# Part 14. Admin module

```
10. Admin
├── 10.1 Users
├── 10.2 Roles and Permissions
├── 10.3 Field Visibility ......... NEW
├── 10.4 Feature Control .......... NEW
├── 10.5 Field Help (English / Urdu) NEW
├── 10.6 Audit Log
├── 10.7 Integrity Check .......... NEW
└── 10.8 Settings
```

## 10.1 Users

User Name · Full Name · Email / Phone · Password (hidden; Owner sets, user changes on first login; stored as a hash) · Role (Owner, Manager, Accountant, Viewer, or custom) · **Linked Employee** · **Language** (English / Urdu / Both for labels; help order) · Active · Last Login. Only the Owner manages users. At least one active Owner always exists.

## 10.2 Roles and Permissions

| Role | In plain words |
| --- | --- |
| **Owner** | Everything: add, edit, cancel, approve, see costs, profit and salaries, manage users, features, fields and settings |
| **Manager** | Adds and views entries; cannot edit or cancel saved entries; cannot see salaries, costs or profit unless allowed in Field Visibility |
| **Accountant** | Adds and edits finance and payroll entries; views everything else; cannot change stock entries or users |
| **Viewer** | Read only, on the screens allowed |

A = Add · V = View · E = Edit · C = Cancel · — = no access.

| Module / sub-menu | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Dashboard: operations cards | V | V | V | V |
| Dashboard: money cards | V | V (setting) | V | V (setting) |
| Dashboard: cost, salary, worker cards | V | — | V | — |
| Operations: all sub-menus | A V E C | A V | V | V |
| Processing: all sub-menus | A V E C | A V | V | V |
| Inventory: views | V | V | V | V |
| Inventory: Than Tools, Yarn Use Change | A V E C | A V | V | — |
| Inventory: Stock Adjustment, Opening Stock | A V E C | — | V | — |
| Inventory: Waste Disposal | A V E C | A V | A V E | V |
| Sales: Invoice, Return, Job Work Delivery, Other Sales | A V E C | A V | V | V |
| Sales: Dispatch Gatepass | A V E C | A V | V | V |
| Sales: override credit limit | Yes | No | No | No |
| Finance: Payables, Receivables, Ledger (view) | V | V (setting) | V | V (setting) |
| Finance: Make / Receive Payment | A V E C | A V (setting) | A V E | — |
| Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger | as v2 | as v2 | as v2 | as v2 |
| Payroll: Employees (names, jobs, looms) | A V E | V | A V E | — |
| Payroll: pay rates, earnings, advances, sheets, Pay Worker, Worker Ledger | A V E C | — (setting) | A V E | — |
| Payroll: Contract Rate Card | A V E | — | V | — |
| Masters: Parties, Qualities, Looms, Process Types, Designs | A V E | A V | V | V |
| Masters: credit limits, rates | E | — | — | — |
| Reports: production, stock, wastage, processing | V | V | V | V |
| Reports: finance | V | — (setting) | V | — (setting) |
| Reports: payroll, cost and profit | V | — | V | — |
| Admin: Users, Roles, Field Visibility, Feature Control, Field Help, Settings | A V E | — | — | — |
| Admin: Audit Log, Integrity Check | V | — | V | — |

**Custom roles:** copy a role and tick or untick each permission (e.g. a **Guard** role that can only add Dispatch Gatepasses and tick Left Gate). Stored per role: module, sub-menu, can_view, can_add, can_edit, can_cancel, plus flags: override_credit_limit, view_costs_profit, view_salaries, approve_large_expense, **approve_advance**, lock_month, **manage_features**, **manage_fields**, **edit_field_help**.

**Approvals:** large expense (6.8), large advance (7.5), over-receipt from processor (3.2), credit override (5.1) create an approval request visible to the Owner on the dashboard; approve or reject with a reason; both are audited.

## 10.3 Field Visibility (NEW)

```
┌ Field Visibility ─ Screen [Sales Invoice ▼] Role [Manager ▼] User exception [— ▼] ┐
│ Field                 │ Editable │ View only │ Hidden │ Default if hidden          │
│ Rate                  │    ●     │           │        │                            │
│ Discount              │          │     ●     │        │                            │
│ Cost of Goods         │          │           │   ●    │ (calculated, never typed) │
│ Gross Profit          │          │           │   ●    │                            │
│ Received Now          │          │           │   ●    │ 0                          │
│ Vehicle No            │    ●     │           │        │                            │
│                                         [Copy from role ▼] [Reset]    [Save]       │
└────────────────────────────────────────────────────────────────────────────────────┘
```

Rules in Part 4.2. Also used to hide whole optional fields for everyone (e.g. a factory that never uses Fault Notes). Each change is audited. A **preview** button shows the form as that role or user will see it.

## 10.4 Feature Control (NEW)

A list of every switch in Part 4.3 with: name, description (English / Urdu), status (On / Off), depends on (e.g. In-house Packing depends on Processing), "Off behaviour" text, and a **Check** button that lists open records preventing a switch-off. Owner only; audited. Switching a parent off switches its children off; switching a child on asks to switch the parent on.

## 10.5 Field Help (English / Urdu) (NEW)

List of every field in the software by module and screen: Field key · Label (English) · Label (Urdu) · Help (English) · Help (Urdu) · Example · Status (Default / Edited / Missing Urdu). Owner can edit; each edit keeps a version; "Reset to default". **Export / import as a spreadsheet** so a translator can work offline. A **Missing help** filter shows fields without text (must be empty before release).

## 10.6 Audit Log

Date and Time · User · Action (Created, Edited, Cancelled, Approved, Rejected, Login, Failed login, Permission change, **Field visibility change**, **Feature switch**, **Help text change**, **Viewed sensitive**) · Module, Entry · Old → New · Reason. Read-only for everyone; never edited or deleted.

## 10.7 Integrity Check (NEW)

Runs the balance checks in Part 18 nightly and on demand. Each check shows Pass / Fail, the difference, and the records involved (clickable). Failed checks appear on the Owner's dashboard. No check ever "fixes" data by itself; a correction is always a normal entry (adjustment, edit, cancel) with a reason.

## 10.8 Settings

| Setting | Default | Used by |
| --- | --- | --- |
| Factory name, address, NTN, logo | | Printouts |
| Weight per bag | 100 lbs | Bora Entry |
| Weighed vs bill weight tolerance | 1% | Bora Entry |
| Tana crimp %, Bana crimp %, Wastage % | 8, 5, 3 | Quality Master |
| Sizing wastage alert / open order alert | 3% / 15 days | Sizing |
| Bana wastage alert | 5% (per beam) | Beam Finished |
| Shifts and hours | Morning / Night, 12 h | Production |
| Efficiency target by loom type | Owner | Looms |
| Pick rate unit | Per pick per meter | Conversion |
| Contract earning split method | By shift meters | Doffing |
| Contract earning event | At Doffing | Payroll (option: at Daily Production, see Part 20) |
| Minimum wage (monthly) | Rs 40,000 | Minimum wage check |
| Advance approval above / advance limit per worker | Rs 20,000 / Rs 50,000 | Advances |
| Working days per month, OT factor | 30, 1.0 | Salary Sheet |
| Processing: alert days at processor, over-receipt allowance, bill per issue or receipt | 15 days, 3%, per issue | Processing |
| Awaiting dispatch alert | 3 days | Sales |
| Overdue block days (if party has none) | 60 | Sales |
| Large expense approval above | Rs 50,000 | Expenses |
| Manager can edit own entries same day | Off | Permissions |
| Overhead sharing for cost by quality | By meters | Cost Sheet |
| Rounding | Money 2 decimals, lbs 2, meters 1, pieces 0; round only at display and at final totals | All |
| Labels language / help order | English / English first | UI |
| Number series prefixes | BE-, YR-, SI-, SO-, DB-, BL-, PR-, TH-, PI-, PR-P-, IP-, SA-, GP-, SR-, JW-, JD-, OS-, WD-, PB-, PAY-, RCV-, EX-, SAL-, CPS-, PW-, ADV-, ADJ- | All |

---

# Part 15. How it all connects: one lot from purchase to payment

```
Example Cotton Mills
 └ BE-0045 (manager1, no gatepass) ─ Supplier bill 300,000 ─┬ PAY-0090 200,000 bank (Partly Paid)
     ├ Lot T-031 Tana 500 lbs                                └ (next payment clears it)
     │   └ SI-012 (challan, vehicle LES-4521)
     │       └ SO-012 ─ Sizing bill 40,000 (we owe Example Sizing)
     │           ├ BM-0101 ─ BL-0033 on L-07 ─ PR-2201…2234 (1,000 m)
     │           │     └ TH-0501…TH-0510 doffed ─► Akram / Nadeem earn per meter (Worker Ledger)
     │           │           ├ TH-0501…0505 ─► PI-0007 to Example Printers (500 m)
     │           │           │     └ PR-P-0010 300 m (PL-0001) + PR-P-0011 174 m A + 6 m B (PL-0002), loss
     │           │           │           └ Printing bill 14,400 (we owe Example Printers)
     │           │           │           └ PL-0001 200 m ─► IP-0004 in-house packing ─► PK-0001 78 pcs + 4
     │           │           │                 └ Bilal earns 78 × 15 = 1,170
     │           │           └ TH-0506…0510 + more thans ─► SA-0033 (900 m grey + 78 pcs packed = 254,100)
     │           │                 └ GP-0205 vehicle LES-9012, left gate 16:55
     │           │                 └ RCV-0051 cheque 100,000 (Pending → Cleared), balance 154,100
     │           └ BM-0102 ready
     └ Lot B-032 Bana 500 lbs ─ issued 205 lbs (195.2 in cloth + 9.8 bana waste at Beam Finished)
Month end: expenses, SAL-2026-12, contract earnings → Cost Sheet → grey 263.33/m → printed 304.30/m → packe…
```

| Step | Entry | Stock effect | Money / worker effect | Dashboard |
| --- | --- | --- | --- | --- |
| 1 | BE-0045 | Tana +500, Bana +500 | Supplier bill 300,000 | We Owe +300,000 |
| 2 | SI-012 | Tana −500, At sizing +500 | — | Pending Sizings +1 |
| 3 | SO-012 (closes SI-012) | At sizing −500; Beams +2; Tana +38; Waste +13.2 | Sizing bill 40,000 | We Owe +40,000 |
| 4 | BL-0033 | Beams −1; On loom +1,080 m | — | Looms Running +1 |
| 5 | PR-2201…2234 | Bana store −205, Bana on loom +205; beam −1,080 m | — | |
| 6 | TH-0501…0510 | Grey +1,000 m; bana on loom −195.2 into cloth | Contract earnings 1,000 m × 20 = 20,000 to Akram and Nadeem by share | Meters This Month +1,000 |
| 7 | Beam Finished BM-0101 | Bana on loom −9.8 → Waste (bana) | — | |
| 8 | PI-0007 | Grey −500, At Example Printers +500 | — | Cloth Where-Is |
| 9 | PR-P-0010, PR-P-0011 (close) | At printer −500; Printed +480 (474 A, 6 B); Loss 20 | Printing bill 14,400 | We Owe +14,400 |
| 10 | IP-0004 | Printed −200; Packed +78 pcs; Fents +4 m; Loss 1 m | Bilal earns 1,170 | |
| 11 | SA-0033 | Grey −900, Packed −78 → Sold awaiting dispatch | Buyer Debit 254,100 | They Owe Us +254,100; Awaiting Dispatch +1 |
| 12 | GP-0205 | Sold awaiting dispatch → Dispatched | — | Awaiting Dispatch −1 |
| 13 | RCV-0051 cheque, cleared | — | Buyer Credit 100,000; bank +100,000 on clearing | They Owe Us −100,000 |
| 14 | PAY-0090 | — | Supplier Debit 200,000; bank −200,000 | We Owe −200,000 |
| 15 | ADV-021, PW-0102 | — | Akram: advance 2,000; paid 8,000 against 10,000 earned (week of 14-12) | Owed to Workers |

**Balances check:** lot T-031: 500 = 448.8 in beams + 38 returned + 13.2 wasted. Lot B-032: 500 = 195.2 in cloth + 9.8 wasted + 295 in store. PI-0007: 500 = 474 + 6 + 0 + 20. IP-0004: 200 = 195 + 4 + 1. Example Textiles: 254,100 − 100,000 = 154,100. Akram (week of 14-12): −2,000 + 10,000 − 8,000 = 0.

**Backward trace from one packed piece (PK-0001):** in-house packing IP-0004 by Bilal → printed lot PL-0001 (design D-214 Blue) → PI-0007 at Example Printers → thans TH-0501…0503 → loom L-07, weavers Akram and Nadeem → beam BM-0101 → SO-012 → SI-012 → lot T-031 → BE-0045 → Example Cotton Mills; sold on SA-0033, left on GP-0205 in vehicle LES-9012.

---

# Part 16. Formula reference

Constants: 840 yards per hank · 1.0936 yards per meter · 39.37 inches per meter · 36 inches per yard · 453.59 g per lb · 0.0254 m per inch. Calculations keep full precision; rounding only for display and final totals (Settings).

| No. | Formula | Example |
| --- | --- | --- |
| F-01 | Total Ends = EPI × Width (+ Selvedge Ends) | 76 × 63 = 4,788 |
| F-02 | Reed Width = Width × (1 + Bana Crimp) | 66.15 in |
| F-03 | Tana lbs/m = Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Count) | 0.2244 |
| F-04 | Bana lbs/m = PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Count) | 0.1952 |
| F-05 | Yarn for an order = (F-03 + F-04) × meters × (1 + Wastage) | 432.2 lbs per 1,000 m |
| F-06 | GSM = (F-03 + F-04) × 453.59 ÷ (Width × 0.0254) | 119 |
| F-07 | Yarn in beam = Ends × Beam Length × 1.0936 ÷ (840 × Count) | 224.4 lbs |
| F-08 | Sizing wastage (at close) = Sent − Σ In beams − Σ Returned | 13.2 lbs (2.6%) |
| F-09 | Size pick-up % = (Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100 | 6.1% |
| F-10 | Cloth from beam = Beam Length ÷ (1 + Tana Crimp) | 1,000 m |
| F-11 | Bora Bill lbs = Bags × lbs per Bag | 500 |
| F-12 | Bora Amount = Bill lbs ÷ 10 × Rate per 10 lbs | 150,000 |
| F-13 | Meters from picks = Picks ÷ (PPI × 39.37) | 30.0 |
| F-14 | Max meters per hour = RPM × 60 ÷ (PPI × 39.37) | 3.14 |
| F-15 | Efficiency % = Meters ÷ (F-14 × Shift Hours) × 100 | 79.7% |
| F-16 | Running efficiency % = Meters ÷ (RPM × (Shift min − Stop min) ÷ (PPI × 39.37)) × 100 | 86.9% |
| F-17 | Beam meters left = Beam Length − Σ Meters × (1 + Tana Crimp) | 756 after 300 m |
| F-18 | Bana wastage (per beam, at Beam Finished) = Σ Issued on beam − Σ doffed meters × F-04; % = ÷ Issued × 100 | 9.8 lbs, 4.8% |
| F-19 | Picks = Meters × PPI (× 1.0936 if per yard) | 2,040 per 30 m |
| F-20 | (v2 per-pick wage, kept as an optional rate-card basis) = Picks × Rate | 2,937.60 |
| F-21 | Conversion bill = Meters × PPI × Conversion Rate | 20,400 |
| F-22 | Sale line Amount = Quantity × Rate; Invoice Total = Σ Amount − Discount + Freight + Other | 254,100 |
| F-23 | Due Date = Bill Date + Credit Days | 31-12-2026 |
| F-24 | Bill Balance = Total − Σ allocated payments | 100,000 |
| F-25 | Party Balance = Σ Debit − Σ Credit (positive = they owe us) | 154,100 |
| F-26 | Available Credit = Credit Limit − Party Balance | |
| F-27 | Credit check: Party Balance + Invoice Total − Received Now ≤ Credit Limit | |
| F-28 | Party advance = Payment − Σ allocated | 0 |
| F-29 | Account Balance = Opening + Σ In − Σ Out | |
| F-30 | Earned Salary = Monthly Salary × Days Present ÷ Working Days | 37,333 |
| F-31 | Net Salary = Earned + Overtime + Bonus − Advance deduction − Other | 34,000 |
| F-32 | Grey cost per meter (month) = Total weaving cost ÷ Meters produced | 789,980 ÷ 3,000 = 263.33 |
| F-33 | Profit estimate = Sales − Cost of goods sold + Other income | |
| F-34 | Aging bucket = Today − Invoice (or Due) Date → 0–30 / 31–60 / 61–90 / 90+ | |
| F-35 | Job-work yarn: Received = In cloth + Returned + Held + Wastage | 660 = 419.6 + 0 + 220 + 20.4 |
| F-36 | Short / excess at receipt = Weighed lbs − Bill lbs | 0 |
| F-37 | Purchase return amount = lbs × lot rate per lb | 30,000 |
| F-38 | Contract earning (per meter) = Than Meters × Worker Share × Rate (quality, grade, loom type, date) | 100 × 55% × 20 = 1,100 |
| F-39 | Worker share (by shift meters) = worker's production meters on the loom since last doff ÷ all production meters since last doff | 55 ÷ 100 = 55% |
| F-40 | Contract earning (per piece / per beam / per day) = Quantity × Rate | 78 × 15 = 1,170 |
| F-41 | Worker Balance = Σ Earned + Σ Adjustments − Σ Advances − Σ Paid − Σ Deductions (positive = we owe worker) | −2,000 + 10,000 − 8,000 = 0 |
| F-42 | Net payable now = max(0, Worker Balance) | 8,000 |
| F-43 | Advance outstanding = Advance − Σ recovered (oldest first) | 0 |
| F-44 | Process loss (at close) = Sent − Σ Good − Σ Rejected − Σ Returned − Σ Fents (in meters; pieces × piece length) | 500 − 474 − 6 − 0 − 0 = 20 |
| F-45 | Process loss % = Loss ÷ Sent × 100 | 4.0% |
| F-46 | Processed cost per unit = (Cost of cloth consumed + Processing charge + Freight − Claim) ÷ (Good + Rejected output units, fents in meters) | (131,663 + 14,400) ÷ 480 = 304.30 |
| F-47 | Packing meters used = Pieces × Piece Length | 78 × 2.5 = 195 |
| F-48 | Still at processor = Sent − Σ all receipt buckets − Loss | 0 when closed |
| F-49 | Awaiting dispatch = Σ invoiced items − Σ dispatched items | 0 after GP-0205 |
| F-50 | Beam-end yarn (lbs) = meters left × Yarn in Beam ÷ Beam Length | |

---

# Part 17. Corner cases and the rule for each

**"We must not lose anything."** Each case below is a way information or quantity could be lost, and the rule that stops it. IDs are used in tests.

## A. Yarn, sizing and beams

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-01 | Supplier bills 500 lbs but our scale shows 492 | Both kept; stock at weighed lbs; 8 lbs short shown and optionally claimed by debit note (2.1) |
| CC-02 | Yarn has to go back to the supplier | Yarn Purchase Return (2.2); bill balance reduced; if bill paid, becomes supplier advance |
| CC-03 | A bana lot is needed as tana (or the reverse) | Yarn Use Change (4.7) with reason; lot history kept |
| CC-04 | One beam set uses two yarn lots of the same count | Sizing Input accepts several lots; beams link to all of them |
| CC-05 | Beams come back from sizing in two or three trips | Partial Sizing Outputs; wastage only when the order is closed (2.4) |
| CC-06 | Sizing unit keeps yarn and never returns it | Order stays Open; alert after 15 days; on closing, the unreturned yarn is wastage and can be claimed from the sizing unit |
| CC-07 | Client sends ready beams, or we buy beams | Direct Beam Receipt (2.5) |
| CC-08 | Duplicate beam number from two sizing units | Beam numbers unique per factory; the user adds a suffix |
| CC-09 | Loom breaks down mid-beam | Beam Transfer to another loom (2.6); meters left move with the beam |
| CC-10 | Beam finishes with tana left on it | Beam-end yarn posted (F-50) to Waste or reusable beam-end lot, user's choice |
| CC-11 | Bana is issued but not all of it ends up in cloth | Bana sits "On loom" until doffing / beam finish; the difference is bana wastage, posted at Beam Finished (fixes PD-06) |
| CC-12 | Bana issued from one lot to a beam of a different count | Blocked; only same count and owner lots are offered |

## B. Production, doffing and quality

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-13 | Two weavers (day and night) work on one than | Earnings split by shift meters (F-39), equal, or manual %; shares must total 100% |
| CC-14 | A than crosses a beam change | Than links to both beams; tana used split by meters |
| CC-15 | Daily Production not entered for some shifts | Split falls back to the loom's default weavers; user can type the split; Integrity Check flags looms with doffing but no production rows (if Daily Production is on) |
| CC-16 | Measured than is longer than the beam could give | Warning above expected + 3%; Owner can confirm |
| CC-17 | Than regraded A → B after inspection | Than Tools Regrade; contract earning adjusted by the grade rate difference (adjustment line) |
| CC-18 | Only part of a than is sold or sent for printing | Than Split (4.6); pieces keep the parent's history |
| CC-19 | Short leftover pieces and rags | Fent / Rag stock, sellable, with cost |
| CC-20 | Than cancelled after its earning was paid | Payment untouched; negative earning adjustment recovered from the next pay |
| CC-21 | Loom stopped for days (no weaver, repair) | Loom Status form records start and end with reason; downtime report |
| CC-22 | Job-work client's cloth mixed with own cloth | Owner on every movement; client thans cannot be sold as own; filters by owner everywhere |

## C. Processing (printing and packing)

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-23 | Printer returns the cloth in several lots | Many receipts per issue; issue open until closed |
| CC-24 | Printed meters less than meters sent | Length loss at close (F-44); within allowance absorbed into cost; above it flagged and claimable |
| CC-25 | Printed meters more than sent (stretch) | Up to 3% allowed with warning; above needs Owner approval; recorded as negative loss only with approval |
| CC-26 | Some cloth comes back misprinted | Rejected output bucket → printed B grade, or re-process (3.4) |
| CC-27 | Printer returns some cloth unprinted | Returned unprocessed bucket → back to grey |
| CC-28 | Printer never returns part of the cloth | Issue stays open; "At processor too long" alert; on close, missing meters are loss and claimable |
| CC-29 | Printer's bill does not match rate × quantity | Warning; bill amount as on the printer's bill; difference visible in report |
| CC-30 | Printed cloth sent to packing (two steps) | Process Issue from Printed stock to a packer; packed lot links to printed lot links to thans |
| CC-31 | Grey cloth packed without printing | Packing accepts Grey as source |
| CC-32 | Packing done in-house | In-house Packing (3.3), packers paid per piece through the rate card |
| CC-33 | Cutting into pieces leaves short ends | Fents bucket (sellable) and loss |
| CC-34 | Buyer wants a different pack size after packing | Unpack / Repack (3.4); meters and cost preserved |
| CC-35 | Client's (job-work) cloth sent for printing | Only if the Job Work Order allows; processing charges billed to the client |
| CC-36 | Packing material cost | Entered on in-house packing (lot cost) or as expense head "Packing material" |
| CC-37 | Processor holds cloth at month end | Shown as our stock at the processor, valued at cost; Processor Statement for monthly agreement |
| CC-38 | New process (e.g. dyeing) is needed later | Added as a Process Type (8.4) without code changes |

## D. Sales and dispatch

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-39 | One invoice has grey, printed and packed goods | Mixed lines with Sale Type per line (5.1) |
| CC-40 | Invoice saved, goods not yet loaded | Goods are "Sold, awaiting dispatch": not sellable again, still physically counted; Awaiting Dispatch card |
| CC-41 | One invoice goes in two vehicles | Two gatepasses, each with its items; dispatch status Partly → Dispatched |
| CC-42 | One vehicle carries goods for two invoices or buyers | One gatepass with several invoices |
| CC-43 | Vehicle loaded but did not leave | Gatepass without Left Gate shows in Pending Exits; can be cancelled; goods back to awaiting dispatch |
| CC-44 | Buyer collects at the gate himself | Dispatch Method "Buyer collects now": gatepass opens right after save |
| CC-45 | Goods returned by the buyer | Back to the same stage (grey / printed / packed); amount credited |
| CC-46 | Return on a fully paid invoice | Becomes buyer advance or refund (fixes PD-14) |
| CC-47 | Return due to weaving fault | Optional charge to the weaver's ledger (setting) |
| CC-48 | Invoice cancelled after gatepass | Blocked; make a Sales Return instead (goods have left) |
| CC-49 | Selling waste, fents or surplus yarn | Other Sales (5.6), with gatepass |
| CC-50 | Buyer over credit limit / overdue | Warn or block; Owner override with reason; party value over Settings (fixes PD-12) |

## E. Workers and payroll

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-51 | Advance on day 1, earnings on day 5 | Net payable = earned − advance (7.0) |
| CC-52 | Advance bigger than earnings | Balance stays negative (worker owes us); nothing negative is paid; carries to next period |
| CC-53 | Worker wants only part of the advance recovered now | Pay more than the balance; the extra stays as advance (7.8); or set a recovery plan |
| CC-54 | Rate changes on the 15th | Rate card dates; each than uses the rate valid on its doffing date |
| CC-55 | No rate exists for a quality or grade | Doffing blocks and names the missing rate |
| CC-56 | Worker changes from salary to contract mid-month | Effective date; salary pro-rata to the day before; contract from the date |
| CC-57 | Worker leaves owing an advance | Final Settlement; recover or Owner write-off with reason (expense) |
| CC-58 | Worker leaves with wages owed | Final Settlement pays; inactive only at balance 0 |
| CC-59 | Weekly pay sheet spans two months | Earnings belong to the month of the doffing date (cost) regardless of pay date (fixes PD-10) |
| CC-60 | Contract worker's month earnings below minimum wage | Warning only (switch); Owner decides on a top-up adjustment |
| CC-61 | Payment made without a pay sheet | Allowed through Pay Worker; ledger keeps everything |
| CC-62 | Pay amount typed wrongly | Payment cancelled with reason (money back in) and re-entered; never edited silently |
| CC-63 | Helper or packer paid per piece, knotter per beam | Rate card bases: per piece, per beam, per day |
| CC-64 | Worker opening balance at go-live | Opening Stock wizard, worker step (4.9) |

## F. Money, admin and system

| ID | Corner case | Rule |
| --- | --- | --- |
| CC-65 | Go-live with existing stock, balances and cloth at printers | Opening Balances wizard (4.9) |
| CC-66 | Backdated entry into a locked month | Blocked until the Owner unlocks; audited |
| CC-67 | Feature switched off while records are open | Switch blocked with the list of open records (4.3) |
| CC-68 | Required field hidden for a role | Needs a safe default, otherwise cannot be hidden (4.2) |
| CC-69 | Two users edit the same entry | Second save is refused with "changed by X at time"; reload and retry (version check) |
| CC-70 | Entry saved offline, synced later | Number reserved per device; conflicts shown in Sync Conflicts; stock never goes negative on sync without an alert |
| CC-71 | Large expense or advance by a Manager | Pending approval until the Owner approves (6.8, 7.5) |
| CC-72 | Cheque bounces after the invoice was marked paid | Ledger Debit back; invoice balance and status restored (6.6) |
| CC-73 | Help text missing in Urdu | Release check fails; Field Help "Missing" filter |
| CC-74 | Someone wants to delete an entry | Not possible; cancel with reason; entry and effects stay in history (4.6) |

---

# Part 18. Balances that must always add up (Integrity Check)

These equations are checked nightly and on demand (10.7). If any fails, something was lost or entered wrongly, and the Owner sees it on the dashboard with the records involved.

| Check | Equation (must be true) |
| --- | --- |
| Yarn per lot | Received (weighed) + Opening + Returned from sizing ± Use changes ± Adjustments = Sent to sizing + Issued to looms + Purchase returns + Sold + Balance in store |
| Sizing per order (closed) | Yarn sent = Σ Yarn in beams + Σ Returned + Wastage |
| Bana per beam (finished) | Σ Issued = Σ in doffed cloth + Bana wastage |
| Beam | Beam length = Tana used in doffed cloth + Beam-end yarn (in meters) |
| Cloth per quality (meters) | Σ Doffed + Opening = Grey in stock + Grey at processors + Grey sold / delivered − Grey returned + Meters consumed by processing (good + rejected + fents + loss) ± Regrade / Split / Adjustments |
| Processing per issue | Sent = Good + Rejected + Returned + Fents + Loss + Still at processor |
| Packed lots | Pieces received = Pieces in stock + Sold − Returned + Unpacked |
| Sold vs dispatched | Every invoice item is either Awaiting dispatch or on exactly one gatepass |
| Waste per type | Σ Wastage = Waste in stock + Σ Disposed (by action) |
| Party | Party balance = Σ Debit − Σ Credit = Σ open bill/invoice balances − Σ advances |
| Cash and bank | Account balance = Opening + Σ In − Σ Out; daily closing differences explained |
| Worker | Worker balance = Σ Earned + Σ Adjustments − Σ Advances − Σ Paid − Σ Deductions; every advance is either recovered, outstanding or written off |
| Earnings vs doffing | Σ contract earnings (per meter) for each than = than meters × rate (shares total 100%) |
| Stock never negative | No place, lot, than or processed lot below zero |

---

# Part 19. Glossary (English and Urdu)

These definitions are also the default help text for the related fields.

| Word | Meaning | اردو |
| --- | --- | --- |
| Tana (warp) | Threads along the cloth; sized and wound on a beam | تانا: کپڑے کی لمبائی والے دھاگے، جو سائزنگ کے بعد بیم پر لپیٹے جاتے ہیں |
| Bana (weft) | Threads across the cloth | بانا: کپڑے کی چوڑائی والے دھاگے |
| Bora / bori | Yarn bag, usually 100 lbs | بوری: دھاگے کا تھیلا، عام طور پر 100 پاؤنڈ |
| Count | Yarn thickness; higher = finer | کاؤنٹ: دھاگے کی موٹائی؛ زیادہ کاؤنٹ = باریک دھاگہ |
| Lot | One batch of yarn from one bill | لاٹ: ایک بل سے آنے والے دھاگے کی کھیپ |
| Sizing | Starch coating of tana | سائزنگ: تانے پر مایہ (نشاستہ) لگانا |
| Beam | Roller holding sized tana | بیم: سائز شدہ تانے والا بیلن |
| Ends, EPI | Tana threads; per inch | اینڈز: تانے کے دھاگے؛ فی انچ |
| Pick, PPI | One bana thread across; picks per inch | پک: بانے کا ایک دھاگہ؛ فی انچ پک |
| Reed | Comb on the loom that spaces the tana | ریڈ (کنگھی): لوم کی کنگھی جو تانے کو ترتیب دیتی ہے |
| Crimp | Extra yarn length taken by the weave | کرمپ (سکڑاؤ): بُنائی میں دھاگے کی اضافی لمبائی |
| Pana | Cloth width | پنا: کپڑے کی چوڑائی |
| Than | Roll of grey cloth | تھان: کورے کپڑے کا رول |
| Doffing | Cutting a roll off the loom and measuring it | ڈوفنگ: لوم سے تھان اتار کر ناپنا |
| Grey cloth | Cloth as it comes off the loom | کورا کپڑا: لوم سے نکلا ہوا کپڑا |
| Printed cloth | Grey cloth after printing | پرنٹڈ کپڑا: پرنٹنگ کے بعد کا کپڑا |
| Packed goods | Cloth cut into pieces and packed | پیکڈ مال: ٹکڑوں میں کٹا اور پیک کیا ہوا کپڑا |
| Processor | Outside printer or packer | پروسیسر: باہر کا پرنٹر یا پیکر |
| Length loss | Meters lost in processing | لمبائی کا نقصان: پروسیسنگ میں کم ہونے والے میٹر |
| Fent | Short leftover piece of cloth | فینٹ / کترن: کپڑے کا بچا ہوا چھوٹا ٹکڑا |
| Gatepass | Record of sold goods leaving the factory in a vehicle | گیٹ پاس: فروخت شدہ مال کے گاڑی میں فیکٹری سے نکلنے کا ریکارڈ |
| Salary worker | Paid a fixed monthly salary | تنخواہ دار ملازم: مقررہ ماہانہ تنخواہ |
| Contract worker | Paid by work done (meters, pieces) | ٹھیکے دار کاریگر: کام کے حساب سے اجرت (میٹر، پیس) |
| Rate card | List of piece rates by quality and grade | ریٹ کارڈ: کوالٹی اور گریڈ کے حساب سے اجرت کے ریٹ |
| Advance | Money given to a worker before it is earned | ایڈوانس: کام سے پہلے دی گئی رقم |
| Worker ledger | Running account of a worker | کھاتہ: کاریگر کا حساب کتاب |
| GSM | Grams per square meter | جی ایس ایم: ایک مربع میٹر کا وزن گرام میں |
| Efficiency | Real meters ÷ possible meters | ایفیشنسی: اصل میٹر ÷ ممکنہ میٹر |
| Conversion / job work | Weaving someone else's yarn for a fee | جاب ورک: کسی اور کے دھاگے سے فیس لے کر کپڑا بُننا |
| Bill / Invoice | We owe / they owe | بل: ہم نے دینا ہے؛ انوائس: انہوں نے دینا ہے |
| Credit limit / days | Most a party may owe; days to pay | کریڈٹ حد / دن: زیادہ سے زیادہ ادھار؛ ادائیگی کے دن |
| Ledger / khata | Running statement of a party | کھاتہ: پارٹی کا حساب |
| Cost per meter | Total monthly cost ÷ meters made | فی میٹر لاگت |
| Feature switch | Admin on/off control for a feature | فیچر سوئچ: کسی سہولت کو آن یا آف کرنا |
| Audit log | Permanent record of who did what | آڈٹ لاگ: کس نے کب کیا کیا، اس کا مستقل ریکارڈ |

---

# Part 20. Open questions for the client

**Still open from v2** (now with a working default, so building can start):

1. **Gatepass scope.** v3 makes gatepasses only for sales dispatches (sales invoices, job-work deliveries, waste and other sales). Should cloth sent to a printer or packer also get a gatepass? It physically leaves the gate. Default: no gatepass; a Processing Challan is printed instead.
2. Is sizing charged per beam or per lb? (Both supported; default per beam.)
3. Are per-pick conversion rates quoted per meter or per yard? (Setting.)
4. How many shifts, and how many hours each? (Default 2 × 12 h.)
5. Should a Manager record payments and receipts? (Default: off.)
6. Should the Viewer see money cards and finance reports? (Default: no.)
7. Over-limit buyers: warn or block by default? (Default: warn.)
8. Overheads shared across qualities by meters or picks? (Default: meters.)
9. Is sales tax (GST) charged on invoices? If yes, tax fields and a tax report are added.
10. More than one company or location in the same software? (Default: one.)

**New in v3:**

11. **When is a contract weaver's pay earned**: at Doffing (than measured, default, as described by the client) or from Daily Production meters (paid before the than is cut)? Both can be supported by a setting.
12. Do contract rates differ by grade (A / B / rag)? By loom type? (Default: by quality and grade.)
13. Are helpers, knotters or packers also on contract? With which basis (per piece, per beam, per day)?
14. Should advances be recovered in full at the next payment by default (as in the client's example) or in instalments? (Default: full for advances, instalments for loans.)
15. Do printers charge per meter sent, per meter received, or per piece? Normal allowed length loss % for printing? (Default: per meter received, 6%.)
16. Is packing done in-house, by an outside packer, or both? What are the pack sizes (meters per piece, pieces per pack, packs per carton)?
17. What should happen to waste by default: sell, reuse, give away or write off?
18. Should field labels on screens be in Urdu, English or both, or only the help pop-up in both? (Default: English labels, help in both.)
19. Should a sales return for a weaving fault be charged to the weaver? (Default: off.)

---

# Sources

**Weaving and textile:**
- [ICAP: Textile industry guidelines](https://www.icap.org.pk/paib/pdf/guidelines/textileindustry.pdf)
- [Fibre2Fashion: Loom speeds by type](https://static.fibre2fashion.com/articleresources/PdfFiles/70/6916.pdf) · [Size pick-up](https://static.fibre2fashion.com/articleresources/PdfFiles/72/7114.pdf)
- [My Textile Notes: Warp and weft calculation](https://mytextilenotes.blogspot.com/2011/01/how-to-calculate-weight-of-fabric.html) · [Textile School: Weaving calculations](https://www.textileschool.com/?p=242)
- [Cotton Incorporated: Guide to improved shrinkage performance of cotton fabrics](https://www.cottoninc.com/wp-content/uploads/2017/12/ISP-1009-Guide-to-Improved-Shrinkage-Performance-of-Cotton-Fabrics.pdf)

**Weaving and processing software:**
- [Chandni Soft](https://chandnisoft.com/weaving-software.html) · [Weaving ERP](https://weavingerp.com/) · [NexaEx](https://nexaex.in/blog/job-work-tracking-software-erode-powerloom) · [HysabOne](https://blog.hysabone.com/?p=69)
- [LogicERP: Mill process flows (grey fabric to processing mill and receipt against issue)](https://kb.logicerp.com/logic-erp-in-action-a-feature-overview/manufacturing/mill-process-flows)

**Workers and wages:**
- [Express Tribune: Power loom wage standoff (piece rate, Rs 40,000 minimum wage from July 2025)](https://tribune.com.pk/story/2577642/powerloom-wage-standoff-hits-200000-workers)
- [WageIndicator: Punjab minimum wages, power looms](https://wageindicator.org/salary/minimum-wage/pakistan/168-punjab/1408-small-units-power-looms-industry)

**Accounting, permissions and software design:**
- [ERPNext: Credit limit](https://docs.frappe.io/erpnext/credit-limit) · [Zoho: Payments received](https://www.zoho.com/en-in/erp/help/sales/payments-received/understanding-payments-received.html) · [QuickBooks: User types](https://quickbooks.intuit.com/learn-support/en-us/manage-subscription-and-users/learn-about-user-types-and-permissions-in-quickbooks-online/00/262328) · [AccountingTools: Aging buckets](https://www.accountingtools.com/articles/the-accounts-payable-aging-report.html)
- [Zoho ERP: Enable modules](https://www.zoho.com/en-in/erp/help/set-up-erp/enable-modules.html) · [Zoho: Field level permissions](https://help.zoho.com/portal/en/kb/fsm/customize-field-services/articles/field-level-permissions)
- [Qt: Right-to-left user interfaces](https://doc.qt.io/qt-6/qtquick-positioning-righttoleft.html)

**Earlier documents:** StockFlow PRD v1 and v2 · StockFlow High-Level Field Guide v1.0 (17 December 2026).
