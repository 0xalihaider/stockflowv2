# Calculation Guide: where each input comes from

Source: PRD v3 field tables (`docs/prd/StockFlow-PRD-v3.md`). Use this when wiring a formula into a screen, service or test.

| Calculated field | Formula | Inputs and their sources |
| --- | --- | --- |
| Bora Bill lbs | F-11 | Bags (input), lbs per Bag (Settings default 100, editable per line) |
| Weighed lbs | input | Default = Bill lbs; **stock is added at Weighed lbs** (Part 6 §2.1) |
| Short / Excess lbs | F-36 | Weighed − Bill; warn above the Settings tolerance (1%); optional debit note = short lbs × rate (CC-01) |
| Bora Amount | F-12 | **Bill lbs**, Rate per 10 lbs (input; 0 only for job work; block Own with Rate 0) |
| Lot cost per lb | bill ÷ weighed | Bill amount ÷ Weighed lbs when they differ, else Rate ÷ 10 (Part 6 §2.1 After Submit 1) |
| Purchase Return Amount | F-37 | lbs returned × lot rate per lb (Part 6 §2.2; blocked for client yarn) |
| Due Date | F-23 | Entry Date, party Credit Days (Masters 7.1) |
| Sizing Total Weight | Bags Sent × lot lbs per Bag | editable for part bags |
| Total Ends | F-01 | Quality EPI × Width + Selvedge Ends (Quality Master, 0 if blank); editable on Sizing Input |
| Yarn Needed | F-07 × Beams | Ends, Beam Length (input), Count (linked from lot) |
| Expected Cloth per Beam | F-10 | Beam Length, Quality Tana Crimp |
| Expected Sizing Bill | Rate × Beams or Rate × Weight | Sizing Rate (party default), Rate Basis (OQ-01) |
| Yarn in Beam | F-07 | Beam Ends (default from SI), Beam Length (input per beam), lot Count |
| Size pick-up | F-09 | Beam Weight (input, net of empty beam), Yarn in Beam |
| Sizing Wastage | F-08 | Yarn Sent (SI, may be several lots, CC-04), Σ Yarn in Beams, Σ Returned; only when **Close Sizing Input?** is ticked (CC-05) |
| Beam Cost | Yarn in Beam × lot rate/lb + beam's share of sizing bill | share rule per beam is "bill ÷ beams" in the example; per-lb basis open (OQ-01) |
| Expected Finish Date | Date + Expected Cloth ÷ loom Expected Meters per Day | Loom master |
| Meters (from counter) | F-13 | Pick Counter (input), Quality PPI |
| Max Meters (shift) | F-14 × Shift Hours | Loom RPM, Quality PPI, Shift Hours (Settings) |
| Efficiency % | F-15 | Meters, Max Meters |
| Running Efficiency % | F-16 | Meters, RPM, Shift minutes, Stop Minutes (input), PPI |
| Bana Expected (Daily Production) | Meters × F-04 | Quality bana lbs/m; information only, the judged figure is F-18 at Beam Finished (D-18) |
| Bana Wastage (beam) | F-18 | Σ bana issued on the beam − Σ **doffed** meters × F-04; at Beam Finished; alert 5% (Settings) |
| Beam-end yarn | F-50 | Meters left (F-17) × Yarn in Beam ÷ Beam Length; to Waste or a reusable BE-yarn lot (CC-10) |
| Tana Used (m) | Meters × (1 + Tana Crimp) | Quality Tana Crimp |
| Beam meters left | F-17 | Beam Length, Σ Meters on this beam |
| Picks | F-19 | Meters, PPI, pick unit (Settings, OQ-02); conversion bills only |
| Measured GSM | Weight g ÷ (Meters × Width m) | Than Weight (optional input), Quality Width × 0.0254 |
| Than Cost | Meters × grey cost per meter of the quality | **provisional** from the latest Cost Sheet, final at month lock (PD-04) |
| Contract earning share | F-39 | Worker's Daily Production meters on the loom since last doff ÷ all; or Equal / Manual % (Settings) |
| Contract earning | F-38 / F-40 | Than meters × share × rate (rate card valid on the doffing date); pieces / beams / days × rate |
| Sale line Amount | F-22 | Quantity (meters for Grey / Printed / Fent, pieces for Packed) × Rate (standard rate of the quality or design for that Sale Type) |
| Invoice Total | F-22 | Σ Amount − Discount + Freight + Other Charges |
| Cost of Goods (invoice) | Σ item cost | Than cost or processed lot cost (F-46) of each item; hidden without view_costs_profit |
| Awaiting dispatch | F-49 | Σ invoiced items − Σ dispatched items |
| Conversion Amount | F-21 | Σ meters, Quality PPI, order Conversion Rate |
| Worker Balance | F-41 | Worker ledger lines: Earned + Adjustments − Advances − Paid − Deductions |
| Net payable now | F-42 | max(0, Worker Balance) |
| Advance outstanding | F-43 | Advance − Σ recovered, oldest first |
| Process loss / % | F-44, F-45 | Sent − good − rejected − returned − fents (meters) at close; ÷ Sent × 100 vs Process Type allowance |
| Processed lot cost | F-46 | Cloth cost consumed + processing charge + freight − claim, ÷ good + rejected units (fents in meters) |
| Still at processor | F-48 | Sent − Σ receipt buckets − Loss |
| Earned Salary | F-30 | Employee Monthly Salary, Days Present (input), Working Days (Settings 30) |
| Overtime | OT Hours × (Salary ÷ Working Days ÷ 8) × OT factor | OT factor per employee, default from Settings 1.0 (PRD Part 11 §7.1, answers PD-20) |
| Grey Cost per Meter | F-32 | Cost Sheet lines (weaving labour = contract earnings by doffing date), own **doffed** meters |
| Profit Estimate | F-33 | Sales − Σ item cost of dispatched sales + Other income (conversion, waste and other sales) |

## Edge cases to handle explicitly

- Meters = 0 (loom stopped whole shift): efficiency 0; no division by zero in F-18 when Issued = 0 (wastage % undefined → show blank, not 0).
- Stop Minutes = Shift minutes: running efficiency undefined → show blank.
- Meters Produced = 0 in a month: cost per meter undefined → show "no production", never divide.
- Credit Limit = 0: no-credit rule (FIN-35), not "unlimited".
- Partial bag or scale difference: type Weighed lbs; Bill lbs stays the supplier's figure (F-11).
- Count differs between tana and bana: F-03 uses tana count; F-04 uses bana count.
- Per-yard pick unit: picks = meters × 1.0936 × PPI.
- Shares on a than not totalling 100%: block (Part 6 §2.8). Contract worker with no rate on the doffing date: block (CC-55).
- Worker balance negative: net payable 0, never a negative payment (CC-52).
- Processor returns more than sent: up to the over-receipt % warn, above needs Owner approval (CC-25).
- Than crossing a beam change: link both beams, split tana used by meters (CC-14).
