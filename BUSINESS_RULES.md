# StockFlow Business Rules

**Source:** `docs/prd/StockFlow-PRD-v2.md` (PRD). This file indexes the business rules by ID so skills, tests and reviews can cite them. It restates the PRD; it does not add requirements. Precedence: **PRD > this file and the other rule files > skills**. A conflict is a bug: log it in `OPEN_QUESTIONS.md` and follow the PRD.

Detailed rule sets live in: `INVENTORY_RULES.md` (INV-), `FINANCIAL_RULES.md` (FIN-), `PERMISSIONS_REFERENCE.md` (PERM-), `OFFLINE_SYNC_RULES.md` (SYNC-), `FORMULAS_REFERENCE.md` (F-).

## 1. The business (PRD Part 1)

A Pakistani power-loom weaving factory buys yarn, weaves grey cloth, sells it by the meter, and also weaves clients' yarn for a fee (job work / conversion).

```
Supplier ─► Bora Entry ─┬─ Tana ─► Sizing Input ─► Sizing Output (beam) ─► Beam Loading ─┐
                        │                                                                  ├─► Daily Production ─► Doffing (thans) ─► Grey Cloth ─► Sales Invoice ─► Buyer
                        └─ Bana ─► Bana Store ─────────────────────────────────────────────┘
```

## 2. Modules (PRD Part 3 §3.1)

| # | Module | Sub-menus |
| --- | --- | --- |
| 1 | Dashboard | cards + who-owes / we-owe lists |
| 2 | Operations | 2.1 Bora Entry · 2.2 Sizing Input · 2.3 Sizing Output · 2.4 Beam Loading · 2.5 Daily Production · 2.6 Doffing · 2.7 Loom Status Board · 2.8 Job Work Orders |
| 3 | Inventory | 3.1 Stock Summary · 3.2 Yarn Stock · 3.3 Beam Stock · 3.4 Grey Cloth Stock · 3.5 Waste Stock and Sale · 3.6 Stock Adjustment · 3.7 Stock Movement History |
| 4 | Sales | 4.1 Sales Invoice · 4.2 Sales Return · 4.3 Job Work Delivery and Conversion Bill |
| 5 | Finance | 5.1 Payables · 5.2 Make Payment · 5.3 Receivables · 5.4 Receive Payment · 5.5 Party Ledger · 5.6 Cheque Register · 5.7 Cash and Bank Book · 5.8 Daily Expenses · 5.9 Staff Salaries · 5.10 Weaver Wages · 5.11 Advances · 5.12 Monthly Cost Sheet |
| 6 | Gate | 6.1 Inward · 6.2 Outward · 6.3 Register |
| 7 | Masters | 7.1 Parties · 7.2 Quality Master · 7.3 Looms · 7.4 Employees · 7.5 Expense Heads · 7.6 Cash and Bank Accounts |
| 8 | Reports | 8.1 Production · 8.2 Stock · 8.3 Wastage · 8.4 Finance · 8.5 Cost and Profit |
| 9 | Admin | 9.1 Users · 9.2 Roles and Permissions · 9.3 Audit Log · 9.4 Settings |

PRD numbering note: inside Parts 5 to 12 the PRD numbers sections by module (Part 5 uses §2.x, Part 8 uses §5.x). Cite as "PRD Part 5 §2.3".

## 3. Global rules

| ID | Rule | PRD |
| --- | --- | --- |
| BR-01 | Three books behind every screen: stock movements, party ledger, cash and bank book. One Save can write to all three, and they must agree. | Part 3 §3.4 |
| BR-02 | Stock is never typed. It is always the sum of stock movements. | Part 3 §3.4; Part 6 |
| BR-03 | Party Balance = Σ Debit − Σ Credit. Positive = they owe us; negative = we owe them. | Part 3 §3.4; Part 8 §8.0(6) |
| BR-04 | Account Balance = Opening + Σ In − Σ Out. | Part 3 §3.4; F-29 |
| BR-05 | Every stock record carries an **Owner** (Own or a job-work client). The same screens serve own production and job work. Owner decides whether a bill is created. | Part 1; Part 5 §2.1 |
| BR-06 | Entries are never deleted. Saved entries are edited (reverse old effects, write new) or cancelled (reverse all effects, mark Cancelled with reason, keep visible). | Part 12 §9.2 |
| BR-07 | Masters (parties, qualities, looms, employees, accounts) and users are never deleted; they are set inactive. Inactive records disappear from dropdowns. | Part 10 §7.1, §7.4; Part 12 §9.1 |
| BR-08 | Every document gets an auto number from its series (BE-, SI-, SO-, BL-, PR-, TH-, SA-, SR-, JW-, JD-, PB-, PAY-, RCV-, EX-, SAL-, WG-, ADV-, GP-IN-, GP-OUT-; also ADJ-, WS-). Prefixes are Settings. | Part 12 §9.4 |
| BR-09 | Every record stores the number of the record before it, so the chain can be traced both ways (than → beam → sizing → lot → bora → supplier, and forward to sale and receipt). | Part 13 |
| BR-10 | Every save, edit, cancel, override, adjustment, login, failed login and permission change is written to the Audit Log, with the reason where required. | Part 12 §9.3 |
| BR-11 | Months locked by the Owner cannot be edited without the Owner unlocking them. | Part 8 §5.12; Part 12 §9.2 |
| BR-12 | Masters must be set up before daily work starts. | Part 10 |
| BR-13 | Units: yarn in lbs, cloth in meters, money in Rs. | PRD "About the numbers" |
| BR-14 | Settings supply defaults (bag weight 100 lbs, crimps 8/5, wastage 3%, sizing alert 3%, bana alert 5%, shifts, efficiency targets, pick rate unit, working days 30, overdue block days 60, large expense Rs 50,000, Manager same-day edit Off, overhead sharing By meters). Defaults are editable; code reads Settings, never literals. | Part 12 §9.4 |

## 4. Operations rules (PRD Part 5)

| ID | Screen | Rule |
| --- | --- | --- |
| BR-20 | Bora Entry | One entry = one supplier bill; several lines allowed. Each line needs **Use** (Tana/Bana) which routes the yarn to Tana store or Bana store. |
| BR-21 | Bora Entry | Block: no supplier; no lines; line without Use; Bags ≤ 0; Lot No already used; Paid Now > Bill Amount; Owner = Own with Rate = 0. Rate 0 allowed only for job work. Warn: supplier balance unusually high (threshold open, PD-13). |
| BR-22 | Bora Entry | After Submit: yarn lot per line; + lbs to Tana/Bana store; Gatepass Inward; if Owner = Own a Supplier Bill (Due Date = Date + Credit Days) and ledger Credit; if Paid Now > 0 a payment allocated to this bill, ledger Debit, cash/bank money out; dashboard and audit. |
| BR-23 | Sizing Input | Lot must be Use = Tana with balance > 0. Block Total Weight > lot balance. Warn Yarn Needed > Total Weight. Creates **returnable** Gatepass Outward. Stock: − Tana store, + At sizing. Status Open / Partly received / Closed. |
| BR-24 | Sizing Output | Each beam has a unique Beam Number (block duplicates). Block Total Yarn in Beams + Returned > Yarn Sent. Warn wastage % above Settings (3%) or pick-up % outside limits. Warn Bill Difference ≠ 0. After Submit: − At sizing, + beams ready, + returned yarn to Tana store, + wastage to Waste; Sizing Bill + ledger Credit; Gatepass Inward; returnable gatepass marked Returned; Sizing Input status updated. |
| BR-25 | Beam Loading | Loom must be Idle or Beam change; beam must be Ready. Loom gets Current Beam and Status Running. Stock: − 1 beam ready, + beam length meters On loom. |
| BR-26 | Beam Finished | Marks beam finished, loom → Beam change; unwoven tana to Waste: lbs = meters left × Yarn in Beam ÷ Beam Length. |
| BR-27 | Daily Production | One row per loom per shift. Block a second entry for the same loom, date and shift; block Meters > Max Meters; block Bana Issued > lot balance. Bana lot must match count and owner. Warn if bana issued on this beam exceeds expected + bana wastage limit. After Submit: − bana lbs; − tana meters from beam; meters to loom, weaver wages, month and job-work order. |
| BR-28 | Doffing | Than gets an auto number (printed label), Grade A/B/Rag, + meters to Grey cloth by quality, grade and owner. Traceability: beam, tana lot, bana lots since last doff. Warn measured GSM more than 5% off quality GSM. |
| BR-29 | Loom Status Board | Read only. Status Running / Stopped / Beam change / Repair / Idle. Amber below efficiency target, red when stopped. |
| BR-30 | Job Work Order | Links client yarn, production and conversion bill. Yarn reconciliation F-35; flag when wastage % > Allowed Wastage % (Settings default 3). Status Open / Partly delivered / Closed. |

## 5. Inventory rules (summary; full list INVENTORY_RULES.md)

| ID | Rule | PRD |
| --- | --- | --- |
| BR-40 | Every inventory figure is the sum of movements; every number can be clicked to open the movements behind it. | Part 6 |
| BR-41 | Stock Adjustment is Owner only, needs a reason, is logged, and writes a movement with source = adjustment. Places: Tana store, Bana store, Grey cloth, Waste. | Part 6 §3.6 |
| BR-42 | Waste Sale: − waste lbs, Amount = Weight × Rate, ledger Debit (or cash if paid now), Gatepass Outward, Other income in Cost Sheet. | Part 6 §3.5 |

## 6. Sales rules (PRD Part 7)

| ID | Rule |
| --- | --- |
| BR-50 | Sales Invoice sells only thans that are In stock, of the chosen quality and grade, with Owner = Own. Block: no thans; a than not In stock; Rate ≤ 0; credit check (FIN-30..35). |
| BR-51 | After Submit: − meters grey cloth; thans Sold and linked to the invoice; ledger Debit to buyer; invoice in Receivables with Due Date; Received Now creates a receipt allocated to this invoice and cash/bank money in; non-returnable Gatepass Outward; audit. |
| BR-52 | Cost of Cloth and Gross Profit on the invoice are hidden from Manager and Viewer. |
| BR-53 | Sales Return: thans from that invoice only; than → Returned and back In stock with the re-checked grade; + meters; Return Amount = meters × invoice rate; ledger Credit to buyer; invoice balance reduced; Reason required; Gatepass Inward. |
| BR-54 | Job Work Delivery: thans with Owner = this client; − client grey cloth; Conversion Amount F-21; ledger Debit to client; Receivables; Gatepass Outward; Conversion income in Cost Sheet. |
| BR-55 | Payments from buyers are recorded in Finance → Receive Payment so one payment can cover several invoices. |

## 7. Finance rules (summary; full list FINANCIAL_RULES.md)

Bills are promises; payments move money. Partial payments, oldest-first allocation, advances, bill status, credit limits and days, cheques, cash and bank, expenses, salaries, wages, advances to workers and the monthly cost sheet. See `FINANCIAL_RULES.md`.

## 8. Gate rules (PRD Part 9)

| ID | Rule |
| --- | --- |
| BR-70 | Gatepasses are created automatically at every point goods cross the gate (Bora Entry, Sizing Input, Sizing Output, Sales Invoice, Sales Return, Job Work Delivery, Waste Sale). Separate IN and OUT series. |
| BR-71 | A hand-made gatepass is a gate record only; it never moves stock. |
| BR-72 | Returnable defaults: Yes for Sizing Input and repairs; No for sales. Return Status stays Pending until the linked return is saved (e.g. Sizing Output marks GP-OUT Returned). |
| BR-73 | The guard confirms Left Gate / Entered with time; Pending Exits = outward passes with Left Gate = No. |

## 9. Masters rules (PRD Part 10)

| ID | Rule |
| --- | --- |
| BR-80 | Party Roles (multi-select: Supplier, Buyer, Sizing Unit, Job Work Client, Transporter, Waste Buyer, Other) decide which dropdowns show the party. |
| BR-81 | Party Opening Balance creates the ledger opening entry, with direction (they owe us / we owe them). |
| BR-82 | Credit Limit 0 = no credit (for buyers: cash sales only, Received Now must equal Invoice Total). Over-limit Action Warn/Block per party. Block-if-overdue days optional per party. |
| BR-83 | Quality recipe = tana count × bana count / EPI × PPI / width; derived fields F-01..F-06 are calculated, not typed. Crimp and wastage default from Settings. |
| BR-84 | Loom RPM defaults by type (Normal Power Loom 144; Automatic 144–210; Air Jet up to 1,000). Max meters/hour and expected meters/day are calculated. |
| BR-85 | Employee Pay Type decides Salaries (monthly) or Wages (per pick / per meter / daily). Managers see employees without pay rates. |
| BR-86 | Expense Heads have Group (Fixed/Variable) and Include in Cost per Meter (Yes/No). |
| BR-87 | Cash and Bank Accounts: Type Cash / Bank / Mobile wallet, opening balance and date; Current Balance calculated. |

## 10. Reports (PRD Part 11)

| ID | Rule |
| --- | --- |
| BR-90 | Every report has a date range, filters, totals, PDF and Excel export, and print. |
| BR-91 | Reports with salaries, costs or profit follow View Salaries and View Costs and Profit permissions. |
| BR-92 | Aging buckets 0–30, 31–60, 61–90, 90+ (F-34). |

## 11. Golden workflow (PRD Part 13)

The ten-step story (BE-0045 → SI-012 → SO-012 → BL-0033 → PR-2201…2234 → TH-0501…0510 → SA-0033 → RCV-0051 → cheque cleared → PAY-0090) and its balance checks are the master acceptance scenario. It is restated with expected values in `.claude/skills/stockflow-qa-engineer/references/golden-scenario-part13.md`.

## 12. Things that are NOT decided

See `OPEN_QUESTIONS.md`. Never resolve an OQ, PD or EQ item in code, tests or docs by assumption.
