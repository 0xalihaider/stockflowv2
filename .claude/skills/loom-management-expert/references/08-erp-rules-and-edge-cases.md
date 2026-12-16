# 08. ERP business rules, edge cases, master data, review checklist

These are [R] recommended design rules unless tagged. They are written so a developer can implement them and a mill manager can agree with them.

## 0. Module effects matrix (what each module does to stock and money)

| Module / document | Stock effect | Money effect |
| --- | --- | --- |
| Purchase order | none (commitment) | none |
| Gate inward/outward | none (confirms physical passage of a referenced document) | none |
| Yarn receipt (bora entry) | + yarn (lot, owner, store) | GRNI accrual if unbilled |
| Supplier bill / debit note | value adjustment only | + / − supplier payable |
| Purchase return | − yarn (same lot) | − payable |
| Client yarn receipt | + client yarn (owner = client), no value | none |
| Issue to sizer / sizing receipt | yarn moves store → sizer; beams created; spare back; waste recorded | sizing bill → payable; cost to beam |
| Beam load / unload / transfer | beam location and status change | none |
| Weft issue / return | bana store ↔ loom | none (cost when consumed) |
| Production entry | − beam warp (m), − weft at loom, + cloth WIP | wage accrual; overhead absorption |
| Doffing | − cloth WIP, + thans | none |
| Inspection / grading | than grade/status change; split creates child thans | NRV write-down if needed |
| Waste generation | + waste stock by type and owner | normal: in cost; abnormal: expense |
| Sales order / reservation | reserve thans | none |
| Delivery challan / sales invoice | − thans | + receivable, revenue, COGS |
| Sales return | + same thans | credit note, − receivable, reverse COGS |
| Conversion delivery / invoice | − client thans | + conversion receivable and income |
| Waste sale | − waste stock | + receivable/cash; by-product credit or other income |
| Stock adjustment (count) | ± by lot with reason | inventory gain/loss |
| Receipt / payment / cheque clearing | none | cash/bank ± , party ledger ± |
| Expense, salary, wage sheet | none | expense/payable; feeds cost per metre |
| Maintenance work order, spare issue | − spare parts | maintenance expense to loom/cost centre |

## 1. Data-integrity rules

| # | Rule | How to enforce | Edge cases |
| --- | --- | --- | --- |
| 1 | Stock cannot silently become negative | Check balance per (item, lot, owner, location) inside the posting transaction; block, or allow with a named permission and a "negative stock" flag that appears on reports | Backdated issue makes a later date negative: re-check all later balances, not just the posting date |
| 2 | Every stock movement has a source document | Stock ledger rows only created by posting a document; no direct edits; document type + no. + line on each row | Opening balances come from an "Opening stock" document |
| 3 | Every lot preserves ownership | Owner is part of the stock key; transfer between owners only by sale/purchase/conversion document | Client yarn mixed physically: system must still keep separate lots; joint beams (own + client yarn) only with explicit share lines |
| 4 | Beam history is traceable | Beam events are append-only (created, received, inspected, loaded, unloaded, transferred, completed) | Beam loaded on wrong loom: correct with unload + load events dated the same time, not an edit |
| 5 | Production links to the correct loom and beam | Production requires a loom with an active beam at that date/shift; quality = beam's quality | Production entered after the beam was unloaded: reject or require back-dated correction |
| 6 | Doffing reconciles with production | Per loom/beam: Σ production m vs Σ doffed m within tolerance; cloth on roller counted as WIP | Than doffed across two beams (knotted warp): attach to both beams with metres split |
| 7 | Sales deduct the correct thans | Invoice/challan lines reference than numbers; than status must be Available and owner = seller | Partial than sale: split first, then sell the child |
| 8 | Returns restore the correct stock | Return references original invoice + than numbers; restores at original cost | Returned than cut or damaged: return original then split/downgrade by inspection |
| 9 | Payments allocated correctly | Allocation table payment ↔ bills/invoices; unallocated = advance | Cheque bounced: reverse receipt and allocations; restore receivable; bank charges separate |
| 10 | Cancelled entries reverse their effects | Cancel posts a mirror document with same quantities, lots, rates, dates (or cancel date by policy) | Cancel a receipt whose lot was already issued: blocked until issues are cancelled, or negative-stock rule applies |
| 11 | History is never silently overwritten | Posted documents are immutable; amendments create a new version that cancels and replaces | Rate correction on a bill after costing closed: post an adjustment in the open period |
| 12 | Audit log for important changes | Who, when, what (old → new), why, for masters (rates, crimp, wastage limits) and documents | Deleted drafts still logged |
| 13 | Duplicate transactions prevented | Unique keys: supplier + bill no.; loom + date + shift for production; than no.; beam no.; gate entry + vehicle + time; idempotency key on offline sync | Two operators enter the same shift: second is blocked, offered as edit request |
| 14 | Units stay consistent | Each item has a base unit; conversion factors in master; rate unit stored with rate (per lb, per 10 lb, per kg, per bag, per m, per pick-m, per pick-yd) | Supplier bills per kg, store weighs in lb: convert at posting, keep both |
| 15 | Financial and inventory balances reconcile | Stock ledger value = inventory control accounts; party ledger = sum of open documents; cash book = counted cash | Goods received not billed (GRNI) accrual at month end |

Additional rules worth enforcing:
- Production picks ≤ rpm × elapsed minutes; metres ≤ theoretical at 100 %.
- Weft issue count/quality must match the loom's beam quality (or recorded substitution).
- Beam ends must equal the quality's ends (± selvedge) to load.
- Sizing set cannot close until sent = beams + spare + waste.
- Job-work deliveries cannot exceed client yarn available after allowance without approval.
- Credit-limit and overdue checks at sales order and invoice.
- Period lock: after month close, postings go to the next open period.
- Rates and qualities are effective-dated; documents use the version valid on their date.

## 2. Difficult edge cases and recommended handling

- **Back-dated entries**: allowed only inside open periods; re-run dependent calculations (beam remaining, stock balances, costing) and show what changed.
- **Weft lot change mid-beam**: two weft lots on one beam → production rows carry the lot; than may carry "mixed lot" flag (shade risk in dyeing).
- **Beam split across two qualities** (PPI change on the same beam): production rows carry quality; beam consumption still in warp metres.
- **Loom rpm changed mid-shift**: production uses a time-weighted rpm or two rows.
- **Than doffed with metres different from production**: accept doffed (physical) metres for stock; keep production for efficiency; report the difference.
- **Customer returns a than from another invoice**: block; require the correct invoice.
- **Client asks to buy factory's own yarn for their order**: sale of yarn (own → client) then conversion; never a silent owner swap.
- **Sizer returns a beam of another party**: receive under correct owner after verification; never into own stock.
- **Offline or multi-device entry**: per-device number series or server-assigned numbers at sync; conflict rule for the same loom/shift.
- **Rounding**: compute at full precision with decimals; round only for display or at a stated point (e.g. invoice line); never compare rounded values for equality.

## 3. Inventory inconsistency detection (queries to run)

| Symptom | Query idea | Likely cause |
| --- | --- | --- |
| Negative balance anywhere | balance < 0 by key and date | back-dated issue, missing receipt |
| Beam remaining < 0 | Σ warp consumed > beam length | wrong crimp, production on wrong beam |
| Weft waste < 0 or > limit | LF-28 per beam | weft issued to wrong loom, wrong PPI/count |
| Thans with no production | than's loom/beam had no production that date | fake or mis-keyed doffing |
| Production with no doffing for long | loom WIP > roller capacity | missing doffing entry |
| Sales of than not in stock | than status ≠ Available at invoice | double sale |
| Client yarn balance < 0 | client receipts − standard use − allowance | over-delivery, own yarn used without record |
| Gate outward without document | gate record with no stock doc | unrecorded dispatch |
| Stock value ≠ GL | per account | manual journals into inventory |

## 4. Master data and configuration (create before transactions)

Why first: every transaction references masters for validation, units, rates, owners and reporting; creating them on the fly causes duplicates ("30s", "30 s", "Ne30"), wrong units and unreportable data.

| Master | Key fields |
| --- | --- |
| Parties (one table, roles) | Name, type flags: supplier, buyer, sizer (sizing unit), job-work client, transporter; tax IDs; credit limit; credit days; opening balance; contact |
| Yarn types | Fibre/blend, spinning system, ply, carded/combed, filament/spun |
| Yarn counts | System (Ne/tex/denier), value, normalised tex |
| Yarn items | Type + count (+ brand) = item; base unit; tare defaults |
| Qualities (sorts) / fabric constructions | See file 03 I.3 (versioned) |
| Looms | See file 01 B.3 |
| Physical beams | Beam no., tare weight, flange size, owner |
| Employees / weavers | Role, wage method, rate, shift, ID |
| Shifts | Code, start, end, break minutes |
| Locations | Stores (yarn, bana, beam, fabric, waste, spares), sizer locations, client locations |
| Expense heads | Power, repairs, salaries, freight, etc.; cost-centre mapping |
| Cash and bank accounts | Opening balances; cheque books |
| Units of measurement | lb, kg, m, yd, in, cm, bag, than, beam, pick; conversion factors |
| Production settings | Default efficiency targets by loom type/quality; picks per rev; shift hours basis |
| Wastage limits | Sizing %, weft % by loom type, beam-end lb, fent % |
| Rate calculation settings | Yarn rate unit, sizing charge basis, wage basis and length unit, conversion basis, rounding rules |
| Grade rules | Points limits per grade per buyer |
| Number series | Per document type (and per device if offline) |

## 5. ERP review checklist (use to find missing rules in a proposed design)

1. Is there a quality master with crimp, reed width and computed lb/m, versioned by date?
2. Are yarn lots keyed by owner and location?
3. Is the beam a first-class object with events, linked to lots, sizing set and production?
4. Does production require loom + active beam + shift + weaver, and validate picks/metres?
5. Is weft issue reconciled against theoretical consumption per beam/period?
6. Is doffing reconciled with production, and are thans unique and traceable to loom/beam?
7. Does inspection set grade by documented points, with NRV for lower grades?
8. Are sales and returns than-based?
9. Is job-work stock separate, with client yarn reconciliation and allowance?
10. Do gate records reference operational documents without moving stock twice?
11. Is cancellation by reversal, with an audit trail?
12. Is cost per metre built from actual yarn, sizing, wages and overhead on normal capacity, with waste credit?
13. Are units and rate bases stored with every rate?
14. Are maintenance events tied to loom status and downtime?
15. Do inventory and finance balances reconcile, with period locks?
If any answer is "no", name the gap, its consequence, and the rule to add.
