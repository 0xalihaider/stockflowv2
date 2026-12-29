#### 1. Business Purpose

Contract Earnings lists every rupee that contract workers earned, with the entry that made it. The tab Earning Adjustment adds or takes back an amount by hand.

##### When to use it

- A worker asks why the pay is this much.
- An amount must be corrected that no entry covers, for example a bonus or a fine.

##### Before you start

- The feature **Contract Pay** is on and your role may see pay.
- Only the Owner and an Accountant see the tab Earning Adjustment.

##### Example (DEMO DATA)

Demo Weaver 1 doffed 100 m of grade A at Rs 2.50. The list shows Source Doffing, Quantity 100, Rate 2.50, Amount 250. After payment the last column shows the number of the payment.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Earnings

List columns (Contract Earnings):

| Column | What it shows |
|---|---|
| **Date** | Day the work was done |
| **Worker** | The contract worker |
| **Source** | Doffing, Beam Loading, Daily Production, In-house Packing, Repack, Regrade or Earning Adjustment |
| **Entry** | Number of the source entry |
| **Quality** | Quality of the cloth, if there is one |
| **Grade** | Grade of the cloth, if there is one |
| **Quantity** | Meters, pieces, beams or days |
| **Rate** | Rupees for one unit |
| **Amount** | Quantity × rate |
| **Paid? (on which payment)** | Number of the payment that covered it. Empty = not paid yet |

Tools above the list: search box, From and To dates, filters Worker, Source, Entry, Columns, Excel, PDF and Print.

##### Tab: Earning Adjustment

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Adjustment** | Date, Worker, Amount (+ / −), Reason, Linked entry, Notes | Open |

List columns (Earning Adjustment):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Earning Adjustment: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Worker** | Yes | Choose from the list | Who gets or loses the amount | Demo Weaver 1 | Required | Worker Ledger |
| **Amount (+ / −)** | Yes | Number | Plus pays more, minus takes back | 200 | Required. Not 0 | Unpaid earnings |
| **Reason** | Yes | Text | Why | Extra cleaning work | Required | Worker Ledger, pay sheet |
| **Linked entry** | No | Choose from the list | The entry it belongs to | — | May stay empty | Detail View |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Save** | Earning Adjustment | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Earning Adjustment | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Earning Adjustment | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Contract Earnings**.
2. Filter by Worker, Source or date.
3. Click a line to open the entry that made it.
4. For a correction open **Earning Adjustment**, fill Worker, Amount and Reason, and press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Correcting wrong meters with an adjustment. Edit the Doffing entry. The earning follows by itself.
- Forgetting the minus sign when money is taken back.

#### 6. Business Logic

- Earnings are made by other screens. The list itself is read only.
- When the source entry is edited, the difference is posted as an adjustment line. When it is cancelled, the earning is taken back.
- The way a than is shared between the weavers of two shifts comes from Settings and can be typed on the Doffing form.

#### 7. Calculations and Validations

- Payments cover the oldest unpaid earnings first. That fills the column "Paid?".

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Earnings tab | Reads only |
| Earning Adjustment | One line in the Worker Ledger, plus or minus |
| Monthly Cost Sheet | Contract labour changes by the amount |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.earnings` |
| Entry type | `earning_adjustment` |
| Rules | `src/stockflow/services/ops/earnings.py` |
| Screen | `src/stockflow/ui/pages/earnings.py` |
| Local tables | `worker_line`, `document` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_accept_py_pages.py` |

#### 10. Module Dependencies

- **Needs:** Employees, Contract Rate Card, Doffing, Daily Production, Beam Loading, In-house Packing.
- **Feeds:** Contract Pay Sheet, Pay Worker, Worker Ledger, Monthly Cost Sheet.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `Only the Owner or an Accountant adjusts earnings` | Ask one of them |
| `not nothing: + pays the worker more, − takes back` | Type an amount other than 0 |
| `no rate for … on …: add a rate in Contract Rate Card` | Seen on the work screens. Add the rate first |

#### 12. Edge Cases

- A worker who changed from Salary to Contract earns contract pay only for days after the change.
- A sales return can make a minus line, if that setting is on.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Edit the meters of a doffed than | A second line with the difference appears |
| Cancel the Doffing | The earning is taken back |

#### 14. Known Issues

- "Paid?" shows the payments that covered the line by age. It is not a choice made by the person who paid.

#### 15. Change-Impact Analysis

A change in the earning rules changes pay sheets, worker balances and the cost per meter.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
