# 05. Maintenance, weavers and wages, finance and costing, reports and KPIs

Tags: [V] verified (Sx in `10-sources.md`), [P] factory policy, [S] software-specific, [R] recommended ERP design.

## M. Maintenance management

### M.1 Types

| Type | Trigger | Example in a loom shed |
| --- | --- | --- |
| Preventive (PM) | Calendar or running hours / picks | Weekly cleaning and oiling, monthly check of picking/rapier parts, heald and reed inspection [P] intervals |
| Breakdown | Machine stops due to failure | Broken crank arm, motor burnt, shuttle smash |
| Corrective | Fault found (in PM or quality check) and fixed before failure | Worn picking stick replaced, temple adjusted |
| Predictive (optional) | Condition measurement (vibration, temperature, breakage trend) | Rising warp break rate on one loom |

### M.2 Records [R]

Maintenance schedule (loom, task, interval, last done, next due); repair request (loom, reported by, symptom, time); work order (technician, start/end, cause, action); spare parts issued (part, qty, cost, from store); downtime link (loom status = Repair/PM for the duration); service history per loom. Odoo's OEE documentation treats a work centre blocked by a maintenance request as "Equipment failure" loss [S] S32. ERPNext records machine downtime with Downtime Entry and reports Downtime Analysis [S] S31.

### M.3 KPIs

- **MTBF** = operating time ÷ number of failures (LF-31) [V] S19. Example: 1,000 h, 3 failures → 333.3 h.
- **MTTR** = total repair downtime ÷ number of failures (LF-32) [V] S19. Example: 10 h over 5 failures → 2 h.
- **Inherent availability** = MTBF ÷ (MTBF + MTTR) (LF-33) [S20]. Example: 333.3 ÷ 335.3 = 99.4 %.
- **Machine availability (operational)** = (planned time − downtime) ÷ planned time, i.e. the Availability factor of OEE [V] S18.
- Maintenance cost per loom per month and per metre; PM compliance % = PM tasks done on time ÷ due [R]; repeat breakdowns within N days [R].

## N. Weaver and employee management

### N.1 Records [R]

Employee master (ID, name, CNIC/ID, role: weaver, jobber/fitter, helper, sizer, store, guard; wage type; rate; bank/cash), shift attendance (in/out), loom assignment per shift, advances and loans, deductions, incentives.

### N.2 Wage methods (all are factory policy [P])

Pakistani power-loom workers are commonly paid piece-rate rather than a fixed wage, and statutory minimum wages still apply (Punjab raised the unskilled minimum to Rs 40,000/month from 1 July 2025, per press report) [V] S42, S43. Rates below are illustrative only.

| Method | Formula | Example |
| --- | --- | --- |
| Per metre | metres woven × rate/m (LF-34) | 1,000 m × Rs 6 = Rs 6,000 |
| Per pick (cloth-length convention) | metres (or yards) × PPI × rate per pick (LF-35) | 1,000 m × 68 × Rs 0.08 = Rs 5,440 |
| Per 1,000 actual picks (counter) | counter picks ÷ 1,000 × rate (LF-35b) | 2,677,165 picks × Rs 2/1,000 = Rs 5,354 |
| Fixed salary | monthly salary × days present ÷ working days [P] | |
| Incentive | e.g. bonus if efficiency ≥ target or A-grade % ≥ target [P] | |
| Deductions | advances recovered, fines for defects (where lawful), absent days [P] | |

The per-pick convention pays for picks implied by the cloth (PPI × length), not picks counted on the loom; the two differ by the metre-to-inch factor (39.37) and by PPI drift. Store the convention, the length unit and the rate together [R].

**Wage sheet** = Σ (production × rate) + fixed + incentives − deductions − advance recovery; top up to statutory minimum if required [P]. Production must be attributed to the weaver who minded the loom in that shift; where two weavers share a loom shift, split by agreed rule [P].

**Weaver-wise performance**: metres, efficiency, weft waste %, A-grade %, defects attributed (by inspection link to loom/shift) [R].

## O. Finance and cost accounting

### O.1 Ledgers and books [R]

Party ledger (one account per supplier/buyer/client/sizer, all transactions), supplier payables (bills − payments − debit notes), buyer receivables (invoices − receipts − credit notes), cash book, bank book (per bank account), cheque register (issued/received: date, no., bank, status: pending/cleared/bounced; money moves at clearing), daily expenses by expense head, salaries and wages payable, sizing payable, partial payment allocation.

### O.2 The cost of one metre (Q-REF, one beam = 1,000 m)

| Cost element | Basis | Amount (Rs) |
| --- | --- | --- |
| Warp yarn | 224.41 lb in beam × Rs 300 | 67,322.83 |
| Sizing | Charge for this beam (illustrative) | 20,000.00 |
| Weft yarn | 205 lb issued × Rs 280 | 57,400.00 |
| Weaving wages | Per-pick convention (above) | 5,440.00 |
| Overheads absorbed | Power, salaries, repairs, rent, depreciation at Rs 14/m (from monthly totals ÷ normal metres) | 14,000.00 |
| Less waste credit | (half of 13.18 lb sizing waste + 9.79 lb weft waste) × Rs 60/lb | (982.83) |
| **Total** | | **163,180.00** |
| **Cost per metre** | ÷ 1,000 m | **163.18** |
| Cost per 100 m than | 163.18 × 100 | 16,318.00 |

Assumptions: rates and overhead rate illustrative; warp at unsized yarn equivalent (size material is inside the sizing charge); waste credited at sale value (IAS 2 by-product treatment) [V] S21; overhead absorbed on **normal capacity**, so idle looms do not inflate cost per metre (IAS 2 ¶13) [V] S21.

### O.3 Quality-wise and grade-wise costing

- Quality-wise cost per metre comes from the quality's own yarn per metre (LF-09, LF-10), its own efficiency (drives wages and overhead per metre) and its own waste.
- Grades: all grades share the same production cost; B-grade and rejects are written down to NRV if lower (IAS 2 ¶9, ¶28–33) [V] S21; alternatively joint-cost allocation by relative sales value (IAS 2 ¶14) [V] S21. Choose one method and keep it [R].

### O.4 Six terms that must not be confused

| Term | Meaning | Example (1,000 m above) |
| --- | --- | --- |
| Production cost | Cost to make the goods in a period | 163,180 for 1,000 m |
| Inventory valuation | Cost (or lower NRV) of goods still in stock at period end | If 400 m unsold: 400 × 163.18 = 65,272 (A grade) |
| Cost of goods sold (COGS) | Cost of the goods actually sold | 600 m sold: 97,908 |
| Revenue | Sales value invoiced (net of discounts and returns, excluding sales tax) | 600 m × Rs 185 = 111,000 |
| Gross profit | Revenue − COGS | 13,092 |
| Net profit | Gross profit − selling, admin, finance costs (and abnormal waste) + other income | depends on period expenses |

If all 1,000 m were sold (950 m A at Rs 185 and 50 m B at Rs 140 → revenue 182,750) gross profit = 19,570 (before NRV adjustments).

### O.5 Inventory valuation methods (IAS 2) [V] S21

FIFO or weighted average (same method for similar items); specific identification for items not ordinarily interchangeable. Example: 500 lb at Rs 300 + 1,000 lb at Rs 310 → weighted average Rs 306.67/lb; issuing 700 lb under FIFO costs 500 × 300 + 200 × 310 = Rs 212,000 (vs 214,667 at average). Normal waste stays in cost; abnormal waste is expensed (¶16).

### O.6 Other income and costs [R]

Job-work income (conversion invoices) is revenue with no yarn cost; its cost is wages, power, overhead, sizing (if factory pays) and waste beyond allowance. Waste-sales income: by-product credit to production cost or other income [P], but be consistent. Loom-wise profitability = loom's output value (sales value or conversion income) − its direct costs (yarn, wages, power share, repairs) − allocated overhead.

## P. Reports and KPIs

| Report | Purpose | Required data | Calculation | Decisions supported |
| --- | --- | --- | --- | --- |
| Daily production | What was woven yesterday | Production entries | Σ m by loom/quality; efficiency | Who/what to fix today |
| Monthly production | Trend and capacity | Daily totals | Σ m, avg efficiency, m/loom/day | Capacity, orders, targets |
| Loom-wise production and efficiency | Weak looms | Loom, m, minutes, rpm, PPI | LF-22 | Repair, re-tune, replace |
| Weaver-wise production | Pay and performance | Assignment, m, waste, defects | Σ m, efficiency, A-grade % | Wages, training, incentives |
| Shift-wise production | Shift comparison | Shift, m | Σ m per shift | Supervision, staffing |
| Loom downtime | Loss causes | Stop events, reasons | minutes by reason, LF-24 | Maintenance, weft supply, staffing |
| Yarn consumption | Standard vs actual | Production, beams, bana issues | Theoretical (LF-09/10) vs actual | Theft/waste control, quality master accuracy |
| Beam consumption | Beam status and yield | Beam events, production | Metres woven, metres left, yield vs expected | Sizing orders, beam planning |
| Sizing wastage | Sizer performance | Sizing sets | LF-17 | Claims, choice of sizer |
| Bana wastage | Weft control | Bana issues, returns, metres | LF-28 | Weaver discipline, loom setting |
| Than stock | What we can sell | Thans by status | Count, metres, kg by quality/grade/age | Sales, aging clearance |
| Quality-wise stock | Saleable mix | Thans × grade | Σ m by quality × grade | Pricing, orders |
| Sales report | Revenue | Invoices, returns | Σ net by buyer/quality/month | Pricing, buyers |
| Purchase report | Yarn spend | Receipts, bills | Σ lb and Rs by count/supplier | Supplier choice |
| Job-work report | Client status | Client yarn, deliveries, invoices | Yarn balance, metres, billing | Reconcile, chase |
| Supplier outstanding | Payables | Bills, payments | Aging buckets | Payment planning |
| Buyer outstanding | Receivables | Invoices, receipts | Aging, over-limit | Credit control, block |
| Cost per metre | Margin basis | Cost sheet | O.2 | Pricing, quote acceptance |
| Quality-wise profitability | Which qualities pay | Sales, cost by quality | (Price − cost/m) × m | Product mix |
| Loom-wise profitability | Which looms pay | Loom output value, loom costs | O.6 | Replace/scrap/reassign looms |
