# StockFlow Formulas Reference (F-01 to F-50)

**Source of truth:** `docs/prd/StockFlow-PRD-v3.md`, Part 16 (formula table) and the field tables of Parts 6 to 12. v2 (Part 14 there) is archived in `docs/prd/archive/`.
This file restates the PRD formulas with units, inputs and a recomputed example. It adds **no new business formulas**. Where an example in the PRD does not match its own formula, the mismatch is logged here and in `OPEN_QUESTIONS.md` (PD-xx) and is **not** silently corrected. IDs keep their v2 meaning; v3 changes are marked **(v3)**.

Executable oracle: `.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py`; run `python -I formula_oracle.py`; it must print `ALL FORMULA CHECKS PASSED`. **As of this update the oracle still asserts the v2 examples** for F-22 (180,000), F-32 (251.49) and F-33 (meters sold × cost per meter), and does not implement F-36 to F-50. Updating it is a separate step; until then the v3 examples below are checked by hand only.

## Constants (PRD Part 16)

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

**Q-01 = 30×30 / 76×68 / 63"**: tana count 30, bana count 30, EPI 76, PPI 68, width 63 in, Selvedge Ends 0 in the example, Tana crimp 8%, Bana crimp 5%, Wastage 3% (Settings defaults, PRD Part 14 §10.8). Yarn rate Rs 3,000 per 10 lbs = Rs 300/lb. Loom RPM 140. Shift 12 h. Contract weaver rate Q-01 A Rs 20/m, B Rs 15/m, Rag 0; packer Rs 15/piece; knotter Rs 300/beam (Part 11 §7.2).

## Units and precision rules

- Yarn: **lbs** (kg accepted and shown by conversion, flexibility rule). Cloth: **meters**. Packed goods: **pieces**. Money: **Rs**. Beam length: **meters of tana**. Width: **inches**.
- Exact decimal arithmetic (`decimal.Decimal` in Python, `numeric` in PostgreSQL, integer paisa or TEXT-encoded decimals in SQLite). Never binary floats for stock or money.
- **(v3)** Part 14 §10.8 and Part 16: keep full precision; round only at display and at final totals: money 2 decimals, lbs 2, meters 1, pieces 0. Never compare money or stock for equality after display rounding. Stored precision and per-line vs per-total rounding of bills remain EQ-01.

## A. Cloth recipe (Quality Master, PRD Part 12 §8.2)

| No. | Formula | Inputs and units | PRD example | Recomputed |
| --- | --- | --- | --- | --- |
| F-01 | Total Ends = EPI × Width **+ Selvedge Ends (v3)** | EPI (ends/in), Width (in), Selvedge Ends (optional, default 0) | 76 × 63 = 4,788 (+ 0) | 4,788 ✔ |
| F-02 | Reed Width = Width × (1 + Bana Crimp) | in | 66.15 in | 66.15 ✔ |
| F-03 | Tana lbs/m = Ends × 1.0936 × (1 + Tana Crimp) ÷ (840 × Tana Count) | lbs per meter of cloth | 0.2244 | 0.224407 ✔ |
| F-04 | Bana lbs/m = PPI × 39.37 × Reed Width ÷ 36 ÷ (840 × Bana Count) | lbs per meter of cloth | 0.1952 | 0.195210 ✔ |
| F-05 | Yarn for an order = (F-03 + F-04) × meters × (1 + Wastage) | lbs | 432.2 lbs per 1,000 m | 432.20 ✔ |
| F-06 | GSM = (F-03 + F-04) × 453.59 ÷ (Width × 0.0254) | g/m² | 119 | 118.94 ✔ (rounds to 119) |

Quality Master related fields: Yarn per meter incl. wastage = (F-03 + F-04) × (1 + Wastage) = 0.4322. Picks per meter = PPI × 39.37 = 2,677. Expected Meters per Day = RPM × 60 × 24 × target efficiency ÷ picks per meter = 140 × 60 × 24 × 0.8 ÷ 2,677.16 = 60.2.

## B. Sizing and beams (PRD Part 6 §2.3 to §2.6)

| No. | Formula | Inputs and units | PRD example | Recomputed |
| --- | --- | --- | --- | --- |
| F-07 | Yarn in beam = Ends × Beam Length × 1.0936 ÷ (840 × Count) | Beam Length in m; lbs (raw yarn, no size) | 224.4 lbs | 224.4067 ✔ |
| F-08 | Sizing wastage **(at close, v3)** = Sent − Σ In beams − Σ Returned | lbs over all outputs of the order; % = wastage ÷ Sent × 100 | 13.2 lbs (2.6%) | 500 − 448.81 − 38 = 13.19 (2.64%) ✔ |
| F-09 | Size pick-up % = (Beam Weight − Yarn in Beam) ÷ Yarn in Beam × 100 | Beam Weight = net sized yarn, lbs | 6.1% | (238 − 224.41) ÷ 224.41 = 6.06% ✔ |
| F-10 | Cloth from beam = Beam Length ÷ (1 + Tana Crimp) | m | 1,000 m | 1,000 ✔ |
| F-50 | **(v3)** Beam-end yarn (lbs) = meters left × Yarn in Beam ÷ Beam Length | at Beam Finished; to Waste or a BE-yarn lot | no example | e.g. 54 m left → 54 × 224.41 ÷ 1,080 = 11.22 lbs (illustrative) |

Related field formulas:

- Sizing Input **Yarn Needed** = Ends × Beam Length × 1.0936 × Beams ÷ (840 × Count) = 448.8 lbs for 2 beams. **Spare Yarn** = Total Weight − Yarn Needed = 51.2 lbs.
- **Expected Sizing Bill** = Rate × Beams (per beam) or Rate × Total Weight (per lb) = 20,000 × 2 = 40,000 (OQ-01).
- **Beam Cost** = Yarn in Beam × lot cost per lb + this beam's share of the sizing bill = 224.4 × 300 + 20,000 = 87,320 (the PRD still rounds yarn to 224.4 first; full precision 87,322.02, PD-02).
- **Bill Difference** = Sizing Bill − Expected Sizing Bill (warn if ≠ 0).
- **Expected Finish Date** (Beam Loading) = Date + Expected Cloth ÷ loom expected meters per day ≈ 24-12-2026.

## C. Bora Entry and purchase return (PRD Part 6 §2.1, §2.2)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-11 | **Bill lbs (v3 name)** = Bags × lbs per Bag | 5 × 100 = 500 | 500 ✔ |
| F-12 | Bora Amount = **Bill lbs** ÷ 10 × Rate per 10 lbs | 500 ÷ 10 × 3,000 = 150,000 | 150,000 ✔ |
| F-36 | **(v3)** Short / excess at receipt = Weighed lbs − Bill lbs (stock at Weighed lbs) | 500 − 500 = 0 | 0 ✔; CC-01: 492 − 500 = −8 short |
| F-37 | **(v3)** Purchase return amount = lbs returned × lot rate per lb | 100 × 300 = 30,000 | 30,000 ✔ |

Rate per lb = Rate per 10 lbs ÷ 10 = 300. Lot cost per lb = bill amount ÷ weighed lbs when the weights differ. Bill Amount = Σ line Amounts = 300,000. Balance = Bill Amount − Paid Now. Debit note on a short = Short lbs × rate (Part 6 §2.1 step 5).

## D. Production and looms (PRD Part 6 §2.7, §2.8; Part 12 §8.3)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-13 | Meters from picks = Picks ÷ (PPI × 39.37) | 80,315 ÷ 2,677 = 30.0 | 30.0001 ✔ |
| F-14 | Max meters per hour = RPM × 60 ÷ (PPI × 39.37) | 3.14 | 3.1377 ✔ |
| F-15 | Efficiency % = Meters ÷ (F-14 × Shift Hours) × 100 | 79.7% | 30 ÷ 37.652 = 79.68% ✔ |
| F-16 | Running efficiency % = Meters ÷ (RPM × (Shift min − Stop min) ÷ (PPI × 39.37)) × 100 | 86.9% | 30 ÷ 34.514 = 86.92% ✔ |
| F-17 | Beam meters left = Beam Length − Σ Meters × (1 + Tana Crimp) | 756 after 300 m | 1,080 − 324 = 756 ✔ |
| F-18 | **(v3)** Bana wastage **per beam, at Beam Finished** = Σ Issued on the beam − Σ **doffed** meters × F-04; % = ÷ Issued × 100 | 9.8 lbs, 4.8% | 205 − 1,000 × 0.19521 = 9.79 lbs; 4.78% ✔ (answers PD-01 scope and PD-06 timing) |
| F-19 | **(v3 name: Picks)** Picks = Meters × PPI (× 1.0936 if the rate is per yard); used for conversion bills only | 2,040 per 30 m | 2,040 ✔ |

Related field formulas:

- Max Meters (shift) = RPM × 60 × Shift Hours ÷ (PPI × 39.37) = 37.65.
- Bana Expected (Daily Production, information) = Meters × F-04 = 30 × 0.1952 = 5.86. It uses production meters while F-18 uses doffed meters (PD-59).
- Tana Used (m) = Meters × (1 + Tana Crimp) = 32.4 m (deducted from the beam).
- Measured GSM (Doffing, switch) = Weight (g) ÷ (Meters × Width m) = 19,000 ÷ (100 × 1.6002) = 118.7 → 119; weight entered in kg (answers PD-05); warn if more than 5% off Quality GSM.
- Than Cost **(v3)** = Meters × latest cost per meter (provisional); final at month lock (answers PD-04).
- Doffing check: warn if Meters > beam's expected cloth left × 1.03 (CC-16).

## E. Contract pay, wages and job work (PRD Part 11; Part 6 §2.10; Part 9 §5.5)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-20 | **(v3: optional rate-card basis only)** Per-pick wage = Picks × Rate | 24,480 × 0.12 = 2,937.60 | 2,937.60 ✔ (360 m × 68). The v2 Weaver Wages screen is retired (FIN-43) |
| F-21 | Conversion bill = Meters × PPI × Conversion Rate (× 1.0936 per yard) | 1,000 × 68 × 0.30 = 20,400 | 20,400 ✔. The v3 "per meter" basis has no formula (PD-70) |
| F-35 | Job-work yarn: Received = In cloth + Returned + Held + Wastage | 660 = 419.6 + 0 + 220 + 20.4 | In cloth 1,000 m × (0.2244 + 0.1952) = 419.62 ✔; wastage 20.4 ÷ 440 used = 4.6% > 3% → flagged ✔ |
| F-38 | **(v3)** Contract earning (per meter) = Than Meters × Worker Share × Rate (quality, grade, loom type, job, valid on doffing date) | 100 × 55% × 20 = 1,100 | 1,100 ✔; Nadeem 100 × 45% × 20 = 900 ✔ |
| F-39 | **(v3)** Worker share (by shift meters) = worker's production meters on the loom since last doff ÷ all production meters since last doff | 55 ÷ 100 = 55% | ✔ (shares are percentages even if logged meters ≠ than meters) |
| F-40 | **(v3)** Contract earning (per piece / per beam / per day) = Quantity × Rate | 78 × 15 = 1,170 | 1,170 ✔ |
| F-41 | **(v3)** Worker Balance = Σ Earned + Σ Adjustments − Σ Advances − Σ Paid − Σ Deductions (positive = we owe the worker) | −2,000 + 10,000 − 8,000 = 0 | 0 ✔ (Part 3 §3.4 and §7.1 omit Adjustments, PD-47; Write-off not included, PD-80) |
| F-42 | **(v3)** Net payable now = max(0, Worker Balance) | 8,000 | 8,000 ✔ |
| F-43 | **(v3)** Advance outstanding = Advance − Σ recovered (oldest first) | 0 | 2,000 − 2,000 = 0 ✔ |

Part 15 step 6: TH-0501…0510 = 1,000 m × 20 = 20,000 split between Akram and Nadeem by share. Contract Pay Sheet Net payable = Earnings + Adjustments + Earlier owed − Deduction − Other = 10,000 + 0 + 0 − 2,000 − 0 = 8,000.

## F. Sales and finance (PRD Part 9, Part 10)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-22 | **(v3)** Sale line Amount = **Quantity** × Rate; Invoice Total = Σ Amount − Discount + Freight **+ Other** | 900 m × 200 + 78 pcs × 950 = 254,100 | 180,000 + 74,100 = 254,100 ✔ |
| F-23 | Due Date = Bill Date + Credit Days | 01-12-2026 + 30 = 31-12-2026 | 31-12-2026 ✔; SA-0033 20-12-2026 + 30 = 19-01-2027 ✔ |
| F-24 | Bill Balance = Total − Σ allocated payments | 300,000 − 200,000 = 100,000 | ✔ |
| F-25 | Party Balance = Σ Debit − Σ Credit (positive = they owe us) | 154,100 | 254,100 − 100,000 = 154,100 ✔ |
| F-26 | Available Credit = Credit Limit − Party Balance | (v3 no example; v2 300,000 − 80,000 = 220,000) | ✔ |
| F-27 | Credit check: Party Balance + Invoice Total − Received Now ≤ Credit Limit | (v3 no example; v2 180,000 + 150,000 − 0 = 330,000 > 300,000) | ✔ |
| F-28 | Party advance = Payment − Σ allocated | 0 | ✔ |
| F-29 | Account Balance = Opening + Σ In − Σ Out | (v3 no example; v2 550,000 − 200,000 = 350,000) | ✔ |
| F-34 | Aging bucket = Today − Invoice (or Due) Date → 0–30 / 31–60 / 61–90 / 90+ | | Invoice or Due Date is EQ-04 |
| F-49 | **(v3)** Awaiting dispatch = Σ invoiced items − Σ dispatched items | 0 after GP-0205 | ✔ |

Related: Invoice Cost of Goods = Σ item cost; Gross Profit = Total − Cost: 900 × 263.33 + 78 × 779.27 = 236,994 + 60,783 = 297,777; 254,100 − 297,777 = −43,677 ✔ (grey at full-precision 263.3267). Sales Return Amount = Quantity × invoice rate less a share of discount (PD-69). Other Sale Amount = Quantity × Rate (waste example 23 × 40 = 920). Make Payment "We Owe This Party" = −(Σ Debit − Σ Credit); Balance After = owed − amount. Party Balance vs Limit % = Balance ÷ Limit × 100. Stock adjustment Difference = Counted − System.

## G. Salaries (PRD Part 11 §7.6)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-30 | Earned Salary = Monthly Salary × Days Present ÷ Working Days (pro-rata if the salary changed in the month) | 40,000 × 28 ÷ 30 = 37,333 | 37,333.33 ✔ |
| F-31 | Net Salary = Earned + Overtime + Bonus − Advance deduction − Other | 37,333 + 1,667 − 5,000 = 34,000 | 34,000.00 ✔ |

Overtime Amount = OT Hours × (Monthly Salary ÷ Working Days ÷ 8) × the employee's OT factor (default 1.0) = 10 × 166.67 × 1 = 1,666.67. Gross = Earned + Overtime + Bonus = 39,000. Advance Deduction defaults to the recovery plan instalment, max = Gross. **An advance is not an expense** and never enters the Cost Sheet.

## H. Processing (PRD Part 7)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-44 | **(v3)** Process loss (at close) = Sent − Σ Good − Σ Rejected − Σ Returned − Σ Fents (meters; pieces × piece length) | 500 − 474 − 6 − 0 − 0 = 20 | 20 ✔ |
| F-45 | **(v3)** Process loss % = Loss ÷ Sent × 100 | 4.0% | 4.0% ✔ (allowed 6%) |
| F-46 | **(v3)** Processed cost per unit = (Cost of cloth consumed + Processing charge + Freight − Claim) ÷ (Good + Rejected output units, fents in meters) | (131,663 + 14,400) ÷ 480 = 304.30 | 500 × 263.3267 = 131,663.33; 146,063.33 ÷ 480 = 304.30 ✔ |
| F-47 | **(v3)** Packing meters used = Pieces × Piece Length | 78 × 2.5 = 195 | 195 ✔ |
| F-48 | **(v3)** Still at processor = Sent − Σ all receipt buckets − Loss | 0 when closed | 500 − 480 − 20 = 0 ✔ |

Packed cost example (Part 10 §6.9): (200 × 304.30 + 78 × 15) ÷ 199 m (195 m in pieces + 4 m fents) = 62,030 ÷ 199 = 311.71 per m → × 2.5 = **779.27 per piece** ✔ arithmetic; it divides by meters while F-46 says output units (pieces), and the 1,170 is the packer's earning, not a processor charge (PD-54). In-house packing loss = Source meters − Pieces × Piece Length − Fents = 200 − 195 − 4 = 1 m.

## I. Monthly Cost Sheet (PRD Part 10 §6.9)

| No. | Formula | PRD example | Recomputed |
| --- | --- | --- | --- |
| F-32 | **(v3)** **Grey** cost per meter (month) = Total weaving cost ÷ Meters produced (Σ doffed, own) | 789,980 ÷ 3,000 = 263.33 | 263.3267 ✔ |
| F-33 | **(v3)** Profit estimate = Sales − **Cost of goods sold** (Σ item cost of dispatched sales) + Other income | no worked example | The screen example still shows (214.29 − 263.33) × 2,800 = −137,312, i.e. the v2 form (PD-77) |

Example lines: tana 693.4 × 300 = 208,020; bana 603.2 × 300 = 180,960; sizing 60,000; weaving labour (contract) 3,000 m × 20 = 60,000; staff salaries 90,000; electricity 120,000; rent 50,000; other 21,000; total 789,980 ✔. Yarn cost per meter = 388,980 ÷ 3,000 = 129.66. Conversion cost per meter = (789,980 − 388,980) ÷ 3,000 = 133.67. Other Income = conversion income + waste and other sales. Overheads per quality shared **by meters or by picks** (Settings; OQ-07). Per-beam and per-day earnings have no Cost Sheet line (PD-71).

**Known example mismatch (PD-03, still in v3):** 693.4 and 603.2 lbs are recipe figures with the 3% wastage allowance (3,000 × 0.2244 × 1.03; 3,000 × 0.1952 × 1.03); the PRD itself says the real sheet uses actual movements.

## J. Inventory balances (PRD Part 8 §4.1, Part 18)

- Yarn lot Balance = Received (weighed) + Opening − Sent to sizing + Returned − Issued − Purchase returns ± Use changes ± Adjustments − Sold. T-031: 500 − 500 + 38 = 38. B-032: 500 − 205 = 295.
- Bana on Looms = Σ issued − Σ consumed in doffed cloth − Σ bana wastage at beam finish (0 after BM-0101 finishes).
- Lot Value = Balance × cost per lb. Days in stock = Today − Bora date.
- Beam: meters of tana left = Beam Length − Σ Tana Used; expected cloth left = meters left ÷ (1 + Tana Crimp).
- Grey Cloth = Σ doffed − Σ sent to processing + Σ returned unprocessed − Σ sold − Σ delivered + Σ sales returns ± regrade/split.
- Waste (per type) = Σ wastage − Σ disposed.
- Stock Value (Own) = Σ quantity × unit cost at every place (PD-40).

## K. Part 15 end-to-end balance checks (golden scenario)

| Check | Equation | Holds |
| --- | --- | --- |
| Lot T-031 | 500 = 448.8 in beams + 38 returned + 13.2 wasted | ✔ |
| Lot B-032 | 500 = 195.2 in cloth + 9.8 wasted + 295 in store | ✔ (1,000 m × 0.19521 = 195.21) |
| PI-0007 | 500 = 474 + 6 + 0 + 20 | ✔ |
| IP-0004 | 200 = 195 + 4 + 1 | ✔ |
| Example Textiles | 254,100 − 100,000 = 154,100 (they owe us) | ✔ |
| Example Cotton Mills | −300,000 + 200,000 = −100,000 (we owe) | ✔ |
| Akram (week of 14-12) | −2,000 + 10,000 − 8,000 = 0 | Arithmetic ✔; ignores his share of TH-0501…0510 from step 6 (PD-48) |
| Gross profit SA-0033 | 254,100 − 297,777 = −43,677 | ✔ |
