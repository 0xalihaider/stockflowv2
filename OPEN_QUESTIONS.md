# StockFlow Open Questions and Unresolved Decisions

No item here has a final client answer. Since 17 Dec 2026 each is built with the flexible option in `docs/plan/ROADMAP.md` (see the answer log), which overrides the "Until answered" and "Proposed handling" columns. Otherwise, Skills and code must **keep each item configurable or blocked** until the client (or the PRD owner, for PD items) answers. When an item is answered, record the answer, the date and who decided it here, update the PRD, and only then change rules or code.

Three groups:

- **OQ**: the nine questions in PRD Part 16, copied unchanged.
- **PD**: places where the PRD is ambiguous or where its own examples disagree with its formulas, found while building this pack. They need the PRD owner's confirmation.
- **EQ**: decisions the PRD does not cover but that the requested architecture (offline-first SQLite, Supabase, desktop release) forces. They change what users see, so they need the client's sign-off.

## OQ: PRD Part 16 (verbatim)

| ID | Question | Where it matters | Until answered |
| --- | --- | --- | --- |
| OQ-01 | Is sizing charged **per beam** or **per lb**? | Sizing Input Expected Bill, Beam Cost share, Cost Sheet sizing line | Keep Rate Basis as a per-party/per-entry dropdown (PRD already does); support both |
| OQ-02 | Are per-pick rates (wages and conversion) quoted **per meter** or **per yard**? | F-19, F-20, F-21, Settings "Pick rate unit" | Read the unit from Settings; never hard-code; tests cover both |
| OQ-03 | How many shifts, and how many hours each? | Production shift dropdown (PRD lists Morning/Evening/Night) vs Settings default (Morning/Night, 12 h) | Shifts and hours come from Settings only |
| OQ-04 | Should a **Manager** be able to record payments and receipts, or only the Owner and Accountant? | Permission table "Make / Receive Payment: Manager A V (setting)"; also Bora Entry **Paid Now** and Sales Invoice **Received Now** (see PD-07) | Implement as a permission setting with no assumed default: the Owner chooses it explicitly at setup |
| OQ-05 | Should the Viewer see money cards and finance reports? | Dashboard money cards, Finance reports | Permission setting; no default assumed |
| OQ-06 | Over-limit buyers: **warn** or **block** by default? | Party "Over-limit Action" default | Required field on Party; no silent default |
| OQ-07 | Should overheads be shared across qualities **by meters** or **by picks**? | Cost per Meter by Quality | Setting "Overhead sharing" (PRD default: By meters) stays configurable |
| OQ-08 | Is sales tax (GST) charged on invoices? If yes, tax fields and a tax report are needed. | Sales Invoice, Conversion Bill, reports | No tax fields are built; do not add tax maths |
| OQ-09 | Will the factory need more than one company or location in the same software? | Data model (company/location keys), RLS, numbering | Design keys so a company/location column can be added; do not build multi-company |

## PD: PRD ambiguities and example mismatches

| ID | Finding | PRD location | Proposed handling (needs confirmation) |
| --- | --- | --- | --- |
| PD-01 | F-18 example (4.8%) is computed on the whole beam (205 lbs issued for 1,000 m). The single shift row in §2.5 (6.2 lbs for 30 m) gives 5.54%. The PRD does not say whether the bana-wastage warning runs per entry, per beam or per period. | Part 14 F-18; Part 5 §2.5 Checks ("bana issued for this beam") | Compute per beam (as the §2.5 check text says) and show per-row figures as information only |
| PD-02 | Beam Cost example 87,320 rounds Yarn in Beam to 224.4 before multiplying; full precision is 87,322.02. | Part 5 §2.3 | Depends on EQ-01 rounding policy |
| PD-03 | Cost Sheet example uses tana 693.4 lbs and bana 603.2 lbs for 3,000 m; these are recipe figures **including 3% wastage**, while the field formula says actual tana used and bana issued. Also, Production records Tana Used in **meters**; converting to lbs (meters × Yarn in Beam ÷ Beam Length) is implied but not written. | Part 8 §5.12; Part 5 §2.5 | Use actual movements; convert tana meters to lbs with the beam's own Yarn in Beam ÷ Beam Length |
| PD-04 | Sales Invoice example uses than cost 180.06/m, the Cost Sheet example gives 251.49/m. Both are illustrative but inconsistent. | Part 7 §4.1; Part 8 §5.12 | Than cost always comes from the Cost Sheet (provisional until month lock) |
| PD-05 | Doffing Weight field example is 19.0 kg, but the GSM formula uses 19,040 g. | Part 5 §2.6 | Use the entered weight; example is illustrative |
| PD-06 | Production After Submit does not list a Waste stock movement for bana wastage, yet Part 13 step 5 shows "Waste +9.8" and Stock Summary Waste includes "Σ bana wastage". When (per entry, at doffing, at Beam Finished) bana wastage is posted to Waste is undefined. | Part 5 §2.5; Part 6 §3.1; Part 13 | Needs decision before building the waste posting |
| PD-07 | Bora Entry **Paid Now** and Sales Invoice **Received Now** create payments/receipts and cash/bank movements. A Manager can add both entries, but Make/Receive Payment for a Manager is only "(setting)" and OQ-04 is open. | Part 5 §2.1; Part 7 §4.1; Part 12 §9.2 | Hide or disable Paid Now/Received Now for users without payment permission, pending OQ-04 |
| PD-08 | Dashboard text says money cards are hidden for roles without finance view; the table gives Manager "V" for money cards. The Cost per Meter card and the Expenses card (includes salaries and wages) are money cards, yet Managers must not see costs or salaries. | Part 4; Part 12 §9.2 | Gate Cost per Meter behind view_costs_profit and Expenses-with-salaries behind view_salaries, pending confirmation |
| PD-09 | Purchase Bills feed the Cost Sheet "with For Month = this month", but the Purchase Bill form has no For Month field. | Part 8 §5.1, §5.12 | Use bill Date month until a For Month field is approved |
| PD-10 | Weaver wage sheets are weekly or fortnightly and can span two months; the Cost Sheet takes "gross wages for production in the month". The split rule is not stated. | Part 8 §5.10, §5.12 | Accrue wages by production date, not by sheet date (confirm) |
| PD-11 | Sizing Input can be **Partly received**, but wastage (F-08) and Spare Yarn are only defined for a complete receipt. | Part 5 §2.2, §2.3 | Compute wastage only when the Sizing Input closes; show running figures as provisional |
| PD-12 | Overdue blocking has two sources: Party "Block if overdue more than (days)" and Settings "Overdue block days 60". Precedence is not stated. | Part 7 §4.1; Part 10 §7.1; Part 12 §9.4 | Party value overrides Settings when set (confirm) |
| PD-13 | Supplier credit limit: "StockFlow can warn before we buy more than the supplier allows", but Bora Entry checks only say "Warn: supplier has an unusually high balance" with no threshold; meaning of Credit Limit = 0 for a supplier is not stated. | Part 8 §8.0(5); Part 5 §2.1 | Warn when F-27-style check against the supplier limit fails; threshold for "unusually high" needs a number |
| PD-14 | Sales Return on an invoice that is already fully paid: the PRD reduces the invoice balance by the return amount but does not say whether the excess becomes a party advance or a refund. | Part 7 §4.2 | Keep as party advance (same as overpayment rule) pending confirmation |
| PD-15 | Job-work clients may send ready beams ("Σ Bora entries + beams with Owner = client"), but no screen receives client beams without a Sizing Input. | Part 5 §2.8 | Not built until a screen is specified |
| PD-16 | "Beam Finished" and loom statuses Stopped/Repair: the PRD does not say which role may set them or whether Beam Finished counts as Add (Manager allowed) or Edit. | Part 5 §2.4, §2.7 | Treat as a new event (Add) with audit; confirm |
| PD-17 | Large-expense approval: "the Owner can require approval" but no pending/approved state or approval screen is specified. | Part 8 §5.8; flag approve_large_expense | Warn only, until the approval flow is specified |
| PD-18 | Received cheque: "Into Account: Cash (cheque in hand)" at receipt, then "Deposited To" bank at clearing. Which account the money finally lands in is the Deposited To account; the Into Account role for cheques is unclear. | Part 8 §5.4, §5.6 | Money in only at Cleared, to Deposited To |
| PD-19 | Cash and Bank Book example shows Meezan Bank at 350,000 after PAY-0090 (550,000 − 200,000), while Part 13 step 9 adds a cleared cheque of 100,000 to "Bank" without naming the account. If it is Meezan Bank the balance is 450,000. | Part 8 §5.7; Part 13 | Treat the examples as separate illustrations; balances always from F-29 |
| PD-20 | Overtime uses an "OT factor" (example 1) but no Settings or Employee field for it is defined. | Part 8 §5.9 | Needs a field location before building overtime |
| PD-21 | The login field is "User Name" (e.g. manager1), but Supabase Auth signs a user in by email or phone. The PRD does not say how a user name maps to an account. | Part 12 §9.1; ADR-0001 | Sign in by email until decided; sign-in by User Name is not built |
| PD-22 | There is no way to enter opening stock (yarn lots, beams, grey cloth, waste) or opening worker advances on the day StockFlow starts. Stock Adjustment only corrects existing lots and thans. | Part 6 §3.6; Part 8 §5.11; Part 10 | Not built until a screen or import is specified |
| PD-23 | Layouts, paper sizes and printers for the printed Sales Invoice, gatepass and than label are not specified. | Part 5 §2.6; Part 7 §4.1; Part 9 | Print layouts are not built until a sample of each is approved |
| PD-24 | Waste Sale posts "Cash in if Paid Now", but the field table has no Paid Now field and no account field. | Part 6 §3.5 | Waste Sale is a ledger Debit only; cash at sale is not built |
| PD-25 | Job Work Order "Yarn Received" sums Bora entries and beams "for this order", but Bora Entry has no order field. | Part 5 §2.1, §2.8 | Per-order yarn reconciliation is not built until the link is specified |
| PD-26 | The permission table has no row for adding a Purchase Bill, an Account Transfer or a Daily Cash Closing. | Part 8 §5.1, §5.7; Part 12 §9.2 | Owner only; grants to other roles are not made until decided |
| PD-27 | A bounced received cheque allows "an optional bounce charge", but no amount field, posting or expense head is given. | Part 8 §5.6 | Bounce reversal is built without a charge |
| PD-28 | Weaver Wages has a "B-Grade Deduction (if enabled)", but no setting enables it and no field holds the penalty per meter. | Part 8 §5.10; Part 12 §9.4 | No B-grade deduction until the fields are specified |
| PD-29 | The permission table has special flags (override_credit_limit, view_costs_profit, view_salaries, approve_large_expense, lock_month) but does not say who holds each by default. | Part 12 §9.2; PERM-07, PERM-09 | Owner holds all; Accountant sees costs, profit and salaries; Manager and Viewer hold none. The Owner can change them per role |
| PD-30 | "Admin: Users, Roles, Settings" is Owner only in the table, and custom roles can tick any permission. May a custom role manage users or roles? | Part 12 §9.1, §9.2; PERM-03 | No: the server allows user and role changes to the Owner role only, and the Owner role cannot be edited |
| PD-31 | The number series list in Settings has no prefix for Waste Sale or Stock Adjustment, but their field tables show WS-004 and ADJ-003. | Part 12 §9.4; Part 6 §3.5, §3.6 | Both are included, as `WS-` and `ADJ-`, and can be changed like the other prefixes |
| PD-32 | Salary and wage sheet numbers are shown as SAL-2026-12 and WG-2026-12-A. What is the last letter, and how is a second sheet of one month numbered? | Part 8 §5.9, §5.10 | The letter counts the sheets of that month (A, B, C). The first salary sheet has none, a second is SAL-2026-12-B |
| PD-33 | Who may set a party's Opening Balance on the Parties screen, and what date does its ledger entry carry? | Part 10 §7.1; Part 8 §5.5; FIN-17 | Needs the manual-ledger permission; typed date, today if blank; changing it needs a reason |
| PD-34 | RPM defaults are given as 144 / 144–210 / up to 1,000. What is the default for Automatic and Air Jet looms? | Part 10 §7.3; BR-84 | Automatic 144, none for Air Jet; changeable in Settings |
| PD-35 | A Manager adds Daily Expenses (Paid From is an account) but has no permission to view Cash and Bank Accounts. | Part 8 §5.8; Part 12 §9.2 | No access for now; settle before the expenses screen |
| PD-36 | A ready beam received from a job-work client has no number series of its own. | Part 5 §2.8 | Numbered in the Sizing Output series (`SO-`) |
| PD-37 | The yarn reconciliation has "Yarn Returned", but no screen returns unwoven client yarn. | Part 5 §2.8 | Shows 0 until a return document is specified |
| PD-38 | Editing or cancelling an entry whose yarn, beam or cloth a later entry already uses is not described. | Part 12 §9.2 | Blocked; cancel the later entry first |
| PD-39 | Which fields of an operations document count as cost, to be kept off the PCs of roles without "See costs and profit". The PRD names the flag but not the fields. | Part 12 §9.2; PERM-E3 | The list in Settings `cost_fields` (rates, amounts, bill totals, Paid Now); the server removes them before sending |
| PD-40 | What makes up Stock Value (Own) beyond yarn at lot rate: beam cost (sizing charge, tana and bana yarn) and grey cloth value. These need the Cost Sheet (Phase 9). | Part 6 §3.1; F-30 | The card shows yarn at lot rate only and says "Partial"; beam and cloth values stay blank until the Cost Sheet exists |
| PD-41 | Opening worker advances before the Advances module (P8-40 to P8-43) exists. | Part 6 §3.7 | Stored on the Opening Stock document; the Masters screen reads them as the advance balance until P8-40 |

## EQ: engineering decisions that need client sign-off

| ID | Decision | Why it matters to users | Options |
| --- | --- | --- | --- |
| EQ-01 | Stored precision and rounding: lbs (1, 2 or 3 decimals?), meters (1 or 2?), money (whole Rs or paisa?), rates such as 0.12 Rs per pick | Totals on bills and ledgers must match paper bills exactly | Store full precision; round at bill total? at line? |
| EQ-02 | Document numbers created offline (BE-0045, SA-0033 …): a number printed on a gatepass or invoice cannot change later | Printed invoices and gatepasses carry the number | (a) per-device series prefix, e.g. BE-A-0045; (b) provisional number replaced at sync (not allowed after printing); (c) number blocks reserved per device |
| EQ-03 | How many computers will enter data at the same time, and can they be offline together? | Decides whether negative-stock and duplicate-than checks can be guaranteed before sync | Single writer PC; several PCs online-only; several PCs offline with server re-check and conflict inbox |
| EQ-04 | Aging measured from Invoice Date or Due Date (F-34 allows either) | Report buckets change | Setting |
| EQ-05 | Offline credit-limit check uses the last synced balance, which may be stale | A sale could pass offline and fail on sync | Block risky sales offline; allow with warning and server re-check |
| EQ-06 | Offline login: allow login without internet using a cached verifier? | Security vs keeping the gate and store working during outages | Allow for last-logged-in users for N days; never allow first login offline |
| EQ-07 | Where data lives on each PC (encryption of the local SQLite file, Windows user account per operator or shared) | Local copy contains salaries, costs and ledgers | Encrypt at rest (SQLCipher) or restrict to OS user; decide |
| EQ-08 | Backup schedule and retention, and who holds the backup | Recovery after disk failure | Daily local + Supabase backups; retention N days |
| EQ-09 | Supported OS versions (Windows 10/11, which Linux distributions) | Installer and testing matrix | List to be agreed |
| EQ-10 | Timezone and day boundary (PKT, UTC+5) for "today", shift dates and night shifts crossing midnight | Production date of a night shift; due dates | Production date = shift start date (confirm) |
| EQ-11 | Creating users and resetting passwords needs a server-side component that holds the Supabase secret key, which never goes in the desktop app. ADR-0001 does not cover it. | Owner cannot add users or reset passwords inside StockFlow without it | (a) Supabase Edge Function called by the Owner; (b) create users in the Supabase dashboard and only assign roles in the app |
| EQ-12 | Code-signing certificate for the Windows installer (not chosen, ADR-0001). | Unsigned installers show a Windows warning at install | Buy a certificate; or ship unsigned with published checksums |

## Answer log

| Date | ID | Answer | Decided by |
| --- | --- | --- | --- |
| 17 Dec 2026 | All OQ, PD and EQ items (interim) | Build the flexible option listed in `docs/plan/ROADMAP.md` "Flexible options"; change later if the client answers differently | Project owner |
| 17 Dec 2026 | EQ-06 | Offline login must work | Project owner |
| 17 Dec 2026 | EQ-03, EQ-06 | ADR-0002: server decides clashes, PC duties, author-only upload with Owner approval, offline login limit 3 days | Project owner |
