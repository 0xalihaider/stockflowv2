# UI field inventory, 2026-12-29

Generated from the code (documents: `ui/pages/document_layout.py` and the page specs; masters: `services/masters.py`
and `ui/pages/master_layout.py`) and compared with the copy of the tree taken before this UI pass.
Fields removed: none. Fields added: none.

Classes: **Required** is marked `*`. **Auto** is filled in by the program when left blank. **Conditional** is needed
only in the case shown. **Advanced** sits in a closed group. "Role" shows the built-in default rules; the Owner can
change them in Field Visibility. Every document also has **Reason for change**: shown only when editing, required.
All documents use `document` (+ the books and outbox rows posted by `services/ops`); line values are inside
`document.data`.

Totals: Advanced 63, Auto 81, Conditional 33, Optional 176, Required 151 (a conditional or auto field in a closed group also counts as Advanced).

## Documents

### Bora Entry (`bora_entry`, menu `operations.bora_entry`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 13 | Purchase | Auto | date | `document.data.date` | Yes | - |
| Supplier (`party_id`) | row 2 of 13 | Purchase | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Owner (`owner`) | row 3 of 13 | Purchase | Optional | fixed choice | `document.data.owner` | Yes | - |
| Job Work Order (`order_id`) | row 4 of 13 | Purchase | Optional | pick from list | `document.data.order_id` | Yes | - |
| Invoice No (`invoice_no`) | row 5 of 13 | Purchase | Optional | text | `document.data.invoice_no` | Yes | - |
| Vehicle No (`vehicle_no`) | row 6 of 13 | Payment and transport | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver Name (`driver_name`) | row 7 of 13 | Payment and transport | Optional | text | `document.data.driver_name` | Yes | - |
| Driver Phone (`driver_phone`) | row 8 of 13 | Driver phone and credit days (closed) | Advanced | text | `document.data.driver_phone` | No (one click) | - |
| Credit Days (`credit_days`) | row 9 of 13 | Driver phone and credit days (closed) | Advanced | number | `document.data.credit_days` | No (one click) | - |
| Paid Now (`paid_now`) | row 10 of 13 | Payment and transport | Optional | number | `document.data.paid_now` | Yes | hidden by default for Manager, Viewer |
| Paid From (`paid_from`) | row 11 of 13 | Payment and transport | Conditional | pick from list, if paid now | `document.data.paid_from` | Yes | - |
| Claim from supplier (`claim_supplier`) | row 12 of 13 | Payment and transport | Optional | yes/no | `document.data.claim_supplier` | Yes | - |
| Notes (`notes`) | row 13 of 13 | Payment and transport | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Yarn Type (`yarn_type`, dropdown); Count (`count`, number); Use (`use`, dropdown); Lot No (`lot_no`, text); Bags (`bags`, number); Pounds/Bag (`lbs_per_bag`, number); Total Pounds (`bill_lbs`, calculated); Weighed Pounds (`weighed_lbs`, number); Short / Excess (`short_excess_lbs`, calculated); Rate per 10 Pounds (`rate_per_10`, number, hidden by default for Manager, Viewer); Rate per Bag (`rate_per_bag`, number, hidden by default for Manager, Viewer); Amount (`amount`, number, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Yarn Purchase Return (`yarn_return`, menu `operations.purchase_return`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 9 | Return | Auto | date | `document.data.date` | Yes | - |
| Supplier (`party_id`) | row 2 of 9 | Return | Optional | pick from list | `document.data.party_id` | Yes | - |
| Against Bora Entry (`entry_id`) | row 3 of 9 | Return | Required | pick from list, required | `document.data.entry_id` | Yes | - |
| Lot (`lot_id`) | row 4 of 9 | Return | Required | pick from list, required | `document.data.lot_id` | Yes | - |
| Bags Returned (`bags`) | row 5 of 9 | Return | Optional | number | `document.data.bags` | Yes | - |
| Pounds Returned (`lbs`) | row 6 of 9 | Return | Auto | number | `document.data.lbs` | Yes | - |
| Reason (`return_reason`) | row 7 of 9 | Return | Required | text, required | `document.data.return_reason` | Yes | - |
| Vehicle No (`vehicle_no`) | row 8 of 9 | Transport | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 9 of 9 | Transport | Optional | text | `document.data.driver_name` | Yes | - |

### Sizing Input (`sizing_input`, menu `operations.sizing_input`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 11 | Order | Auto | date | `document.data.date` | Yes | - |
| Sizing Party (`party_id`) | row 2 of 11 | Order | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 3 of 11 | Order | Required | pick from list, required | `document.data.quality_id` | Yes | - |
| Total Ends (`ends`) | row 4 of 11 | Beams and rate | Auto | number | `document.data.ends` | Yes | - |
| Beam Length (m) (`beam_length`) | row 5 of 11 | Beams and rate | Required | number, required | `document.data.beam_length` | Yes | - |
| No. of Beams (`beams`) | row 6 of 11 | Beams and rate | Required | number, required | `document.data.beams` | Yes | - |
| Sizing Rate (`rate`) | row 7 of 11 | Beams and rate | Auto | number | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Rate Basis (`rate_basis`) | row 8 of 11 | Beams and rate | Auto | fixed choice | `document.data.rate_basis` | Yes | - |
| Job Work Order (`order_id`) | row 9 of 11 | Order | Optional | pick from list | `document.data.order_id` | Yes | - |
| Vehicle No (`vehicle_no`) | row 10 of 11 | Transport | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 11 of 11 | Transport | Optional | text | `document.data.driver_name` | Yes | - |

Line columns (grid, position unchanged): Yarn Lot (`lot_id`, dropdown); Bags Sent (`bags`, number); Weight (Pounds, part bags) (`weight`, number). Stored in `document.data` lines.

### Sizing Output (`sizing_output`, menu `operations.sizing_output`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 9 | Receipt | Auto | date | `document.data.date` | Yes | - |
| Sizing Input (`input_id`) | row 2 of 9 | Receipt | Required | pick from list, required | `document.data.input_id` | Yes | - |
| Returned Yarn (Pounds) (`returned`) | row 3 of 9 | Receipt | Optional | number | `document.data.returned` | Yes | - |
| Close Sizing Input? (`close`) | row 4 of 9 | Receipt | Auto | yes/no | `document.data.close` | Yes | - |
| Claim unreturned yarn (`claim_unreturned`) | row 5 of 9 | Shortage and transport | Optional | yes/no | `document.data.claim_unreturned` | Yes | - |
| Claim Amount (`claim_amount`) | row 6 of 9 | Shortage and transport | Auto | number | `document.data.claim_amount` | Yes | hidden by default for Manager, Viewer |
| Sizing Bill (`bill`) | row 7 of 9 | Bill | Auto | number | `document.data.bill` | Yes | hidden by default for Manager, Viewer |
| Due Date (`due_date`) | row 8 of 9 | Bill | Auto | date | `document.data.due_date` | Yes | - |
| Vehicle No (`vehicle_no`) | row 9 of 9 | Shortage and transport | Optional | text | `document.data.vehicle_no` | Yes | - |

Line columns (grid, position unchanged): Beam No (`beam_no`, text); Ends (`ends`, number); Length (m) (`length`, number); Weight (Pounds) (`weight`, number); Yarn in Beam (`yarn_lbs`, calculated); Pick-up % (`pickup_pct`, calculated). Stored in `document.data` lines.

### Direct Beam Receipt (`direct_beam`, menu `operations.direct_beam_receipt`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 9 | Receipt | Auto | date | `document.data.date` | Yes | - |
| From Party (`party_id`) | row 2 of 9 | Receipt | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Owner (`owner`) | row 3 of 9 | Receipt | Auto | fixed choice | `document.data.owner` | Yes | - |
| Job Work Order (`order_id`) | row 4 of 9 | Receipt | Optional | pick from list | `document.data.order_id` | Yes | - |
| Quality (`quality_id`) | row 5 of 9 | Receipt | Required | pick from list, required | `document.data.quality_id` | Yes | - |
| Rate per beam (`rate`) | row 6 of 9 | Price and transport | Optional | number | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Amount (`amount`) | row 7 of 9 | Price and transport | Auto | number | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Vehicle No (`vehicle_no`) | row 8 of 9 | Price and transport | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 9 of 9 | Price and transport | Optional | text | `document.data.driver_name` | Yes | - |

Line columns (grid, position unchanged): Beam No (`beam_no`, text); Ends (`ends`, number); Length (m) (`length`, number); Count (`count`, number); Weight (Pounds) (`weight`, number); Yarn in Beam (`yarn_lbs`, calculated); Pick-up % (`pickup_pct`, calculated). Stored in `document.data` lines.

### Client Beams (`client_beams`, menu `operations.sizing_output`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Receipt | Auto | date | `document.data.date` | Yes | - |
| Job Work Client (`party_id`) | row 2 of 5 | Receipt | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 3 of 5 | Receipt | Required | pick from list, required | `document.data.quality_id` | Yes | - |
| Job Work Order (`order_id`) | row 4 of 5 | Receipt | Optional | pick from list | `document.data.order_id` | Yes | - |
| Vehicle No (`vehicle_no`) | row 5 of 5 | Receipt | Optional | text | `document.data.vehicle_no` | Yes | - |

Line columns (grid, position unchanged): Beam No (`beam_no`, text); Ends (`ends`, number); Length (m) (`length`, number); Weight (Pounds) (`weight`, number); Yarn in Beam (`yarn_lbs`, calculated); Pick-up % (`pickup_pct`, calculated). Stored in `document.data` lines.

### Beam Loading (`beam_loading`, menu `operations.beam_loading`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Loading | Auto | date | `document.data.date` | Yes | - |
| Loom (`loom_id`) | row 2 of 5 | Loading | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Beam (`beam_id`) | row 3 of 5 | Loading | Required | pick from list, required | `document.data.beam_id` | Yes | - |
| Fitter (Knotter) (`fitter_id`) | row 4 of 5 | Loading | Optional | pick from list | `document.data.fitter_id` | Yes | - |
| Weavers by shift (`weavers`) | row 5 of 5 | Weavers | Auto | weaver per shift | `document.data.weavers` | Yes | - |

### Beam Transfer (`beam_transfer`, menu `operations.beam_loading`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Move | Auto | date | `document.data.date` | Yes | - |
| From Loom (`loom_id`) | row 2 of 5 | Move | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Beam (two-beam loom) (`beam_id`) | row 3 of 5 | Move | Optional | pick from list | `document.data.beam_id` | Yes | - |
| To Loom (`to_loom_id`) | row 4 of 5 | Move | Required | pick from list, required | `document.data.to_loom_id` | Yes | - |
| Reason for moving (`move_reason`) | row 5 of 5 | Move | Required | text, required | `document.data.move_reason` | Yes | - |

### Bana Issue to Loom (`bana_issue`, menu `operations.beam_loading`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Bana issue | Auto | date | `document.data.date` | Yes | - |
| Loom (`loom_id`) | row 2 of 5 | Bana issue | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Beam (two-beam loom) (`beam_id`) | row 3 of 5 | Bana issue | Optional | pick from list | `document.data.beam_id` | Yes | - |
| Bana Lot (`bana_lot_id`) | row 4 of 5 | Bana issue | Required | pick from list, required | `document.data.bana_lot_id` | Yes | - |
| Bana Issued (Pounds) (`bana_lbs`) | row 5 of 5 | Bana issue | Required | number, required | `document.data.bana_lbs` | Yes | - |

### Daily Production (`production`, menu `operations.daily_production`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 11 | Loom and shift | Auto | date | `document.data.date` | Yes | - |
| Shift (`shift`) | row 2 of 11 | Loom and shift | Required | fixed choice, required | `document.data.shift` | Yes | - |
| Loom (`loom_id`) | row 3 of 11 | Loom and shift | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Beam (two-beam loom) (`beam_id`) | row 4 of 11 | Loom and shift | Optional | pick from list | `document.data.beam_id` | Yes | - |
| Weaver (`weaver_id`) | row 5 of 11 | Loom and shift | Auto | pick from list | `document.data.weaver_id` | Yes | - |
| Pick Counter (`pick_counter`) | row 6 of 11 | Output | Conditional | number, needed or Meters | `document.data.pick_counter` | Yes | - |
| Meters (`meters`) | row 7 of 11 | Output | Auto | number | `document.data.meters` | Yes | - |
| Bana Lot (`bana_lot_id`) | row 8 of 11 | Bana and stoppage | Conditional | pick from list, needed with Bana | `document.data.bana_lot_id` | Yes | - |
| Bana Issued (Pounds) (`bana_lbs`) | row 9 of 11 | Bana and stoppage | Optional | number | `document.data.bana_lbs` | Yes | - |
| Stop Minutes (`stop_min`) | row 10 of 11 | Bana and stoppage | Optional | number | `document.data.stop_min` | Yes | - |
| Stop Reason (`stop_reason`) | row 11 of 11 | Bana and stoppage | Optional | pick from list | `document.data.stop_reason` | Yes | - |

### Doffing (`doffing`, menu `operations.doffing`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 11 | Than | Auto | date | `document.data.date` | Yes | - |
| Loom (`loom_id`) | row 2 of 11 | Than | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Beam (two-beam loom) (`beam_id`) | row 3 of 11 | Than | Optional | pick from list | `document.data.beam_id` | Yes | - |
| Previous beam (than crosses a beam change) (`prev_beam_id`) | row 4 of 11 | Than that crosses a beam change (closed) | Advanced | pick from list | `document.data.prev_beam_id` | No (one click) | - |
| Meters from previous beam (`prev_meters`) | row 5 of 11 | Than that crosses a beam change (closed) | Advanced | number | `document.data.prev_meters` | No (one click) | - |
| Meters (`meters`) | row 6 of 11 | Than | Required | number, required | `document.data.meters` | Yes | - |
| Grade (`grade`) | row 7 of 11 | Than | Auto | pick from list | `document.data.grade` | Yes | - |
| Fault Notes (`fault_notes`) | row 8 of 11 | Than | Optional | text | `document.data.fault_notes` | Yes | - |
| Weight (kg) (`weight_kg`) | row 9 of 11 | Than | Optional | number | `document.data.weight_kg` | Yes | - |
| Split Method (`split_method`) | row 10 of 11 | Weaver shares | Auto | fixed choice | `document.data.split_method` | Yes | - |
| Reason for a 0 share (`split_reason`) | row 11 of 11 | Weaver shares | Conditional | text, for a 0 share | `document.data.split_reason` | Yes | - |

Line columns (grid, position unchanged): Worker (`employee_id`, dropdown); Share % (`pct`, number). Stored in `document.data` lines.

### Earning Adjustment (`earning_adjustment`, menu `payroll.earnings`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Adjustment | Auto | date | `document.data.date` | Yes | - |
| Worker (`employee_id`) | row 2 of 6 | Adjustment | Required | pick from list, required | `document.data.employee_id` | Yes | - |
| Amount (+ / −) (`amount`) | row 3 of 6 | Adjustment | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Reason (`adjust_reason`) | row 4 of 6 | Adjustment | Required | text, required | `document.data.adjust_reason` | Yes | - |
| Linked entry (`linked_id`) | row 5 of 6 | Adjustment | Optional | pick from list | `document.data.linked_id` | Yes | - |
| Notes (`notes`) | row 6 of 6 | Adjustment | Optional | text | `document.data.notes` | Yes | - |

### Attendance (`attendance`, menu `payroll.attendance`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 1 | Day | Auto | date | `document.data.date` | Yes | - |

Line columns (grid, position unchanged): Worker (`employee_id`, dropdown); Status (`attendance_status`, dropdown); In (HH:MM) (`in_time`, text); Out (HH:MM) (`out_time`, text); Overtime Hours (`ot_hours`, number). Stored in `document.data` lines.

### Salary Sheet (`salary_sheet`, menu `payroll.salary_sheet`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Month (`month`) | row 1 of 1 | Sheet | Required | fixed choice, required | `document.data.month` | Yes | - |

Line columns (grid, position unchanged): Worker (`employee_id`, dropdown); Monthly Salary (`monthly_salary`, calculated, hidden by default for Manager, Viewer); Working Days (`working_days`, calculated); Days Present (`days_present`, number); Earned (`earned_salary`, calculated, hidden by default for Manager, Viewer); Overtime Hours (`ot_hours`, number); Overtime Amount (`ot_amount`, calculated, hidden by default for Manager, Viewer); Bonus (`bonus`, number, hidden by default for Manager, Viewer); Gross (`gross`, calculated, hidden by default for Manager, Viewer); Advances Outstanding (`advance_outstanding`, calculated, hidden by default for Manager, Viewer); Advance Deduction (`advance_deduction`, number, hidden by default for Manager, Viewer); Other Deduction (`other_deduction`, number, hidden by default for Manager, Viewer); Deduction Reason (`deduction_reason`, text); Net Salary (`net`, calculated, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Contract Pay Sheet (`contract_sheet`, menu `payroll.contract_sheet`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 3 | Sheet | Auto | date | `document.data.date` | Yes | - |
| From (`period_from`) | row 2 of 3 | Sheet | Required | date, required | `document.data.period_from` | Yes | - |
| To (`period_to`) | row 3 of 3 | Sheet | Required | date, required | `document.data.period_to` | Yes | - |

Line columns (grid, position unchanged): Worker (`employee_id`, dropdown); Meters / Pieces (`detail`, calculated); Earnings (`earnings`, calculated, hidden by default for Manager, Viewer); Adjustments (`adjustments`, calculated, hidden by default for Manager, Viewer); Earlier Balance (`earlier`, calculated, hidden by default for Manager, Viewer); Advances Outstanding (`advance_outstanding`, calculated, hidden by default for Manager, Viewer); Suggested Deduction (`advance_deduction`, number, hidden by default for Manager, Viewer); Other Deduction (`other_deduction`, number, hidden by default for Manager, Viewer); Deduction Reason (`deduction_reason`, text); Net Payable (`net`, calculated, hidden by default for Manager, Viewer); Pay Now (`pay_now`, number, hidden by default for Manager, Viewer); Carry Forward (`carry`, calculated, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Advance / Loan (`advance`, menu `payroll.advances`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 8 | Advance | Auto | date | `document.data.date` | Yes | - |
| Worker (`employee_id`) | row 2 of 8 | Advance | Required | pick from list, required | `document.data.employee_id` | Yes | - |
| Type (`advance_type`) | row 3 of 8 | Advance | Optional | fixed choice | `document.data.advance_type` | Yes | - |
| Amount (`amount`) | row 4 of 8 | Advance | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Paid From (`paid_from`) | row 5 of 8 | Advance | Required | pick from list, required | `document.data.paid_from` | Yes | - |
| Recovery Plan (blank = by type) (`recovery_plan`) | row 6 of 8 | Recovery | Auto | fixed choice | `document.data.recovery_plan` | Yes | - |
| Instalment (`instalment`) | row 7 of 8 | Recovery | Conditional | number, for instalments | `document.data.instalment` | Yes | - |
| Reason / Notes (`notes`) | row 8 of 8 | Recovery | Optional | text | `document.data.notes` | Yes | - |

### Advance Write-off (`advance_write_off`, menu `payroll.advances`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 3 | Write-off | Auto | date | `document.data.date` | Yes | - |
| Advance (`advance_id`) | row 2 of 3 | Write-off | Required | pick from list, required | `document.data.advance_id` | Yes | - |
| Reason (`write_off_reason`) | row 3 of 3 | Write-off | Required | text, required | `document.data.write_off_reason` | Yes | - |

### Final Settlement (`final_settlement`, menu `payroll.pay_worker`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Leaving Date (`date`) | row 1 of 12 | Leaving worker | Required | date, required | `document.data.date` | Yes | - |
| Worker (`employee_id`) | row 2 of 12 | Leaving worker | Required | pick from list, required | `document.data.employee_id` | Yes | - |
| Days Present (blank = by dates) (`days_present`) | row 3 of 12 | Leaving worker | Auto | number | `document.data.days_present` | Yes | - |
| Overtime Hours (`ot_hours`) | row 4 of 12 | Leaving worker | Optional | number | `document.data.ot_hours` | Yes | - |
| Bonus (`bonus`) | row 5 of 12 | Leaving worker | Optional | number | `document.data.bonus` | Yes | hidden by default for Manager, Viewer |
| Other Deduction (`other_deduction`) | row 6 of 12 | Deductions and payment | Optional | number | `document.data.other_deduction` | Yes | hidden by default for Manager, Viewer |
| Deduction Reason (`deduction_reason`) | row 7 of 12 | Deductions and payment | Conditional | text, if deducted | `document.data.deduction_reason` | Yes | - |
| Cash received from worker (`received`) | row 8 of 12 | Deductions and payment | Optional | number | `document.data.received` | Yes | hidden by default for Manager, Viewer |
| Write off what is still receivable (`write_off`) | row 9 of 12 | Write off a balance (closed) | Advanced | yes/no | `document.data.write_off` | No (one click) | - |
| Write-off Reason (`write_off_reason`) | row 10 of 12 | Write off a balance (closed) | Conditional, closed group | text, if written off | `document.data.write_off_reason` | No (one click) | - |
| Account (paid from / received into) (`paid_from`) | row 11 of 12 | Deductions and payment | Conditional | pick from list, if money moves | `document.data.paid_from` | Yes | - |
| Notes (`notes`) | row 12 of 12 | Deductions and payment | Optional | text | `document.data.notes` | Yes | - |

### Pay Worker (`pay_worker`, menu `payroll.pay_worker`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 7 | Payment | Auto | date | `document.data.date` | Yes | - |
| Worker (`employee_id`) | row 2 of 7 | Payment | Required | pick from list, required | `document.data.employee_id` | Yes | - |
| From Account (`paid_from`) | row 3 of 7 | Payment | Required | pick from list, required | `document.data.paid_from` | Yes | - |
| Pay Amount (blank = net payable) (`amount`) | row 4 of 7 | Payment | Auto | number | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Other Deduction (`other_deduction`) | row 5 of 7 | Deduction | Optional | number | `document.data.other_deduction` | Yes | hidden by default for Manager, Viewer |
| Deduction Reason (`deduction_reason`) | row 6 of 7 | Deduction | Conditional | text, if deducted | `document.data.deduction_reason` | Yes | - |
| Notes (`notes`) | row 7 of 7 | Deduction | Optional | text | `document.data.notes` | Yes | - |

### Loom Status (`loom_state`, menu `operations.loom_status`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Loom status | Auto | date | `document.data.date` | Yes | - |
| Time (`time`) | row 2 of 6 | Loom status | Required | HH:MM, required | `document.data.time` | Yes | - |
| Loom (`loom_id`) | row 3 of 6 | Loom status | Required | pick from list, required | `document.data.loom_id` | Yes | - |
| Status (`state`) | row 4 of 6 | Loom status | Required | fixed choice, required | `document.data.state` | Yes | - |
| Reason (not for Running) (`stop_reason`) | row 5 of 6 | Loom status | Conditional | pick from list, if not Running | `document.data.stop_reason` | Yes | - |
| Notes (`notes`) | row 6 of 6 | Loom status | Optional | text | `document.data.notes` | Yes | - |

### Job Work Order (`job_order`, menu `operations.job_work_orders`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Order | Auto | date | `document.data.date` | Yes | - |
| Client (`party_id`) | row 2 of 10 | Order | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 3 of 10 | Order | Required | pick from list, required | `document.data.quality_id` | Yes | - |
| Meters Ordered (`meters`) | row 4 of 10 | Order | Required | number, required | `document.data.meters` | Yes | - |
| Conversion Rate (`rate`) | row 5 of 10 | Terms | Required | number, required | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Basis (`rate_basis`) | row 6 of 10 | Terms | Auto | fixed choice | `document.data.rate_basis` | Yes | - |
| Allowed Wastage % (`wastage_pct`) | row 7 of 10 | Terms | Auto | number | `document.data.wastage_pct` | Yes | - |
| Processing by us allowed? (`processing_allowed`) | row 8 of 10 | Terms | Optional | yes/no | `document.data.processing_allowed` | Yes | - |
| Closed (`closed`) | row 9 of 10 | Terms | Optional | yes/no | `document.data.closed` | Yes | - |
| Notes (`notes`) | row 10 of 10 | Terms | Optional | text | `document.data.notes` | Yes | - |

### Send for Processing (`process_issue`, menu `processing.process_issue`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 12 | Issue | Auto | date | `document.data.date` | Yes | - |
| Process (`process_type_id`) | row 2 of 12 | Issue | Required | pick from list, required | `document.data.process_type_id` | Yes | - |
| Processor (`party_id`) | row 3 of 12 | Issue | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Design (`design_id`) | row 4 of 12 | What to make | Optional | pick from list | `document.data.design_id` | Yes | - |
| Colour Way (`colour_way`) | row 5 of 12 | What to make | Optional | text | `document.data.colour_way` | Yes | - |
| Output Spec (packing) (`packing_spec_id`) | row 6 of 12 | What to make | Optional | pick from list | `document.data.packing_spec_id` | Yes | - |
| Rate (`rate`) | row 7 of 12 | Charge and transport | Auto | number | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Charge Basis (`rate_basis`) | row 8 of 12 | Charge and transport | Auto | fixed choice | `document.data.rate_basis` | Yes | - |
| Expected Back (`expected_back`) | row 9 of 12 | Issue | Optional | date | `document.data.expected_back` | Yes | - |
| Vehicle No (`vehicle_no`) | row 10 of 12 | Charge and transport | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 11 of 12 | Charge and transport | Optional | text | `document.data.driver_name` | Yes | - |
| Notes (`notes`) | row 12 of 12 | Charge and transport | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Than / Lot (`item_id`, dropdown); Meters (blank = all) (`meters`, number); Stage (`stage`, calculated); Grade (`grade`, calculated). Stored in `document.data` lines.

### Receive from Processing (`process_receipt`, menu `processing.process_receipt`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 15 | Receipt | Auto | date | `document.data.date` | Yes | - |
| Against Issue (`issue_id`) | row 2 of 15 | Receipt | Required | pick from list, required | `document.data.issue_id` | Yes | - |
| Quality (`quality_id`) | row 3 of 15 | Receipt | Auto | pick from list | `document.data.quality_id` | Yes | - |
| Good Output (m or pieces) (`good`) | row 4 of 15 | Output | Optional | number | `document.data.good` | Yes | - |
| Rejected Output (m or pieces) (`rejected`) | row 5 of 15 | Output | Optional | number | `document.data.rejected` | Yes | - |
| Returned Unprocessed (m) (`returned`) | row 6 of 15 | Output | Optional | number | `document.data.returned` | Yes | - |
| Fents / Cut Pieces (m) (`fents`) | row 7 of 15 | Output | Optional | number | `document.data.fents` | Yes | - |
| Packing Spec (pieces) (`packing_spec_id`) | row 8 of 15 | Output | Optional | pick from list | `document.data.packing_spec_id` | Yes | - |
| Close this issue (`close`) | row 9 of 15 | Output | Optional | yes/no | `document.data.close` | Yes | - |
| Claim from processor (`claim_loss`) | row 10 of 15 | Claim and notes | Optional | yes/no | `document.data.claim_loss` | Yes | - |
| Claim Amount (`claim_amount`) | row 11 of 15 | Claim and notes | Auto | number | `document.data.claim_amount` | Yes | hidden by default for Manager, Viewer |
| Processor Bill (blank = from rate) (`bill`) | row 12 of 15 | Bill | Auto | number | `document.data.bill` | Yes | hidden by default for Manager, Viewer |
| Bill No (`bill_no`) | row 13 of 15 | Bill | Optional | text | `document.data.bill_no` | Yes | - |
| Due Date (`due_date`) | row 14 of 15 | Bill | Auto | date | `document.data.due_date` | Yes | - |
| Notes (`notes`) | row 15 of 15 | Claim and notes | Optional | text | `document.data.notes` | Yes | - |

### In-house Packing (`inhouse_packing`, menu `processing.inhouse_packing`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Packing | Auto | date | `document.data.date` | Yes | - |
| Packing Spec (`packing_spec_id`) | row 2 of 10 | Packing | Optional | pick from list | `document.data.packing_spec_id` | Yes | - |
| Piece Length (m) (`piece_length_m`) | row 3 of 10 | Packing | Required | number, required | `document.data.piece_length_m` | Yes | - |
| Pieces per Pack (`pieces_per_pack`) | row 4 of 10 | Packing | Auto | number | `document.data.pieces_per_pack` | Yes | - |
| Pieces Packed (`pieces`) | row 5 of 10 | Packing | Required | number, required | `document.data.pieces` | Yes | - |
| Count the Lot in (`output_unit`) | row 6 of 10 | Packing | Auto | fixed choice | `document.data.output_unit` | Yes | - |
| Fents (m) (`fents`) | row 7 of 10 | Offcuts, material and notes | Optional | number | `document.data.fents` | Yes | - |
| Packing Material Cost (`material_cost`) | row 8 of 10 | Offcuts, material and notes | Optional | number | `document.data.material_cost` | Yes | hidden by default for Manager, Viewer |
| Carton / Bale Nos (`carton_nos`) | row 9 of 10 | Offcuts, material and notes | Optional | text | `document.data.carton_nos` | Yes | - |
| Notes (`notes`) | row 10 of 10 | Offcuts, material and notes | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Than / Lot (`item_id`, dropdown); Meters (blank = all) (`meters`, number); Stage (`stage`, calculated); Grade (`grade`, calculated). Stored in `document.data` lines.

### Unpack / Re-process (`unpack`, menu `processing.unpack`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Unpack | Auto | date | `document.data.date` | Yes | - |
| Packed Lot (`lot_id`) | row 2 of 10 | Unpack | Required | pick from list, required | `document.data.lot_id` | Yes | - |
| Pieces / Packs to Open (`units`) | row 3 of 10 | Unpack | Required | number, required | `document.data.units` | Yes | - |
| Reason (`unpack_reason`) | row 4 of 10 | Unpack | Required | text, required | `document.data.unpack_reason` | Yes | - |
| Pack again now (`repack`) | row 5 of 10 | Unpack | Optional | yes/no | `document.data.repack` | Yes | - |
| New Piece Length (m) (`piece_length_m`) | row 6 of 10 | Repacking | Conditional | number, if repacking | `document.data.piece_length_m` | Yes | - |
| New Pieces Packed (`pieces`) | row 7 of 10 | Repacking | Conditional | number, if repacking | `document.data.pieces` | Yes | - |
| Fents (m) (`fents`) | row 8 of 10 | Repacking | Optional | number | `document.data.fents` | Yes | - |
| Packing Material Cost (`material_cost`) | row 9 of 10 | Repacking | Optional | number | `document.data.material_cost` | Yes | hidden by default for Manager, Viewer |
| Notes (`notes`) | row 10 of 10 | Repacking | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Packer (repack only) (`employee_id`, dropdown); Pieces (`pieces`, number). Stored in `document.data` lines.

### Waste Disposal (`waste_disposal`, menu `inventory.waste`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Waste | Auto | date | `document.data.date` | Yes | - |
| Waste Type (`waste_source`) | row 2 of 10 | Waste | Required | fixed choice, required | `document.data.waste_source` | Yes | - |
| Owner (`owner`) | row 3 of 10 | Waste | Optional | pick from list | `document.data.owner` | Yes | - |
| Quantity (Pounds) (`lbs`) | row 4 of 10 | Waste | Required | number, required | `document.data.lbs` | Yes | - |
| Action (`action`) | row 5 of 10 | Waste | Required | fixed choice, required | `document.data.action` | Yes | - |
| Receiver or Buyer (`party_id`) | row 6 of 10 | Details | Conditional | pick from list, needed sell, give or return | `document.data.party_id` | Yes | - |
| Rate per Pound (Sell) (`rate`) | row 7 of 10 | Details | Conditional | number, for Sell | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Reuse into Lot (`reuse_lot_id`) | row 8 of 10 | Details | Conditional | pick from list, for Reuse | `document.data.reuse_lot_id` | Yes | - |
| Reason (`disposal_reason`) | row 9 of 10 | Details | Conditional | text, needed give away, write off | `document.data.disposal_reason` | Yes | - |
| Notes (`notes`) | row 10 of 10 | Details | Optional | text | `document.data.notes` | Yes | - |

### Opening Yarn (`opening_yarn`, menu `inventory.opening_stock`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 3 | Opening yarn | Auto | date | `document.data.date` | Yes | - |
| Owner (`owner`) | row 2 of 3 | Opening yarn | Optional | fixed choice | `document.data.owner` | Yes | - |
| Client (`party_id`) | row 3 of 3 | Opening yarn | Conditional | pick from list, for client yarn | `document.data.party_id` | Yes | - |

Line columns (grid, position unchanged): Lot No (`lot_no`, text); Yarn Type (`yarn_type`, text); Count (`count`, number); Tana / Bana (`use`, text); Pounds (`total_lbs`, number); Cost / Pound (`cost_per_lb`, number, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Opening Beams (`opening_beams`, menu `inventory.opening_stock`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 4 | Opening beams | Auto | date | `document.data.date` | Yes | - |
| Owner (`owner`) | row 2 of 4 | Opening beams | Optional | fixed choice | `document.data.owner` | Yes | - |
| Client (`party_id`) | row 3 of 4 | Opening beams | Conditional | pick from list, for client beams | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 4 of 4 | Opening beams | Required | pick from list, required | `document.data.quality_id` | Yes | - |

Line columns (grid, position unchanged): Beam No (`beam_no`, text); Ends (`ends`, number); Meters Left (`length`, number); Weight (`weight`, number); Count (`count`, number). Stored in `document.data` lines.

### Opening Grey Cloth (`opening_than`, menu `inventory.opening_stock`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 4 | Opening grey cloth | Auto | date | `document.data.date` | Yes | - |
| Owner (`owner`) | row 2 of 4 | Opening grey cloth | Optional | fixed choice | `document.data.owner` | Yes | - |
| Client (`party_id`) | row 3 of 4 | Opening grey cloth | Conditional | pick from list, for client cloth | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 4 of 4 | Opening grey cloth | Required | pick from list, required | `document.data.quality_id` | Yes | - |

Line columns (grid, position unchanged): Than No (`than_no`, text); Meters (`meters`, number); Grade (`grade`, text); Cost / m (`cost_per_m`, number). Stored in `document.data` lines.

### Opening Printed, Packed and Fents (`opening_lot`, menu `inventory.opening_stock`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Opening processed goods | Auto | date | `document.data.date` | Yes | - |
| Owner (`owner`) | row 2 of 6 | Opening processed goods | Optional | fixed choice | `document.data.owner` | Yes | - |
| Client (`party_id`) | row 3 of 6 | Opening processed goods | Conditional | pick from list, for client goods | `document.data.party_id` | Yes | - |
| Quality (`quality_id`) | row 4 of 6 | Opening processed goods | Required | pick from list, required | `document.data.quality_id` | Yes | - |
| Kind (`kind`) | row 5 of 6 | Opening processed goods | Required | fixed choice, required | `document.data.kind` | Yes | - |
| Piece Length (m), packed (`piece_length_m`) | row 6 of 6 | Opening processed goods | Conditional | number, needed packed only | `document.data.piece_length_m` | Yes | - |

Line columns (grid, position unchanged): Lot No (`lot_no`, text); Quantity (`quantity`, number); Colour Way (`colour_way`, text); Grade (`grade`, text); Cost / Unit (`cost_per_unit`, number, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Opening Waste (`opening_waste`, menu `inventory.opening_stock`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Opening waste | Auto | date | `document.data.date` | Yes | - |
| Owner (`owner`) | row 2 of 5 | Opening waste | Optional | fixed choice | `document.data.owner` | Yes | - |
| Client (`party_id`) | row 3 of 5 | Opening waste | Conditional | pick from list, for client waste | `document.data.party_id` | Yes | - |
| Waste Source (`waste_source`) | row 4 of 5 | Opening waste | Required | fixed choice, required | `document.data.waste_source` | Yes | - |
| Quantity (Pounds) (`lbs`) | row 5 of 5 | Opening waste | Required | number, required | `document.data.lbs` | Yes | - |

### Sales Invoice (`sales_invoice`, menu `sales.invoice`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 12 | Sale | Auto | date | `document.data.date` | Yes | - |
| Party (`party_id`) | row 2 of 12 | Sale | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Delivery Address (`delivery_address`) | row 3 of 12 | Sale | Optional | text | `document.data.delivery_address` | Yes | - |
| Discount (`discount`) | row 4 of 12 | Money | Optional | number | `document.data.discount` | Yes | - |
| Freight (`freight`) | row 5 of 12 | Money | Optional | number | `document.data.freight` | Yes | - |
| Other Charges (`other_charges`) | row 6 of 12 | Money | Optional | number | `document.data.other_charges` | Yes | - |
| Received Now (`received_now`) | row 7 of 12 | Money | Optional | number | `document.data.received_now` | Yes | hidden by default for Manager, Viewer |
| Into Account (`received_into`) | row 8 of 12 | Money | Conditional | pick from list, if received | `document.data.received_into` | Yes | - |
| Credit Override Reason (`override_reason`) | row 9 of 12 | Credit limit override (closed) | Advanced | text | `document.data.override_reason` | No (one click) | - |
| Vehicle No (`vehicle_no`) | row 10 of 12 | Transport and notes | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 11 of 12 | Transport and notes | Optional | text | `document.data.driver_name` | Yes | - |
| Notes (`notes`) | row 12 of 12 | Transport and notes | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Item (`item`, dropdown); Quantity (empty = all) (`quantity`, number); Rate (`rate`, number, hidden by default for Manager, Viewer); Amount (`amount`, calculated, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Other Sales (`other_sale`, menu `sales.other_sales`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 12 | Sale | Auto | date | `document.data.date` | Yes | - |
| Party (`party_id`) | row 2 of 12 | Sale | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Delivery Address (`delivery_address`) | row 3 of 12 | Sale | Optional | text | `document.data.delivery_address` | Yes | - |
| Discount (`discount`) | row 4 of 12 | Money | Optional | number | `document.data.discount` | Yes | - |
| Freight (`freight`) | row 5 of 12 | Money | Optional | number | `document.data.freight` | Yes | - |
| Other Charges (`other_charges`) | row 6 of 12 | Money | Optional | number | `document.data.other_charges` | Yes | - |
| Received Now (`received_now`) | row 7 of 12 | Money | Optional | number | `document.data.received_now` | Yes | hidden by default for Manager, Viewer |
| Into Account (`received_into`) | row 8 of 12 | Money | Conditional | pick from list, if received | `document.data.received_into` | Yes | - |
| Credit Override Reason (`override_reason`) | row 9 of 12 | Credit limit override (closed) | Advanced | text | `document.data.override_reason` | No (one click) | - |
| Vehicle No (`vehicle_no`) | row 10 of 12 | Transport and notes | Optional | text | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 11 of 12 | Transport and notes | Optional | text | `document.data.driver_name` | Yes | - |
| Notes (`notes`) | row 12 of 12 | Transport and notes | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Item (`item`, dropdown); Quantity (empty = all) (`quantity`, number); Rate (`rate`, number, hidden by default for Manager, Viewer); Amount (`amount`, calculated, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Dispatch Gatepass (`dispatch_gatepass`, menu `sales.dispatch_gatepass`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 11 | Vehicle | Auto | date | `document.data.date` | Yes | - |
| Vehicle No (`vehicle_no`) | row 2 of 11 | Vehicle | Required | text, required | `document.data.vehicle_no` | Yes | - |
| Driver (`driver_name`) | row 3 of 11 | Vehicle | Optional | text | `document.data.driver_name` | Yes | - |
| Driver Phone (`driver_phone`) | row 4 of 11 | Vehicle | Optional | text | `document.data.driver_phone` | Yes | - |
| Driver CNIC (`driver_cnic`) | row 5 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.driver_cnic` | No (one click) | - |
| Transporter (`transporter`) | row 6 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.transporter` | No (one click) | - |
| Bilty / LR No (`bilty_no`) | row 7 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.bilty_no` | No (one click) | - |
| Packages (`packages`) | row 8 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.packages` | No (one click) | - |
| Loaded By (`loaded_by`) | row 9 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.loaded_by` | No (one click) | - |
| Checked By (`checked_by`) | row 10 of 11 | Transporter and loading details (closed) | Advanced | text | `document.data.checked_by` | No (one click) | - |
| Notes (`notes`) | row 11 of 11 | Vehicle | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Item Waiting (`item`, dropdown); Quantity (empty = all) (`quantity`, number). Stored in `document.data` lines.

### Left Gate (`gate_left`, menu `sales.dispatch_gatepass`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 3 | Gate | Auto | date | `document.data.date` | Yes | - |
| Gatepass (`gatepass_id`) | row 2 of 3 | Gate | Required | pick from list, required | `document.data.gatepass_id` | Yes | - |
| Left at (HH:MM) (`left_time`) | row 3 of 3 | Gate | Required | text, required | `document.data.left_time` | Yes | - |

### Sales Return (`sales_return`, menu `sales.return`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Return | Auto | date | `document.data.date` | Yes | - |
| Reason (`return_reason`) | row 2 of 5 | Return | Required | fixed choice, required | `document.data.return_reason` | Yes | - |
| If already paid (`settle`) | row 3 of 5 | Return | Optional | fixed choice | `document.data.settle` | Yes | - |
| Refund From (`account_id`) | row 4 of 5 | Return | Conditional | pick from list, for a refund | `document.data.account_id` | Yes | - |
| Notes (`notes`) | row 5 of 5 | Return | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Invoice Item (`item`, dropdown); Quantity (empty = all) (`quantity`, number); Return Grade (`return_grade`, text). Stored in `document.data` lines.

### Job Work Delivery (`job_work_delivery`, menu `sales.job_work_delivery`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Delivery | Auto | date | `document.data.date` | Yes | - |
| Job Work Order (`order_id`) | row 2 of 6 | Delivery | Required | pick from list, required | `document.data.order_id` | Yes | - |
| Processing Charges (`processing_charges`) | row 3 of 6 | Delivery | Auto | number | `document.data.processing_charges` | Yes | - |
| Credit Days (`credit_days`) | row 4 of 6 | Delivery | Auto | number | `document.data.credit_days` | Yes | - |
| Vehicle No (`vehicle_no`) | row 5 of 6 | Delivery | Optional | text | `document.data.vehicle_no` | Yes | - |
| Notes (`notes`) | row 6 of 6 | Delivery | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Than or Lot (`than_id`, dropdown); Meters (`meters`, calculated). Stored in `document.data` lines.

### Than Tools (`than_tool`, menu `inventory.than_tools`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Than | Auto | date | `document.data.date` | Yes | - |
| Tool (`tool`) | row 2 of 6 | Than | Required | fixed choice, required | `document.data.tool` | Yes | - |
| Than (`than_id`) | row 3 of 6 | Than | Required | pick from list, required | `document.data.than_id` | Yes | - |
| New Grade (regrade) (`new_grade`) | row 4 of 6 | Than | Optional | pick from list | `document.data.new_grade` | Yes | - |
| Cut Loss (split) (`cut_loss`) | row 5 of 6 | Than | Optional | number | `document.data.cut_loss` | Yes | - |
| Reason (`tool_reason`) | row 6 of 6 | Than | Required | text, required | `document.data.tool_reason` | Yes | - |

Line columns (grid, position unchanged): Piece Meters (split) (`meters`, number). Stored in `document.data` lines.

### Yarn Use Change (`use_change`, menu `inventory.yarn_use_change`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Change of use | Auto | date | `document.data.date` | Yes | - |
| Lot (`lot_id`) | row 2 of 5 | Change of use | Required | pick from list, required | `document.data.lot_id` | Yes | - |
| Move to (`to_use`) | row 3 of 5 | Change of use | Required | fixed choice, required | `document.data.to_use` | Yes | - |
| Quantity (Pounds) (`lbs`) | row 4 of 5 | Change of use | Required | number, required | `document.data.lbs` | Yes | - |
| Reason (`change_reason`) | row 5 of 5 | Change of use | Required | text, required | `document.data.change_reason` | Yes | - |

### Client Yarn Return (`client_yarn_return`, menu `operations.job_work_orders`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 6 | Return to client | Auto | date | `document.data.date` | Yes | - |
| Job Work Order (`order_id`) | row 2 of 6 | Return to client | Required | pick from list, required | `document.data.order_id` | Yes | - |
| Lot (`lot_id`) | row 3 of 6 | Return to client | Required | pick from list, required | `document.data.lot_id` | Yes | - |
| Pounds Returned (`lbs`) | row 4 of 6 | Return to client | Required | number, required | `document.data.lbs` | Yes | - |
| Reason (`return_reason`) | row 5 of 6 | Return to client | Optional | text | `document.data.return_reason` | Yes | - |
| Vehicle No (`vehicle_no`) | row 6 of 6 | Return to client | Optional | text | `document.data.vehicle_no` | Yes | - |

### Waste Sale (`waste_sale`, menu `inventory.waste`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 9 | Sale | Auto | date | `document.data.date` | Yes | - |
| Buyer (`party_id`) | row 2 of 9 | Sale | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Weight (Pounds) (`weight`) | row 3 of 9 | Sale | Required | number, required | `document.data.weight` | Yes | - |
| Rate per Pound (`rate`) | row 4 of 9 | Sale | Required | number, required | `document.data.rate` | Yes | hidden by default for Manager, Viewer |
| Credit Days (`credit_days`) | row 5 of 9 | Sale | Auto | number | `document.data.credit_days` | Yes | - |
| Received Now (`received_now`) | row 6 of 9 | Payment and notes | Optional | number | `document.data.received_now` | Yes | hidden by default for Manager, Viewer |
| Received Into (`received_into`) | row 7 of 9 | Payment and notes | Conditional | pick from list, if received | `document.data.received_into` | Yes | - |
| Vehicle No (`vehicle_no`) | row 8 of 9 | Payment and notes | Optional | text | `document.data.vehicle_no` | Yes | - |
| Notes (`notes`) | row 9 of 9 | Payment and notes | Optional | text | `document.data.notes` | Yes | - |

### Stock Adjustment (`stock_adjustment`, menu `inventory.stock_adjustment`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Count | Auto | date | `document.data.date` | Yes | - |
| Stock Place (`place`) | row 2 of 10 | Count | Required | fixed choice, required | `document.data.place` | Yes | - |
| Lot (`lot_id`) | row 3 of 10 | Count | Optional | pick from list | `document.data.lot_id` | Yes | - |
| Than (`than_id`) | row 4 of 10 | Count | Optional | pick from list | `document.data.than_id` | Yes | - |
| Waste Source (`waste_source`) | row 5 of 10 | Count | Optional | fixed choice | `document.data.waste_source` | Yes | - |
| Printed / Packed / Fent Lot (`processed_lot_id`) | row 6 of 10 | Count | Optional | pick from list | `document.data.processed_lot_id` | Yes | - |
| Processing Issue (`issue_id`) | row 7 of 10 | Count | Optional | pick from list | `document.data.issue_id` | Yes | - |
| Than / Lot Sent (`item_id`) | row 8 of 10 | Count | Optional | pick from list | `document.data.item_id` | Yes | - |
| Counted Quantity (`counted`) | row 9 of 10 | Count | Required | number, required | `document.data.counted` | Yes | - |
| Reason (`adjust_reason`) | row 10 of 10 | Count | Required | text, required | `document.data.adjust_reason` | Yes | - |

### Make Payment (`payment`, menu `finance.make_payment`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 9 | Payment | Auto | date | `document.data.date` | Yes | - |
| Party (`party_id`) | row 2 of 9 | Payment | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Amount Paying (`amount`) | row 3 of 9 | Payment | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| From Account (`account_id`) | row 4 of 9 | Payment | Required | pick from list, required | `document.data.account_id` | Yes | - |
| Mode (`mode`) | row 5 of 9 | How it was paid | Auto | fixed choice | `document.data.mode` | Yes | - |
| Cheque No (`cheque_no`) | row 6 of 9 | How it was paid | Conditional | text, for cheques | `document.data.cheque_no` | Yes | - |
| Cheque Date (`cheque_date`) | row 7 of 9 | How it was paid | Conditional | date, for cheques | `document.data.cheque_date` | Yes | - |
| Reference (`reference`) | row 8 of 9 | How it was paid | Optional | text | `document.data.reference` | Yes | - |
| Notes (`notes`) | row 9 of 9 | How it was paid | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Bill (`bill_no`, calculated); Date (`bill_date`, calculated); Balance (`balance`, calculated); Pay (`amount`, number, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Purchase Bill (`purchase_bill`, menu `finance.payables`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 8 | Bill | Auto | date | `document.data.date` | Yes | - |
| For Month (YYYY-MM) (`for_month`) | row 2 of 8 | Cost month and credit days (closed) | Advanced | text | `document.data.for_month` | No (one click) | - |
| Supplier (`party_id`) | row 3 of 8 | Bill | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Supplier Invoice No (`supplier_invoice_no`) | row 4 of 8 | Bill | Optional | text | `document.data.supplier_invoice_no` | Yes | - |
| Expense Head (`head_id`) | row 5 of 8 | Bill | Required | pick from list, required | `document.data.head_id` | Yes | - |
| Description (`description`) | row 6 of 8 | Bill | Optional | text | `document.data.description` | Yes | - |
| Amount (`amount`) | row 7 of 8 | Bill | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Credit Days (`credit_days`) | row 8 of 8 | Cost month and credit days (closed) | Advanced | number | `document.data.credit_days` | No (one click) | - |

### Receive Payment (`receipt`, menu `finance.receive_payment`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Receipt | Auto | date | `document.data.date` | Yes | - |
| Party (`party_id`) | row 2 of 10 | Receipt | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Amount Received (`amount`) | row 3 of 10 | Receipt | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Into Account (`account_id`) | row 4 of 10 | Receipt | Required | pick from list, required | `document.data.account_id` | Yes | - |
| Mode (`mode`) | row 5 of 10 | How it was received | Auto | fixed choice | `document.data.mode` | Yes | - |
| Cheque No (`cheque_no`) | row 6 of 10 | How it was received | Conditional | text, for cheques | `document.data.cheque_no` | Yes | - |
| Cheque Date (`cheque_date`) | row 7 of 10 | How it was received | Conditional | date, for cheques | `document.data.cheque_date` | Yes | - |
| Cheque Bank (`cheque_bank`) | row 8 of 10 | How it was received | Optional | text | `document.data.cheque_bank` | Yes | - |
| Reference (`reference`) | row 9 of 10 | How it was received | Optional | text | `document.data.reference` | Yes | - |
| Notes (`notes`) | row 10 of 10 | How it was received | Optional | text | `document.data.notes` | Yes | - |

Line columns (grid, position unchanged): Invoice No (`bill_no`, calculated); Invoice Date (`bill_date`, calculated); Balance (`balance`, calculated); Receive (`amount`, number, hidden by default for Manager, Viewer). Stored in `document.data` lines.

### Cheque Status (`cheque_status`, menu `finance.cheque_register`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Status Date (`date`) | row 1 of 6 | Cheque | Auto | date | `document.data.date` | Yes | - |
| Cheque (`cheque_id`) | row 2 of 6 | Cheque | Required | pick from list, required | `document.data.cheque_id` | Yes | - |
| New Status (`status`) | row 3 of 6 | Cheque | Required | fixed choice, required | `document.data.status` | Yes | - |
| Deposited To (`account_id`) | row 4 of 6 | Cheque | Conditional | pick from list, if deposited | `document.data.account_id` | Yes | - |
| Bounce Charge (`bounce_charge`) | row 5 of 6 | Cheque | Conditional | number, if bounced | `document.data.bounce_charge` | Yes | - |
| Notes (`notes`) | row 6 of 6 | Cheque | Optional | text | `document.data.notes` | Yes | - |

### Manual Ledger Entry (`ledger_entry`, menu `finance.manual_ledger`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Entry | Auto | date | `document.data.date` | Yes | - |
| Party (`party_id`) | row 2 of 5 | Entry | Required | pick from list, required | `document.data.party_id` | Yes | - |
| Debit or Credit (`side`) | row 3 of 5 | Entry | Required | fixed choice, required | `document.data.side` | Yes | - |
| Amount (`amount`) | row 4 of 5 | Entry | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Reason (`entry_reason`) | row 5 of 5 | Entry | Required | text, required | `document.data.entry_reason` | Yes | - |

### Account Transfer (`account_transfer`, menu `finance.cash_bank_book`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 5 | Transfer | Auto | date | `document.data.date` | Yes | - |
| From Account (`account_id`) | row 2 of 5 | Transfer | Required | pick from list, required | `document.data.account_id` | Yes | - |
| To Account (`to_account_id`) | row 3 of 5 | Transfer | Required | pick from list, required | `document.data.to_account_id` | Yes | - |
| Amount (`amount`) | row 4 of 5 | Transfer | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Notes (`notes`) | row 5 of 5 | Transfer | Optional | text | `document.data.notes` | Yes | - |

### Daily Cash Closing (`cash_closing`, menu `finance.cash_bank_book`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 4 | Closing | Auto | date | `document.data.date` | Yes | - |
| Account (`account_id`) | row 2 of 4 | Closing | Required | pick from list, required | `document.data.account_id` | Yes | - |
| Counted Cash (`counted`) | row 3 of 4 | Closing | Required | number, required | `document.data.counted` | Yes | - |
| Notes (`notes`) | row 4 of 4 | Closing | Optional | text | `document.data.notes` | Yes | - |

### Expense (`expense`, menu `finance.daily_expenses`)

| Field | Was | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Date (`date`) | row 1 of 10 | Expense | Auto | date | `document.data.date` | Yes | - |
| For Month (YYYY-MM) (`for_month`) | row 2 of 10 | Cost month and loom (closed) | Advanced | text | `document.data.for_month` | No (one click) | - |
| Head (`head_id`) | row 3 of 10 | Expense | Required | pick from list, required | `document.data.head_id` | Yes | - |
| Description (`description`) | row 4 of 10 | Expense | Optional | text | `document.data.description` | Yes | - |
| Paid To (`paid_to`) | row 5 of 10 | Expense | Optional | text | `document.data.paid_to` | Yes | - |
| Amount (`amount`) | row 6 of 10 | Expense | Required | number, required | `document.data.amount` | Yes | hidden by default for Manager, Viewer |
| Paid From (blank = on credit) (`paid_from`) | row 7 of 10 | Expense | Optional | pick from list | `document.data.paid_from` | Yes | - |
| Party (on credit) (`party_id`) | row 8 of 10 | On credit | Conditional | pick from list, if on credit | `document.data.party_id` | Yes | - |
| Credit Days (`credit_days`) | row 9 of 10 | On credit | Optional | number | `document.data.credit_days` | Yes | - |
| Loom (`loom_id`) | row 10 of 10 | Cost month and loom (closed) | Advanced | pick from list | `document.data.loom_id` | No (one click) | - |

## Masters

### qualities (`quality`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Quality Name (`quality_name`) | Fabric | Optional | text | `quality.quality_name` | Yes | - |
| Tana Count (`tana_count`) | Warp (tana) and weft (bana) | Required | number, required, above 0 | `quality.tana_count` | Yes | - |
| Tana Yarn Type (`tana_yarn_type`) | Warp (tana) and weft (bana) | Required | choice, required | `quality.tana_yarn_type` | Yes | - |
| Bana Count (`bana_count`) | Warp (tana) and weft (bana) | Required | number, required, above 0 | `quality.bana_count` | Yes | - |
| Bana Yarn Type (`bana_yarn_type`) | Warp (tana) and weft (bana) | Required | choice, required | `quality.bana_yarn_type` | Yes | - |
| EPI (`epi`) | Fabric | Required | number, required, above 0 | `quality.epi` | Yes | - |
| PPI (`ppi`) | Fabric | Required | number, required, above 0 | `quality.ppi` | Yes | - |
| Width (in) (`width_in`) | Fabric | Required | number, required, above 0 | `quality.width_in` | Yes | - |
| Weave (`weave`) | Fabric | Required | choice, required | `quality.weave` | Yes | - |
| Tana Crimp % (`tana_crimp_pct`) | Advanced specifications (closed) | Required | number, required | `quality.tana_crimp_pct` | No (one click) | - |
| Bana Crimp % (`bana_crimp_pct`) | Advanced specifications (closed) | Required | number, required | `quality.bana_crimp_pct` | No (one click) | - |
| Wastage % (`wastage_pct`) | Advanced specifications (closed) | Required | number, required | `quality.wastage_pct` | No (one click) | - |
| Reed Count (`reed_count`) | Advanced specifications (closed) | Advanced | number, above 0 | `quality.reed_count` | No (one click) | - |
| Ends per Dent (`ends_per_dent`) | Advanced specifications (closed) | Advanced | int, above 0 | `quality.ends_per_dent` | No (one click) | - |
| Selvedge Ends (`selvedge_ends`) | Advanced specifications (closed) | Advanced | int | `quality.selvedge_ends` | No (one click) | - |
| Standard Than Length (m) (`than_length`) | Advanced specifications (closed) | Advanced | number, above 0 | `quality.than_length` | No (one click) | - |
| Standard Sale Rate Grey (per m) (`sale_rate`) | Sale rates | Optional | number | `quality.sale_rate` | Yes | - |
| Standard Sale Rate Printed (per m) (`rate_printed`) | Sale rates | Optional | number | `quality.rate_printed` | Yes | - |
| Standard Sale Rate Packed (per pc) (`rate_packed`) | Sale rates | Optional | number | `quality.rate_packed` | Yes | - |
| Conversion Rate (per pick) (`conversion_rate`) | Sale rates | Optional | number | `quality.conversion_rate` | Yes | - |
| Active (`active`) | Active button | Optional | bool | `quality.active` | Yes | - |

### employees (`employee`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Name (`name`) | Employee | Required | text, required | `employee.name` | Yes | - |
| Father's Name (`father_name`) | Personal details, pay overrides and opening balance (closed) | Advanced | text | `employee.father_name` | No (one click) | - |
| CNIC (`cnic`) | Personal details, pay overrides and opening balance (closed) | Advanced | text | `employee.cnic` | No (one click) | - |
| Phone (`phone`) | Employee | Optional | text | `employee.phone` | Yes | - |
| Address (`address`) | Personal details, pay overrides and opening balance (closed) | Advanced | text | `employee.address` | No (one click) | - |
| Job (`job`) | Employee | Required | list, required | `employee.job` | Yes | - |
| Pay Type (`pay_type`) | Pay | Required | choice, required | `employee.pay_type` | Yes | - |
| Monthly Salary (`rate`) | Pay | Optional | number | not a column of the record | Yes | needs flag view_salaries |
| Working Days per Month (`working_days`) | Personal details, pay overrides and opening balance (closed) | Advanced | int, above 0 | not a column of the record | No (one click) | needs flag view_salaries |
| Overtime Rate Factor (`ot_factor`) | Personal details, pay overrides and opening balance (closed) | Advanced | number, above 0 | not a column of the record | No (one click) | needs flag view_salaries |
| Contract Basis (`contract_basis`) | Pay | Optional | choice | not a column of the record | Yes | needs flag view_salaries |
| Personal Rate Override (`rate_override`) | Personal details, pay overrides and opening balance (closed) | Advanced | number | not a column of the record | No (one click) | needs flag view_salaries |
| Pay Cycle (`pay_cycle`) | Personal details, pay overrides and opening balance (closed) | Advanced | choice | not a column of the record | No (one click) | needs flag view_salaries |
| Change Effective From (`effective_date`) | Pay | Optional | date | not a column of the record | Yes | - |
| Joining Date (`joining_date`) | Employee | Optional | date | `employee.joining_date` | Yes | - |
| Leaving Date (`leaving_date`) | Personal details, pay overrides and opening balance (closed) | Advanced | date | `employee.leaving_date` | No (one click) | - |
| Opening Balance (+ payable, - receivable) (`opening_balance`) | Personal details, pay overrides and opening balance (closed) | Advanced | signed | not a column of the record | No (one click) | needs flag view_salaries |
| Opening As Of (`opening_date`) | Personal details, pay overrides and opening balance (closed) | Advanced | date | not a column of the record | No (one click) | needs flag view_salaries |
| Reason for Change (`opening_reason`) | Pay | Optional | text | not a column of the record | Yes | - |
| Linked App User (`linked_user_id`) | Personal details, pay overrides and opening balance (closed) | Advanced | choice | `employee.linked_user_id` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `employee.active` | Yes | - |

### looms (`loom`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Loom No (`loom_no`) | Loom | Required | text, required | `loom.loom_no` | Yes | - |
| Loom Type (`loom_type`) | Loom | Required | choice, required | `loom.loom_type` | Yes | - |
| Loom Width (in) (`width_in`) | Loom | Required | number, required, above 0 | `loom.width_in` | Yes | - |
| Double Beam? (`double_beam`) | Loom | Optional | bool | `loom.double_beam` | Yes | - |
| RPM (`rpm`) | Machine settings (closed) | Advanced | number, above 0 | `loom.rpm` | No (one click) | - |
| Hall / Shed (`hall`) | Loom | Optional | text | `loom.hall` | Yes | - |
| Weavers by Shift (`weavers`) | Weavers | Optional | weavers | `loom.weavers` | Yes | - |
| Efficiency Target % (`efficiency_target`) | Machine settings (closed) | Advanced | number | `loom.efficiency_target` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `loom.active` | Yes | - |

### process types (`process_type`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Name (`name`) | Process | Required | text, required | `process_type.name` | Yes | - |
| Input Stages (`input_stages`) | Process | Required | multi, required | `process_type.input_stages` | Yes | - |
| Output Stage (`output_stage`) | Process | Required | text, required | `process_type.output_stage` | Yes | - |
| Output Unit (`output_unit`) | Process | Required | choice, required | `process_type.output_unit` | Yes | - |
| Allowed Loss % (`allowed_loss_pct`) | Billing and alerts (closed) | Advanced | number | `process_type.allowed_loss_pct` | No (one click) | - |
| Normal Days (`normal_days`) | Billing and alerts (closed) | Advanced | int | `process_type.normal_days` | No (one click) | - |
| Charge Basis (`charge_basis`) | Process | Required | choice, required | `process_type.charge_basis` | Yes | - |
| Bill per (`bill_on`) | Billing and alerts (closed) | Required | choice, required | `process_type.bill_on` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `process_type.active` | Yes | - |

### designs (`design`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Design No (`design_no`) | Design | Required | text, required | `design.design_no` | Yes | - |
| Name (`name`) | Design | Required | text, required | `design.name` | Yes | - |
| Process Type (`process_type_id`) | Design | Required | ref, required | `design.process_type_id` | Yes | - |
| Colour Ways (one per line) (`colour_ways`) | Colours and rate (closed) | Advanced | lines | `design.colour_ways` | No (one click) | - |
| Standard Rate (`standard_rate`) | Colours and rate (closed) | Advanced | number | `design.standard_rate` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `design.active` | Yes | - |

### packing specs (`packing_spec`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Name (`name`) | Packing | Required | text, required | `packing_spec.name` | Yes | - |
| Piece Length (m) (`piece_length_m`) | Packing | Required | number, required, above 0 | `packing_spec.piece_length_m` | Yes | - |
| Pieces per Pack (`pieces_per_pack`) | Packing | Required | int, required, above 0 | `packing_spec.pieces_per_pack` | Yes | - |
| Packs per Carton (`packs_per_carton`) | Carton and material cost (closed) | Advanced | int, above 0 | `packing_spec.packs_per_carton` | No (one click) | - |
| Material Cost per Piece (`material_cost_per_piece`) | Carton and material cost (closed) | Advanced | number | `packing_spec.material_cost_per_piece` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `packing_spec.active` | Yes | - |

### expense heads (`expense_head`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Head Name (`name`) | Expense head | Required | text, required | `expense_head.name` | Yes | - |
| Group (`cost_group`) | Expense head | Required | choice, required | `expense_head.cost_group` | Yes | - |
| Include in Cost per Meter (`include_in_cost`) | Expense head | Optional | bool | `expense_head.include_in_cost` | Yes | - |
| Active (`active`) | Active button | Optional | bool | `expense_head.active` | Yes | - |

### accounts (`account`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Account Name (`name`) | Account | Required | text, required | `account.name` | Yes | - |
| Type (`type`) | Account | Required | choice, required | `account.type` | Yes | - |
| Bank (`bank`) | Bank details (closed) | Advanced | text | `account.bank` | No (one click) | - |
| Account No (`account_no`) | Bank details (closed) | Advanced | text | `account.account_no` | No (one click) | - |
| IBAN (`iban`) | Bank details (closed) | Advanced | text | `account.iban` | No (one click) | - |
| Opening Balance (`opening_balance`) | Account | Optional | number | `account.opening_balance` | Yes | - |
| Opening Date (`opening_date`) | Account | Optional | date | `account.opening_date` | Yes | - |
| Active (`active`) | Active button | Optional | bool | `account.active` | Yes | - |

### lists (`list_item`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| List (`kind`) | List item | Required | choice, required | `list_item.kind` | Yes | - |
| Code (`code`) | List item | Optional | text | `list_item.code` | Yes | - |
| Name (`name`) | List item | Required | text, required | `list_item.name` | Yes | - |
| Hours (`hours`) | List item | Optional | number | `list_item.hours` | Yes | - |
| Sale Rate % of A (`sale_rate_pct`) | List item | Optional | number | `list_item.sale_rate_pct` | Yes | - |
| Default Disposal Action (`disposal_action`) | List item | Optional | choice | `list_item.disposal_action` | Yes | - |
| Active (`active`) | Active button | Optional | bool | `list_item.active` | Yes | - |

### contract rates (`rate_card`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Job (`job`) | Rate | Required | list, required | `rate_card.job` | Yes | - |
| Basis (`basis`) | Rate | Required | choice, required | `rate_card.basis` | Yes | - |
| Quality (blank = all) (`quality_id`) | Applies to (blank = all) | Optional | ref | `rate_card.quality_id` | Yes | - |
| Grade (blank = all) (`grade`) | Applies to (blank = all) | Optional | list | `rate_card.grade` | Yes | - |
| Loom Type (blank = all) (`loom_type`) | Applies to (blank = all) | Optional | choice | `rate_card.loom_type` | Yes | - |
| Rate (Rs) (`rate`) | Rate | Required | number, required | `rate_card.rate` | Yes | - |
| Effective From (`effective_from`) | Rate | Required | date, required | `rate_card.effective_from` | Yes | - |
| Effective To (`effective_to`) | End date and notes (closed) | Advanced | date | `rate_card.effective_to` | No (one click) | - |
| Notes (`notes`) | End date and notes (closed) | Advanced | text | `rate_card.notes` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `rate_card.active` | Yes | - |

### parties (`party`)

| Field | Now | Class | Rule on Save | Stored as | Shown | Role |
| --- | --- | --- | --- | --- | --- | --- |
| Party Name (`party_name`) | Party | Required | text, required | `party.party_name` | Yes | - |
| Party Type (`party_type`) | Party | Required | choice, required | `party.party_type` | Yes | - |
| Roles (`roles`) | Party | Required | multi, required | `party.roles` | Yes | - |
| Contact Person (`contact_person`) | Contact | Optional | text | `party.contact_person` | Yes | - |
| Phone (`phone`) | Contact | Optional | text | `party.phone` | Yes | - |
| Address (`address`) | Contact | Optional | text | `party.address` | Yes | - |
| Delivery Addresses (`delivery_addresses`) | Tax numbers, delivery and rates (closed) | Advanced | lines | `party.delivery_addresses` | No (one click) | - |
| City (`city`) | Contact | Optional | text | `party.city` | Yes | - |
| NTN (`ntn`) | Tax numbers, delivery and rates (closed) | Advanced | text | `party.ntn` | No (one click) | - |
| STRN (`strn`) | Tax numbers, delivery and rates (closed) | Advanced | text | `party.strn` | No (one click) | - |
| CNIC (`cnic`) | Tax numbers, delivery and rates (closed) | Advanced | text | `party.cnic` | No (one click) | - |
| Opening Balance (`opening_balance`) | Balance and credit | Optional | number | `party.opening_balance` | Yes | - |
| Opening Balance Side (`opening_side`) | Balance and credit | Optional | choice | `party.opening_side` | Yes | - |
| Opening As Of (`opening_date`) | Balance and credit | Optional | date | `party.opening_date` | Yes | - |
| Reason for Change (`opening_reason`) | Balance and credit | Optional | text | not a column of the record | Yes | - |
| Credit Limit (Rs) (`credit_limit`) | Balance and credit | Optional | number | `party.credit_limit` | Yes | - |
| Credit Days (`credit_days`) | Balance and credit | Optional | int | `party.credit_days` | Yes | - |
| Over-limit Action (`over_limit_action`) | Tax numbers, delivery and rates (closed) | Advanced | choice | `party.over_limit_action` | No (one click) | - |
| Block if overdue more than (days) (`overdue_block_days`) | Tax numbers, delivery and rates (closed) | Advanced | int | `party.overdue_block_days` | No (one click) | - |
| Sizing Rate per Beam (`default_rate`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.default_rate` | No (one click) | - |
| Grey Sale Rate per Meter (`rate_grey_m`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_grey_m` | No (one click) | - |
| Printed Sale Rate per Meter (`rate_printed_m`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_printed_m` | No (one click) | - |
| Packed Sale Rate per Meter (`rate_packed_m`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_packed_m` | No (one click) | - |
| Printing Rate per Meter (`rate_printing_m`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_printing_m` | No (one click) | - |
| Packing Rate per Piece (`rate_packing_pc`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_packing_pc` | No (one click) | - |
| Conversion Rate per Pick (`rate_conversion_pick`) | Tax numbers, delivery and rates (closed) | Advanced | number | `party.rate_conversion_pick` | No (one click) | - |
| Active (`active`) | Active button | Optional | bool | `party.active` | Yes | - |

## Forms that are not built from a spec

| Screen | Fields | Required | Change in this pass |
| --- | --- | --- | --- |
| Sign in | User name or email, Password | both | none |
| Change password | New password, Type it again | both | none |
| First-run setup (`ui/setup_dialog.py`) | factory setup values | per dialog | none |
| Users > New user | Email, Full Name, User Name, Phone, Role, Temporary password, "sign-in already exists" | Email, Full Name, User Name | `*` added |
| Payment Invoices dialog | Invoice date, Recipient type, Recipient, Category, Amount, Purpose, Payment method, Reference, Remarks, Authorized by | Recipient, Amount, Purpose | `*` added |
| Beam Finished dialog | beam end choice, last than crosses | has defaults | none |
| Daily Production shift grid | Date, Shift, per loom: Meters, Bana Lot, Bana Pounds, Stop Min, Stop Reason | per row used | none |
| Roles, Field Visibility, Feature Control, Field Help, Settings, Cost Sheet, Reports, stock views | filters, switches and settings | n/a | none |
