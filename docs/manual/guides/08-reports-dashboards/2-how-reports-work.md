# How reports work

The Reports menu has seven groups. Every group is one page with a list of reports. All reports work the same way.

| Group | Screen chapter | Default roles |
|---|---|---|
| Production | [11.1](../../reports/11-1-production.md) | All |
| Stock | [11.2](../../reports/11-2-stock.md) | All |
| Wastage | [11.3](../../reports/11-3-wastage.md) | All |
| Processing | [11.4](../../reports/11-4-processing.md) | All |
| Finance | [11.5](../../reports/11-5-finance.md) | Owner, Accountant |
| Payroll | [11.6](../../reports/11-6-payroll.md) | Owner, Accountant |
| Cost and Profit | [11.7](../../reports/11-7-cost-and-profit.md) | Owner, Accountant |

![A report page](screenshots/reports_finance_0.png)

## Steps

1. Open the group and choose a report.
2. Choose the date or dates, if the report has them.
3. Choose the option, if there is one. *Receivable Aging*, for example, ages from the invoice date or the due date.
4. Run the report. It is worked out in the background, so the program stays usable.
5. Search, filter, sort, and choose columns. Totals follow the rows that are shown.
6. Double-click a row to open the entry or record behind it.
7. Export to Excel or PDF, or print. The factory letterhead is added.

## Four kinds of dates

| Kind | What you choose | Meaning |
|---|---|---|
| Period | From and To; the start value is the 1st of this month to today | Entries dated in the period |
| As of | One date | The position at the end of that date |
| Month | One month | That calendar month |
| No date | Nothing | The position now |

The date is always the **entry date**, not the day it was typed.

## Live or cached

All reports are **live**: they read the entries on this PC at the time you run them. Entries that another PC has not
uploaded, or that this PC has not downloaded, are missing. Compare two PCs only after both have synced.

## Why a report or column is missing

1. Your role does not have the report group.
2. The report needs the right *See Salaries* or *See Costs and Profit*. *Stock Value (Own)* is in the Stock group, but
   it needs *See Costs and Profit*.
3. A feature is switched off. With Processing off, all processing reports go.
4. Field Visibility hides the field. The column is then missing from the screen, the export and the print.
5. *Sales Tax* appears only when a tax percentage is set or a saved invoice has tax.

## Which reports show live figures even if you choose an old date

!!! warning "Some 'as of' reports use today's payments"
    *Receivable Aging* and *Payable Aging* choose the bills up to the date, but take off **all** payments made until
    now. An aging report for last month, run today, is therefore not the report you would have printed last month. For a
    true past balance use *Party Balances*, which adds only lines up to the date.

*Beam Stock* and the processing lists without a date always show the position now. In *Pay Register* the column
**Balance now** is also the present balance.

## Source and verification

- `services/reports/base.py`: `Report`, `available`, `visible_columns`, `run`; `services/reports/__init__.py`.
- `ui/pages/reports.py` for dates, background run, export and print.
- **Verified:** every report was run for the Owner on a demo database, and the list was checked for all four built-in
  roles. **Not verified:** printing on paper.
