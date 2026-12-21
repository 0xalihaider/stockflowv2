# Document Effects Matrix (PRD v3)

Source: PRD v3 "After Submit" and "Checks" of each screen (`docs/prd/StockFlow-PRD-v3.md`), with the v2 → v3 changes in `docs/prd/V3_DELTA.md` section A. Reversal = the same rows with opposite sign, linked to the original, written by Cancel or as the first half of Edit. Rows marked **(retired)** are built v2 behaviour that v3 drops: keep them behind a switch so saved documents stay readable and cancellable (ADR-0004, owner's flexibility rule); new saves use the v3 row.

Blocks marked [ENG] are engineering guards against negative or meaningless values that the PRD screen does not list explicitly; they never add a business rule beyond INV-05 / FIN-E rules. Root rule IDs for v3-only documents may not exist yet; cite the PRD section and the CC-xx corner case.

Legend: S = stock movement, L = party ledger, C = cash/bank, W = worker ledger, G = dispatch gatepass, St = status change, Ap = approval request, A = audit.

## Operations (Part 6)

| Document | Writes | Blocks (inside transaction) | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Bora Entry | lot per line; S + Tana/Bana store at **Weighed lbs**; if Own: bill on **Bill lbs** + L Credit; lot cost = bill ÷ weighed when they differ; optional debit note for short lbs (L Debit); if Paid Now: payment + allocation + L Debit + C Out; A. **No gatepass** (v2 inward pass: retired) | no supplier; no lines; no Use; Bags ≤ 0; Lot No used; Paid Now > Bill; Own & Rate 0; Paid Now without payment permission (PD-07) | weighed vs bill above tolerance (CC-01); supplier limit | P6 §2.1 |
| Yarn Purchase Return (YR-) | S − store (lot); L Debit = lbs × lot rate (F-37); bill balance −; paid bill → supplier advance; A | client yarn; lbs > lot balance | — | P6 §2.2, CC-02 |
| Sizing Input | S − Tana store (one or several lots, same count and owner), + At sizing; St Open; Sizing Challan; A. **No returnable gatepass** (retired) | weight > lot balance; lot not Tana; lots of different count/owner | Yarn Needed > weight | P6 §2.3, CC-04 |
| Sizing Output | beams (linked to all input lots); S − At sizing, + beams ready, + Tana store returned; at **close** only: + Waste (sizing) or automatic write-off when Waste tracking is off; sizing bill + L Credit; St SI Partly/Closed; A. **No gatepass** (retired) | in beams + returned > sent; duplicate beam no. (CC-08) | wastage %, pick-up %, bill difference; order open > alert days (CC-06) | P6 §2.4, CC-05 |
| Direct Beam Receipt (DB-, switch) | beams; S + beams ready (Owner = client or Own); bought beams: bill + L Credit; A | — | — | P6 §2.5, CC-07 |
| Beam Loading | S − beam ready, + on loom meters; St loom Running, beam On loom; weavers by shift; fitter on contract: W Earned per beam; A | loom not Idle/Beam change; beam not Ready; second beam on a loom not marked double-beam | — | P6 §2.6 |
| Beam Transfer | S beam on loom A → on loom B (meters left kept); A | target loom busy | — | P6 §2.6, CC-09 |
| Beam Finished | St beam Finished, loom Beam change; S beam-end yarn (F-50) → Waste **or** BE-yarn lot (user's choice); S bana on loom − bana wastage → Waste (bana) (F-18); A | beam not on loom [ENG]; thans woven on it not doffed | bana wastage above alert (per beam) | P6 §2.6, CC-10, CC-11 |
| Daily Production (switch) | S − Bana store, **+ On loom (bana)**; − tana meters (beam); job-work progress; A. **No wage** (v2 wage accrual: retired) | duplicate loom+date+shift; Meters > Max; Bana > lot balance; bana lot count/owner mismatch (CC-12) | — | P6 §2.7 |
| Bana Issue to Loom (Daily Production off) | S − Bana store, + On loom (bana); A | Bana > lot balance; count/owner mismatch | — | P6 §2.7 |
| Doffing | than (links both beams if it crosses a change, CC-14); S + grey cloth; S bana on loom → into cloth; than cost provisional; W Earned per contract worker (F-38, F-39); A | Meters ≤ 0; missing rate (CC-55); shares ≠ 100% | meters > expected + 3% (CC-16); GSM off > 5% | P6 §2.8 |
| Doffing edit/cancel/regrade after earning paid | reversal + re-post of S; **W Adjustment** (never edit the earning or the payment); A | later entry uses the than (named) | — | P6 §2.8, CC-17, CC-20 |
| Loom Status | St loom Stopped/Repair with start/end and reason; A | — | — | P6 §2.9, CC-21 |
| Client Yarn Return | S − client yarn; job order yarn returned; A | lbs > held | — | P6 §2.10, PD-37 |

## Processing (Part 7, switch)

| Document | Writes | Blocks | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Send for Processing (PI-) | S − Grey or Printed, + At processor (party); cost sent; Processing Challan; A | item not in stock; client cloth when the order does not allow processing (CC-35) | — | P7 §3.1 |
| Receive from Processing (PR-P-) | S − At processor; + Printed (PL-) / Packed (PK-) good and rejected; + Grey for returned unprocessed; + Fents; at close: process loss movement (F-44); processor bill per issue or receipt + L Credit; optional claim debit note; processed lot cost (F-46); A | receipt > still at processor beyond over-receipt % without Owner approval (Ap, CC-25) | loss % above allowance (CC-24); bill ≠ rate × qty (CC-29); at processor too long | P7 §3.2 |
| In-house Packing (IP-, switch) | S − Printed/Grey, + Packed pieces, + Fents, loss; packing material cost; W Earned per piece (F-40); A | source meters < pieces × length + fents | — | P7 §3.3, CC-32 |
| Unpack / Re-process / Repack | S − Packed/Printed, + source stage; meters and cost kept; A | — | — | P7 §3.4, CC-34 |

## Inventory (Part 8)

| Document | Writes | Blocks | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Waste Disposal (WD-) | S − Waste by action: Sell → creates Other Sale; Reuse; Give away; Write off; Return to client; A | weight > waste balance; client waste sold or given away | — | P8 §4.5 |
| Waste Sale (WS-) **(retired)** | S − Waste; L Debit (or C In if paid now); v2 gatepass out; A | weight > waste balance [ENG] | — | v2; delta row 61 |
| Than Tools: Regrade / Split / Fent | S regrade or split (meters add up, cut loss typed); W Adjustment if grade rates differ; A | split meters ≠ parent − loss | — | P8 §4.6, CC-17 to CC-19 |
| Yarn Use Change | S Tana ↔ Bana, lot keeps cost and history; A with reason | — | — | P8 §4.7, CC-03 |
| Stock Adjustment | S ± difference (Tana, Bana, Grey, Waste, Printed, Packed, Fents, At processor); A with reason | user not Owner; no reason | — | P8 §4.8 |
| Opening Stock (wizard) | S with source Opening (lots, beams, cloth by stage, waste); open processing issues; party openings and open bills; account openings; W Opening; A | user not Owner; first month already locked | — | P8 §4.9, CC-64, CC-65 |

## Sales (Part 9)

| Document | Writes | Blocks | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Sales Invoice | lines by Sale Type (Grey, Printed, Packed, Fent); S − stage, **+ Sold awaiting dispatch**; invoice + L Debit (F-22 incl. Other Charges); COGS = Σ item cost; if Received Now: receipt + allocation + L Credit + C In; switch off or "Buyer collects now": dispatched at save; A. **No gatepass at save** | no items; item not in stock; Rate ≤ 0; Owner ≠ Own (CC-22); credit Block without override (Ap) | credit Warn; awaiting dispatch > alert days | P9 §5.1, CC-39, CC-40 |
| Dispatch Gatepass (GP-, switch) | St items Sold awaiting dispatch → Dispatched (several invoices per vehicle, several vehicles per invoice); Left Gate time; A | Vehicle No missing; item not awaiting dispatch | — | P9 §5.2, CC-41 to CC-43 |
| Dispatch Gatepass cancel | St items back to awaiting dispatch; after Left Gate only Owner with reason; A | — | — | P9 §5.2 |
| Invoice cancel after gatepass | — | blocked: make a Sales Return (CC-48) | — | P9 §5.2 |
| Sales Return | S + the stage sold from, with Return Grade; L Credit; invoice balance −; paid invoice → buyer advance or refund (user chooses, CC-46); optional W Deduction to the weaver (setting, CC-47); A. **No gatepass** | item not on that invoice or not dispatched; no reason | — | P9 §5.4 |
| Job Work Delivery | S − client grey, + Sold awaiting dispatch (client); conversion bill (+ optional processing charges) + L Debit; A. v2 gatepass at save: retired | than owner ≠ client | — | P9 §5.5 |
| Other Sale (OS-) | S − Waste / yarn lot / fents → Sold awaiting dispatch; L Debit; Received Now as on the invoice; A | quantity > balance | — | P9 §5.6, CC-49 |

## Finance (Part 10)

| Document | Writes | Blocks | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Purchase Bill | bill + L Credit; For Month; A | amount ≤ 0 [ENG] | — | P10 §6.1 |
| Debit note | L Debit to supplier / processor; negative line in Payables; A | — | — | P10 §6.1, §6.5 |
| Make Payment | payment; allocations oldest first; L Debit; C Out (cheque: register Issued Pending, C on Cleared); advance if unallocated; A | amount ≤ 0; allocated > amount; allocation > bill balance | account below 0; paying more than owed | P10 §6.2 |
| Receive Payment | receipt; allocations; L Credit; C In (cheque: Received Pending, C on Cleared to Deposited To); advance; A | amount ≤ 0 [ENG]; allocated > amount [ENG] | — | P10 §6.4 |
| Cheque Cleared | C In (to Deposited To) or C Out; A | not Pending/Deposited [ENG] | — | P10 §6.6 |
| Cheque Bounced | L Debit back (received) / L Credit back (issued); bill/invoice balance and status restored; optional bounce charge; A | — | — | P10 §6.6, CC-72 |
| Account Transfer | C Out from, C In to; A | same account; amount ≤ 0 [ENG] | — | P10 §6.7 |
| Daily Expense | C Out or (On credit) bill + L Credit; Cost Sheet by For Month; Manager above limit: **Pending approval** (Ap), no money moves until approved; A | amount ≤ 0 | — | P10 §6.8, CC-71 |
| Manual ledger entry | L Debit or Credit; A with reason | role not allowed; no reason | — | P10 §6.5 |
| Lock Month | month locked; than costs final; processed lot costs recalculated from final grey cost; A | not Owner | — | P10 §6.9, CC-66 |

## Workers and Payroll (Part 11)

| Document | Writes | Blocks | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Advance / Loan (ADV-) | W Advance (or Loan) with recovery plan; C Out; **not** an expense; above approval limit: Ap; A | amount ≤ 0 [ENG] | above per-worker limit or average earnings | P11 §7.5, CC-71 |
| Advance write-off | W Write-off; expense "Bad debts – workers"; A with reason | not Owner | — | P11 §7.5, CC-57 |
| Earning Adjustment | W Adjustment (±) linked to the than / return; A | role not Owner/Accountant | — | P11 §7.4 |
| Salary Sheet post (SAL-) | W Earned (gross) per worker; Cost Sheet salaries; advance deductions per recovery plan (W Deduction, ≤ Gross); A | locked month | — | P11 §7.6 |
| Contract Pay Sheet (CPS-) | per worker: W Paid (pay now) and C Out; suggested deduction as W Deduction; rest carried forward; A | — | minimum wage check (switch, CC-60) | P11 §7.7 |
| Pay Worker (PW-) | W Paid; C Out; advances recovered oldest first; pay > balance → new W Advance; A | — | — | P11 §7.8, CC-53, CC-61 |
| Pay Worker cancel | reversal W and C with reason; never edited (CC-62) | — | — | P11 §7.8 |
| Final Settlement | pays the balance or recovers / writes off the advance; worker inactive only at balance 0; A | balance ≠ 0 at deactivation (CC-58) | — | P11 §7.8 |

## Invariants checked before commit

- Payment/receipt: Σ allocations + advance = amount; no allocation > bill balance.
- Sizing Output at close: sent = Σ yarn in beams + returned + wastage, wastage ≥ 0.
- Sales Invoice: Invoice Total = Σ Amount − Discount + Freight + Other; every item is either awaiting dispatch or on exactly one gatepass.
- Processing issue at close: Sent = Good + Rejected + Returned + Fents + Loss (Part 18).
- Doffing: Σ earnings of the than = than meters × rate, shares total 100%.
- Every movement has owner, place, source document and signed quantity; every ledger line has party, Debit xor Credit, source document; every worker ledger line has worker, type, signed amount, source document.
