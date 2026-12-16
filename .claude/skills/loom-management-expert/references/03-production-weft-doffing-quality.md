# 03. Weaving production, weft (bana), doffing and thans, fabric quality

Tags: [V] verified (Sx in `10-sources.md`), [P] factory policy, [S] software-specific, [R] recommended ERP design. Formulas LF-xx in `06-formula-reference.md`.

## F. Weaving production management

### F.1 What a production entry records [R]

Date, shift, loom, weaver(s), beam ID, quality, PPI set, rpm (from loom master or monitor), **picks counter start/end** (best) or **metres measured**, running minutes, stop minutes by reason, weft lot issued/used, remarks. One row per loom per shift is the normal grain.

Data source options: manual pick counter readings, cloth-mark measurement, or a loom monitoring system that collects meters, efficiency and picks automatically per shift and stop codes entered by operators [V] S39.

### F.2 Theoretical vs actual production

- **Theoretical (maximum) metres per hour** at 100 % efficiency: rpm × 60 ÷ (PPI × 39.37) (LF-19) [V] S2, S3.
  Q-REF: 140 × 60 ÷ (68 × 39.37) = **3.14 m/h**; 12 h → 37.65 m.
- **Expected production** = theoretical × target efficiency (LF-20): at 80 % → **30.1 m per 12 h shift**.
- **Actual production**: from picks counter: metres = picks ÷ (PPI × 39.37) (LF-21). 80,315 picks ÷ 2,677.2 = 30.0 m.
- **Efficiency** (LF-22) = actual ÷ theoretical over the same time. 30.0 ÷ 37.65 = **79.7 %**.

Why actual < theoretical [V] S17: frequency-dependent stops (warp breaks, weft breaks, beam gaiting) and random stops (broken healds, doffing, repairs, weave-away); attention-type stops need the weaver, non-attention stops (repairs, cleaning, oiling, gaiting) need others. Also power failures, no weft, no weaver, quality holds [R]. On a picks-counter basis, actual PPI can also drift from the set PPI, so metres by picks and metres by measuring tape differ slightly.

### F.3 Efficiency definitions (state which one!) [R]

| Name | Denominator | Use |
| --- | --- | --- |
| Shift (overall) efficiency | Whole shift time | Management, costing, wages |
| Running efficiency | Shift time minus long stops (repairs, no beam, power) | Weaver and loom tuning |
| Pick efficiency | Actual picks ÷ (rpm × minutes) | Monitoring systems |
| OEE | Availability × Performance × Quality [V] S18 | Cross-machine comparison |

Example with the same shift (720 min, 108 min of long stops): shift efficiency 79.7 %; running efficiency = 30.0 ÷ (140 × 612 ÷ 2,677.2) = 93.7 %. Both are "correct"; only one may carry the label "efficiency" in a given report.

### F.4 Weft insertion rate and loom comparison

WIR (m/min) = rpm × working width (m) (× efficiency for effective WIR) [V] S3. Use WIR or m²/h, not rpm, to compare looms of different widths. Area production m²/h = m/h × width (m) [V] S3.

### F.5 Targets, losses and reconciliation [R]

- Target per loom per shift = theoretical × target efficiency for that quality and loom type [P].
- Production loss (m) = target − actual; split by stop reason using minutes × theoretical m/min.
- **Production reconciliation**: Σ shift production of a beam ≈ cloth doffed from that beam ≈ beam warp consumed ÷ (1 + crimp). Differences above tolerance → investigate (wrong PPI, unrecorded production, wrong beam on entry).

## G. Weft (bana) management

### G.1 Flow [R]

Purchase (lot, count, use = bana) → bana store → **issue to loom/weaver** (cones or pirns, by weight) → consumption on loom → return of unused packages → weft waste (cut fringe/selvedge cuttings, faulty cones, loom setting) [V] S16 for waste types.

### G.2 Consumption

- Theoretical weft per metre (LF-10): PPI × 39.37 × reed width (in) ÷ 36 ÷ (840 × Ne) lb/m. Q-REF: **0.1952 lb/m**.
- Per pick: weft weight per pick = reed width (yd) ÷ (840 × Ne) lb = 66.15/36 ÷ 25,200 = 0.0000729 lb.
- Shuttleless looms cut a fringe at one or both selvedges and may use waste/catch-cord selvedges, so weft length per pick is reed width **plus** a fringe allowance [V] S16 (cut fringe is significant weft waste). Add the allowance as a loom-type parameter [R].

### G.3 Theoretical vs actual and waste

For a beam that wove 1,000 m: theoretical = 195.21 lb; issued 205 lb, nothing returned → weft waste 9.79 lb = **4.78 %** of weft used (LF-28). The JTATM study reported weft waste of 2.43–3.51 % in two air-jet mills [V] S16; shuttle-loom figures differ; set limits per loom type [P].

Per-shift figures are noisy (weft on pirns/cones on the loom is not counted), e.g. 6.2 lb issued for 30 m gives 5.54 %. Reconcile weft per beam or per period, not per shift [R].

### G.4 Bana stock reconciliation [R]

`Opening store + receipts − issues to looms + returns from looms = closing store` and
`Issues − returns = theoretical consumption + weft waste (measured) + unexplained loss`.
Unexplained loss beyond tolerance → audit (theft, wrong PPI, wrong count used, unrecorded production).

## H. Doffing and than management

### H.1 Doffing [R]

When the cloth roller is full or a than length is reached, the cloth is cut and doffed. The doffing entry creates thans: than no., loom, beam, quality, doff date/shift, metres (measured), weight, owner, status = Uninspected.

### H.2 Than numbering and attributes [R]

- Unique, never reused, readable on the than (tag/stamp/barcode). Barcoded takas are common in Indian weaving software [S] S26.
- Attributes: quality, metres, weight, GSM check (weight ÷ (m × width)), grade, points, loom, beam, weaver/shift, doff date, location, owner, status (Uninspected → Graded → Reserved → Dispatched / Returned / Rejected), order/client link.
- Roll length and weight: length policy (e.g. fixed than length or "as doffed") [P]; weight lets you check GSM and detect wrong weft count or PPI.

### H.3 Inspection, rejection, downgrading

Inspection assigns points and grade (section I). Rejected or downgraded thans keep their history; only the grade/status changes, by a dated inspection document [R].

### H.4 Split, merge, transfer [R]

- **Split**: one than → two or more child thans; sum of child metres = parent metres (minus cut loss recorded as fent/waste); children keep the parent's loom/beam references.
- **Merge**: rarely physical (joining pieces); if allowed, the new than references all parents; grade = worst parent or re-inspected.
- **Transfer**: location or ownership change by document; ownership change between own and client stock is a sale/purchase or conversion delivery, never a silent edit.

### H.5 Reconciling production with doffing [R]

Per loom and per beam: Σ production metres (picks-based) vs Σ doffed than metres. Tolerance [P]. Causes of difference: cloth still on the roller (count it as WIP), PPI drift, measuring error, fents cut at doffing. The beam's final reconciliation happens at beam completion.

## I. Fabric quality management

### I.1 Parameters and how they are measured

| Parameter | Measure | Note |
| --- | --- | --- |
| EPI, PPI | Pick glass / counter on fabric | Grey EPI/PPI differ from reed settings due to crimp |
| Width | Tape, grey width | Compare to quality spec ± tolerance [P] |
| Yarn count | Lab test of yarn | Wrong lot/count is a common cause of GSM error |
| Crimp / take-up | ASTM D3883 method [V] S5 | Use to update quality master crimp values |
| GSM / weight | Cut swatch: GSM = g ÷ (m × m) (LF-12c); or than weight ÷ (m × width) | Compare to theoretical GSM |
| Shrinkage | Wash/relaxation test, % | Buyer requirement [P] |
| Defects | Visual inspection, 4-point or 10-point [V] S6 | Warp-way defects (ends out, reed marks) and weft-way (broken picks, thick/thin places, starting marks) |
| Grade | From points per 100 sq yd | Limits by agreement [V] S6 |

### I.2 4-point system [V] S6, S8

| Defect length | Points |
| --- | --- |
| up to 3 in | 1 |
| over 3 up to 6 in | 2 |
| over 6 up to 9 in | 3 |
| over 9 in | 4 |

Holes: under 1 in = 2 points, over 1 in = 4 [V] S8. Max 4 points per linear yard; running defects 4 points per yard [V] S6.
Points per 100 sq yd = total points × 3,600 ÷ (yards inspected × cuttable width in inches) (LF-30) [V] S6.
Example: 28 points in 120 yd of 63-in cloth → 28 × 3,600 ÷ (120 × 63) = **13.3**.
Acceptance: commonly 40 points per 100 (sq) yd, but the actual limit is agreed between buyer and seller [V] S6, S7.

10-point system summary [V] S6: warp defects 1/2/5/10 points by length up to 36 in; filling defects 1/3/5/10 points up to full width.

### I.3 Storing specifications in an ERP [R]

Quality master (versioned): warp count/blend, weft count/blend, EPI, PPI, grey width, reed count and denting, reed width, weave, selvedge ends, warp crimp %, weft crimp %, expected GSM (computed and stored), warp lb/m and weft lb/m (computed), wastage allowances, standard efficiency by loom type, rates. A quality change (e.g. new crimp value) creates a new version from a date; old production keeps the old version.

Inspection record: than, inspector, date, metres checked, defects (type, position, length, points), total points, points/100 sq yd, grade, decision. Quality-wise production = metres by quality × grade per period.
