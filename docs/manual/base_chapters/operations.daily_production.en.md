#### 1. Business purpose
Records, per loom and shift, meters woven, weft yarn used and stoppages.

#### 2. Screen [U]
Two tabs. **Shift grid**: Date, Shift, one row per loaded beam not yet entered, **Save shift**. **Entries**: list and
single-entry form. An empty grid means no beam is loaded or all are entered for that date and shift. Users without add
permission see only Entries.

![Shift grid](screenshots/daily_production_data.png)
![Entries tab](screenshots/daily_production_entries.png)

#### 3. Fields [S]
| Field | Entered | Rules |
|---|---|---|
| Date | Default working date | Not before the beam was loaded |
| Shift | List | One entry per loom, date and shift (per beam on double-beam) |
| Loom, Beam | Automatic in grid; chosen on the form | Loom must have a beam |
| Weaver | Filled from the load | Editable |
| Pick Counter | Optional, form only | Converts to meters when switch `pick_counter` is on |
| Meters | Manual | Not above loom capacity for the shift |
| Bana Lot | Dropdown | Bana lot with the beam's count and owner |
| Bana Issued (Pounds) / Bana Pounds | Manual | Not above lot balance |
| Stop Minutes / Stop Min | Manual | Not above shift length |
| Stop Reason | List | Needed when stop minutes are entered |
| Max Meters, Efficiency %, Running Efficiency %, Bana Expected (Pounds), Picks, Tana Used (m) | Calculated | |

#### 4. Workflow
Open Daily Production, set Date and Shift, type meters (and bana, stops) in each row, press Save shift. Rows without
meters are skipped. Each row is saved as its own entry; failed rows stay with their reason.

#### 5. Add line
The grid has no Add line: rows come from loaded looms. [S]

#### 6. Business logic [S]
- Max meters from RPM, PPI and shift hours. Efficiency % on the whole shift; running efficiency excludes stop time.
- Tana used = meters × (1 + crimp), taken from On loom. Bana moves from Bana store to On loom bana.
- Contract earnings are settled when contract pay is on.
- Warnings: more meters than the beam has left; (`weaving_checks`) stopped whole shift with meters, loom in Repair,
  weft yarn type differs, pick counter differs.

Runtime [R]: 30 m, 6 Pounds bana, 60 stop min → max 37.65 m, efficiency 79.68%, running 86.92%, tana used 32.4 m.

#### 7. Technical mapping
`ui/pages/production.py` (`ProductionPage`, `save_all`), `SPECS["production"]`; `services/ops/weaving.py`
(`Production`); server `private.doc_production`; view `production_row`. Permission `operations.daily_production`;
switch `daily_production`.

#### 8. Dependencies
Gets load (Beam Loading), Quality, Loom, bana lots, weavers. Gives meters to Doffing checks, stock, payroll, reports.

#### 9. Errors and edge cases [R]
| Case | Result |
|---|---|
| Same loom, date, shift | `L-07 already has an entry for this date and shift` |
| Above capacity | `the loom cannot make more than 37.65 meters in this shift` |
| Bana above lot | `bana_lbs: more than the lot balance (444.00 lbs)` |

#### 10. Change impact
Changing tana or bana calculation affects On loom stock, Beam Finished waste, Doffing and cost figures.

#### 11. Test cases
Save two looms in one go; enter same shift twice (refused); above capacity (refused); edit meters and check stock.

#### 12. Needs Verification [NV]
Grid Save shift with rows at runtime (only the single-entry service was run); contract earnings values; server upload.
