# 06. Formula reference (LF-01 to LF-40)

Every formula is implemented in `scripts/loom_calc.py`, which asserts every example below (`python3 -I scripts/loom_calc.py` → `ALL CHECKS PASSED`). Sources Sx are listed in `10-sources.md`.

**Exact constants**: 1 yd = 0.9144 m (1.093613 yd/m); 1 in = 2.54 cm (39.3701 in/m); 1 lb = 453.59237 g; Ne hank = 840 yd; tex = 590.5/Ne (S1, S4). Sources often round (1.0936, 39.37, 453.6); rounding changes the 4th significant figure, which matters for stock reconciliation but not for planning.

**Reference cloth Q-REF**: 30s × 30s / 76 × 68 / 63 in, warp crimp 8 %, weft crimp 5 %.

Format of each entry: Formula · Variables (units) · Example · Assumptions · Common mistakes · Do not use when.

---

## Yarn and bags

**LF-01 Count conversion** [V] S4
tex = 590.5/Ne · denier = 5315/Ne · Nm = 1.693 × Ne · denier = 9 × tex · dtex = 5905/Ne.
Example: 30 Ne = 19.68 tex = 177.17 den = 50.80 Nm; 150 den = 35.43 Ne.
Assumptions: single yarn. Mistakes: treating Ne like a direct count (higher Ne is finer); using 2/40s as 40s for weight (≈ 20s). Do not use for worsted/woollen counts (different hank lengths).

**LF-02 Weight from length, indirect count** [V] S1, S2
Weight (lb) = Length (yd) ÷ (840 × Ne).
Example: 25,200 yd of 30s = 1 lb.
Assumptions: nominal count; real yarn varies (count CV). Mistakes: metres not converted to yards. Do not use for net weight of a delivered lot (weigh it).

**LF-03 Weight from length, direct count** [V] S1
Weight (kg) = Length (m) × tex ÷ 1,000,000.

**LF-04 Net bag weight** [R] (arithmetic)
Net = Gross − tare per package × packages (include cones/tubes in tare if yarn is billed without them).
Example: 460.5 − 0.35 × 10 = 457.0 kg; invoice 453.6 kg → +3.4 kg.
Mistakes: forgetting cone/tube tare; comparing net at different humidity. Do not use a nominal bag weight instead of weighing.

**LF-05 Conditioned (commercial) weight** [V] concept S40; regain value not verified (S41)
Conditioned = oven-dry weight × (1 + R), R = commercial regain.
Example: 1,000 kg oven-dry at R = 8.5 % → 1,085 kg.
Assumptions: R from the contract/standard (8.5 % commonly quoted for cotton; confirm in ASTM D1909). Do not use on as-is weights.

## Construction

**LF-06 Total ends** [V] S1, S15
Ends = EPI × cloth width (in) + selvedge ends.
Example: 76 × 63 = 4,788 (+ 2 × 24 selvedge = 4,836).
Mistakes: using reed width instead of cloth width with grey EPI; forgetting selvedge ends. Do not use for fabrics with varying density across width (stripes): sum each section.

**LF-07 Reed width** [V] S1
Reed width = cloth width × (1 + weft crimp).
Example: 63 × 1.05 = 66.15 in.
Assumptions: weft crimp is the only width contraction (grey). Do not use for finished width (finishing shrinkage).

**LF-08 Reed count** [V] S1
Dents per inch = ends ÷ (reed width × ends per dent); Stockport = dents per inch × 2.
Example: 4,788 ÷ (66.15 × 2) = 36.19 dents/in (≈ 72 Stockport).

**LF-09 Warp weight per metre of cloth** [V] S1 (tex form), S2
Warp lb/m = Ends × 1.09361 × (1 + warp crimp) ÷ (840 × warp Ne).
Metric: warp kg = Ends × cloth m × (1 + crimp) × tex ÷ 10⁶.
Example: 4,788 × 1.09361 × 1.08 ÷ 25,200 = **0.22441 lb/m**; 1,000 m → 224.41 lb = 101.78 kg.
Assumptions: crimp defined on fabric length (ASTM crimp). Mistakes: using take-up % as crimp (use ÷(1 − T) instead); forgetting selvedge ends; using cloth length as beam length. Do not use for sized weight (add pick-up) or for purchase quantity (add waste, LF-29).

**LF-10 Weft weight per metre of cloth** [V] S1
Weft lb/m = PPI × 39.37 × (reed width in ÷ 36) ÷ (840 × weft Ne).
Metric: weft kg = PPI × 39.37 × cloth m × reed width m × tex ÷ 10⁶.
Example: 68 × 39.37 × 1.8375 ÷ 25,200 = **0.19521 lb/m**; 1,000 m → 195.21 lb = 88.54 kg.
Assumptions: weft length per pick = reed width. Mistakes: using cloth width without weft crimp; ignoring fringe/selvedge cut-off on shuttleless looms (add allowance). Do not use when PPI on fabric differs from loom PPI (use measured).

**LF-11 Crimp and take-up** [V] S5 (ASTM D3883)
Crimp C = 100 (Y − F)/F · Take-up T = 100 (Y − F)/Y · Y = straightened yarn length, F = fabric length.
Example: Y = 106, F = 100 → C = 6.0 %, T = 5.66 %. Conversion: C = T/(1 − T).
Mistakes: mixing the two; measuring under no tension. Do not use a crimp from one quality for another.

**LF-12 GSM** [V] S1
(a) GSM = (warp lb/m + weft lb/m) × 453.59 ÷ (width in × 0.0254) → 0.41962 × 453.59 ÷ 1.6002 = **118.94**.
(b) GSM = 23.25 × [EPI (1 + c₁)/Ne₁ + PPI (1 + c₂)/Ne₂] (23.25 = 590.5/25.4) → 118.94. S1 example 120 × 80, 40s × 40s, 6 %/4 % → 122.3.
(c) Measured: GSM = swatch g ÷ area m² (1.19 g on 10 × 10 cm = 119).
Assumptions: grey, conditioned. Mistakes: kg/lb confusion; using finished width. Do not use (a)/(b) when sizing is not removed and you compare with a lab desized GSM.

## Beam and sizing

**LF-13 Yarn in beam (unsized)** [V] via LF-02
lb = Ends × beam length m × 1.09361 ÷ (840 × Ne).
Example: 4,788 × 1,080 × 1.09361 ÷ 25,200 = **224.41 lb**.
Mistakes: using sized weight as yarn weight; missing selvedge ends.

**LF-14 Cloth from beam** [V] from crimp definition S5
Cloth m = (beam length − gaiting/beam-end loss) ÷ (1 + warp crimp).
Example: 1,080 ÷ 1.08 = 1,000 m (loss ignored).

**LF-15 Beam length to order** [R]
Beam m = cloth m × (1 + crimp) + loss allowance. Example: 1,000 × 1.08 + 6 = 1,086 m. Allowance is [P].

**LF-16 Size pick-up / add-on** [V] definition S14
Lab (dry basis): add-on % = size solids ÷ unsized dry yarn × 100 (S14 gives a desizing method).
Factory (as-is): (sized net beam weight − unsized yarn weight) ÷ unsized yarn × 100.
Example: (238 − 224.41) ÷ 224.41 = **6.06 %**.
Mistakes: different moisture bases; using nominal instead of real ends; tare of empty beam wrong. Do not use to bill size by weight unless both parties agree the basis.

**LF-17 Sizing waste** [R] (mass balance)
Waste = yarn sent − unsized yarn in beams − spare yarn returned; % of yarn sent.
Example: 500 − 448.82 − 38 = **13.18 lb = 2.64 %**.
Do not use while the set is open (partly received).

**LF-18 Beam warp remaining** [R]
Remaining m = beam length − Σ cloth m × (1 + crimp). Remaining lb = remaining m × yarn in beam ÷ beam length.
Example: 1,080 − 300 × 1.08 = 756 m = 157.09 lb.

## Production

**LF-19 Maximum cloth per hour** [V] S2, S3
m/h = rpm × picks per rev × 60 ÷ (PPI × 39.37). (S3 metric: L = 60 n η ÷ (D × 100 × 100), D = picks/cm, η in %.)
Example: 140 × 60 ÷ (68 × 39.37) = **3.138 m/h**.
Assumptions: one pick per revolution, one cloth panel. Mistakes: using yards formula with metres; using catalogue rpm instead of set rpm. Do not use for multi-phase or double-width looms without adjusting picks per rev/panels.

**LF-20 Expected production** [V] S2
m = LF-19 × hours × efficiency. Example: 3.138 × 12 × 0.80 = **30.12 m**; air-jet 700 rpm, 24 h, 85 %: 320.04 m. S2 example: 30 looms × 200 ppm, PPI 51, 12 h, 90 % → 1,936.4 m.

**LF-21 Actual metres from picks** [V] S2
m = picks ÷ (PPI × 39.37). Example: 80,315 ÷ 2,677.2 = **30.0 m**.

**LF-22 Loom efficiency** [V] S2, S17
Efficiency % = actual output ÷ theoretical output for the same time × 100 = actual picks ÷ (rpm × minutes) × 100 = actual running time ÷ shift time × 100 (S2).
Example: 30 ÷ 37.65 = **79.7 %**; per shift by picks 80,315 ÷ (140 × 720) = 79.7 %.
Mistakes: mixing shift-based and running-based; time base excludes planned breaks in one report and not another. Do not compare looms with different PPI using metres — use picks or efficiency.

**LF-23 Machine utilisation** [R] = run minutes ÷ available minutes × 100. 612 ÷ 720 = 85 %.
**LF-24 Downtime %** [R] = stop minutes ÷ available minutes × 100. 108 ÷ 720 = 15 %.
**LF-25 Weft insertion rate** [V] S3 = rpm × working width (m). 700 × 1.68 = 1,176 m/min.
**LF-26 OEE** [V] S18 = Availability × Performance × Quality. 0.866 × 0.93 × 0.913 = 73.5 %. Note Odoo computes OEE as fully productive time ÷ active time with its own loss categories [S] S32.

## Consumption and waste

**LF-27 Waste %** [R] = (input − good output) ÷ input × 100. 1,000 in, 962 good → 3.8 %. State the base.

**LF-28 Weft (bana) waste** [R] with LF-10
Waste lb = (issued − returned) − cloth m × weft lb/m; % of (issued − returned).
Example: 205 − 1,000 × 0.19521 = **9.79 lb = 4.78 %**. Per shift: 6.2 lb for 30 m → 5.54 % (noisy; reconcile per beam).

**LF-29 Yarn requirement for an order** [V] S2 (crimp allowance) + waste [P]
Yarn = (warp lb/m + weft lb/m) × metres × (1 + waste allowance).
Example: (0.22441 + 0.19521) × 1,000 × 1.03 = **432.2 lb**. Consumption per metre = 0.4196 lb/m (0.4322 with 3 % waste).

## Quality and maintenance

**LF-30 4-point score** [V] S6 = points × 3,600 ÷ (yards inspected × width in). 28 × 3,600 ÷ (120 × 63) = **13.33 per 100 sq yd**.
**LF-31 MTBF** [V] S19 = operating time ÷ failures. 1,000 ÷ 3 = 333.3 h.
**LF-32 MTTR** [V] S19 = repair downtime ÷ failures. 10 ÷ 5 = 2 h.
**LF-33 Inherent availability** [S20] = MTBF ÷ (MTBF + MTTR) = 99.4 %.

## Money

**LF-34 Wage per metre** [P] = metres × rate. 1,000 × 6 = Rs 6,000.
**LF-35 Wage per pick** [P] convention: length × PPI × rate (1,000 × 68 × 0.08 = Rs 5,440); counter: picks ÷ 1,000 × rate (2,677,165 × 2/1,000 = Rs 5,354.33). Mistake: rate quoted per yard applied to metres.
**LF-36 Conversion charge** [P] = metres × rate/m, or metres × PPI × rate per pick (1,000 × 68 × 0.15 = Rs 10,200).
**LF-37 Cost per metre** [R], IAS 2 principles [V] S21 = (yarn + sizing + wages + absorbed overhead − by-product credit) ÷ good metres. Example: 163,180 ÷ 1,000 = **Rs 163.18/m**. Mistakes: dividing by metres including rejects without NRV write-down; absorbing overhead on actual (low) output.
**LF-38 Cost per than** = cost/m × than metres. 163.18 × 100 = Rs 16,318.
**LF-39 Inventory valuation** [V] S21: weighted average rate = Σ(q × r) ÷ Σq (500 @ 300 + 1,000 @ 310 → 306.67); FIFO issue of 700 lb = 212,000. Lower of cost and NRV.
**LF-40 Gross profit** = revenue − COGS. 182,750 − 163,180 = Rs 19,570 (if all 1,000 m sold).

---

## Known disagreements and pitfalls

| Topic | Disagreement | Assumption behind each | Guidance |
| --- | --- | --- | --- |
| Crimp vs take-up | ASTM D3883 defines both; many factory sheets call either "crimp" | Base = fabric length vs yarn length | Ask; convert with C = T/(1 − T) |
| Weft length | S1 uses reed width; GSM formula uses cloth width × (1 + weft crimp) | Equivalent when reed width = width × (1 + c₂) | Use real reed width plus fringe allowance for shuttleless looms |
| Efficiency | S2 defines it by running time; S17 by output; monitoring by picks | Time vs output basis | Name the basis in every report |
| Speed data | S10 says air-jet "up to ~600 ppm"; S3's 1992 examples show 896–1,342 rpm | Generic text vs specific machines and years | Never use catalogue speed; record set rpm |
| Size pick-up | Lab add-on on dry weights (S14); factory on as-is weights | Moisture basis | Call factory figure "apparent pick-up" |
| Per-pick wages/charges | Convention (length × PPI × rate) vs counted picks | Metre vs yard; implied vs counted picks | Store basis and unit with the rate |
| S2 example | Textilelearner warp example states ends 60 × 56 = 3,360 but computes with 3,600 | Typo in source | Recompute examples; do not copy blindly |
| Rounded constants | 1.0936, 39.37, 453.6 vs exact | Display vs storage | Store exact; round for display only |

When a project PRD (e.g. a StockFlow-style spec) uses these formulas, check: (1) its crimp is ASTM crimp, (2) weft uses reed width, (3) per-shift weft waste warnings are not over-sensitive, (4) the per-pick wage/charge unit is stated, (5) "pick-up" is labelled apparent.
