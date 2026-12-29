# Cloth and production formulas

All examples use one cloth: **30×30 / 76×68 / 63"**. That is tana count 30, bana count 30, 76 ends per inch (EPI), 68 picks
per inch (PPI), width 63 inches. Tana crimp is 8%, bana crimp 5%, wastage 3%.

**Count** is the fineness of yarn: how many hanks of 840 yards weigh one Pound. **Crimp** is the extra yarn length used
because yarn bends in the cloth.

Fixed numbers: 840 yards in a hank, 1.0936 yards in a meter, 39.37 inches in a meter, 36 inches in a yard, 453.59 grams in
a Pound, 0.0254 meters in an inch.

## The cloth recipe

Made by [Quality Master](../../masters/10-2-quality-master.md) and shown there as calculated fields.

| No | Figure | Formula | Example |
|---|---|---|---|
| F-01 | Total ends | EPI × width + selvedge ends | 76 × 63 + 0 = **4,788** |
| F-02 | Reed width | width × (1 + bana crimp) | 63 × 1.05 = **66.15"** |
| F-03 | Tana Pounds per meter | ends × 1.0936 × (1 + tana crimp) ÷ (840 × count) | **0.224407** |
| F-04 | Bana Pounds per meter | PPI × 39.37 × reed width ÷ 36 ÷ (840 × count) | **0.195210** |
| F-05 | Yarn for an order | (tana + bana) × meters × (1 + wastage) | 1,000 m: **432.20** Pounds |
| F-06 | GSM, grams per square meter | (tana + bana) × 453.59 ÷ (width × 0.0254) | **118.94** |

Step by step for F-03:

1. Yards of one end in a meter of cloth: 1.0936 × 1.08 = 1.181088.
2. All ends: 4,788 × 1.181088 = 5,655.05 yards.
3. Yards in one Pound: 840 × 30 = 25,200.
4. 5,655.05 ÷ 25,200 = **0.224407** Pounds.

## Bora and sizing

| No | Figure | Formula | Example |
|---|---|---|---|
| F-11 | Billed Pounds | bags × Pounds per bag | 5 × 100 = **500** |
| F-12 | Bora amount | billed Pounds ÷ 10 × rate for 10 Pounds | 500 ÷ 10 × 3,000 = **150,000** |
| F-07 | Yarn in a beam | ends × length × 1.0936 ÷ (840 × count) | 1,080 m: **224.40672** |
| F-08 | Sizing wastage | sent − in beams − returned | 500 − 448.81344 − 38 = **13.18656**, or **2.64%** of sent |
| F-09 | Size pick-up | (beam weight − yarn) ÷ yarn | (248 − 224.40672) ÷ 224.40672 = **10.51%** |
| F-10 | Cloth from a beam | length ÷ (1 + tana crimp) | 1,080 ÷ 1.08 = **1,000 m** |
| | Expected sizing bill | rate × beams, or rate × Pounds | 20,000 × 2 = **40,000** |

The Pounds in a beam are calculated, not weighed. The weighed beam includes the size (starch), so it is heavier.

## Production

| No | Figure | Formula | Example |
|---|---|---|---|
| F-14 | Maximum meters in an hour | RPM × 60 ÷ (PPI × 39.37) | 140 RPM: **3.1377**; in 12 hours **37.65** |
| F-15 | Efficiency | meters ÷ maximum meters of the shift | 30 ÷ 37.65 = **79.68%** |
| F-16 | Running efficiency | meters ÷ maximum meters without the stop minutes | 60 minutes stopped: **86.92%** |
| F-17 | Tana left on a beam | length − meters × (1 + tana crimp) | 1,080 − 30 × 1.08 = **1,047.60 m** |
| F-50 | Beam-end yarn | meters left × yarn in beam ÷ length | 10 m: **2.07784** Pounds |
| F-18 | Bana wastage of a beam | issued − doffed meters × bana per meter | 205 − 195.20958 = **9.79042**, or **4.78%** of issued |

Meters **left on the beam** are tana meters. They are longer than the cloth they will make, by the crimp.

## Processing

| No | Figure | Formula | Example |
|---|---|---|---|
| F-44 | Processing loss | sent − good − rejected − returned − fents | 500 − 474 − 6 = **20 m** |
| F-45 | Loss % | loss ÷ sent | 20 ÷ 500 = **4.00%** |
| F-48 | Still at the processor | sent − all received − loss | 500 − 300 = **200 m** |
| F-49 | Awaiting dispatch | invoiced − dispatched | 900 − 600 = **300 m** |

A **fent** is a short or damaged piece sold apart.

## Formulas that are written but not called

`domain/formulas.py` holds all formulas of the product document. Some are used only by the tests, for example F-20 (a
weaver's wage per pick) and F-13 (meters from a pick counter). The app has its own code for part of the others, such as
the share of a weaver. **There is no pick counter entry in the program.**

## How to check

1. Open the quality and compare its calculated fields with the table.
2. For a wastage, take the Pounds from the entry and use the formula.
3. For efficiency, look at the RPM of the loom and the PPI of the quality. A wrong RPM is the most common reason for an
   efficiency above 100% or far too low.

## Source and verification

- `domain/formulas.py`; `services/masters.py`: `quality_values`; `services/ops/sizing.py`, `weaving.py`, `receipt.py`.
- **Verified:** every example was run through the real functions. The sizing and bana wastage also came out of saved demo
  entries.
