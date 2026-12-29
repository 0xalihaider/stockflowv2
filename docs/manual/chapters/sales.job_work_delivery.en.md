#### 1. Business Purpose

This screen gives finished cloth back to a job work client and raises the conversion bill in the same Save. Job work means weaving the client's yarn for a fee. The cloth was never yours, so only the fee is income.

##### When to use it

- Cloth woven on a Job Work Order is ready and the client takes it.

##### Before you start

- An open Job Work Order with a conversion rate above 0.
- Thans of that client and quality are in stock, or printed or packed lots of that order.

##### Example (DEMO DATA)

Order JW-0001 is for quality 30×30 / 76×68 / 63" at Rs 12 per meter of cloth. The client takes 100 m. The amount is 100 × 12 = Rs 1,200. With a rate of Rs 0.10 per pick per meter it would be 100 × 68 (PPI) × 0.10 = Rs 680.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Delivery** | Date, Job Work Order, Processing Charges, Credit Days, Vehicle No, Notes | Open |

List columns (Job Work Delivery):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day of the entry | 29-12-2026 | A date in a locked month is refused | Ledgers, reports and month totals |
| **Job Work Order** | Yes | Choose from the list | The client's order. It gives the client, quality, rate and basis | JW-0001 | Required. A closed order or one without a rate is refused | Order progress |
| **Processing Charges** | Filled by the app, can be changed | Number | Printing or packing you paid for this client's cloth and charge on | 3000 | Empty = processor bills of the order not charged yet. Type another amount to change it, 0 to charge nothing | Amount of the bill |
| **Credit Days** | Filled by the app, can be changed | Number | Days until the bill is due | 15 | Empty = credit days of the client | Due date, Receivables |
| **Vehicle No** | No | Text | Vehicle that takes the cloth | LEA-1234 | Not stored while the Dispatch Gatepass feature is on | Old style gatepass |
| **Notes** | No | Text | Anything worth remembering | Checked by the office | May stay empty | Detail View only |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Than or Lot** | Choose from the list | One than, or one printed, packed or fent lot of the client | TH-0010 | Required. Whole thans and lots only | Client stock |
| **Meters** | Calculated or linked, read only. Added up under the grid | Meters of the than or lot in stock | 100 | Filled from stock | Total meters |

##### Calculated values shown on the screen

| Value | How it is found |
|---|---|
| **Meters** | Sum of the lines |
| **Picks** | Meters × picks per meter. Shown for a pick rate |
| **Rate** | Conversion rate of the order |
| **Amount** | Conversion amount + processing charges + sales tax if Settings has one |
| **Due** | Date + credit days |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Sales > Job Work Delivery and Conversion Bill** and press **New**.
2. Choose the **Job Work Order**.
3. Press **Add line** for each than or lot that goes to the client.
4. Check **Processing Charges** and **Credit Days**.
5. Check Meters, Rate and Amount and press **Save**.
6. Make the **Dispatch Gatepass** when the vehicle loads.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes, type a **Reason for change** and press **Save**. The old posting is reversed and the new one is made.
- **Cancel:** open the entry, press **Cancel entry** and type a reason. All its effects are reversed.
- **Delete:** not possible. A cancelled entry stays in the list.
- **Refused** when a later entry already uses this one, when the month is locked, or when your role has no Edit or Cancel right.

##### Common mistakes

- Choosing an order of another quality. The thans are refused.
- Typing processing charges that were already charged on an earlier delivery. Leave the box empty to charge only what is open.

#### 6. Business Logic

- Only cloth of the same client and quality is accepted.
- With the gatepass feature on, the cloth waits for dispatch like a sale.
- Earlier advances of the client are applied to the new bill.

#### 7. Calculations and Validations

- Per meter: meters × rate.
- Per pick per meter: picks = meters × PPI, and amount = picks × rate. For 100 m, PPI 68 and Rs 0.10: 6,800 × 0.10 = Rs 680.
- Per pick per yard: picks = meters × 1.0936 × PPI, and amount = picks × rate.
- Sales tax applies to the whole amount when the setting is above 0.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Client stock | The cloth leaves and waits for dispatch |
| Receivable bill | One bill for the amount |
| Party ledger | Debit for the conversion bill |
| Job Work Order | Delivered meters go up |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.job_work_delivery` |
| Entry type | `job_work_delivery` |
| Rules | `src/stockflow/services/ops/inventory.py` (`JobWorkDelivery`) |
| Screen | `src/stockflow/ui/pages/operations.py` (`JobDeliveryPage`) |
| Formula | `conversion_amount`, `picks` in `src/stockflow/domain/formulas.py` |
| Tests that use it | `tests/test_job_work_v3.py`, `tests/test_ops_delivery.py` |

#### 10. Module Dependencies

- **Needs:** Job Work Orders, Doffing, Receive from Processing, Parties.
- **Feeds:** Dispatch Gatepass, Receivables, Party Ledger, Reports > Wastage (Job Work Reconciliation).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `is closed` | Reopen the order in Job Work Orders |
| `has no conversion rate` | Type a rate on the order |
| `add at least one than` | Add a line |
| `the same than twice` | Remove one line |
| `… is not this client's cloth` | Choose a than of this client |
| `… is a different quality from the order` | Choose another order or than |
| `… has no cloth in stock` | It was already delivered or moved |

#### 12. Edge Cases

- Fents of a client can be delivered too.
- A than is always delivered whole. Split it first in Than Tools if the client takes a part.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Deliver one than of an order | Client stock falls and the bill equals the formula |
| Try a than of another client | Refused |

#### 14. Known Issues

- The list title is "Job Work Delivery", while the menu says "Job Work Delivery and Conversion Bill". It is the same screen.

#### 15. Change-Impact Analysis

A change in the conversion formula also affects the order figures, Receivables and the profit reports.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
