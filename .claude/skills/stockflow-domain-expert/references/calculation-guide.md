# Calculation Guide: where each input comes from

Source: PRD field tables. Use this when wiring a formula into a screen, service or test.

| Calculated field | Formula | Inputs and their sources |
| --- | --- | --- |
| Bora Total lbs | F-11 | Bags (input), lbs per Bag (Settings default 100, editable per line); Total lbs itself is editable if the scale differs |
| Bora Amount | F-12 | Total lbs, Rate per 10 lbs (input; 0 only for job work) |
| Due Date | F-23 | Entry Date, party Credit Days (Masters 7.1) |
| Sizing Total Weight | Bags Sent × lot lbs per Bag | editable for part bags |
| Total Ends | F-01 | Quality EPI × Width; editable on Sizing Input |
| Yarn Needed | F-07 × Beams | Ends, Beam Length (input), Count (linked from lot) |
| Expected Cloth per Beam | F-10 | Beam Length, Quality Tana Crimp |
| Expected Sizing Bill | Rate × Beams or Rate × Weight | Sizing Rate (party default), Rate Basis (OQ-01) |
| Yarn in Beam | F-07 | Beam Ends (default from SI), Beam Length (input per beam), lot Count |
| Size pick-up | F-09 | Beam Weight (input, net of empty beam), Yarn in Beam |
| Sizing Wastage | F-08 | Yarn Sent (SI), Σ Yarn in Beams, Returned (input) |
| Beam Cost | Yarn in Beam × lot rate/lb + beam's share of sizing bill | share rule per beam is "bill ÷ beams" in the example; per-lb basis open (OQ-01) |
| Expected Finish Date | Date + Expected Cloth ÷ loom Expected Meters per Day | Loom master |
| Meters (from counter) | F-13 | Pick Counter (input), Quality PPI |
| Max Meters (shift) | F-14 × Shift Hours | Loom RPM, Quality PPI, Shift Hours (Settings) |
| Efficiency % | F-15 | Meters, Max Meters |
| Running Efficiency % | F-16 | Meters, RPM, Shift minutes, Stop Minutes (input), PPI |
| Bana Expected | Meters × F-04 | Quality bana lbs/m |
| Tana Used (m) | Meters × (1 + Tana Crimp) | Quality Tana Crimp |
| Beam meters left | F-17 | Beam Length, Σ Meters on this beam |
| Picks for Pay | F-19 | Meters, PPI, pick unit (Settings, OQ-02) |
| Measured GSM | Weight g ÷ (Meters × Width m) | Than Weight (optional input), Quality Width × 0.0254 |
| Than Cost | Meters × cost per meter of the quality | latest Cost Sheet; locked value after Lock Month |
| Invoice Total | F-22 | Σ than meters, Rate (Quality Standard Sale Rate default), Discount, Freight |
| Conversion Amount | F-21 | Σ meters, Quality PPI, order Conversion Rate |
| Weaver Gross | F-20 / per meter / daily | Production rows in period, Employee Wage Basis and Rate |
| Earned Salary | F-30 | Employee Monthly Salary, Days Present (input), Working Days (Settings 30) |
| Overtime | OT Hours × (Salary ÷ Working Days ÷ 8) × OT factor | OT factor source not defined (PD-20) |
| Cost per Meter | F-32 | Cost Sheet lines, own Meters Produced |

## Edge cases to handle explicitly

- Meters = 0 (loom stopped whole shift): efficiency 0; no division by zero in F-18 when Issued = 0 (wastage % undefined → show blank, not 0).
- Stop Minutes = Shift minutes: running efficiency undefined → show blank.
- Meters Produced = 0 in a month: cost per meter undefined → show "no production", never divide.
- Credit Limit = 0: no-credit rule (FIN-35), not "unlimited".
- Partial bag: Total lbs edited by user; F-11 is only the default.
- Count differs between tana and bana: F-03 uses tana count; F-04 uses bana count.
- Per-yard pick unit: picks = meters × 1.0936 × PPI.
