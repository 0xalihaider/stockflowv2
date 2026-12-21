# Contract Pay, Worker Ledger and Processing (PRD v3)

Source: PRD v3 Part 6 §2.8 (doffing earnings), Part 7 (Processing §7.0, §3.1–3.5), Part 10 §6.9 (processing section of the Cost Sheet), Part 11 (Workers and Payroll §7.0–7.9), Part 16 F-38 to F-49, Part 17 CC-13 to CC-20, CC-23 to CC-38, CC-51 to CC-64, Part 18. Oracle functions are in `scripts/formula_oracle.py`. Root rule files may not yet carry rule IDs for these areas; cite the PRD section and the CC-xx corner case until they do.

## Two kinds of worker (Part 11 intro)

| | Salary | Contract |
| --- | --- | --- |
| Pay worked out | Monthly salary × days present ÷ working days (F-30) + overtime + bonus | Quantity of work × rate from the Contract Rate Card |
| Earned | Every working day, posted by the Salary Sheet (SAL-) | At each Doffing (per meter), In-house Packing (per piece), Beam Loading (per beam), or per day |
| Paid | Monthly, or advances during the month | Any day: Contract Pay Sheet (CPS-) or Pay Worker (PW-) |

Pay Type history has an effective date; a change mid-month pro-rates the salary to the day before (CC-56).

## Contract earnings at doffing (F-38, F-39)

1. Contract workers on the loom whose basis is per meter of cloth (weavers by shift, from the loom master).
2. Share (F-39) = worker's Daily Production meters on this loom since the last doff ÷ all such meters. Logged meters are used as a percentage even if they differ from the measured than. Other methods: Equal, Manual % (Settings "split method").
3. Daily Production off or no rows: PRD conflict D-5 in `docs/prd/V3_DELTA.md` (manual % vs default weaver 100% vs default weavers). Keep the method switchable; do not pick one silently.
4. Earning (F-38) = Than Meters × Share × Rate, Rate from the rate card row valid on the **doffing date** for quality, grade, loom type and job; the most specific row wins.
5. Checks: block a missing rate (CC-55); block shares not totalling 100%.

Example TH-0501 (Part 6 §2.8): 100 m, Akram 55 m logged, Nadeem 45 m, Q-01 A at Rs 20 → 100 × 55% × 20 = **1,100**; 100 × 45% × 20 = **900**.

Per piece / per beam / per day (F-40) = Quantity × Rate. Example IP-0004: Bilal packs 78 pieces × 15 = **1,170**.

**After the earning exists:** it is never edited. A than edit, cancel or regrade after posting writes an **earning adjustment** (CC-17, CC-20); a sales return charged to the weaver (setting, default off; CC-47) writes a deduction.

## Worker ledger (khata)

Line types: Opening, Earned, Adjustment, Advance, Loan, Paid, Deduction, Write-off (Part 11 §7.9).

- F-41 Worker Balance = Σ Earned + Σ Adjustments − Σ Advances − Σ Paid − Σ Deductions; positive = we owe the worker. (Part 3 §3.4 and §7.1 omit adjustments: conflict D-6; follow F-41 and Part 18.)
- F-42 Net payable now = max(0, balance). Nothing negative is ever paid (CC-52).
- F-43 Advance outstanding = Advance − Σ recovered, recovered **oldest first**.
- Pay Worker (§7.8): pay less → the rest stays owed; pay more → the extra becomes a new advance (CC-53).
- Worked example §7.0 (Akram): ADV-021 −2,000 → earnings +10,000 (500 m × 20) → balance 8,000 → PW-0102 pays 8,000 → **0**.
- Advances are not an expense; Owner write-off becomes expense "Bad debts – workers" (CC-57). Approval above Rs 20,000, warning above the Rs 50,000 limit (Settings).
- An employee with a non-zero balance cannot be deactivated (CC-58).
- Cost Sheet: contract earnings belong to the month of the doffing date, whatever the pay date (CC-59).
- Minimum wage check (switch, Rs 40,000): warning only (CC-60).

## Processing stages (Part 7 §7.0)

Grey → **At processor (party)** → **Printed** (PL- lots) → **At packer** → **Packed** (PK- lots), plus **Fents** and a non-physical **process loss** movement. Grey may go straight to packing (CC-31). Every processed lot links back to its thans or lots.

### Receipt buckets and loss

| Formula | Meaning | Example (PI-0007, 500 m sent) |
| --- | --- | --- |
| F-44 Process loss (at close) | Sent − Σ Good − Σ Rejected − Σ Returned − Σ Fents (in meters; pieces × piece length) | 500 − 474 − 6 − 0 − 0 = **20** |
| F-45 Loss % | Loss ÷ Sent × 100; warn above the Process Type allowance | **4.0%** (allowance printing 6%) |
| F-48 Still at processor | Sent − Σ all receipt buckets − Loss | 200 before PR-P-0011; **0** when closed |
| F-47 Packing meters used | Pieces × Piece Length | 78 × 2.5 = **195** |

Over-receipt (stretch) up to 3% warns; above needs Owner approval and is recorded as negative loss only with approval (CC-25). Loss above the allowance is claimable by debit note (CC-24, CC-28).

### Processed lot cost (F-46)

Output cost per unit = (cost of cloth consumed + processing charge + freight − claim) ÷ (good + rejected output units, fents in meters). Cost of cloth consumed = cost of meters sent − cost of meters returned unprocessed.

| Step | Working (full precision) | PRD shows |
| --- | --- | --- |
| Grey cost per meter (F-32) | 789,980 ÷ 3,000 = 263.3267 | 263.33 |
| Grey sent to printing | 500 × 263.3267 | 131,663 |
| Printed cost per meter | (131,663.33 + 480 × 30) ÷ 480 = 304.2986 | 304.30 |
| Packed cost | (200 × 304.2986 + 78 × 15) ÷ (195 + 4) m = 311.706 per m | 311.71 per m → 779.27 per piece (2.5 m) |

The packing step divides by meters, not pieces, and the "packing charge" 1,170 is the packer's contract earning: conflict D-13. The oracle reproduces the PRD figures this way; flag the divisor question rather than choosing silently.

## Sales by type and cost of goods (Part 9 §5.1, CC-39, CC-40)

- Line Amount = Quantity × Rate (meters for grey, printed and fent; pieces for packed). Invoice Total = Σ Amount − Discount + Freight + Other (F-22).
- SA-0033: 900 m grey × 200 = 180,000 + 78 pcs packed × 950 = 74,100 → **254,100**.
- Cost of Goods = Σ item cost: 900 × 263.3267 + 78 × 779.27 = **297,777**; Gross Profit = 254,100 − 297,777 = **−43,677**.
- The invoice moves goods to **Sold, awaiting dispatch**; F-49 Awaiting dispatch = Σ invoiced − Σ dispatched (0 after GP-0205).
- Cost Sheet Profit (F-33) = Sales − Σ item cost of dispatched sales + Other income.
