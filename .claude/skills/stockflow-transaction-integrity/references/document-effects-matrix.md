# Document Effects Matrix

Source: PRD "After Submit" and "Checks" of each screen. Reversal = the same rows with opposite sign, linked to the original, written by Cancel or as the first half of Edit.

Blocks marked [ENG] are engineering guards against negative or meaningless values that the PRD screen does not list explicitly; they never add a business rule beyond INV-05 / FIN-E rules.

Legend: S = stock movement, L = party ledger, C = cash/bank, G = gatepass, St = status change, A = audit.

| Document | Writes | Blocks (inside transaction) | Warnings | PRD |
| --- | --- | --- | --- | --- |
| Bora Entry | lot per line; S + Tana/Bana store; G Inward; if Own: bill + L Credit; if Paid Now: payment + allocation + L Debit + C Out; A | no supplier; no lines; no Use; Bags ≤ 0; Lot No used; Paid Now > Bill; Own & Rate 0 | supplier balance high (PD-13) | P5 §2.1 |
| Sizing Input | S − Tana store, + At sizing; G Outward returnable; St Open; A | weight > lot balance; lot not Tana | Yarn Needed > weight | §2.2 |
| Sizing Output | beams; S − At sizing, + beams ready, + Tana store returned, + Waste; sizing bill + L Credit; G Inward; St returnable pass Returned; St SI Closed/Partly; A | in beams + returned > sent; duplicate beam no. | wastage %, pick-up %, bill difference | §2.3 |
| Beam Loading | S − beam ready, + on loom meters; St loom Running, beam On loom; A | loom not Idle/Beam change; beam not Ready | — | §2.4 |
| Beam Finished | St beam Finished, loom Beam change; S unwoven tana → Waste; A | beam not on loom [ENG] | — | §2.4 |
| Daily Production | S − bana lbs (lot), − tana meters (beam); wages accrual; job-work progress; A | duplicate loom+date+shift; Meters > Max; Bana > lot balance; bana lot count/owner mismatch | bana over expected + limit | §2.5 |
| Doffing | than; S + grey cloth; A | — (than no. auto) | GSM off > 5% | §2.6 |
| Sales Invoice | S − grey cloth; St thans Sold; invoice + L Debit; if Received Now: receipt + allocation + L Credit + C In; G Outward; A | no thans; than not In stock; Rate ≤ 0; Owner ≠ Own; credit Block without override | credit Warn | P7 §4.1 |
| Sales Return | S + grey cloth; St thans Returned/In stock with grade; L Credit; invoice balance −; G Inward; A | than not on that invoice; no reason | — | §4.2 |
| Job Work Delivery | S − client grey cloth; St thans Delivered; conversion bill + L Debit; G Outward; A | than owner ≠ client | — | §4.3 |
| Waste Sale | S − Waste; L Debit (or C In if paid now); G Outward; A | weight > waste balance [ENG] | — | P6 §3.5 |
| Stock Adjustment | S ± difference (source adjustment); A with reason | user not Owner; no reason | — | §3.6 |
| Purchase Bill | bill + L Credit; A | amount ≤ 0 [ENG] | — | P8 §5.1 |
| Make Payment | payment; allocations; L Debit; C Out (cheque: register Issued Pending, C on Cleared); advance if unallocated; A | amount ≤ 0; allocated > amount; allocation > bill balance | account below 0; paying more than owed | §5.2 |
| Receive Payment | receipt; allocations; L Credit; C In (cheque: register Received Pending, C on Cleared); advance; A | amount ≤ 0 [ENG]; allocated > amount [ENG] | — | §5.4 |
| Cheque Cleared | C In (received, to Deposited To) or C Out (issued); A | not Pending/Deposited [ENG] | — | §5.6 |
| Cheque Bounced | L Debit back (received) / L Credit back (issued); invoice/bill balance back; optional charge; A | — | — | §5.6 |
| Account Transfer | C Out from, C In to; A | same account; amount ≤ 0 [ENG] | — | §5.7 |
| Daily Expense | C Out or (On credit) bill + L Credit; cost sheet by For Month; A | amount ≤ 0 | large expense by Manager | §5.8 |
| Salary sheet post | cost sheet Staff salaries; per payment C Out; advance deductions; A | locked month | — | §5.9 |
| Wage sheet post | cost sheet Weaver wages; payment C Out; advance deductions; A | — | — | §5.10 |
| Advance | C Out; employee advance balance; A (no cost sheet) | amount ≤ 0 [ENG] | — | §5.11 |
| Manual ledger entry | L Debit or Credit; A with reason | role not Owner/Accountant; no reason | — | §5.5 |
| Lock Month | month locked; than costs copied; A | not Owner | — | §5.12 |

## Invariants checked before commit

- Payment/receipt: Σ allocations + advance = amount; no allocation > bill balance.
- Sizing Output: sent = Σ yarn in beams + returned + wastage, wastage ≥ 0.
- Sales Invoice: Σ than meters = Total Meters; Invoice Total = Amount − Discount + Freight.
- Every movement has owner, place, source document and signed quantity.
- Every ledger line has party, Debit xor Credit, source document.
