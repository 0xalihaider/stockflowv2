# Golden Scenario: PRD Part 13 (one lot from purchase to payment)

Run on a fresh database with fixture `masters_q01`. After each step assert the listed values. Values are from the PRD; derived values are recomputed with the oracle (full precision, compare at display rounding).

| Step | Entry | Input | Expected stock | Expected money | Expected dashboard / status |
| --- | --- | --- | --- | --- | --- |
| 1 | BE-0045, 01-12-2026, Example Cotton Mills, Owner Own, INV-7781 | lines: Cotton 30 Tana T-031 5 bags × 100 @ 3,000/10 lbs; Cotton 30 Bana B-032 5 × 100 @ 3,000 | Tana store T-031 +500; Bana store B-032 +500 | Supplier bill 300,000, due 31-12-2026, Unpaid; ledger Credit 300,000 → party balance −300,000 | We Owe +300,000; Pending Boras +2; GP-IN-101 created |
| 2 | SI-012, 02-12-2026, Example Sizing | lot T-031, 5 bags = 500 lbs, Q-01, ends 4,788, beam length 1,080, 2 beams, rate 20,000 per beam | Tana −500; At sizing +500 | Expected bill 40,000 (no ledger yet) | Yarn Needed 448.8; Spare 51.2; Pending Sizings +1; GP-OUT-201 returnable Pending |
| 3 | SO-012, 06-12-2026 | BM-0101 and BM-0102: 1,080 m, 238 lbs each; returned 38 | At sizing −500; Beams ready +2; Tana T-031 +38; Waste +13.2 | Sizing bill 40,000; ledger Credit → Example Sizing −40,000 | Yarn in beam 224.4 each; pick-up 6.1%; wastage 2.6% (no warn at 3%); SI-012 Closed; GP-IN-102; GP-OUT-201 Returned; Pending Sizings −1 |
| 4 | BL-0033, 07-12-2026 | BM-0101 on L-07, fitter Rafiq | Beams ready −1; On loom +1,080 m | — | L-07 Running; expected finish ≈ 24-12-2026 |
| 5 | PR-2201…PR-2234 | total 1,000 m on BM-0101, bana B-032 total 205 lbs, weaver Akram | Bana B-032 −205 → 295; beam −1,080 m → 0 left; Waste +9.8 (posting timing PD-06) | Wages accrue to Akram (picks 68,000) | Meters This Month +1,000 |
| 6 | TH-0501…TH-0510 | 10 thans × 100 m, grade A | Grey cloth +1,000 m | — | thans In stock |
| 7 | SA-0033, 20-12-2026, Example Textiles | TH-0501…0509 (900 m) @ 200 | Grey cloth −900 → 100 | Invoice 180,000, due 19-01-2027; ledger Debit → +180,000; credit check passes (0 + 180,000 ≤ 300,000) | They Owe Us +180,000; Sales This Month +180,000; thans Sold; GP-OUT-205 |
| 8 | RCV-0051, 28-12-2026 | cheque 004512, 30-12-2026, HBL, 100,000 allocated to SA-0033 | — | ledger Credit → 80,000; SA-0033 Partly Paid, balance 80,000; Cheque Register Received Pending; no cash/bank movement yet | They Owe Us −100,000; Pending Cheques +100,000 |
| 9 | Cheque 004512 Cleared, Deposited To Meezan Bank | — | — | Bank In 100,000 | Pending Cheques −100,000; Bank +100,000 |
| 10 | PAY-0090, 30-12-2026, Meezan Bank, bank transfer IBFT 55412 | 200,000 allocated to BE-0045 | — | ledger Debit → Example Cotton Mills −100,000; BE-0045 Paid 200,000, Balance 100,000, Partly Paid; Bank Out 200,000 | We Owe −200,000; Bank −200,000 |

Note on step 10 vs PRD §5.7 example: the Cash and Bank Book example shows Meezan Bank balance 350,000 after PAY-0090 (550,000 − 200,000), which does not include step 9's cleared 100,000. If both steps run on the same account, the balance is 450,000. The PRD examples are separate illustrations; assert F-29 from the actual lines, not a fixed 350,000 (PD-19).

## Final balance checks (PRD Part 13)

| Check | Expected |
| --- | --- |
| Lot T-031 | 500 = 448.8 in beams + 38 returned + 13.2 wasted; balance 38 |
| Lot B-032 | 500 = 195.2 in cloth + 9.8 wasted + 295 in store |
| Waste | 23.0 lbs |
| Grey cloth | 100 m (TH-0510) |
| Example Cotton Mills | −100,000 (we owe) |
| Example Sizing | −40,000 (we owe) |
| Example Textiles | 80,000 (they owe us); available credit 220,000 |
| Beam BM-0102 | Ready |

## Backward trace (PRD Part 13)

From TH-0505: loom L-07, weaver Akram → BM-0101 → SO-012 (pick-up 6.1%, wastage 2.6%) → SI-012 → T-031 → BE-0045, INV-7781 → Example Cotton Mills; forward: SA-0033 → Example Textiles, GP-OUT-205, RCV-0051; every step shows the saving user.
