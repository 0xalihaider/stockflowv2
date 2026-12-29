# 8. Selling

An **invoice** says what the buyer took and owes. A **gatepass** is the paper that lets goods out of the gate. They are two steps, because goods can be sold today and leave tomorrow. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Sales Invoice

**Goal.** Sell two grey thans and 70 packed pieces.

**Where.** Sales > Sales Invoice.

**Fill the form.**

<!-- demo:sale -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Sale** |  |  |
| Date (Auto) | `20-11-2026` | The day of the sale. |
| Party (required) | `Demo Cloth Buyer` | Who buys. The credit limit of Rs 200,000 is checked. |
| Delivery Address | `Demo City` | Printed on the invoice. |
| **Money** |  |  |
| Discount | leave empty | Taken off the amount |
| Freight | `1000` | Transport you charge to the buyer. |
| Other Charges | leave empty | Other charges |
| Received Now | leave empty | Money received with this sale |
| Into Account (if received) | leave empty | Account the money goes into |
| **Transport and notes** |  |  |
| Vehicle No | `DEMO-404` | The buyer's vehicle. |
| Driver | leave empty | Driver |
| Notes | leave empty | Notes |
| **Credit limit override** (closed group: click it to open) |  |  |
| Credit Override Reason | leave empty | Why the credit limit is passed |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Line 2 | Line 3 | Why |
| --- | --- | --- | --- | --- |
| Item | `Grey TH-0004 (100.00 m)` | `Grey TH-0006 (100.00 m)` | `Packed PK-0001 (76.00 pcs)` | Everything in stock that is yours is listed. |
| Quantity (empty = all) | empty | empty | `70` | Empty sells the whole roll. |
| Rate | empty | `260` | `900` | Line 1 is left empty to show that the standard rate of the quality is used. |
| Amount | 26,000.00 | 26,000.00 | 63,000.00 | Calculated or copied by the program. Quantity times rate |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Amount | 115,000.00 |
| Total | 116,000.00 |
| Due | 20-12-2026 |

After you press **Save** the message is `Saved SA-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0004 | -100.00 m |
| Stock | Grey cloth: TH-0006 | -100.00 m |
| Stock | Packed goods: PK-0001 | -70.00 pcs |
| Stock | Sold, awaiting dispatch: PK-0001 | +70.00 pcs |
| Stock | Sold, awaiting dispatch: TH-0004 | +100.00 m |
| Stock | Sold, awaiting dispatch: TH-0006 | +100.00 m |
| Party Ledger | Demo Cloth Buyer | Debit 116,000.00 |

<!-- /demo -->

![Sales Invoice](screenshots/demo/sale.png)

**What else changes.** The buyer owes 116,000. The goods are no longer free stock; they are **Sold, awaiting dispatch**.

**Check it.** 52,000 cloth + 63,000 pieces + 1,000 freight.

**Next.** Let the goods out.

## Exercise 2: Dispatch Gatepass and Left Gate

**Goal.** Load the vehicle and record that it left.

**Where.** Sales > Dispatch Gatepass, tab **Gatepass**.

**Fill the form.**

<!-- demo:gatepass -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Vehicle** |  |  |
| Date (Auto) | `20-11-2026` | The day the goods leave. |
| Vehicle No (required) | `DEMO-404` | The guard checks this number. |
| Driver | `Demo Driver` | Printed on the gatepass. |
| Driver Phone | leave empty | Driver phone |
| Notes | leave empty | Notes |
| **Transporter and loading details** (closed group: click it to open) |  |  |
| Driver CNIC | leave empty | Driver CNIC |
| Transporter | leave empty | Transport company |
| Bilty / LR No | leave empty | Bilty number |
| Packages | leave empty | Number of packages |
| Loaded By | leave empty | Who loaded |
| Checked By | leave empty | Who checked |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Item Waiting | `SA-0001: everything waiting` | The whole invoice. Single items of it are listed too. |
| Quantity (empty = all) | empty | How much; empty means all of it |

After you press **Save** the message is `Saved GP-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Sold, awaiting dispatch: PK-0001 | -70.00 pcs |
| Stock | Sold, awaiting dispatch: TH-0004 | -100.00 m |
| Stock | Sold, awaiting dispatch: TH-0006 | -100.00 m |

<!-- /demo -->

![Dispatch Gatepass and Left Gate](screenshots/demo/gatepass.png)

**What else changes.** The goods leave the stock. The money does not change.

**Check it.** When the vehicle drives out, fill tab **Left Gate**:

<!-- demo:left -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Gate** |  |  |
| Date (Auto) | `20-11-2026` | The day the vehicle left. |
| Gatepass (required) | `GP-0002` | The gatepass in the driver's hand. |
| Left at (HH:MM) (required) | `15:30` | The time at the gate. |

After you press **Save** the message is `Saved GP-0002-L1`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

**Next.** Take some goods back.

## Exercise 3: Sales Return

**Goal.** The buyer sends 5 pieces back.

**Where.** Sales > Sales Return.

**Fill the form.**

<!-- demo:sale_return -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Return** |  |  |
| Date (Auto) | `22-11-2026` | The day the goods came back. |
| Reason (required) | `Print fault` | Why they came back. |
| If already paid | leave `Keep as advance` | Keep as advance or pay back |
| Refund From (for a refund) | leave empty | Account the refund comes from |
| Notes | leave empty | Notes |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Invoice Item | `SA-0001: PK-0001 (70.00 pcs)` | Only goods that were sold and dispatched are listed. |
| Quantity (empty = all) | `5` | 5 of the 70 pieces. |
| Return Grade | empty | Grade as it came back |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Return Amount | 4,500.00 |
| Refund | 0.00 |

After you press **Save** the message is `Saved SR-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Packed goods: PK-0001 | +5.00 pcs |
| Party Ledger | Demo Cloth Buyer | Credit 4,500.00 |

<!-- /demo -->

![Sales Return](screenshots/demo/sale_return.png)

**What else changes.** The pieces are in stock again. The buyer owes 4,500 less.

**Check it.** 5 × 900 = 4,500.

**Next.** Sell some waste.

## Exercise 4: Other Sales

**Goal.** Sell waste for cash.

**Where.** Sales > Other Sales.

**Fill the form.**

<!-- demo:other_sale -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Sale** |  |  |
| Date (Auto) | `23-11-2026` | The day of the sale. |
| Party (required) | `Demo Scrap Buyer` | Who buys the waste. |
| Delivery Address | leave empty | Where the goods go |
| **Money** |  |  |
| Discount | leave empty | Taken off the amount |
| Freight | leave empty | Freight charged |
| Other Charges | leave empty | Other charges |
| Received Now | `320` | This buyer has no credit, so take the whole amount now. |
| Into Account (if received) | `Demo Cash` | The money goes in the cash box. |
| **Transport and notes** |  |  |
| Vehicle No | leave empty | Vehicle number |
| Driver | leave empty | Driver |
| Notes | leave empty | Notes |
| **Credit limit override** (closed group: click it to open) |  |  |
| Credit Override Reason | leave empty | Why the credit limit is passed |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Item | `Waste sizing waste (8.39 lbs)` | Waste, yarn and fents are sold here. |
| Quantity (empty = all) | `8` | Pounds. |
| Rate | `40` | Price of one unit |
| Amount | 320.00 | Calculated or copied by the program. Quantity times rate |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Amount | 320.00 |
| Total | 320.00 |
| Due | 23-11-2026 |

After you press **Save** the message is `Saved OS-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Sold, awaiting dispatch: sizing waste | +8.00 Pounds |
| Stock | Waste stock: T-01 | -8.00 Pounds |
| Party Ledger | Demo Scrap Buyer | Credit 320.00 |
| Party Ledger | Demo Scrap Buyer | Debit 320.00 |
| Cash and Bank Book | Demo Cash | In 320.00 |

<!-- /demo -->

![Other Sales](screenshots/demo/other_sale.png)

**What else changes.** The program made a sale of 320 and a receipt of 320, so the buyer owes nothing.

**Check it.** The waste is still **awaiting dispatch**. Leave it like that: on page 12 you will see how the dashboard reminds you of goods that have no gatepass.

**Next.** Check the page.

## Check the page

<!-- demo:sales.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Cloth Buyer, closing balance (plus = they owe you) | **111,500.00** |
| Inventory > Cloth Stock > Grey | Your own grey cloth in stock, meters | **200.00** |
| Inventory > Cloth Stock > Packed | Packed pieces in stock | **11.00** |
| Inventory > Waste Stock and Waste Disposal | Sizing waste, Pounds | **0.39** |
| Finance > Cash and Bank Book | Demo Cash, closing balance | **100,320.00** |

<!-- /demo -->

## Next

Go to [9. Correcting stock](09-inventory.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/sales.py`, `ui/pages/operations.py`.
- Screen chapters: [Sales Invoice](../../sales/7-1-sales-invoice.md), [Dispatch Gatepass](../../sales/7-2-dispatch-gatepass.md), [Sales Return](../../sales/7-4-sales-return.md), [Other Sales](../../sales/7-6-other-sales.md).
