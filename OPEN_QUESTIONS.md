# StockFlow Open Questions and Unresolved Decisions

**Source:** `docs/prd/StockFlow-PRD-v3.md` (PRD v3, 21 Dec 2026; the PDF wins if the two differ), Part 20 for client questions. v2 is archived in `docs/prd/archive/`; the v2 → v3 map is `docs/prd/V3_DELTA.md` (its section D lists the contradictions copied below as PD-42 to PD-68).

No OQ or EQ item here has a final client answer. Since 17 Dec 2026 each open item is built with the flexible option in `docs/plan/ROADMAP.md` "Flexible options", which overrides the "Until answered" and "Proposed handling" columns. Otherwise, skills and code must **keep each item configurable or blocked** until the client (or the PRD owner, for PD items) answers. When an item is answered, record the answer, the date and who decided it in the answer log, update the PRD, and only then change rules or code.

Where PRD v3 settles a PD or EQ item, the "PRD v3" column says **Answered by PRD v3 Part X** and whether the **built default differs** (the code still follows the old default until its roadmap step changes it). Locations in the "PRD location" column of PD-01 to PD-41 and EQ items cite PRD v2 (archived); the "PRD v3" column gives the v3 place.

Three groups:

- **OQ**: client questions. OQ-01 to OQ-09 are the nine v2 Part 16 questions (kept verbatim); v3 Part 20 repeats them as Q2 to Q10 with defaults. OQ-10 to OQ-19 are new in v3 Part 20.
- **PD**: places where the PRD is ambiguous, contradicts itself or another source, or where its examples disagree with its formulas. They need the PRD owner's confirmation.
- **EQ**: decisions the PRD does not cover but that the architecture (offline-first SQLite, Supabase, desktop release) forces. They change what users see, so they need the client's sign-off.

## PRD v3 Part 20 questions (verbatim)

| v3 Q | ID | Question as printed in PRD v3 Part 20 |
| --- | --- | --- |
| 1 | OQ-10 | Gatepass scope. v3 makes gatepasses only for sales dispatches (sales invoices, job-work deliveries, waste and other sales). Should cloth sent to a printer or packer also get a gatepass? It physically leaves the gate. Default: no gatepass; a Processing Challan is printed instead. |
| 2 | OQ-01 | Is sizing charged per beam or per lb? (Both supported; default per beam.) |
| 3 | OQ-02 | Are per-pick conversion rates quoted per meter or per yard? (Setting.) |
| 4 | OQ-03 | How many shifts, and how many hours each? (Default 2 × 12 h.) |
| 5 | OQ-04 | Should a Manager record payments and receipts? (Default: off.) |
| 6 | OQ-05 | Should the Viewer see money cards and finance reports? (Default: no.) |
| 7 | OQ-06 | Over-limit buyers: warn or block by default? (Default: warn.) |
| 8 | OQ-07 | Overheads shared across qualities by meters or picks? (Default: meters.) |
| 9 | OQ-08 | Is sales tax (GST) charged on invoices? If yes, tax fields and a tax report are added. |
| 10 | OQ-09 | More than one company or location in the same software? (Default: one.) |
| 11 | OQ-11 | When is a contract weaver's pay earned: at Doffing (than measured, default, as described by the client) or from Daily Production meters (paid before the than is cut)? Both can be supported by a setting. |
| 12 | OQ-12 | Do contract rates differ by grade (A / B / rag)? By loom type? (Default: by quality and grade.) |
| 13 | OQ-13 | Are helpers, knotters or packers also on contract? With which basis (per piece, per beam, per day)? |
| 14 | OQ-14 | Should advances be recovered in full at the next payment by default (as in the client's example) or in instalments? (Default: full for advances, instalments for loans.) |
| 15 | OQ-15 | Do printers charge per meter sent, per meter received, or per piece? Normal allowed length loss % for printing? (Default: per meter received, 6%.) |
| 16 | OQ-16 | Is packing done in-house, by an outside packer, or both? What are the pack sizes (meters per piece, pieces per pack, packs per carton)? |
| 17 | OQ-17 | What should happen to waste by default: sell, reuse, give away or write off? |
| 18 | OQ-18 | Should field labels on screens be in Urdu, English or both, or only the help pop-up in both? (Default: English labels, help in both.) |
| 19 | OQ-19 | Should a sales return for a weaving fault be charged to the weaver? (Default: off.) |

## OQ: client questions

OQ-01 to OQ-09: question text copied unchanged from PRD v2 Part 16.

| ID | Question | Where it matters | Until answered | PRD v3 (Part 20) |
| --- | --- | --- | --- | --- |
| OQ-01 | Is sizing charged **per beam** or **per lb**? | Sizing Input Expected Bill, Beam Cost share, Cost Sheet sizing line | Keep Rate Basis as a per-party/per-entry dropdown; support both | Still open (Q2); default per beam; built both: matches |
| OQ-02 | Are per-pick rates (wages and conversion) quoted **per meter** or **per yard**? | F-19, F-21, Settings "Pick rate unit" (v3: conversion only) | Read the unit from Settings; never hard-code; tests cover both | Still open (Q3); setting; built per meter: matches |
| OQ-03 | How many shifts, and how many hours each? | Production shift dropdown, contract split | Shifts and hours from Settings / Lists master | Still open (Q4); default 2 × 12 h: matches |
| OQ-04 | Should a **Manager** be able to record payments and receipts, or only the Owner and Accountant? | Make / Receive Payment "(setting)"; Paid Now / Received Now | Permission setting | Still open (Q5); default off; built off: matches |
| OQ-05 | Should the Viewer see money cards and finance reports? | Dashboard money cards, Finance reports | Permission setting | Still open (Q6); default no; built no: matches |
| OQ-06 | Over-limit buyers: **warn** or **block** by default? | Party "Over-limit Action" default | Settings default, per party | Still open (Q7); default warn; built warn: matches |
| OQ-07 | Should overheads be shared across qualities **by meters** or **by picks**? | Cost per Meter by Quality | Setting "Overhead sharing" | Still open (Q8); default meters: matches |
| OQ-08 | Is sales tax (GST) charged on invoices? If yes, tax fields and a tax report are needed. | Sales Invoice, Conversion Bill, Other Sales, reports | No tax maths by default | Still open (Q9); no default stated; built tax off |
| OQ-09 | Will the factory need more than one company or location in the same software? | Data model keys, RLS, numbering | Keys reserved; do not build multi-company | Still open (Q10); default one: matches |
| OQ-10 | Should cloth sent to a printer or packer also get a gatepass? | Process Issue / Receipt, Dispatch Gatepass, retired IN/OUT gatepass code (BR-70 to BR-72) | No gatepass; Processing Challan; old gatepass code kept behind a switch | New (Q1) |
| OQ-11 | Contract pay earned at Doffing or from Daily Production meters? | FIN-62, FIN-43, Settings "Contract earning event" | At Doffing; the other option behind the setting | New (Q11) |
| OQ-12 | Do contract rates differ by grade? By loom type? | Rate Card lookup (FIN-65) | Rate Card supports quality, grade and loom type; default rows by quality and grade | New (Q12) |
| OQ-13 | Helpers, knotters, packers on contract, and on which basis? | Rate Card bases, FIN-63 | All four bases available | New (Q13) |
| OQ-14 | Advances recovered in full at next pay or in instalments? | Recovery Plan default (FIN-66) | Full for Advance, Instalment for Loan | New (Q14) |
| OQ-15 | Printer charge basis and allowed loss %? | Process Types master, F-44 to F-46 | Per meter received, 6% (master values) | New (Q15) |
| OQ-16 | Packing in-house, outside or both; pack sizes? | In-house Packing switch, Packing Specs | Both available; sizes in Packing Specs | New (Q16) |
| OQ-17 | Default waste action? | Waste Types default action (BR-43) | Per waste type in the Lists master; no global default | New (Q17) |
| OQ-18 | Field labels in Urdu, English or both? | Per-user label language (BR-18) | English labels, help in both; per-user setting | New (Q18) |
| OQ-19 | Charge a weaving-fault sales return to the weaver? | Sales Return, FIN-73 | Setting, default off | New (Q19) |

## PD: PRD ambiguities, contradictions and example mismatches

### PD-01 to PD-41 (found in PRD v2)

| ID | Finding | PRD v2 location | Proposed handling (needs confirmation) | PRD v3 |
| --- | --- | --- | --- | --- |
| PD-01 | F-18 example (4.8%) is computed on the whole beam; the single shift row gives 5.54%. Per entry, per beam or per period? | Part 14 F-18; Part 5 §2.5 | Per beam; per-row figures information only | **Answered by PRD v3 Part 6 §2.6, Part 16 F-18**: per beam, judged at Beam Finished on doffed meters. **Built differs**: warns at each production entry (P5-25) |
| PD-02 | Beam Cost example 87,320 rounds Yarn in Beam to 224.4 first; full precision 87,322.02. | Part 5 §2.3 | Depends on EQ-01 | Partly answered by Part 14 §10.8 (full precision, round at display and final totals); Part 6 §2.4 still prints 87,320 |
| PD-03 | Cost Sheet example tana/bana lbs are recipe figures incl. 3% wastage, but the formula says actual movements; tana meters → lbs conversion not written. | Part 8 §5.12; Part 5 §2.5 | Actual movements; convert with the beam's own Yarn in Beam ÷ Beam Length | **Answered by Part 10 §6.9 note** (actual movements): matches. Meters → lbs conversion still not written |
| PD-04 | Than cost 180.06/m on the invoice vs 251.49/m on the Cost Sheet. | Part 7 §4.1; Part 8 §5.12 | Than cost from the Cost Sheet, provisional until lock | **Answered by Part 6 §2.8, Part 10 §6.9**: provisional from latest cost per meter, final at month lock. **Built partly differs**: provisional only, no update at lock yet |
| PD-05 | Doffing weight 19.0 kg vs 19,040 g in the formula. | Part 5 §2.6 | Use the entered weight | **Answered by Part 6 §2.8** (kg): matches |
| PD-06 | When bana wastage is posted to Waste is undefined. | Part 5 §2.5; Part 13 | Needs decision | **Answered by Part 6 §2.6, CC-11**: at Beam Finished: matches the built default; the per-entry and at-doffing options stay behind the switch |
| PD-07 | Paid Now / Received Now for a Manager without payment permission. | Part 5 §2.1; Part 7 §4.1 | Follow payment permission | **Answered by Part 6 §2.1** ("needs payment permission"): matches |
| PD-08 | Manager "V" for money cards vs no costs or salaries. | Part 4; Part 12 §9.2 | Gate cards by view_costs_profit / view_salaries | **Answered by Part 5 card table and Part 14 §10.2** (cost, salary, worker cards: Manager —): matches |
| PD-09 | Purchase Bill has no For Month field. | Part 8 §5.1 | Use bill month | **Answered by Part 10 §6.1** (For Month, default month of Date): matches the planned default |
| PD-10 | Weaver wage month split for sheets spanning two months. | Part 8 §5.10, §5.12 | By production date | **Answered by CC-59, Part 10 §6.9**: contract earnings by doffing date. **Planned default differs** (production date; production pay is gone) |
| PD-11 | Wastage on partial sizing receipts. | Part 5 §2.2, §2.3 | Only at close | **Answered by Part 6 §2.4, CC-05**: matches |
| PD-12 | Party vs Settings overdue-block days. | Part 7 §4.1; Part 10 §7.1 | Party overrides Settings | **Answered by Part 12 §8.1, CC-50**: matches |
| PD-13 | Supplier credit warning threshold; meaning of 0 for a supplier. | Part 8 §8.0(5); Part 5 §2.1 | Warn against the supplier limit | Partly answered by Part 6 §2.1: warn when the supplier balance would exceed the supplier's credit limit. A 0 supplier limit is still undefined |
| PD-14 | Sales return on a fully paid invoice: advance or refund? | Part 7 §4.2 | Party advance | **Answered by Part 9 §5.4, CC-46**: user chooses advance or refund each time. **Planned default differs** (advance by default) |
| PD-15 | No screen for client beams without a Sizing Input. | Part 5 §2.8 | Not built until specified | **Answered by Part 6 §2.5** (Direct Beam Receipt, client or bought). **Built partly differs**: client beams only, no bought beams with a bill |
| PD-16 | Who may finish a beam or set Stopped/Repair. | Part 5 §2.4, §2.7 | New event (Add), audited | **Answered by Part 6 §2.9** (Manager or Owner): matches |
| PD-17 | Large-expense approval flow. | Part 8 §5.8 | Warn only | **Answered by Part 10 §6.8, CC-71**: Pending approval until the Owner approves. **Planned default differs** (warn only) |
| PD-18 | Into Account vs Deposited To for cheques. | Part 8 §5.4, §5.6 | Money in at Cleared to Deposited To | **Answered by Part 10 §6.4**: matches |
| PD-19 | Meezan Bank example balances. | Part 8 §5.7; Part 13 | Balances from F-29 | Not addressed in v3 |
| PD-20 | No field for the OT factor. | Part 8 §5.9 | Needs a field | **Answered by Part 11 §7.1, Part 14 §10.8**: per employee, default 1.0 from Settings. **Planned default partly differs** (Settings value only) |
| PD-21 | User Name vs email sign-in. | Part 12 §9.1 | Email until decided | Not addressed (Part 14 §10.1 lists User Name and Email / Phone); built User Name or email |
| PD-22 | No way to enter opening stock or opening worker advances. | Part 6 §3.6; Part 8 §5.11 | Not built until specified | **Answered by Part 8 §4.9** (7-step Opening Balances wizard). **Scope larger** than the planned P6-22 |
| PD-23 | Print layouts not specified. | Part 5 §2.6; Part 7 §4.1; Part 9 | Simple templates | Not answered; v3 adds challans, pay slips, Processor Statement, gatepass print |
| PD-24 | Waste Sale Paid Now has no fields. | Part 6 §3.5 | Ledger Debit only | Answered indirectly: waste is sold as an Other Sale with Received Now (Part 9 §5.6); Waste Sale retired (BR-42) |
| PD-25 | No order field on Bora Entry. | Part 5 §2.1, §2.8 | Not built until specified | **Answered by Part 6 §2.1, §2.5** (Job Work Order field): matches |
| PD-26 | No permission row for Purchase Bill, Account Transfer, Daily Cash Closing. | Part 8 §5.1, §5.7; Part 12 §9.2 | Owner only | Not answered (v3 "as v2"; see PD-51) |
| PD-27 | Bounce charge has no amount field, posting or head. | Part 8 §5.6 | Built without a charge | Not answered: Part 10 §6.6 repeats "optional bounce charge" without field, posting or head |
| PD-28 | B-grade deduction has no setting or field. | Part 8 §5.10 | No deduction | **Superseded by Part 11 §7.2, Part 8 §4.6**: grade-wise rate-card rates and regrade adjustments; B-grade deduction retired behind a switch |
| PD-29 | Default holders of the special flags. | Part 12 §9.2 | Owner all; Accountant costs and salaries | Partly: four new flags (Part 14 §10.2); defaults only implied (Owner "everything") |
| PD-30 | May a custom role manage users or roles? | Part 12 §9.1, §9.2 | No | **Answered by Part 14 §10.1** (only the Owner manages users): matches |
| PD-31 | No prefixes for Waste Sale and Stock Adjustment. | Part 12 §9.4 | `WS-`, `ADJ-` | **Answered by Part 14 §10.8**: ADJ- listed; no WS- (waste sold as OS-, disposal WD-). Built WS- retired behind a switch |
| PD-32 | Numbering of SAL- and WG- sheets. | Part 8 §5.9, §5.10 | Letter per extra sheet | Partly: SAL-2026-12 example; contract pay sheets use CPS-; WG- retired |
| PD-33 | Who sets a party Opening Balance and its date. | Part 10 §7.1; FIN-17 | Manual-ledger permission | Not answered; two entry points now (PD-58) |
| PD-34 | RPM defaults for Automatic and Air Jet. | Part 10 §7.3 | Automatic 144, Air Jet none | Not answered (Part 1 repeats ~144, 144–210, up to 1,000) |
| PD-35 | Manager adds expenses but cannot view accounts. | Part 8 §5.8; Part 12 §9.2 | No access for now | Not answered ("as v2") |
| PD-36 | Client beams have no number series. | Part 5 §2.8 | SO- series | **Answered by Part 6 §2.5, Part 14 §10.8**: DB- series. **Built differs** (SO-) |
| PD-37 | No screen returns unwoven client yarn. | Part 5 §2.8 | Shows 0 | **Answered by Part 6 §2.10** (Client Yarn Return form). **Built differs** (no screen; new work) |
| PD-38 | Editing an entry a later entry uses. | Part 12 §9.2 | Blocked | **Answered by Part 4 §4.6**: matches |
| PD-39 | Which fields count as cost for roles without view_costs_profit. | Part 12 §9.2 | Settings `cost_fields` | **Superseded by Part 4 §4.2, Part 14 §10.3** (Field Visibility per field, role and user); `cost_fields` becomes a default of it |
| PD-40 | Stock Value beyond yarn. | Part 6 §3.1 | Yarn only, "Partial" | **Answered by Part 8 §4.1** (Σ quantity × unit cost at every place). **Built differs** (yarn only) |
| PD-41 | Opening worker advances before the Advances module. | Part 6 §3.7 | Stored on the Opening Stock document | **Answered by Part 8 §4.9 step 7, Part 11 §7.1**: posted to the Worker Ledger. **Planned default differs** |

### PD-42 to PD-68 (V3_DELTA section D: contradictions in v3; not resolved)

PD-n = V3_DELTA D-(n − 41). PD-42 to PD-59 are inside PRD v3; PD-60 to PD-68 are Field Guide v2.0 vs PRD v3 (the PRD wins; the Field Guide needs correcting).

| ID | Finding | PRD v3 location | Proposed handling (needs confirmation) |
| --- | --- | --- | --- |
| PD-42 | The menu tree does not mark 2.7 Daily Production "(switch)"; §2.7 and the §4.3 switch table do. | Part 3 §3.1; Part 6 §2.7; Part 4 §4.3 | Treat as switchable (the more specific sections) |
| PD-43 | Tree: Cloth Stock with Grey / Printed / Packed tabs; §4.4: also Fents and a Where-Is tab. | Part 3 §3.1; Part 8 §4.4 | Follow §4.4 |
| PD-44 | Tree: Other Sales "(waste, surplus yarn)"; §5.6 also sells fents. | Part 3 §3.1; Part 9 §5.6 | Follow §5.6 |
| PD-45 | §3.1 Lists line has no Jobs; Part 12 tree and §8.7 include Jobs. | Part 3 §3.1; Part 12 §8.7 | Follow §8.7 |
| PD-46 | Daily Production off: §4.3 split "by manual % at doffing"; §2.8 loom's default weaver gets 100% unless typed; CC-15 falls back to the loom's default weaver**s**. | Part 4 §4.3; Part 6 §2.8; CC-15 | Open. Flexible: default to the loom's default weavers by shift, user may type a split |
| PD-47 | Worker balance in §3.4 and §7.1 omits adjustments; F-41 and Part 18 include Σ Adjustments. | Part 3 §3.4; Part 11 §7.1; F-41; Part 18 | Use F-41 (the formula reference and the integrity check agree) |
| PD-48 | Golden scenario: step 6 posts 20,000 of earnings on TH-0501…0510 to Akram and Nadeem; step 15 and the check say Akram is 0 for the week of 14-12 only. His step-6 share is never paid, so his full ledger is not 0. | Part 15 steps 6, 15; Part 11 §7.0 | Test the week-of-14-12 check as printed; assert the full ledger separately once confirmed |
| PD-49 | Prefix PR- (Daily Production) is the leading part of PR-P- (Process Receipt); prefix search or parsing can mix them. | Part 14 §10.8 | Keep both; match on the full prefix plus digits |
| PD-50 | Numbers used but not in Settings: RC-, PL-, PK-; no series for Beam Transfer, Loom Status, Bana Issue to Loom, Yarn Use Change, Than Tools, Unpack / Repack, Client Yarn Return, Earning Adjustment, Debit note, Account Transfer, Daily Cash Closing, Final Settlement. | Part 14 §10.8; Part 7 §7.0; Part 11 §7.2 | Open. Flexible: add Settings prefixes for each, editable |
| PD-51 | "Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger — as v2" points at the archived v2 table; v3 also drops "Masters: Expense Heads, Accounts" and has no row for Lists, Packing Specs, Gatepass Register, Attendance, Earning Adjustment or approval requests. | Part 14 §10.2 | Use the v2 values (PERMISSIONS_REFERENCE §3); other rows Owner-only until confirmed |
| PD-52 | "Masters: credit limits, rates — E (Owner only)" while a Manager may add parties and qualities; which "rates" (party Default Rates, quality standard rates, conversion rate) is not said. | Part 14 §10.2; Part 12 §8.1, §8.2 | Open. Flexible: rate fields Owner-edit by default, switchable per field in Field Visibility |
| PD-53 | Manager "cannot see salaries, costs or profit unless allowed in Field Visibility", while the flags view_costs_profit and view_salaries remain. Which wins is not stated. | Part 14 §10.2; Part 4 §4.2 | Open. Flexible: flag gives the default; a per-role/per-user Field Visibility exception may widen it |
| PD-54 | F-46 divides by output units (pieces for packing); the §6.9 example divides by meters (62,030 ÷ 199 m) then converts to a piece cost. The 1,170 "packing charge" is the packer's contract earning; Packing Material Cost is not in the example. | Part 16 F-46; Part 10 §6.9; Part 7 §3.3 | Open. Flexible: compute per meter and per piece and show both |
| PD-55 | §10.2 says approval requests are visible on the dashboard; the Part 5 card table has no Approvals card (the Field Guide has one). | Part 14 §10.2; Part 5 | Add an Approvals card for the Owner (Field Guide) |
| PD-56 | §2.2 Return Amount row is shifted one column in the PDF (formula in "What it means", posting in "Formula / example"). | Part 6 §2.2 | Read as: Return Amount = lbs × rate; ledger Debit; bill balance −30,000 |
| PD-57 | The Part 5 card table has no "Pending Exits" card, though §5.2 and the Gate reports use Pending Exits and the Field Guide shows it as a card. | Part 5; Part 9 §5.2; Part 13 | Keep Pending Exits as a list/report; card behind a switch |
| PD-58 | Two entry points each: worker opening balances (wizard step 7 and Employee Opening Balance) and party openings (Parties and wizard step 5). §4.9 also calls every line "a movement with source Opening", though money openings are ledger and cash lines. | Part 8 §4.9; Part 11 §7.1; Part 12 §8.1 | Open. Flexible: one stored opening per party/worker, editable from either screen, posted as ledger lines dated go-live |
| PD-59 | Daily Production "Bana Expected" uses production meters; F-18 judges bana wastage on doffed meters: two "expected" figures for one beam. | Part 6 §2.7; F-18 | Show Bana Expected as information only; warnings use F-18 |
| PD-60 | Field Guide 7.9 Worker Ledger types lack **Loan**. | Field Guide 7.9; Part 11 §7.9 | PRD wins |
| PD-61 | Field Guide 7.1 Job list differs ("Knotter"; no Store Keeper, Manager, Accountant, Driver, Other). | Field Guide 7.1; Part 11 §7.1 | PRD wins |
| PD-62 | Field Guide 4.5 waste types lack "Processing loss (non-physical)". | Field Guide 4.5; Part 8 §4.5 | PRD wins |
| PD-63 | Field Guide 10.1 flags lack manage_features, manage_fields, edit_field_help. | Field Guide 10.1; Part 14 §10.2 | PRD wins |
| PD-64 | Field Guide switch name "Multi-unit packing" vs PRD "Multi-unit packed goods". | Field Guide 10.4; Part 4 §4.3 | PRD name |
| PD-65 | Urdu PPI label "پی پی آئی" (Field Guide) vs pop-up title "پی پی آئی (فی انچ پک)" (PRD); may be label vs title. | Field Guide 10.5; Part 4 §4.4 | Label from the Field Guide, title from the PRD, until confirmed |
| PD-66 | Field Guide dashboard has "Awaiting Dispatch / Pending Exits" and "Approvals and Integrity Alerts" cards; Part 5 has neither Pending Exits nor Approvals. | Field Guide 1; Part 5 | See PD-55, PD-57 |
| PD-67 | Field Guide 10.8 lists an abbreviated prefix set. | Field Guide 10.8; Part 14 §10.8 | PRD list (27 prefixes) |
| PD-68 | Field Guide loom example RPM 140, width 72"; Part 1 Normal Power Loom about 144 RPM. | Field Guide 8.3; Part 1 | Examples only; built default 144 (PD-34) |

### PD-69 to PD-81 (gaps found while updating the rule files to v3)

| ID | Finding | PRD v3 location | Proposed handling (needs confirmation) |
| --- | --- | --- | --- |
| PD-69 | Sales Return Amount is "Quantity × invoice rate (less a share of discount)"; how the share is worked out is not stated. | Part 9 §5.4 | Open. Flexible: pro rata by line amount; switchable to no discount share |
| PD-70 | Job Work basis "per meter" has no formula; F-21 and §5.5 are pick-based only. | Part 6 §2.10; Part 9 §5.5; F-21 | Open. Flexible: Meters × Rate for that basis |
| PD-71 | The Cost Sheet has no line for per-beam (fitter) and per-day contract earnings; per-piece packing earnings appear only in the processing example. "Weaving labour" = per-meter jobs only. | Part 10 §6.9; Part 11 §7.4 | Open. Flexible: show them as separate lines, included in the total by a setting |
| PD-72 | Salary Sheet "Advance Deduction" and Contract Pay Sheet "Suggested deduction": if recovery also wrote a Worker Ledger Deduction line, F-41 would subtract the advance twice; §7.8 only "marks advances recovered". | Part 11 §7.6, §7.7, §7.8; F-41, F-43 | Open. Proposed: recovery is an allocation against the advance (F-43), not a second ledger line |
| PD-73 | Advance approval "above Settings limit, e.g. Rs 20,000 or more than X days of earnings": X is not defined and no setting holds it. | Part 11 §7.5; Part 14 §10.8 | Amount limit only until X is given |
| PD-74 | Cost of reused waste (Waste Disposal → Reuse into a bana lot) and of reusable BE-yarn lots is not stated. | Part 8 §4.5; Part 6 §2.6 | Open. Flexible: carry the source lot's cost per lb; option zero cost |
| PD-75 | CC-06 says unreturned sizing yarn "can be claimed from the sizing unit", but Sizing Output has no claim / debit-note field. | CC-06; Part 6 §2.4 | Reuse the debit note (FIN-19) as an optional claim |
| PD-76 | Debit notes (Bora short, processor loss) have no form, series or rule for which bill they reduce. | Part 6 §2.1; Part 7 §3.2; Part 10 §6.1 | Open. Proposed: reduce the source bill first, the rest as party advance |
| PD-77 | The Cost Sheet screen example still computes profit as (average price − cost per meter) × meters sold (−137,312), while F-33 now uses cost of goods sold. | Part 10 §6.9; F-33 | Build F-33; the screen example is illustrative |
| PD-78 | Lock Month recalculates processed-lot costs from the final grey cost; whether invoice Cost of Goods / Gross Profit already saved are recalculated too is not stated. | Part 10 §6.9; Part 9 §5.1 | Open. Flexible: reports use final costs; the saved invoice keeps its at-save figure, shown as provisional |
| PD-79 | The Opening wizard is "re-openable until the first month is locked", but Month lock is a switch; with it off the wizard never closes. | Part 8 §4.9; Part 4 §4.3 | Open. Flexible: also closable by the Owner by hand |
| PD-80 | Worker Ledger type "Write-off" is not in F-41, and its sign is not stated (it clears a negative balance). | Part 11 §7.5, §7.9; F-41 | Proposed: Write-off adds to the balance; include it in the integrity check |
| PD-81 | A sales return charged to the weaver is a "Worker Ledger deduction" in §5.4 but an "earning adjustment" in §7.4. | Part 9 §5.4; Part 11 §7.4 | Open. Flexible: post as an adjustment (keeps the earnings history); setting for deduction |

### PD-82 to PD-90 (found while building Phase 6R and the first PF, MS and OP steps, 22 Dec 2026)

None of these is decided. The last column says what the code does until the PRD owner answers.

| ID | Finding | PRD v3 location | Proposed handling (needs confirmation) |
| --- | --- | --- | --- |
| PD-82 | A double-beam loom may carry two beams, but the PRD does not say whether the two warps weave **one cloth** (tana used from both beams for the same meters) or two separate cloths. Tana Used, Doffing and Beam Finished are written for one beam. | Part 6 §2.6, §2.7, §2.8; Part 12 §8.3 | Open, ask the client. Built: each production entry and each than belongs to one beam |
| PD-83 | §2.6 blocks Beam Finished while thans woven on the beam are not yet doffed; CC-14 lets a than cross a beam change, so that than can only be doffed after the first beam is finished. Both cannot hold for the last than. | Part 6 §2.6; CC-14 | Open. Built: blocked, unless the user ticks "The last than runs onto the next beam" |
| PD-84 | A Sizing Input may use several lots, but which lot's yarn goes into which beam, and which lot the wastage or claim comes from, is not stated. | Part 6 §2.3, §2.4; CC-04 | Open. Built: first line first, the last lot takes any rest; a than shows only the first lot |
| PD-85 | "Weavers by shift": may one loom have more than one weaver on the same shift, and how do they share the default split? | Part 12 §8.3; Part 6 §2.6, §2.8; CC-13 | Open. Built: several allowed; the split comes with PY-05 |
| PD-86 | Stop minutes are typed in Daily Production and downtime is also recorded in Loom Status. Which one the downtime report uses, and how the same stop is not counted twice, is not stated. | Part 6 §2.7, §2.9; CC-21; Part 13 | Open. Built: kept apart, never added together; P11-04 needs the answer |
| PD-87 | The debit note (claim) of Bora Entry and Sizing Output has no row in the permission table. | Part 6 §2.1; CC-06; Part 14 §10.2 | Open. Built: whoever may save the entry may claim; the note is seen with the Bora Entry view permission, also for a sizing claim |
| PD-88 | §4.2 rule 3 says "some fields" can never be hidden from the Owner but does not list them. It is also not stated whether other users may see which fields are hidden from them. | Part 4 §4.2 | Open. Built: cost and pay fields are protected for the Owner; every signed-in user can read the rules, not the hidden values |
| PD-89 | §4.2 rule 2 covers hiding a required field, not making it View only. With no default, a View only required field would stop every new entry. | Part 4 §4.2 | Open. Built: it can be typed on a new entry and is locked afterwards |
| PD-90 | "Cloth on loom since last doff" is meters woven not yet doffed, but production meters and measured than meters differ, and the PRD does not say what happens to the difference or what the tile shows without Daily Production. | Part 6 §2.9; Part 4 §4.3 | Open. Built: production meters − doffed meters per load, never below 0; hidden when Daily Production is off |

### PD-91 to PD-96 (found while building Phase PF, 22 and 23 Dec 2026)

None of these is decided. The last column says what the code does until the PRD owner answers.

| ID | Finding | PRD v3 location | Proposed handling (needs confirmation) |
| --- | --- | --- | --- |
| PD-91 | When a rule hides a money field from a role, the PRD does not say whether that role's PC may still receive the bill, ledger and cash lines that hold the figure. Holding them back keeps the figure secret but leaves the role's payables list and balances incomplete; sending them keeps the lists complete but puts the figure on that PC. | Part 4 §4.2 rules 1 and 4; Part 14 §10.3 | Temporary answer (owner, 29 Dec 2026): no money is hidden from Manager or Accountant (PERMISSIONS_REFERENCE §7). Still open for the client and for custom roles and Viewer |
| PD-92 | §4.1 says every row in every list opens a Detail View. A total row (Stock Summary, Cloth by Quality, Waste by source) is not one record. | Part 4 §4.1 | Open. Built: a total row opens Movement History, and each row there opens its Detail View |
| PD-93 | "Viewed by" is logged for "salary sheets, cost sheet". It is not stated whether contract pay sheets count as salary sheets, or whether the Employee Detail View, which shows the pay rate, is sensitive. | Part 4 §4.1; Part 14 §10.6 | Open. Built: contract pay sheets are included, the Employee Detail View is not; one setting switches all of it off |
| PD-94 | Large entries wait for approval, but the PRD does not say what happens when an entry that is already posted is **edited** to an amount above the limit. | Part 14 §10.2 "Approvals"; CC-71 | Open. Built: the posted entry is reversed and waits for approval, and a rejection cancels the whole entry. The other choice is to refuse the edit |
| PD-95 | A user and an employee can be linked in two places: "Linked Employee" on Users and "Linked App User" on Employees. Which one counts when they differ, and may two users have the same employee? | Part 14 §10.1; Part 11 (Employees) | Open. Built: both are kept, not synchronised, and two users may share an employee |
| PD-96 | CC-69 refuses the second edit of "the same entry" with "changed by X at time". Does this also cover masters (parties, qualities, looms) and settings? | Part 17 CC-69; Part 4 §4.6 | Open. Built: transaction entries only; masters and settings have a version check without the name and time |
| PD-97 | A cheque status recorded by mistake: the permission table gives Cheque Register no Cancel, and a status has no Edit, so a wrong "Bounced" could never be corrected. Who may take it back? | Part 14 §10.2; Part 10 §6.6 | Open. Built: only the Owner cancels a cheque status, which reverses its postings; it is then recorded again |
| PD-98 | Bora Entry raises no possible-duplicate warning: the same supplier and Invoice No can be saved twice, giving two bills and double stock. SYNC-25 asks for a warning on the same supplier bill. Purchase Bill warns on same supplier, amount and day, not on the supplier's invoice number. Should the same supplier + Invoice No warn, be blocked, or stay allowed (one invoice delivered in several lorries)? | SYNC-25; PRD Part 6 §2.1; ADR-0002 | Open (block or not). Built as a warning on a repeated supplier + Invoice No (BUG-01); saving anyway stays possible |
| PD-99 | Editing a saved Stock Adjustment recalculates the difference against the stock of today, not the stock at the time of the count. Changing only the reason of an old adjustment changed its difference from -2 lbs to -7 lbs and removed a later 5 lbs receipt from the balance (runtime, tools/docs_inventory.py). Should an edit keep the original difference, warn, or re-base as now? | PRD Part 8 §4.8; BR-06 | Open. Behaviour unchanged |
| PD-100 | Payment authorization invoices are not in PRD v3 (requested 2026-12-28). | New | Built behind a switch that is off | Open: confirm categories, who decides, and that no emergency override is wanted |
| PD-101 | Lot Number required per Yarn Type is not in PRD v3 (client, 2026-12-30). | New | Built: a checkbox on each Yarn Type, off by default; Bora Entry only | Open: Opening Stock already needs a lot number for all yarn; is anything more wanted there? |
| PD-102 | Send via WhatsApp with a public read-only link is not in PRD v3 (client, 2026-12-30). | New | Built behind the `whatsapp_share` switch (on); 1, 7 or 30 days; no money shown; SVG page on the shared Supabase domain | Open: confirm who may share (now anyone who may view Bora Entry), the expiry choices, and whether to pay for a custom domain (HTML page) |
| PD-103 | Weight Unit per Bora Entry line (kg, g, lbs, oz, t) is not in PRD v3 (client, 2026-12-30). | New | Built: the unit applies to Weight/Bag and Weighed; stock, totals and reports stay in Pounds; price stays per 10 Pounds | Open: should the rate also follow the line's unit (for example per kg)? Do other entries need units? |
| PD-104 | Minimum bag stock per Yarn Type is not in PRD v3 (client, 2026-12-30). | New | Built behind `min_bag_alerts` (on): Owner sets whole bags; bags = own Tana and Bana store Pounds of each lot / its Pounds per bag | Open: should client-owned yarn, yarn at sizing or loom stock count; is a limit per count or use also wanted? |

## EQ: engineering decisions that need client sign-off

| ID | Decision | Why it matters to users | Options | PRD v3 |
| --- | --- | --- | --- | --- |
| EQ-01 | Stored precision and rounding: lbs, meters, money, rates such as 0.12 Rs per pick | Bill and ledger totals must match paper bills | Store full precision; round at bill total or at line | Partly answered by Part 14 §10.8: full precision; round at display and final totals; money 2, lbs 2, meters 1, pieces 0. **Built partly differs** (shows 2 places for all) |
| EQ-02 | Document numbers created offline cannot change after printing | Printed invoices and gatepasses carry the number | (a) per-device prefix; (b) provisional number; (c) number blocks per device | Supported by CC-70 ("number reserved per device"). **Built default differs** (no device code; device code is an option) |
| EQ-03 | How many PCs enter data at once, offline together? | Whether negative-stock and duplicate checks are guaranteed before sync | Single writer; online only; several offline with server re-check | Consistent with CC-70; decided by ADR-0002 |
| EQ-04 | Aging from Invoice Date or Due Date (F-34 allows either) | Report buckets | Setting | Not answered |
| EQ-05 | Offline credit check uses the last synced balance | A sale could pass offline and fail on sync | Block risky sales offline; warn and re-check | Not addressed |
| EQ-06 | Offline login with a cached verifier | Gate and store keep working during outages | Last-logged-in users for N days | Not addressed (decided, answer log) |
| EQ-07 | Local data protection (SQLCipher or OS user) | Local copy holds salaries, costs, ledgers and, after a Field Visibility change, fields already downloaded | Encrypt at rest or restrict to OS user | Not addressed; Field Visibility (Part 4 §4.2 rule 6) raises its weight |
| EQ-08 | Backup schedule, retention, holder | Recovery after disk failure | Daily local + Supabase; N days | Not addressed |
| EQ-09 | Supported OS versions | Installer and test matrix | List to be agreed | Not addressed |
| EQ-10 | Timezone and day boundary for night shifts | Production and doffing date of a night shift (now also the earning date) | Production date = shift start date | Not addressed; weight grows because doffing date fixes earning and cost month (FIN-72) |
| EQ-11 | Server component for creating users and resetting passwords | Owner cannot add users without it | Edge Function; Supabase dashboard | Not addressed |
| EQ-12 | Code-signing certificate | Unsigned installer warning | Buy; ship unsigned with checksums | Not addressed |
| EQ-13 | A feature is switched off (or a field hidden) while another PC still holds unsynced records of that feature | The switch-off check (Part 4 §4.3) can only see synced data; the late records could be refused or accepted after the switch | Allow switch-off only when all PCs have synced; or accept records dated before the switch; or refuse into Sync Conflicts | New in v3 (SYNC-28) |

## Answer log

| Date | ID | Answer | Decided by |
| --- | --- | --- | --- |
| 17 Dec 2026 | All OQ, PD and EQ items (interim) | Build the flexible option listed in `docs/plan/ROADMAP.md` "Flexible options"; change later if the client answers differently | Project owner |
| 17 Dec 2026 | EQ-06 | Offline login must work | Project owner |
| 17 Dec 2026 | EQ-03, EQ-06 | ADR-0002: server decides clashes, PC duties, author-only upload with Owner approval, offline login limit 3 days | Project owner |
| 21 Dec 2026 | PD-01, PD-03 to PD-12, PD-14 to PD-18, PD-20, PD-22, PD-24, PD-25, PD-28, PD-30, PD-31, PD-36 to PD-41 (fully or in part; see the PRD v3 column) | Answered or superseded by PRD v3; where the built default differs, the code changes only through its roadmap step | PRD v3 (client document, 21 Dec 2026) |
| 21 Dec 2026 | OQ-01 to OQ-19 | Not answered: PRD v3 Part 20 keeps them open and states defaults | — |
