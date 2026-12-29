# Production, wastage and processing reports

New words: a **than** is one piece of cloth cut from the loom; **doffing** is cutting it; **tana** is the warp yarn and
**bana** the weft yarn.

## Production reports

| Report | One row is | Calculation | Comes from |
|---|---|---|---|
| Daily Production | One production entry | Efficiency = meters ÷ maximum meters of the shift | Daily Production |
| Loom Efficiency | One loom, then one loom type | Σ meters ÷ Σ maximum meters, against the target | Daily Production, loom master, settings |
| Weaver Performance | One weaver | Meters and efficiency from production; doffed meters and B grade % from the weaver's share of thans; earnings from the worker ledger | Daily Production, Doffing, worker ledger |
| Stop Analysis | One loom and reason | Σ stop minutes | Loom Status **and** Daily Production, on separate rows |
| Beam Report | One beam made in the period | Expected cloth = length ÷ (1 + crimp); tana used and expected; beam-end yarn | Sizing Output, Direct Beam Receipt, Beam Loading, Doffing, Beam Finished |

Notes:

- *Daily Production* and *Loom Efficiency* need the Daily Production feature.
- Weaver earnings need *See Salaries*.
- In *Stop Analysis* the column **Recorded in** tells where the minutes were typed. If the same stop was typed in both
  places, the total counts it twice.
- Production meters and doffed meters are different figures. Cloth that is woven but still on the loom is in the first
  and not in the second.

Example (DEMO DATA): 500 m in a shift where the loom can make 537.883 m gives 500 ÷ 537.883 = **92.96%**. Over three
entries, 1,400 m ÷ 1,613.650 m = **86.76%**. Do not average the three percentages; the report divides the totals.

## Wastage reports

| Report | One row is | Calculation | Dated by |
|---|---|---|---|
| Sizing Wastage | One closed Sizing Input | Sent − in beams − returned; % of sent | The closing receipt |
| Bana Wastage per Beam | One finished beam | Issued − doffed meters × bana Pounds per meter; % of issued | Beam Finished |
| Beam-end Yarn | One finished beam with yarn left | Meters left × yarn in beam ÷ beam length | Beam Finished |
| Waste Disposal by Action | One disposal | Pounds by action | The disposal |
| Job Work Reconciliation | One Job Work Order | Received − in cloth − returned − held | Now. Needs the Job Work feature |

Example (DEMO DATA): 500 sent, 448.81344 in beams, 38 returned gives 13.18656 Pounds, **2.64%**. For bana, 205 issued
and 195.20958 expected gives 9.79042 Pounds, **4.78%**.

!!! note "Amount in Waste Disposal by Action"
    For the action **Sell** the amount is shown as 0. The money is on the Other Sale that the disposal makes. Look there
    or in the party ledger. This was checked by running the report.

A Sizing Input that is still open is not in *Sizing Wastage*, because its wastage is known only at closing. A beam that
is still on the loom is not in *Bana Wastage per Beam*.

## Processing reports

All need the Processing feature.

| Report | One row is | Calculation |
|---|---|---|
| Cloth at Processors (aged) | One issue with cloth still out | Days out, and an alert after the days in Settings |
| Issue vs Receipt | One issue **sent** in the period | Sent = good + rejected + returned + fents + loss + still out |
| Loss % by Processor and Design | One processor and design | Loss ÷ meters **received** |
| Processor Statement | One open issue of a processor | As *Issue vs Receipt*, now |
| Processing Cost per Meter | One receipt | Charge ÷ good meters |

!!! warning "Two loss percentages"
    The receipt screen and the allowed loss use loss ÷ meters **sent**. The report *Loss % by Processor and Design* uses
    loss ÷ meters **received**. For 500 m sent, 480 m received and 20 m lost, the first is 4.00% and the second is 4.17%.
    Both were checked by running them.

A receipt with a rate of 30 per meter can show a higher charge per meter. In the demo, 180 m were charged 5,400, but only
174 m were good: 5,400 ÷ 174 = 31.03.

## Source and verification

- `services/reports/production.py`, `wastage.py`, `processing.py`; `services/ops/processor_stock.py`: `rows`;
  `services/ops/queries.py`: `stop_minutes`, `job_reconciliation`.
- **Verified:** all these reports were run on a demo database and the examples are their output. *Job Work
  Reconciliation* and *Beam-end Yarn* ran but had no demo rows; their rules were read in the source.
