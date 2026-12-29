# Fields: Contract sheet

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `contract_sheet.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `period_from` | First day of the pay period | — | — | — | — | required |
| `period_to` | Last day of the pay period | Calc | — | Not after the sheet date | — | required |
| `employee_id` | Contract worker of this row | — | — | — | — | required |
| `detail` | Cloth woven by quality and grade, beams and days of the period | — | — | — | — | — |
| `deduction_reason` | Why the other amount is cut | — | — | — | — | — |
| `earnings` | Earned in the period | Calc | — | Σ earning lines | — | needs `view_salaries`; money |
| `adjustments` | Corrections and bonuses of the period, + or − | — | — | — | — | needs `view_salaries` |
| `earlier` | Payable from before, less anything already paid | — | — | — | — | needs `view_salaries` |
| `advance_outstanding` | Advances and loans still receivable | Calc | — | Σ advance − recovered − written off | — | needs `view_salaries`; money |
| `advance_deduction` | Advance taken back now; follows the recovery plan unless typed | — | — | — | — | needs `view_salaries`; money |
| `other_deduction` | Any other amount cut, with a reason | — | — | — | — | needs `view_salaries`; money |
| `net` | Payable to the worker after deductions | Calc | — | Earnings + Adjustments + Earlier − Deductions | — | needs `view_salaries`; money |
| `pay_now` | Money to hand over now | Calc | — | Not above Net Payable | — | needs `view_salaries`; money |
| `carry` | Left for later | Calc | — | Net Payable − Pay Now | — | needs `view_salaries`; money |
| `total_earnings` | Earnings of all rows | Calc | — | Σ Earnings | — | needs `view_salaries`; money |
| `total_net` | Net payable of all rows | Calc | — | Σ Net Payable | — | needs `view_salaries`; money |
| `total_pay_now` | Money to hand over for the sheet | Calc | — | Σ Pay Now | — | needs `view_salaries`; money |
