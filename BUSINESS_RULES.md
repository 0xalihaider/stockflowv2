# StockFlow Business Rules

**Source:** `docs/prd/StockFlow-PRD-v3.md` (PRD v3, 21 Dec 2026; the PDF `docs/prd/StockFlow-PRD-v3.pdf` wins if the two differ). Companion: `docs/prd/StockFlow-FieldGuide-v2.md` (the PRD wins over it). v2 is archived in `docs/prd/archive/`; the v2 → v3 differences are in `docs/prd/V3_DELTA.md`. This file indexes the business rules by ID so skills, tests and reviews can cite them. It restates the PRD; it does not add requirements. Precedence: **PRD > this file and the other rule files > skills**. A conflict is a bug: log it in `OPEN_QUESTIONS.md` and follow the PRD.

Detailed rule sets live in: `INVENTORY_RULES.md` (INV-), `FINANCIAL_RULES.md` (FIN-, incl. payroll), `PERMISSIONS_REFERENCE.md` (PERM-), `OFFLINE_SYNC_RULES.md` (SYNC-), `FORMULAS_REFERENCE.md` (F-). Corner cases are cited by the PRD's own IDs (CC-01 to CC-74, PRD Part 17).

**ID policy.** IDs from v2 keep their meaning. A rule v3 drops is marked **Retired in v3** and its ID is never reused. New v3 rules take free numbers inside their section's band (e.g. processing from BR-60). Retired behaviour that is already built stays readable behind a switch (ROADMAP "Flexible options").

## 1. The business (PRD Part 1)

A Pakistani power-loom factory buys yarn, weaves grey cloth, and sells it grey, printed or packed; it also weaves clients' yarn for a fee (job work). Workers are paid a monthly salary or by contract (per meter, piece, beam or day).

```
Supplier ─► Bora Entry ─┬─ Tana ─► Sizing Input ─► Sizing Output (beam) ─► Beam Loading ─┐
                        └─ Bana ─► Bana Store ────────────────────────────────────────────┤
     Daily Production (switch) ─► Doffing (than) ─► Grey ─► [Printing] ─► Printed ─► [Packing] ─► Packed
                                      └─► contract earnings (Worker Ledger)          │
     Sales Invoice (Grey / Printed / Packed) ─► Sold, awaiting dispatch ─► Dispatch Gatepass ─► Buyer
```

## 2. Modules (PRD Part 3 §3.1, §3.2)

| # | Module | Sub-menus |
| --- | --- | --- |
| 1 | Dashboard | cards (Part 5) |
| 2 | Operations | 2.1 Bora Entry · 2.2 Yarn Purchase Return · 2.3 Sizing Input · 2.4 Sizing Output · 2.5 Direct Beam Receipt (switch) · 2.6 Beam Loading, Transfer and Finish · 2.7 Daily Production (switch, PD-42) · 2.8 Doffing · 2.9 Loom Status Board · 2.10 Job Work Orders (switch) |
| 3 | Processing (switch) | 3.1 Send for Processing · 3.2 Receive from Processing · 3.3 In-house Packing (switch) · 3.4 Unpack / Re-process · 3.5 Stock at Processors and Reconciliation |
| 4 | Inventory | 4.1 Stock Summary · 4.2 Yarn Stock · 4.3 Beam Stock · 4.4 Cloth Stock (PD-43) · 4.5 Waste Stock and Waste Disposal (switch) · 4.6 Than Tools · 4.7 Yarn Use Change · 4.8 Stock Adjustment · 4.9 Opening Stock · 4.10 Stock Movement History |
| 5 | Sales | 5.1 Sales Invoice · 5.2 Dispatch Gatepass (switch) · 5.3 Gatepass Register · 5.4 Sales Return · 5.5 Job Work Delivery and Conversion Bill (switch) · 5.6 Other Sales (PD-44) |
| 6 | Finance | 6.1 Payables · 6.2 Make Payment · 6.3 Receivables · 6.4 Receive Payment · 6.5 Party Ledger · 6.6 Cheque Register (switch) · 6.7 Cash and Bank Book · 6.8 Daily Expenses · 6.9 Monthly Cost Sheet |
| 7 | Workers and Payroll | 7.1 Employees · 7.2 Contract Rate Card (switch) · 7.3 Attendance (switch) · 7.4 Contract Earnings · 7.5 Advances and Loans · 7.6 Salary Sheet · 7.7 Contract Pay Sheet · 7.8 Pay Worker · 7.9 Worker Ledger |
| 8 | Masters | 8.1 Parties · 8.2 Quality Master · 8.3 Looms · 8.4 Process Types and Designs · 8.5 Expense Heads · 8.6 Cash and Bank Accounts · 8.7 Lists (PD-45) |
| 9 | Reports | 9.1 Production · 9.2 Stock · 9.3 Wastage · 9.4 Processing · 9.5 Finance · 9.6 Payroll · 9.7 Cost and Profit · Gate reports |
| 10 | Admin | 10.1 Users · 10.2 Roles and Permissions · 10.3 Field Visibility · 10.4 Feature Control · 10.5 Field Help · 10.6 Audit Log · 10.7 Integrity Check · 10.8 Settings |

v2's Gate module is gone (gatepass moved to Sales); Employees moved from Masters to Payroll; Staff Salaries, Weaver Wages and Advances left Finance.

PRD numbering note: inside Parts 6 to 14 the PRD numbers sections by menu number (Part 6 uses §2.x, Part 7 §3.x, Part 8 §4.x, Part 9 §5.x, Part 10 §6.x, Part 11 §7.x, Part 12 §8.x, Part 14 §10.x). Cite as "PRD Part 6 §2.3".

## 3. Global and platform rules

| ID | Rule | PRD |
| --- | --- | --- |
| BR-01 | **Four books** behind every screen: stock movements, party ledger, cash and bank book, worker ledger (khata). One Save can write to all four, and they must agree. | Part 3 §3.4 |
| BR-02 | Stock is never typed. It is always the sum of stock movements. | Part 3 §3.4; Part 8 |
| BR-03 | Party Balance = Σ Debit − Σ Credit. Positive = they owe us; negative = we owe them. | Part 3 §3.4; Part 10 §10.0 |
| BR-04 | Account Balance = Opening + Σ In − Σ Out. | Part 3 §3.4; F-29 |
| BR-05 | Every stock record carries an **Owner** (Own or a job-work client); processing keeps it. With the Job work switch off, Owner is hidden and always Own. | Part 1; Part 6 §2.1; Part 7 §7.0; Part 4 §4.3 |
| BR-06 | Entries are never deleted. Saved entries are edited (reverse old effects, write new, both versions kept) or cancelled (reverse all effects, mark Cancelled with reason, keep visible). An edit or cancel that would break a later entry is blocked and names that entry. | Part 4 §4.6; CC-74 |
| BR-07 | Masters (parties, qualities, looms, employees, accounts, process types, designs, list items) and users are never deleted; they are set inactive and leave dropdowns. | Part 12 §8.1, §8.7; Part 11 §7.1; Part 14 §10.1 |
| BR-08 | Every document gets an auto number from its series. v3 prefixes: BE-, YR-, SI-, SO-, DB-, BL-, PR-, TH-, PI-, PR-P-, IP-, SA-, GP-, SR-, JW-, JD-, OS-, WD-, PB-, PAY-, RCV-, EX-, SAL-, CPS-, PW-, ADV-, ADJ-; prefixes are Settings. v2's WG-, GP-IN-, GP-OUT- and the built WS- are **retired in v3** but stay valid for saved numbers. Gaps: PD-49 (PR- vs PR-P-), PD-50 (documents with no series). | Part 14 §10.8 |
| BR-09 | Every record stores the record before it, so the chain traces both ways: packed piece → in-house packing → printed lot → process issue → thans → loom, weavers → beam → sizing → lot → bora → supplier, and forward to sale, gatepass and receipt. | Part 7 §7.0; Part 15 |
| BR-10 | Every save, edit, cancel, approval, rejection, override, adjustment, login, failed login, permission change, field-visibility change, feature switch, help-text change and (where set) sensitive view is written to the Audit Log, with reason where required. | Part 14 §10.6 |
| BR-11 | Months locked by the Owner cannot be edited until the Owner unlocks them (Month lock switch; off = months stay open, edits still audited). | Part 10 §6.9; Part 4 §4.3; CC-66 |
| BR-12 | Masters must be set up before daily work starts; existing stock, balances and worker balances enter through the Opening Balances wizard (BR-47). | Part 12; Part 8 §4.9; CC-65 |
| BR-13 | Units: yarn in lbs, cloth in meters, packed goods in pieces (packs, cartons, bales with Multi-unit switch), money in Rs. Flexibility rule: yarn is stored in lbs and also accepted/shown in kg by conversion. | PRD "About the numbers"; Part 4 §4.3 |
| BR-14 | Settings supply defaults (Part 14 §10.8): bag weight 100 lbs, weighed vs bill tolerance 1%, crimps 8/5, wastage 3%, sizing wastage alert 3% and open-order alert 15 days, bana wastage alert 5% per beam (judged at Beam Finished), shifts Morning/Night 12 h, efficiency targets, pick rate unit (conversion only), contract split method (by shift meters), contract earning event (At Doffing), minimum wage Rs 40,000, advance approval Rs 20,000 and per-worker limit Rs 50,000, working days 30, OT factor 1.0, processing alert 15 days / over-receipt 3% / bill per issue, awaiting dispatch alert 3 days, overdue block days 60, large expense Rs 50,000, Manager same-day edit Off, overhead sharing By meters, rounding (BR-18 note), labels language and help order, prefixes. Code reads Settings, never literals. | Part 14 §10.8 |
| BR-15 | **Detail View**: every row of every list (entries, stock, ledgers, reports, dashboard lists) opens a read-only view with tabs Summary, Lines, Effects (all four books), Linked entries, Attachments, History; Prev/Next within the filtered list; cancelled entries show a red CANCELLED band with reason. Buttons appear only with permission and an unlocked month. It obeys Field Visibility, works offline with a "last synced" note, and logs "viewed by" only for sensitive screens (setting). | Part 4 §4.1 |
| BR-16 | **Field Visibility**: each field is Editable, View only or Hidden per role with per-user exceptions; rules and enforcement are PERM-13 to PERM-16. | Part 4 §4.2; Part 14 §10.3 |
| BR-17 | **Feature switches** (Owner only, audited, Admin → Feature Control): Waste tracking, Dispatch Gatepass, Processing, In-house Packing, Job work, Direct Beam Receipt, Contract pay, Attendance register, Daily Production entry, Pick counter, Than weight / GSM check, Cheques, Credit limits, Month lock, Minimum wage check, Multi-unit packed goods. Off hides screens, fields, cards and reports but never deletes data, and each switch has a defined off-behaviour so no quantity goes unexplained. A switch-off runs its check and lists the open records that prevent it (CC-67). Parent off turns children off; child on asks to turn the parent on. Turning back on shows old data untouched. | Part 4 §4.3; Part 14 §10.4 |
| BR-18 | **Field Help ⓘ** on every field, column header, filter, card and setting; F1 opens an English + Urdu pop-up (Urdu right-to-left, Nastaliq); hover tooltip = first English sentence; text stored with the app and in the database (works offline); Owner edits are versioned with "Reset to default"; help for a hidden field is never shown. Release fails if any field lacks English or Urdu text (CC-73). Per-user label language (English / Urdu / both) and help order. Rounding (Part 14 §10.8): full precision, round only at display and final totals; money 2, lbs 2, meters 1, pieces 0 places (EQ-01). | Part 4 §4.4; Part 14 §10.5, §10.8 |
| BR-19 | **Common list behaviour** on every list: search, date range, filters, column chooser (only columns the role may see), sort, totals row, Excel and PDF export, print, row → Detail View, paged loading. | Part 4 §4.5 |

## 4. Operations rules (PRD Part 6)

No Operations screen creates a gatepass (BR-38).

| ID | Screen | Rule |
| --- | --- | --- |
| BR-20 | Bora Entry | One entry = one supplier bill; several lines. Each line needs **Use** (Tana/Bana) which routes the yarn to Tana or Bana store. Each line records **Bill lbs** (F-11) and **Weighed lbs** (default = Bill lbs); Short/Excess = F-36. Optional Job Work Order (if Owner ≠ Own), Vehicle No, Driver Name / Phone. §2.1 |
| BR-21 | Bora Entry | Block: no supplier; no lines; line without Use; Bags ≤ 0; Lot No already used; Paid Now > Bill Amount; Owner = Own with Rate = 0. Warn: Weighed differs from Bill by more than the Settings tolerance (1%); supplier balance would exceed the supplier's credit limit (FIN-36). §2.1 |
| BR-22 | Bora Entry | After Submit: yarn lot per line (cost per lb = bill amount ÷ weighed lbs if they differ); + Weighed lbs to Tana/Bana store; if Owner = Own a Supplier Bill (Due Date F-23) and ledger Credit; Paid Now > 0 → payment allocated to this bill (needs payment permission, FIN-11); "Claim from supplier" ticked on a short → debit note (FIN-19); dashboard and audit. **No gatepass.** §2.1 |
| BR-23 | Sizing Input | Accepts **one or more Tana lots** of the same count and owner, each with balance > 0; beams link to all of them (CC-04). Block Total Weight > lot balance. Warn Yarn Needed > Total Weight. Stock: − Tana store, + At sizing (party). Prints a **Sizing Challan** (Vehicle, Driver); no gatepass. Status Open / Partly received / Closed. §2.3 |
| BR-24 | Sizing Output | Beams may return in several outputs. Unique Beam Number per factory (CC-08). **Close Sizing Input?** checkbox (default ticked when all ordered beams are in); wastage (F-08) only at close, to Waste (sizing) or auto write-off when Waste tracking is off. Block Yarn in Beams + Returned > yarn still at sizing. Warn wastage % above 3%, pick-up % outside limits, Bill Difference ≠ 0, order open more than 15 days (CC-06). After Submit: − At sizing, + beams ready, + returned yarn to Tana store, sizing bill + ledger Credit, Sizing Input status. No gatepass. §2.4 |
| BR-25 | Beam Loading | Loom must be Idle or Beam change; beam must be Ready; one beam per loom, two only on a double-beam loom. Records Fitter (Knotter) (per-beam contract earning, FIN-63) and Weaver(s) by shift. Stock: − 1 beam ready, + beam length meters On loom. §2.6 |
| BR-26 | Beam Finished | Blocked while thans woven on the beam are not doffed (a last-than doffing is prompted). Loom → Beam change. Unwoven tana = beam-end yarn (F-50): user chooses **Waste** or a reusable **BE-yarn lot** in Tana store (CC-10). The beam's bana reconciliation runs now: bana wastage (F-18) to Waste (bana) or auto write-off; warn above the 5% alert (CC-11). §2.6 |
| BR-27 | Daily Production (switch) | One row per loom per shift. Block a second row for the same loom, date and shift; block Meters > Max Meters; block Bana Issued > lot balance; bana lot must match count and owner (CC-12). After Submit: bana moves Bana store → **On loom (bana)**; − tana meters from the beam; meters stored per loom, shift and weaver. **It pays no one**: its meters only split a than between shift weavers (F-39). Off → BR-34. §2.7 |
| BR-28 | Doffing | Than gets an auto number (label/barcode); Grade A / B / Rag / Fent (Lists master); + meters to Grey cloth by quality, grade, owner; bana for the than moves On loom (bana) → cloth; a than crossing a beam change links to both beams (CC-14). Block Meters ≤ 0; warn Meters > beam's expected cloth left + 3% (Owner may confirm, CC-16); Weight/GSM under its switch, warn > 5% off. Than Cost is provisional (meters × latest cost per meter), final at month lock (FIN-55). Contract earnings: BR-35. §2.8 |
| BR-29 | Loom Status Board | Read only; tile shows weavers per shift and cloth on loom since last doff; tile opens the loom's Detail View. Status Running / Stopped / Beam change / Repair / Idle; amber below efficiency target, red when stopped. Stopped and Repair are recorded on a **Loom Status form** (date, time, status, reason) by Manager or Owner, audited, with start and end for downtime (CC-21). §2.9 |
| BR-30 | Job Work Order (switch) | Links client yarn, direct beams, cloth, deliveries and conversion bill. Basis per pick per meter / per pick per yard / per meter (PD-70). **Processing by us allowed?** blocks Process Issue of client cloth when No (CC-35). Yarn reconciliation F-35; flag wastage % > Allowed (3). **Cannot be Closed until Yarn Still Held = 0** (returned, delivered as cloth, or written off with the client's agreement and a reason). Status Open / Partly delivered / Closed. §2.10 |
| BR-31 | Yarn Purchase Return | Against a Bora Entry and a lot of that entry; − lbs from the store; Return Amount F-37 as ledger Debit, bill balance reduced (FIN-20); Reason required. Block lbs > lot balance; block client yarn (use BR-36). §2.2; CC-02 |
| BR-32 | Direct Beam Receipt (switch) | Beams not from our Sizing Input: from a job-work client (Owner = client, optional Job Work Order) or **bought** from a supplier or sizing unit (creates a supplier bill, FIN-22). Block duplicate beam numbers. + Beams ready. Series DB- (PD-36). §2.5; CC-07 |
| BR-33 | Beam Transfer | Moves a partly woven beam to another loom; records from/to loom, meters left, date, reason. No stock leaves On loom; only the loom link changes. §2.6; CC-09 |
| BR-34 | Bana Issue to Loom | When Daily Production is off: simple form (date, loom, lot, lbs) moving bana to On loom (bana); efficiency is not calculated; Doffing is the only production entry. §2.7; Part 4 §4.3 |
| BR-35 | Doffing → contract earnings | For each contract worker on the loom with a per-meter basis: share by shift meters since last doff (default), Equal or Manual % (F-39); Earning F-38 at the rate-card rate valid on the doffing date (earning date = doffing date). Block a missing rate (CC-55); block shares not totalling 100% (CC-13). Without production rows the split falls back to the loom's default weaver(s) (PD-46). Rules FIN-62 to FIN-64. §2.8 |
| BR-36 | Client Yarn Return | From the Job Work Order: lot, lbs, vehicle, reason; − lbs client stock (answers PD-37). §2.10 |
| BR-37 | Sizing claim | Yarn a sizing unit never returns becomes wastage at close and "can be claimed" (PD-75). CC-06 |
| BR-38 | All Operations | No Operations screen creates a gatepass. Vehicle No and Driver stay as plain fields and print on the entry's challan. v2 gatepass behaviour is retired (BR-70 to BR-72). Part 6 intro; Part 9 §5.2 |

## 5. Processing rules (PRD Part 7, switch "Processing")

| ID | Rule | PRD |
| --- | --- | --- |
| BR-60 | Stages: Grey → At processor (party) → Printed → At processor (packer) → Packed; plus Fents and a process-loss movement; grey may go straight to packing (CC-31). The Process Types master defines input/output stage, unit, allowed loss %, normal days, charge basis, bill per issue or receipt; new types need no code (CC-38). | §7.0; Part 12 §8.4 |
| BR-61 | Printed cloth is tracked by printed lot (PL-), packed goods by packed lot (PK-) with optional rolls/cartons; every processed lot links to the thans or lots it came from. | §7.0 |
| BR-62 | **Send for Processing** (PI-): items of the source stage move to At processor (party), still ours and counted. Part of a than is split first (BR-45). Block items not In stock or not of the source stage; block client cloth unless the order allows it. Warn if the processor holds cloth older than the alert days. Prints a Processing Challan; no gatepass (OQ-10). | §3.1 |
| BR-63 | **Receive from Processing** (PR-P-): against an open issue, in several parts (CC-23); buckets Good, Rejected, Returned unprocessed, Fents; loss (F-44) only when "Close issue" is ticked. Block a receipt above Still at processor + 3% (over-receipt above needs Owner approval, CC-25); block closing with negative loss; warn Loss % > allowed and offer a claim by debit note (CC-24, CC-28); warn bill ≠ rate × quantity (CC-29). Processed lot cost F-46. | §3.2 |
| BR-64 | **In-house Packing** (IP-, switch): one entry consumes printed lots or grey thans, makes a packed lot plus fents and loss; optional packing material cost (lot cost or head "Packing material", CC-36); packers earn per piece (FIN-63). | §3.3 |
| BR-65 | **Unpack / Re-process / Repack**: each a normal entry with reason; meters and cost preserved (CC-34); re-process is a new issue whose source is the B-grade printed lot. | §3.4 |
| BR-66 | **Stock at Processors**: per processor open issues, sent, buckets, loss, still at processor, days out; printable Processor Statement (CC-37). A closed issue has Still at processor = 0 (INV-R10). | §3.5 |

## 6. Inventory rules (summary; full list INVENTORY_RULES.md)

| ID | Rule | PRD |
| --- | --- | --- |
| BR-40 | Every inventory figure is the sum of movements; every number opens the movements behind it and each reference its Detail View. | Part 8; §4.10 |
| BR-41 | Stock Adjustment is Owner only, needs a reason, is logged, writes a movement with source Adjustment, and shows in the Integrity Check as an explained difference. Places: Tana, Bana, Grey, Printed, Packed, Fents, Waste, At processor (after agreeing a statement). | §4.8 |
| BR-42 | **Retired in v3.** Waste Sale (WS-) is replaced by Waste Disposal → Sell (BR-43) and Other Sales (BR-56). Built WS- documents stay readable and cancellable behind a switch. | §4.5; §5.6 |
| BR-43 | **Waste Disposal** (WD-): waste type, owner, lbs, action Sell / Reuse / Give away / Write off / Return to client. Sell creates an Other Sale; Reuse adds lbs to a chosen lot (PD-74); reason required for Give away and Write off; client waste only Return to client or Write off. Each waste type has a default action (OQ-17). | §4.5; Part 12 §8.7 |
| BR-44 | **Waste tracking off**: wastage is still calculated and recorded, then written off at once with reason "Waste tracking off" (one automatic Disposal per source entry). | §4.5; Part 4 §4.3 |
| BR-45 | **Than Tools**: Regrade (reason; earning adjustment if rates differ by grade, CC-17); Split into TH-0501-1, -2 with meters adding up to the original plus a typed cut loss (CC-18); Mark as Fent / Rag (meters and cost move, CC-19). | §4.6 |
| BR-46 | **Yarn Use Change**: moves lbs between Tana and Bana store with reason; the lot keeps its cost and history (CC-03). | §4.7 |
| BR-47 | **Opening Balances wizard**, Owner only, once, re-openable until the first month is locked: yarn lots, beams (ready and on loom), cloth by stage incl. open issues at processors, waste by type, party openings and open bills/invoices, cash and bank openings, worker opening balances; dated the go-live date (PD-58, PD-79). | §4.9; CC-64, CC-65 |

## 7. Sales and dispatch rules (PRD Part 9)

| ID | Rule |
| --- | --- |
| BR-50 | Sales Invoice lines have a **Sale Type** (Grey / Printed / Packed / Fent; Printed and Packed need the Processing switch); items are thans, printed lots/rolls, packed lots/cartons or fent lots (part lots allowed); unit by type; Rate defaults from the quality's or design's standard rate for that type; Amount F-22. Block: no lines; item not In stock; Rate ≤ 0; quantity more than the item holds; credit check (FIN-30 to FIN-37). §5.1; CC-39 |
| BR-51 | After Submit: items Sold and linked; stock moves to **Sold, awaiting dispatch** (still counted, not sellable, CC-40); ledger Debit to buyer; Receivables; Sales This Month by type; Received Now → receipt allocated to this invoice. **No gatepass at save**: Dispatch Status Not / Partly / Dispatched; Dispatch Method "Later on gatepass" (default) or "Buyer collects now" (gatepass opens after save, CC-44). Delivery Address from the party. §5.1 |
| BR-52 | Cost of Goods (Σ item cost) and Gross Profit on the invoice follow view_costs_profit and Field Visibility. §5.1 |
| BR-53 | Sales Return: only **dispatched** items of that invoice (undispatched → edit or cancel the invoice); goods go back to **the stage they were sold from** with a Return Grade; part quantity of lots allowed; Return Amount = quantity × invoice rate less a share of discount (PD-69); ledger Credit; Reason from a list (Weaving fault / Print fault / Short length / Wrong item / Other); optional Charge to weaver (FIN-73); paid invoice → buyer advance or refund, user chooses (FIN-23); **no gatepass**. §5.4; CC-45 to CC-47 |
| BR-54 | Job Work Delivery (switch): thans with Owner = this client go to **Sold, awaiting dispatch (client)** and leave on a Dispatch Gatepass; Conversion Amount F-21 (or per meter, PD-70); optional Processing charges when we printed or packed the client's cloth; ledger Debit; Receivables; conversion income in the Cost Sheet. §5.5 |
| BR-55 | Payments from buyers are recorded in Finance → Receive Payment so one payment can cover several invoices. Part 9 intro |
| BR-56 | **Other Sales** (OS-): same layout as the invoice with Sale Type Waste (lbs by waste type), Yarn (lot, lbs) or Fent (meters); a waste sale is created by Waste Disposal → Sell; leaves on a Dispatch Gatepass; Other income in the Cost Sheet. §5.6; CC-49 |
| BR-57 | An invoice cannot be cancelled after its goods left on a gatepass; make a Sales Return. CC-48 |

## 8. Dispatch Gatepass rules (PRD Part 9 §5.2, §5.3; v2 Gate module)

| ID | Rule |
| --- | --- |
| BR-70 | **Retired in v3.** Automatic gatepasses at Bora Entry, Sizing Input/Output, Sales Return and Waste Sale, and separate IN/OUT series. Old GP-IN-/GP-OUT- passes stay readable. (Part 20 Q1 = OQ-10.) |
| BR-71 | **Retired in v3.** Hand-made ("repair part") gatepasses. |
| BR-72 | **Retired in v3.** Returnable gatepasses and their Return Status. |
| BR-73 | The guard ticks **Left Gate** with time (only after Save); until then the gatepass shows in **Pending Exits** (PD-57). |
| BR-74 | **Dispatch Gatepass** (GP-, switch) is the only gatepass: one vehicle may carry several invoices, Job Work Deliveries and Other Sales, even for different buyers (CC-42); one invoice may go in several vehicles (CC-41). Vehicle No required; Driver name, phone, CNIC; Transporter and Bilty/LR No; Packages; Loaded By; Checked By (user); photo. After Submit: items Sold, awaiting dispatch → **Dispatched** (out of stock); invoice dispatch status updates. Block an item already dispatched, a gatepass with no items, Left Gate before Save; warn an invoice awaiting dispatch more than 3 days. |
| BR-75 | Cancelling a gatepass returns its items to Sold, awaiting dispatch (CC-43); after Left Gate only the Owner may cancel, with reason. |
| BR-76 | Dispatch Gatepass switch **off**: goods are dispatched when the invoice is saved; Vehicle No and Driver appear on the invoice. Switch-off only when no invoice is awaiting dispatch. |
| BR-77 | **Gatepass Register** lists dispatch gatepasses only; filters incl. "not yet left gate"; printable daily gate report. |

## 9. Workers and Payroll (PRD Part 11; full list FINANCIAL_RULES.md §5)

Two pay types (Salary, Contract), a Worker Ledger per worker, contract earnings at Doffing, advances and loans with a recovery plan, Salary Sheet, Contract Pay Sheet, Pay Worker and Final Settlement: FIN-40 to FIN-44 and FIN-60 to FIN-73.

## 10. Masters rules (PRD Part 12)

| ID | Rule |
| --- | --- |
| BR-80 | Party Roles (multi-select: Supplier, Buyer, Sizing Unit, Job Work Client, Printer, Packer, Other Processor, Transporter, Waste Buyer, Other) decide which dropdowns show the party. Parties also hold optional Default Rates per type, several Delivery Addresses, and show Cloth Held for processors. §8.1 |
| BR-81 | Party Opening Balance creates the ledger opening entry, with direction (they owe us / we owe them) (PD-58). §8.1 |
| BR-82 | Credit Limit 0 = no credit (buyers: cash sales only). Over-limit Action Warn/Block per party. Block-if-overdue days per party win over Settings (CC-50). §8.1 |
| BR-83 | Quality recipe = tana count × bana count / EPI × PPI / width; derived fields F-01 to F-06 (Total Ends incl. Selvedge) are calculated. New fields: Weave, Reed Count, Ends per Dent, Selvedge Ends, Standard Than Length, standard sale rates (Grey / Printed / Packed), Conversion Rate, Expected Meters per Day. A **Quality Info panel** opens wherever a quality is chosen. Warn EPI/PPI outside 20–200 or count outside 6–120; block a duplicate recipe name; block deactivating a quality with stock. §8.2 |
| BR-84 | Loom RPM defaults by type (Normal Power Loom 144; Automatic 144–210; Air Jet up to 1,000; PD-34). Looms record Double beam? and Weavers by shift; Max meters/hour (F-14) and expected meters/day are calculated. §8.3 |
| BR-85 | Employees moved to Payroll (Part 11 §7.1). Pay Type is **Salary or Contract** (v2's Monthly salary / Per pick / Per meter / Daily are retired as pay types; old values stay readable). Rules FIN-61. Managers see name, job and loom only (FIN-42). |
| BR-86 | Expense Heads have Group (Fixed/Variable) and Include in Cost per Meter (Yes/No); suggested heads add Packing material. §8.5; Part 10 §6.8 |
| BR-87 | Cash and Bank Accounts: Type Cash / Bank / Mobile wallet, opening balance and date; Current Balance calculated. §8.6 |
| BR-88 | **Lists** master: Shifts (name, hours), Stop Reasons, Grades (A, B, Rag, Fent, with sale-rate % of A), Yarn Types, Units, Waste Types (default disposal action), Jobs; add, rename, deactivate, never delete a used item. §8.7 |
| BR-89 | **Process Types**, **Designs** (number, name, process type, colour ways, sample photo, standard rate) and **Packing Specs** (piece length, pieces per pack, packs per carton, material cost per piece). §8.4 |

## 11. Reports and Integrity (PRD Part 13; Part 14 §10.7; Part 18)

| ID | Rule |
| --- | --- |
| BR-90 | Every report has a date range, filters, totals, PDF and Excel export, print, and row → Detail View; reports follow Field Visibility and Feature Control (a report whose feature is off is hidden; combined reports drop the column). |
| BR-91 | Reports with salaries, payroll, costs or profit follow View Salaries and View Costs and Profit (and Field Visibility). |
| BR-92 | Aging buckets 0–30, 31–60, 61–90, 90+ (F-34). |
| BR-93 | **Integrity Check** runs the Part 18 equations (INV-R1 to INV-R14, FIN-E4, FIN-60) nightly and on demand; each shows Pass/Fail, the difference and the records; failures appear on the Owner's dashboard. It never fixes data; a correction is a normal entry with a reason. |

## 12. Golden workflow (PRD Part 15)

The fifteen-step story (BE-0045 → SI-012 → SO-012 → BL-0033 → PR-2201…2234 → TH-0501…0510 with contract earnings → Beam Finished → PI-0007 → PR-P-0010/0011 → IP-0004 → SA-0033 254,100 → GP-0205 → RCV-0051 → PAY-0090 → ADV-021/PW-0102) and its balance checks are the master acceptance scenario. Known inconsistency in the worker check: PD-48. The QA reference `.claude/skills/stockflow-qa-engineer/references/golden-scenario-part13.md` still restates the v2 Part 13 story until it is updated.

## 13. Things that are NOT decided

See `OPEN_QUESTIONS.md`. Never resolve an OQ, PD or EQ item in code, tests or docs by assumption; build the flexible option listed in ROADMAP "Flexible options".
