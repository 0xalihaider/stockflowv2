# Dashboard cards

The Dashboard is a set of cards. Click a card to list the records behind it. Double-click a record to open its Detail
View, where it has one. Screen chapter: [Dashboard](../../dashboard/3-1-dashboard.md).

![Dashboard](screenshots/dashboard_0.png)

## Rules for all cards

- Cards are read-only and live. They are worked out again when the page opens or is reloaded. The one exception is
  **Integrity Alerts**, which shows a saved result.
- "This month" is the calendar month of the PC date.
- Refused, cancelled and replaced entries are not counted. An entry waiting for approval has posted nothing, so it is
  not counted either.
- A card is missing (not zero) when your role may not see it, when its feature is switched off, or when Field
  Visibility hides it.

## Who sees which card by default

| Group | Permission | Owner | Accountant | Manager | Viewer |
|---|---|---|---|---|---|
| Operations cards | `dashboard` | Yes | Yes | Yes | Yes |
| Money cards | `dashboard.money_cards` | Yes | Yes | No, the Owner can allow it | No, the Owner can allow it |
| Cost, salary and worker cards | `dashboard.cost_cards` | Yes | Yes | No | No |
| Integrity Alerts, Approvals | Owner only | Yes | No | No | No |

**Verified** by building the cards for each built-in role.

## Money cards

| Card | What it adds up | Comes from | Why it may be zero or look wrong |
|---|---|---|---|
| Receivables | The balance of every party that owes us (balance above zero) | Party ledger, with opening balances | Zero when no party owes us. It is after advances, so it can be lower than the unpaid invoices |
| Payables | The balance of every party we owe (balance below zero), shown as a plus figure | Party ledger | As above |
| Due This Week | The unpaid part of bills to pay that are due up to 7 days from today | Bills and allocations | **It includes bills that are already overdue** |
| Overdue From Buyers | The unpaid part of receivable bills whose due date was yesterday or earlier | Bills and allocations | A bill due today is not overdue |
| Cash in Hand | Balance of active accounts of type Cash | Cash and bank book | Zero when no account has the type Cash |
| Bank Balance | Balance of all other active accounts | Cash and bank book | A cheque counts only after it is marked Cleared |
| Pending Cheques | Received cheques with status Pending or Deposited | Receipts and cheque status | Cheques **we issued** are not in it. Needs the Cheques feature |
| Buyers Over Credit Limit | The **number** of parties whose balance is above their limit | Party ledger and party master | A party with limit 0 is never counted. Needs the Credit Limits feature |
| Sales This Month | Sales by type: Grey, Printed, Packed | Sales invoices less returns | After discount, without freight, other charges and tax. Other Sales are not in it. Other types, such as fents, are only in the list |

## Cost and worker cards

| Card | What it adds up | Extra right needed | Notes |
|---|---|---|---|
| Expenses This Month | Daily expenses and purchase bills whose **For Month** is this month, plus salaries and contract earnings dated this month | See Salaries | Yarn, sizing and processing bills are not expenses here. Money paid to workers is not counted; what they **earned** is |
| Cost per Meter (month to date) | The Monthly Cost Sheet of this month so far | See Costs and Profit | Shows `-` until own cloth is doffed this month |
| Payable to Workers | Workers whose ledger balance is above zero | See Salaries | Earned and not yet paid |
| Advances Outstanding | Workers whose ledger balance is **below** zero | See Salaries | It is not the sum of open advances. See the warning below |

!!! warning "Advances Outstanding on the card and in the report are two different figures"
    The card shows workers who owe us **after** their earnings. The report *Advances Outstanding and Ageing* lists each
    advance that is not yet recovered. If a worker has an advance of 5,000 and unpaid earnings of 8,000, the card shows
    nothing for that worker and the report shows 5,000.

## Operations cards

| Card | What it counts | Notes |
|---|---|---|
| Meters This Month | Meters doffed this month | **Own and client cloth together**. Not the Daily Production meters |
| Cloth Where-Is | Quantity in each stage: grey, at processors, printed, packed, sold awaiting dispatch | Needs the Processing feature. Fents are not shown |
| At Processor Too Long | Issues with cloth still out for more days than the setting (15) | Needs Processing |
| Pending Boras | Yarn lots that still have a balance in the tana or bana store | It is not a list of deliveries still to come |
| Pending Sizings | Sizing Inputs that are not closed | |
| Looms | Looms by status now | Running, Stopped and Idle are always listed; Repair and Beam change appear when used |
| Unsold Stock > 30 days | Number of thans and lots older than the setting that are still in stock | Client cloth is counted too. The title shows the days set |
| Awaiting Dispatch | Invoices with goods still waiting for a gatepass, and how many are older than 3 days | Needs the Dispatch Gatepass feature |
| Pending Exits | Gatepasses not yet marked as left | Off by default (Settings) |
| Integrity Alerts | Number of checks that failed in the newest **server** run held on this PC | "Not run yet" is normal before the first run. The result can be old |
| Approvals | Entries that wait for the Owner | |

In the card *Cloth Where-Is*, cloth at an outside party is called "Printed at packers" when the party has the role
Packer, and "Grey at printers" in all other cases. A party that is both a printer and a packer is always shown as a
packer.

## Example with DEMO DATA

One demo factory bought 1,000 Pounds of yarn, wove 1,400 m, printed 500 m, sold 900 m of grey cloth and 78 packed
pieces, and received one cheque. On 28-12-2026 the cards showed:

| Card | Figure | Check |
|---|---|---|
| Receivables | Rs 154,100.00 | Invoice 254,100 − receipt 100,000 |
| Payables | Rs 154,400.00 | Yarn 100,000 + sizing 40,000 + printing 14,400 |
| Due This Week | Rs 140,000.00 | Yarn and sizing. The printer's bill is due later |
| Bank Balance | Rs 440,000.00 | 550,000 + 100,000 − 200,000 − 2,000 − 8,000 |
| Sales This Month | Grey 225,000; Packed 28,860 | 900 × 250; 78 × 370. The freight of 240 is left out |
| Expenses This Month | Rs 29,170.00 | Weavers 28,000 + packer 1,170 |
| Meters This Month | 1,400.00 m | 14 thans of 100 m |
| Payable to Workers | Rs 19,170.00 | 18,000 + 1,170. The first weaver is fully paid |

## Relation to the ledgers

| Card | Must equal |
|---|---|
| Receivables | Total of the Receivable column in the report *Party Balances* for today |
| Payables | Total of the Payable column in the same report |
| Cash in Hand and Bank Balance | Closing column of the report *Cash and Bank*, for active accounts |
| Payable to Workers | Payable column of the report *Worker Balances* |
| Cost per Meter | The Monthly Cost Sheet of the same month |

## Source and verification

- `services/dashboard.py`: `cards` and one function for each card; `ui/pages/dashboard.py`.
- `services/ops/finance_queries.py`: `sales_of_month`, `cost_sheet`; `services/ops/queries.py`: `loom_board`.
- Roles: `domain/permissions.py`. Days: `domain/settings.py`.
- **Verified** by running `dashboard.cards` on demo databases. **Not verified:** a real server integrity result on the
  card.
