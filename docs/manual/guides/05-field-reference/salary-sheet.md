# Fields: Salary sheet

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/fields.py and domain/field_help.py`. Do not edit it by hand.


Field keys start with `salary_sheet.`. A dash means the code records nothing for that column.

| Field | Meaning | Type | Example (demo) | Formula | Used in | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| `doc_no` | Number of this entry, given by the app | — | — | — | — | set by the app |
| `date` | Date of the entry | — | — | — | — | set by the app |
| `status` | Whether the entry is active or cancelled | — | — | — | — | set by the app |
| `created_by` | User who made the entry | — | — | — | — | set by the app |
| `month` | Month the salary is for | — | — | — | — | — |
| `employee_id` | Salary worker of this row | — | — | — | — | required |
| `days_present` | Days worked; from Attendance, or typed | — | — | — | — | — |
| `ot_hours` | Overtime hours of the month | — | — | — | — | — |
| `advance_deduction` | Advance taken back from this salary; follows the recovery plan unless typed | — | — | — | — | needs `view_salaries`; money |
| `deduction_reason` | Why the other amount is cut | — | — | — | — | — |
| `working_days` | Days in a full month of salary | Calc | — | From the worker or Settings | — | — |
| `ot_factor` | Multiplies the hourly rate for overtime | Calc | — | From the worker or Settings | — | — |
| `monthly_salary` | Salary valid in the month, pro-rata if it changed | Calc | — | Average salary of the days on salary | — | needs `view_salaries`; money |
| `earned_salary` | Salary earned for the days present | Calc | — | Monthly Salary × Days Present ÷ Working Days | — | needs `view_salaries`; money |
| `ot_amount` | Money for overtime | Calc | — | Hours × (Salary ÷ Working Days ÷ 8) × OT factor | — | needs `view_salaries`; money |
| `bonus` | Extra amount given this month | — | — | — | — | needs `view_salaries`; money |
| `gross` | Everything earned this month; posted to the Worker Ledger | Calc | — | Earned + Overtime + Bonus | — | needs `view_salaries`; money |
| `advance_outstanding` | Advances and loans still receivable | Calc | — | Σ advance − recovered − written off | — | needs `view_salaries`; money |
| `other_deduction` | Any other amount cut, with a reason | — | — | — | — | needs `view_salaries`; money |
| `net` | Salary to hand over | Calc | — | Gross − Advance Deduction − Other Deduction | — | needs `view_salaries`; money |
| `total_gross` | Gross of all rows | Calc | — | Σ Gross | — | needs `view_salaries`; money |
| `total_net` | Net salary of all rows | Calc | — | Σ Net Salary | — | needs `view_salaries`; money |
