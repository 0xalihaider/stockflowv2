# StockFlow Formulas Reference (F-01 to F-35)

**Source of truth:** `docs/prd/StockFlow-PRD-v2.md`, Part 14 (formula table) and the field tables of Parts 5 to 10.
This file restates the PRD formulas with units, inputs and a recomputed example. It adds **no new business formulas**. Where an example in the PRD does not match its own formula, the mismatch is logged here and in `OPEN_QUESTIONS.md` (PD-xx) and is **not** silently corrected.

Executable oracle: `.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py` implements every formula below and asserts every example. Run `python -I formula_oracle.py`; it must print `ALL FORMULA CHECKS PASSED`.

## Constants (PRD Part 14)

| Constant | Value | Use |
| --- | --- | --- |
| Yards per hank (cotton count system) | 840 | Yarn weight from length |
| Yards per meter | 1.0936 | Meter → yard |
| Inches per meter | 39.37 | Picks per meter = PPI × 39.37 |
| Inches per yard | 36 | Bana length |
| Grams per lb | 453.59 | GSM |
| Meters per inch | 0.0254 | Width in meters |

Count is the English cotton count (Ne): number of 840-yard hanks per lb. Higher count = finer yarn.

## Reference cloth used by every example

**Q-01 = 30×30 / 76×68 / 63"**: tana count 30, bana count 30, EPI 76, PPI 68, width 63 in, Tana crimp 8%, Bana crimp 5%, Wastage 3% (Settings defaults, PRD Part 12 §9.4). Yarn rate Rs 3,000 per 10 lbs = Rs 300/lb. Loom RPM 140. Shift 12 h.

## Units and precision rules

- Yarn: **lbs**. Cloth: **meters**. Money: **Rs**. Beam length: **meters of tana**. Width: **inches**.
- Calculations must use exact decimal arithmetic (`decimal.Decimal` in Python, `numeric` in PostgreSQL, integer paisa or TEXT-encoded decimals in SQLite). Never binary floats for stock or money.
- The PRD shows examples rounded for display (e.g. 224.4 lbs, 6.1%). **The rounding precision to store is not defined in the PRD** (OPEN_QUESTIONS EQ-01). Until decided: compute at full precision, round only for display, and never compare money or stock for equality after display rounding.

## A. Cloth recipe (Quality Master, PRD Part 10 §7.2)

| No. | Formula | Inputs and units | PRD example | Recomputed |
| --- | --- | --- | --- | --- |
| F-01 | Total Ends = EPI × Width | EPI (ends/in), Width (in) | 76 × 63 = 4,788 | 4,788 ✔ |
| F-02 | Reed Width = Width × (1 + Bana Crimp) | in | 66.15 in | 66.15 ✔ |
| F-03 | Tana lbs/m = Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count) | lbs per meter of cloth | 0.2244 | 0.224407 ✔ |
| F-04 | Bana lbs/m = PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count) | lbs per meter of cloth | 0.1952 | 0.195210 ✔ |
| F-05 | Yarn for an order = (F-03 + F-04) × meters × (1 + Wastage) | lbs | 432.2 lbs per 1,000 m | 432.20 ✔ |
| F-06 | GSM = (F-03 + F-04) × 453.59 ÷ (Width × 0.0254) | g/m² | 119 | 118.94 ✔ (rounds to 119) |

"Yarn per meter incl. wastage" on the Quality Master = (F-03 + F-04) × (1 + Wastage) = 0.4322.

## B. Sizing and beams (PRD Part 5 §2.2, §2.3, §2.4)

| No. | Formula | Inputs and units | PRD example | Recomputed |
| --- | --- | --- | --- | --- |
| F-07 | Yarn in beam = Ends × Beam Length × 1.0936 ÷ (840 × Count) | Beam Length in m; result lbs (raw yarn, no size) | 224.4 lbs | 224.4067 ✔ |
| F-08 | Sizing wastage = Sent − In beams − Returned | lbs; % = wastage ÷ Sent × 100 | 13.2 lbs (2.6%) | 500 − 448.81 − 38 = 13.19 (2.64%) ✔ |
| F-09 | Size pick-up % = (Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100 | Beam Weight = net sized yarn, lbs | 6.1% | (238 − 224.41) ÷ 224.41 = 6.06% ✔ |
| F-10 | Cloth from beam = Beam Length ÷ (1 + Tana Crimp) | m | 1,000 m | 1,000 ✔ |

Related field formulas (not numbered in Part 14, but in field tables):

- Sizing Input **Yarn Needed** = Ends × Beam Length × 1.0936 × Beams ÷ (840 × Count) = 448.8 lbs for 2 beams. **Spare Yarn** = Total Weight − Yarn Needed = 51.2 lbs.
- **Expected Sizing Bill** = Rate × Beams (per beam) or Rate × Total Weight (per lb) = 20,000 × 2 = 40,000. The basis is OPEN_QUESTIONS OQ-01.
- **Beam Cost** = Yarn in Beam × lot rate per lb + this beam's share of the sizing bill = 224.4 × 300 + 20,000 = 87,320 (PRD rounds yarn to 224.4 first; full precision gives 87,322.02, see PD-02).
- **Bill Difference** = Sizing Bill − Expected Sizing Bill (warn if ≠ 0).
- **Expected Finish Date** (Beam Loading) = Date + Expected Cloth ÷ loom expected meters per day = 07-12 + 1,000 ÷ 60 ≈ 16.7 days ≈ 24-12-2026.
- **Beam Finished**: unwoven tana to Waste, lbs = meters left × Yarn in Beam ÷ Beam Length.

## C. Bora Entry (PRD Part 5 §2.1)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-11 | Bora Total lbs = Bags × lbs per Bag | 5 × 100 = 500 | 500 ✔ |
| F-12 | Bora Amount = Total lbs ÷ 10 × Rate per 10 lbs | 500 ÷ 10 × 3,000 = 150,000 | 150,000 ✔ |

Rate per lb = Rate per 10 lbs ÷ 10 = 300. Bill Amount = Σ line Amounts = 300,000. Balance = Bill Amount − Paid Now.

## D. Production and looms (PRD Part 5 §2.5, Part 10 §7.3)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-13 | Meters from picks = Picks ÷ (PPI × 39.37) | 80,315 ÷ 2,677 = 30.0 | 30.0001 ✔ |
| F-14 | Max meters per hour = RPM × 60 ÷ (PPI × 39.37) | 3.14 | 3.1377 ✔ |
| F-15 | Efficiency % = Meters ÷ (F-14 × Shift Hours) × 100 | 79.7% | 30 ÷ 37.652 = 79.68% ✔ |
| F-16 | Running efficiency % = Meters ÷ (RPM × (Shift min − Stop min) ÷ (PPI × 39.37)) × 100 | 86.9% | 30 ÷ 34.514 = 86.92% ✔ |
| F-17 | Beam meters left = Beam Length − Σ Meters × (1 + Tana Crimp) | 756 after 300 m | 1,080 − 324 = 756 ✔ |
| F-18 | Bana wastage % = (Issued − Meters × F-04) ÷ Issued × 100 | 4.8% | 4.8% holds for the **whole beam** (issued 205, 1,000 m: (205 − 195.21) ÷ 205 = 4.78%). For the single shift row (issued 6.2, 30 m) it is 5.54%. See PD-01 |
| F-19 | Picks for pay = Meters × PPI | 2,040 per 30 m | 2,040 ✔ |

Related field formulas:

- Max Meters (shift) = RPM × 60 × Shift Hours ÷ (PPI × 39.37) = 37.65.
- Bana Expected (lbs) = Meters × Bana lbs per meter (F-04) = 30 × 0.1952 = 5.86.
- Tana Used (m) = Meters × (1 + Tana Crimp) = 32.4 m (deducted from the beam on the loom).
- Expected Meters per Day (Loom master) = F-14 × hours per day × Efficiency Target = 3.14 × 24 × 0.8 = 60.2.
- Measured GSM (Doffing) = Weight (g) ÷ (Meters × Width m) = 19,040 ÷ (100 × 1.6) = 119; warn if more than 5% off Quality GSM. (PRD writes 19.0 kg in the Weight field and 19,040 g in the formula; PD-05.)
- Than Cost = Meters × cost per meter of the quality (latest Cost Sheet; replaced by the locked month value when the month is locked).

Per-yard pick rates (PRD Part 8 §5.10 note): if pick rates are quoted per yard, Picks = Meters × 1.0936 × PPI. Which unit applies is OQ-02. Do not hard-code either.

## E. Wages and job work (PRD Part 8 §5.10, Part 7 §4.3, Part 5 §2.8)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-20 | Weaver wage = Picks for pay × Rate (per pick basis) | 24,480 × 0.12 = 2,937.60 | 2,937.60 ✔ (360 m × 68 = 24,480 picks) |
| F-21 | Conversion bill = Meters × PPI × Conversion Rate | 1,000 × 68 × 0.30 = 20,400 | 20,400 ✔ |
| F-35 | Job-work yarn: Received = In cloth + Returned + Held + Wastage | 660 = 419.6 + 0 + 220 + 20.4 | In cloth 1,000 m × (0.2244 + 0.1952) = 419.62 ✔; wastage 20.4 ÷ 440 used = 4.6% > 3% → flagged ✔ |

Other wage bases (5.10): per meter Gross = Meters × Rate; daily Gross = Shifts × Rate. Net Wage = Gross − B-grade deduction − Advance = 2,937.60 − 500 = 2,437.60. Job-work wastage % uses **yarn used** (Received − Held) as the denominator in the PRD example.

## F. Sales and finance (PRD Part 7, Part 8)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-22 | Sale Amount = Meters × Rate; Invoice Total = Amount − Discount + Freight | 900 × 200 = 180,000 | 180,000 ✔ |
| F-23 | Due Date = Bill Date + Credit Days | 01-12-2026 + 30 = 31-12-2026 | 31-12-2026 ✔ |
| F-24 | Bill Balance = Total − Σ allocated payments | 300,000 − 200,000 = 100,000 | ✔ |
| F-25 | Party Balance = Σ Debit − Σ Credit (positive = they owe us; negative = we owe them) | 80,000 | 180,000 − 100,000 = 80,000 ✔ |
| F-26 | Available Credit = Credit Limit − Party Balance | 220,000 | 300,000 − 80,000 ✔ |
| F-27 | Credit check: Party Balance + Invoice Total − Received Now ≤ Credit Limit | 180,000 + 150,000 − 0 = 330,000 > 300,000 → warn/block | ✔ |
| F-28 | Advance = Payment − Σ allocated | 0 | ✔ |
| F-29 | Account Balance = Opening + Σ In − Σ Out | 350,000 | 550,000 − 200,000 = 350,000 ✔ |
| F-34 | Aging bucket = Today − Invoice (or Due) Date → 0–30 / 31–60 / 61–90 / 90+ | | Whether aging counts from Invoice Date or Due Date is not fixed by the PRD (EQ-04) |

Related: Return Amount = Meters Returned × invoice Rate = 100 × 200 = 20,000. Waste Sale Amount = Weight × Rate = 23 × 40 = 920. Make Payment "We Owe This Party" = −(Σ Debit − Σ Credit). Balance After = owed − amount. Party Balance vs Limit % = Party Balance ÷ Credit Limit × 100 (red above 100%). Stock adjustment Difference = Counted − System = 292 − 295 = −3.

## G. Salaries (PRD Part 8 §5.9, §5.11)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-30 | Earned Salary = Monthly Salary × Days Present ÷ Working Days | 40,000 × 28 ÷ 30 = 37,333 | 37,333.33 ✔ |
| F-31 | Net Salary = Earned + Overtime + Bonus − Advance − Other | 37,333 + 1,667 − 5,000 = 34,000 | 34,000.00 ✔ |

Overtime Amount = OT Hours × (Monthly Salary ÷ Working Days ÷ 8) × OT factor = 10 × 166.67 × 1 = 1,666.67. Advance Balance = Amount − Σ deductions = 20,000 − 5,000 = 15,000. **An advance is not an expense** and never enters the Cost Sheet.

## H. Monthly Cost Sheet (PRD Part 8 §5.12)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-32 | Cost per Meter (month) = Total monthly cost ÷ Meters produced (own production only) | 754,460 ÷ 3,000 = 251.49 | 251.4867 ✔ |
| F-33 | Profit estimate = Sales − Meters sold × Cost per meter + Other income | (illustrative) −104,160 | (214.29 − 251.49) × 2,800 = −104,160 ✔ |

Cost Sheet lines: Yarn Cost = Σ tana used × lot rate + Σ bana issued × lot rate. Sizing Cost = Σ over beams used: tana meters used ÷ Beam Length × beam's sizing charge. Expense heads = Σ Daily Expenses and Purchase Bills with For Month = month, by head (only heads with Include in Cost per Meter = Yes, Masters §7.5). Salaries and Wages from posted sheets. Yarn cost per meter = 388,980 ÷ 3,000 = 129.66. Conversion cost per meter = 365,480 ÷ 3,000 = 121.83. Other Income = conversion income + waste sales. Overheads per quality are shared **by meters or by picks** (Settings; OQ-07).

**Known example mismatch (PD-03):** the December example uses 693.4 lbs tana and 603.2 lbs bana for 3,000 m. Those equal recipe consumption **with the 3% wastage allowance** (3,000 × 0.2244 × 1.03 and 3,000 × 0.1952 × 1.03), while the field formula says "actual tana used and bana issued". The software must use the field formula (actual movements); the example figures are illustrative.

## I. Inventory balances (PRD Part 6)

- Yarn lot Balance = Received − Sent to sizing + Returned − Issued ± Adjusted (Part 6 §3.2). T-031: 500 − 500 + 38 = 38. B-032: 500 − 205 = 295.
- Lot Value = Balance × Rate per lb. Days in stock = Today − Bora date.
- Beam: meters of tana left = Beam Length − Σ Tana Used; expected cloth left = meters left ÷ (1 + Tana Crimp).
- Grey Cloth = Σ doffed − Σ sold − Σ delivered + Σ sales returns.
- Waste = Σ sizing wastage + Σ bana wastage + Σ beam ends − Σ waste sold (Part 13: 13.2 + 9.8 = 23.0).
- Stock Value (Own) = Σ yarn lbs × lot rate + Σ beam cost + Σ cloth meters × cost per meter.

## J. Part 13 end-to-end balance checks (golden scenario)

| Check | Equation | Holds |
| --- | --- | --- |
| Lot T-031 | 500 = 448.8 in beams + 38 returned + 13.2 wasted | ✔ |
| Lot B-032 | 500 = 195.2 in cloth + 9.8 wasted + 295 in store | ✔ (1,000 m × 0.19521 = 195.21) |
| Example Cotton Mills | −300,000 + 200,000 = −100,000 (we owe) | ✔ |
| Example Textiles | 180,000 − 100,000 = 80,000 (they owe us) | ✔ |
| Gross profit SA-0033 | 180,000 − 900 × 180.06 = 17,946 | Arithmetic ✔; the 180.06 rate does not match the 251.49 Cost Sheet example (PD-04) |
