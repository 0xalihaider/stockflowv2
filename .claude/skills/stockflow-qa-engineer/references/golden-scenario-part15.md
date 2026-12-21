# Golden Scenario: PRD v3 Part 15 (one lot from purchase to payment)

Source: `docs/prd/StockFlow-PRD-v3.md` Part 15 (chain, 15-step table, balances check, backward trace), with field-table examples from Part 6 §2.1–2.8, Part 7 §3.1–3.3, Part 9 §5.1–5.2, Part 10 §6.9, Part 11 §7.0. It replaces the v2 Part 13 scenario (v2 had gatepasses at Bora, Sizing and Sale save, production-based wages and a 180,000 invoice; `docs/prd/V3_DELTA.md` row 140).

Run on a fresh database with fixture `masters_q01` (see `test-strategy.md`). After each step assert every listed value. Values are from the PRD; derived values are recomputed with the oracle (`formula_oracle.py`, full precision, compare at display rounding). Feature switches all **on** (Processing, In-house Packing, Dispatch Gatepass, Contract pay, Cheques, Daily Production, Waste tracking); a second run with switches off is a separate scenario, not this one.

## Fixture additions for v3

| Master | Values (PRD source) |
| --- | --- |
| Parties | Example Cotton Mills (supplier, 30 days), Example Sizing (sizing unit), Example Printers (role Printer), Example Textiles (buyer, limit 300,000, 30 days) (Part 12 §8.1, Part 15) |
| Employees | Akram, Nadeem (contract weavers on L-07, by shift), Bilal (contract packer), Rafiq (fitter) (Part 6 §2.8, Part 15) |
| Contract Rate Card | Weaver, Q-01, grade A, per meter of cloth, Rs 20 from 01-12-2026; Packer, per piece packed, Rs 15 (Part 11 §7.0, Part 10 §6.9) |
| Process Types | Printing: grey → printed, per meter received Rs 30, allowed loss 6%; Packing: per piece, allowed loss 1% (Part 7 §7.0, Part 12 §8.4) |
| Design / Packing spec | D-214 Blue; piece length 2.5 m (Part 15 backward trace, Part 7 §3.3) |
| Accounts | Cash in Hand; Meezan Bank opening 550,000 on 01-12-2026 |

## Steps

| Step | Entry | Expected stock | Expected money / worker | Dashboard / status |
| --- | --- | --- | --- | --- |
| 1 | BE-0045 (manager1), 01-12-2026, Example Cotton Mills, Own; T-031 Tana 5 × 100, B-032 Bana 5 × 100 @ 3,000/10 lbs; Weighed = Bill | Tana T-031 +500; Bana B-032 +500 (at Weighed lbs; F-36 = 0) | Supplier bill 300,000 (F-12 on Bill lbs), due 31-12-2026, Unpaid; ledger Credit 300,000 | We Owe +300,000; **no gatepass created** |
| 2 | SI-012, lot T-031 500 lbs, Q-01, ends 4,788, beam length 1,080, 2 beams, 20,000 per beam | Tana −500; At sizing +500 | Expected bill 40,000 (no ledger yet) | Sizing Challan printed (vehicle LES-4521); status Open; Pending Sizings +1; no gatepass |
| 3 | SO-012 closes SI-012 (Close Sizing Input? ticked): BM-0101, BM-0102 at 1,080 m, 238 lbs; returned 38 | At sizing −500; Beams ready +2; Tana T-031 +38; Waste (sizing) +13.2 | Sizing bill 40,000; Example Sizing −40,000 | Yarn in beam 224.4 each (F-07); pick-up 6.1% (F-09); wastage 13.2 = 2.6% (F-08, no alert at 3%); SI-012 Closed |
| 4 | BL-0033, BM-0101 on L-07, fitter Rafiq, weavers by shift Akram / Nadeem | Beams ready −1; On loom +1,080 m | Fitter earning only if Rafiq is on contract per beam (fixture: salary, so none) | L-07 Running; Looms Running +1 |
| 5 | PR-2201…2234, 1,000 m on BM-0101, bana B-032 issued 205 lbs | Bana store −205 → 295; **Bana on loom +205**; beam −1,080 m | **No wage** (v3: production pays nobody) | — |
| 6 | TH-0501…TH-0510, 10 × 100 m, grade A | Grey +1,000 m; bana on loom −195.2 into cloth | Contract earnings 1,000 m × 20 = **20,000** split between Akram and Nadeem by shift-meter shares (F-38, F-39); each than's shares total 100% | Meters This Month +1,000 (doffed meters) |
| 7 | Beam Finished BM-0101 | Bana on loom −9.8 → Waste (bana) (F-18: 205 − 1,000 × 0.1952 = 9.8 = 4.8%, under the 5% alert); beam-end yarn 0 (F-50, 0 m left) | — | L-07 Beam change |
| 8 | PI-0007 to Example Printers: TH-0501…0505 (500 m), design D-214 Blue | Grey −500; At Example Printers +500 | Cost Sent 500 × grey cost (hidden without view_costs_profit) | Cloth Where-Is shows 500 m at the printer; Processing Challan, no gatepass |
| 9 | PR-P-0010: 300 m good → PL-0001. PR-P-0011: 174 m A + 6 m B → PL-0002, closes PI-0007 | At printer −500; Printed +480 (474 A, 6 B); process loss 20 (F-44) = 4.0% (F-45, within 6%) | Printing bill 480 × 30 = **14,400** (we owe Example Printers) | We Owe +14,400; still at processor 0 (F-48) |
| 10 | IP-0004 in-house packing from PL-0001, 200 m | Printed −200; Packed +78 pcs (PK-0001; 78 × 2.5 = 195 m, F-47); Fents +4 m; loss 1 m | Bilal earns 78 × 15 = **1,170** (F-40) | — |
| 11 | SA-0033 to Example Textiles: Grey 900 m (TH-0506…0510 + more thans, see note) @ 200; Packed PK-0001 78 pcs @ 950 | Grey −900, Packed −78 → **Sold, awaiting dispatch** (still counted, not sellable) | Amounts 180,000 + 74,100; Invoice Total **254,100** (F-22); buyer Debit 254,100; Cost of Goods 297,777, Gross Profit −43,677 (view_costs_profit only); credit check 0 + 254,100 ≤ 300,000 passes | They Owe Us +254,100; Awaiting Dispatch +1; **no gatepass at save** |
| 12 | GP-0205, vehicle LES-9012, SA-0033 items, Left Gate 16:55 | Sold awaiting dispatch → Dispatched (F-49 = 0) | — | Awaiting Dispatch −1; Pending Exits 0 after Left Gate |
| 13 | RCV-0051 cheque 100,000 allocated to SA-0033 → Cleared to the deposit account | — | Buyer Credit 100,000 at receipt; bank +100,000 **only on clearing** (Deposited To) | They Owe Us −100,000; Example Textiles balance **154,100** (F-25) |
| 14 | PAY-0090 200,000 bank against BE-0045 | — | Supplier Debit 200,000; bank −200,000; BE-0045 Partly Paid, balance 100,000 (F-24) | We Owe −200,000 |
| 15 | ADV-021 (14-12) and PW-0102 (18-12) for Akram | — | Advance −2,000; earned +10,000 (TH-0521…0530, 500 m × 20, Part 11 §7.0); paid 8,000; balance **0** (F-41, F-42 = 8,000 before paying) | Owed to Workers; Advances Outstanding 0 for Akram |

**Notes the test must carry (do not "fix" the PRD silently):**

- Step 11 sells 900 m grey but only 500 m of TH-0501…0510 is left after step 8; the PRD says "+ more thans". The fixture must doff at least 400 m more before step 11; record the extra thans in the test, not as PRD values.
- Step 15 and the Akram balance check cover only the week of 14-12 (TH-0521…0530). Akram's share of step 6's 20,000 is not paid in the chain, so his full ledger is **not** 0 (conflict D-7 in `docs/prd/V3_DELTA.md`). Assert the week's lines, and assert his full balance = his share of 20,000 + 10,000 − 2,000 − 8,000.
- Cost figures use the December Cost Sheet (Part 10 §6.9): grey 789,980 ÷ 3,000 = 263.33/m (F-32), printed 304.30/m (F-46), packed 311.71/m = 779.27/piece. Those month totals (3,000 m) are illustrative and are not produced by this chain alone; assert them in a separate cost-sheet test with the §6.9 inputs.
- The bank account in step 13 is not named in Part 15. If it is Meezan Bank, its balance after steps 13 and 14 is 550,000 + 100,000 − 200,000 = 450,000. Assert F-29 from actual lines, never a fixed figure (PD-19).

## Final balance checks (PRD Part 15 "Balances check" and Part 18)

| Check | Expected |
| --- | --- |
| Lot T-031 | 500 = 448.8 in beams + 38 returned + 13.2 wasted; store balance 38 |
| Lot B-032 | 500 = 195.2 in cloth + 9.8 wasted + 295 in store |
| Bana per beam BM-0101 (finished) | Σ issued 205 = 195.2 in doffed cloth + 9.8 bana wastage |
| Beam BM-0101 | 1,080 m = tana used in 1,000 m doffed cloth (× 1.08) + beam-end yarn 0 |
| PI-0007 | 500 = 474 good + 6 rejected + 0 returned + 0 fents + 20 loss + 0 still at processor |
| IP-0004 | 200 = 195 in pieces + 4 fents + 1 loss |
| Packed lots | PK-0001 pieces received 78 = 0 in stock + 78 sold − 0 returned + 0 unpacked |
| Sold vs dispatched | Every SA-0033 item is on exactly one gatepass (GP-0205); awaiting dispatch 0 |
| Waste per type | Sizing 13.2 + Bana 9.8 (+ processing loss 20 m and 1 m as non-physical loss) = in stock + disposed |
| Example Cotton Mills | −100,000 (we owe) |
| Example Sizing | −40,000 (we owe) |
| Example Printers | −14,400 (we owe) |
| Example Textiles | 254,100 − 100,000 = **154,100** (they owe us); available credit 145,900 (F-26) |
| Akram (week of 14-12) | −2,000 + 10,000 − 8,000 = 0 (see note D-7) |
| Earnings vs doffing | For each of TH-0501…0510: Σ earnings = than meters × 20, shares total 100% |
| Beam BM-0102 | Ready |
| Stock never negative | No place, lot, than or processed lot below zero |

## Backward trace (PRD Part 15)

From one packed piece of PK-0001: in-house packing IP-0004 by Bilal → printed lot PL-0001 (design D-214 Blue) → PI-0007 at Example Printers → thans TH-0501…0503 → loom L-07, weavers Akram and Nadeem → beam BM-0101 → SO-012 → SI-012 → lot T-031 → BE-0045 → Example Cotton Mills; forward: sold on SA-0033, left on GP-0205 in vehicle LES-9012. Every step opens in the Detail View (Linked entries tab, PRD Part 4 §4.1) and shows the saving user.

## Corner cases the golden run touches

CC-01 (weighed vs bill, here equal), CC-05 (sizing wastage at close), CC-11 (bana wastage at Beam Finished), CC-13 (two weavers on one than), CC-23 (several receipts per issue), CC-24 (length loss), CC-31/CC-30 (printed cloth to packing), CC-32 (in-house packing), CC-39 (mixed sale types), CC-40 (awaiting dispatch), CC-51 (advance then earnings). Tag each assertion block with its ID.
