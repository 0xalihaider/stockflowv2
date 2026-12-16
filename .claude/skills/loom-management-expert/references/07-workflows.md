# 07. End-to-end workflows with numbers

All numbers use Q-REF (30 × 30 / 76 × 68 / 63 in, crimp 8 %/5 %) and illustrative rates; checked by `scripts/loom_calc.py`. Each step lists the document, the stock effect (+/−, item, owner, location) and the money effect. [R] unless tagged.

## W1. Own production: yarn purchase to customer payment

| # | Step | Document | Stock | Money |
| --- | --- | --- | --- | --- |
| 1 | Order 500 lb 30s warp yarn @ Rs 300/lb and 210 lb 30s weft @ Rs 280/lb | PO | — | — |
| 2 | Truck arrives | Gate inward GI-101 | — | — |
| 3 | Bags weighed; lots L-77 (warp) and L-78 (weft) | Yarn receipt YR-55 ref GI-101 | + 500 lb L-77, + 210 lb L-78, owner Own, Main store | — |
| 4 | Supplier bill | Bill PB-31: 150,000 + 58,800 = 208,800 | — | Payable +208,800 |
| 5 | Send warp to sizer | Sizing issue SI-12 + returnable gate out | L-77 500 lb: Main store → Sizer location (still Own) | — |
| 6 | Two beams of 1,080 m come back (238 lb net each) + 38 lb spare | Sizing receipt SR-12 + gate in | − 486.82 lb L-77 at sizer (448.82 in beams + 38 spare returned); + beams B-1, B-2 (224.41 lb yarn each); + 38 lb L-77 Main; waste 13.18 lb recorded at sizer | Sizing bill 40,000 → payable |
| 7 | Load B-1 on loom L-07 | Beam loading | B-1: store → L-07 | — |
| 8 | Issue weft 205 lb L-78 to L-07 over the beam life | Weft issues | − 205 lb L-78 Main, + weft at loom | — |
| 9 | 34 shifts of production (≈ 30 m each) = 1,000 m | Production entries | Beam B-1 consumed 1,080 m warp; cloth WIP + 1,000 m | Wages accrue 5,440 |
| 10 | Doffing: 10 thans × 100 m | Doffing D-1..D-10 | − WIP 1,000 m; + thans T-1001..T-1010 (Uninspected) | — |
| 11 | Inspection: 9.5 thans A, 0.5 B (split T-1010 into 50 m A + 50 m B) | Inspection | Grades set | B grade at NRV if lower |
| 12 | Beam completion; weft reconciliation | Beam close | Weft waste 9.79 lb → waste stock | Cost sheet: Rs 163.18/m |
| 13 | Sale of 600 m A to Buyer X @ Rs 185 | SO → delivery challan DC-9 (thans T-1001..T-1006) + gate out → invoice SI-9 | − 6 thans | Receivable +111,000; COGS 97,908 |
| 14 | Buyer pays 60,000 now, 51,000 later | Receipts allocated to SI-9 | — | Receivable → 0 after second receipt |
| 15 | Pay supplier and sizer | Payments | — | Payables − |

Profit view: revenue 111,000 − COGS 97,908 = gross profit 13,092; 400 m remain in stock at cost 65,272 (A grade).

## W2. Job work: client yarn receipt to conversion payment

1. Client C sends 500 lb warp + 420 lb weft (owner = C), gate inward + client yarn receipt (no value).
2. Factory sizes warp (its own sizer) → 2 beams owner C; sizing charge billed to C or included in rate [P].
3. Weaving on looms, production entries carry owner C; thans owner C.
4. Delivery: 2,000 m on challan DC-C1 + gatepass; client stock − 2,000 m.
5. Conversion invoice: 2,000 m × 68 × Rs 0.15 = Rs 20,400 (per-pick convention) [P] → receivable C.
6. Yarn reconciliation (file 04 K.4): allowed use 462.28 lb warp, 402.13 lb weft; balance 37.72 lb warp + 17.87 lb weft returned or settled.
7. Receipt from C, allocated to invoice; outstanding report shows 0.
Own stock and own valuation never change in this workflow except for factory-supplied items.

## W3. Beam lifecycle (B-1)

Plan 1,086 m for 1,000 m cloth (LF-15) → sizing output 1,080 m (6 m short: variance noted) → inspect: ends 4,788 OK → store rack R2 → allocate to L-07 → load (gaiting 90 min downtime) → consume: after 300 m cloth, 756 m remain (157.09 lb) → loom L-07 breakdown at 640 m: beam transferred to L-11 (unload/load events) → finish at 1,000 m cloth (1,080 m warp; remaining 0 + 3 lb thrums weighed) → complete: yield = 1,000 m vs expected 1,000 m; history shows L-07 (640 m) and L-11 (360 m).

## W4. Loom production lifecycle (one shift)

Shift A 08:00–20:00 (720 min). L-07 status Running with B-1, weaver W-12. Stops: 3 warp breaks (12 min), weft out (8 min), gaiting none, repair 88 min. Picks counter: start 4,512,300, end 4,592,615 → 80,315 picks → 30.0 m (LF-21).
Calculations: maximum picks = 140 × 720 = 100,800 → theoretical 37.65 m; efficiency 80,315 ÷ 100,800 = 79.7 %; running time 612 min → utilisation 85 %, downtime 15 %; running efficiency 93.7 %.
Postings: production 30.0 m (beam B-1 consumes 32.4 m warp; loom L-07; weaver W-12; quality Q-REF); downtime 108 min by reason; wage accrual 30 × 68 × 0.08 = Rs 163.20.

Validation: a picks reading larger than rpm × elapsed minutes is impossible and must be rejected; a negative counter difference means a counter reset and needs a reason [R].

## W5. Sizing reconciliation (set S-12)

Sent 500 lb (L-77). Received: B-1 and B-2, 1,080 m × 4,788 ends each → 448.82 lb unsized equivalent; beam net weights 238 + 237 lb → apparent pick-up 6.06 % and 5.61 %; spare returned 38 lb. Waste 13.18 lb = 2.64 % vs limit 3 % [P] → OK. Bill: 2 beams × Rs 20,000 = 40,000 = expected → OK. Set closed; waste stays at sizer or is returned [P].

## W6. Fabric sale and return

Invoice SI-9: thans T-1001..T-1006, 600 m × 185 = 111,000. Buyer returns T-1004 (100 m) for a defect. Sales return SR-2 ref SI-9 + gate inward: + T-1004 to stock at original cost 16,318; credit note 18,500 → receivable − 18,500 (or advance if already paid). Re-inspection grades T-1004 B → write-down to NRV if 100 × B price < cost. Gross profit on SI-9 falls from 13,092 to 10,910.

## W7. Yarn and fabric stock reconciliation (month end)

Yarn (L-77): opening 0 + receipt 500 − sent to sizer 500 + spare returned 38 = book 38 lb in Main; physical count 37.5 lb → −0.5 lb adjustment with reason (scale), approved.
Weft (L-78): receipts 210 − issues 205 = 5 lb book; count 5 lb.
Beams: B-1 completed, B-2 on L-03 with 460 m left (computed) vs measured 455 m → note variance.
Fabric: thans doffed 10 − sold 6 + returned 1 = 5 in stock (T-1004, T-1007..T-1010 incl. split pieces) = 500 m; physical scan matches.
Money: stock ledger value = Σ lot/than values; equals the inventory control account in the general ledger.

## W8. Production costing (monthly)

1. Collect: yarn issued by quality (actual), sizing bills, wages, power bill, salaries, repairs, rent, depreciation.
2. Overhead rate = monthly overhead ÷ **normal** capacity metres (IAS 2 ¶13): e.g. Rs 840,000 ÷ 60,000 m = Rs 14/m.
3. Per quality: direct yarn + sizing + wages + overhead × metres − waste credit → cost/m (Q-REF: 163.18).
4. Value closing thans at cost/m (or NRV if lower); COGS = opening + production − closing.
5. Abnormal waste (beyond limits) → expense, not into cost/m [V] S21.

## W9. Machine breakdown and maintenance

Weaver reports L-07 crank noise 10:12 → repair request MR-44; loom status Repair. Fitter starts 10:20, finds worn crank bush; parts issued (bush Rs 1,200) from spares store; loom back 11:48 → downtime 96 min (reason: mechanical). Records: MTTR input 1.6 h; MTBF updated; maintenance cost to L-07; production loss = 96 × 3.138/60 = 5.0 m at 100 % efficiency; PM schedule adjusted if repeat.

## W10. Waste generation and sale

Month waste stock: sizing waste returned 13.18 lb, weft waste 9.79 lb, thrums 3 lb, fents 12 m (5 kg). Each posted to waste stock by type at the time of generation (beam close, weft reconciliation, inspection). Sale: 26 lb yarn waste @ Rs 60/lb = Rs 1,560 + fents 5 kg @ Rs 150 = Rs 750 → invoice + gate outward (non-returnable) → waste stock to 0. Accounting: by-product credit to production cost or other income [P]; client-owned waste excluded unless the contract says otherwise.
