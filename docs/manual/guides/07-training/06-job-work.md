# 6. Job Work

**Job work** means that a client sends yarn or beams, you weave the cloth, and the client pays only for the weaving. The goods stay the client's. The program keeps them apart from yours. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: the order

**Goal.** Record what the client wants and your fee.

**Where.** Operations > Job Work Orders.

**Fill the form.**

<!-- demo:job_order -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Order** |  |  |
| Date (Auto) | `08-11-2026` | The day the client gave the order. |
| Client (required) | `Demo Job Client` | Only parties with the role Job Work Client are listed. |
| Quality (required) | `20×20 / 60×60 / 63"` | The cloth the client wants. |
| Meters Ordered (required) | `100` | How much cloth. |
| **Terms** |  |  |
| Conversion Rate (required) | `0.45` | Your fee for one pick in one meter. |
| Basis (Auto) | nothing: the program fills `Per pick per meter` | Whether the fee is per pick or per meter |
| Allowed Wastage % (Auto) | leave empty: the program fills it | Yarn wastage the client allows |
| Processing by us allowed? | leave unticked | Whether we may print or pack this client's cloth |
| Closed | leave unticked | Tick when the order is finished |
| Notes | leave empty | Any remark you want to keep |

After you press **Save** the message is `Saved JW-001`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

![the order](screenshots/demo/job_order.png)

**What else changes.** Nothing yet. An order is only a plan.

**Check it.** The fee is per pick. A **pick** is one bana thread across the cloth.

**Next.** Receive the client's goods.

## Exercise 2: the client's yarn and beam

**Goal.** Receive one bag of bana and one beam that belong to the client.

**Where.** Operations > Bora Entry.

**Fill the form.**

<!-- demo:client_yarn -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Purchase** |  |  |
| Date (Auto) | `08-11-2026` | The day the client's yarn came. |
| Supplier (required) | `Demo Job Client` | The client, not a supplier. |
| Owner | `Client (job work)` | The yarn stays theirs. It gets no bill and no value in your books. |
| Job Work Order | `JW-001 - Demo Job Client` | The order it is for. |
| Invoice No | leave empty | Supplier's own bill or challan number |
| **Payment and transport** |  |  |
| Paid Now | leave empty | Money paid at the time of entry |
| Paid From (if paid now) | leave empty | Cash or bank account that paid |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |
| Driver Name | leave empty | Name of the vehicle driver |
| Claim from supplier | leave unticked | Claim the short weight from the supplier |
| Notes | leave empty | Any remark you want to keep |
| **Driver phone and credit days** (closed group: click it to open) |  |  |
| Driver Phone | leave empty | Driver's phone number |
| Credit Days | leave empty | Days allowed to pay this bill |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Yarn Type | `Cotton` | Material of the yarn |
| Count | `20` | Yarn thickness; higher = finer |
| Use | `Bana` | Whether the yarn is for tana or bana |
| Lot No | `C-B1` | One batch of yarn from one bill |
| Bags | `1` | Yarn bag, usually 100 Pounds |
| Pounds/Bag | `100` | Weight of one bag in Pounds |
| Total Pounds | 100.00 | Calculated or copied by the program. Weight the supplier charges for |
| Weighed Pounds | empty | Weight found on our scale |
| Short / Excess | 0.00 | Calculated or copied by the program. Difference from the billed weight; minus means short |
| Rate per 10 Pounds | leave 0.00 | Leave it empty: you do not buy this yarn. |
| Rate per Bag | leave 0.00 | Price of one bag |
| Amount | leave 0.00 | Amount of this line |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Total Bags | 1.00 |
| Total Weight (Pounds) | 100.00 |
| Short / Excess (Pounds) | 0.00 |
| Bill Amount | 0.00 |
| Claim | 0.00 |
| Due Date | 23-11-2026 |

After you press **Save** the message is `Saved BE-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: C-B1 | +100.00 Pounds |

<!-- /demo -->

Then Operations > Direct Beam Receipt:

<!-- demo:client_beam -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `08-11-2026` | The day the client's beam came. |
| From Party (required) | `Demo Job Client` | The client who sent it. |
| Owner (Auto) | `Client (job work)` | The beam stays theirs. |
| Job Work Order | `JW-001 - Demo Job Client` | The order it is for. |
| Quality (required) | `20×20 / 60×60 / 63"` | The cloth of the order. |
| **Price and transport** |  |  |
| Rate per beam | leave empty | Price of one bought beam |
| Amount (Auto) | leave empty: the program fills it | Supplier bill for bought beams |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |
| Driver | leave empty | Name of the vehicle driver |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Beam No | `C-01` | Roller holding sized tana |
| Ends | `3780` | Tana threads; per inch |
| Length (m) | `108` | Tana length on the beam, in meters |
| Count | `20` | Yarn thickness; higher = finer |
| Weight (Pounds) | `30` | Weight of sized yarn on the beam, in Pounds |
| Yarn in Beam | 26.57 | Calculated or copied by the program. Raw yarn in the beam, without size |
| Pick-up % | 12.89 | Calculated or copied by the program. Weight added by size |

After you press **Save** the message is `Saved DB-002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Beams ready: C-01 | +1.00 beam |

<!-- /demo -->

**What else changes.** The stock has an owner now. There is no bill, because you did not buy.

**Check it.** Inventory > Yarn Stock shows lot C-B1 with the client as owner.

**Next.** Weave it.

## Exercise 3: weave for the client

**Goal.** Weave 100 m on loom L-02.

1. Operations > Loom Status Board, tab **Loom Status**. The power is back:

<!-- demo:loom_running -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loom status** |  |  |
| Date (Auto) | `13-11-2026` | The day the loom was ready again. |
| Time (required) | `06:00` | The time. |
| Loom (required) | `L-02` | The loom that stopped on 12 November. |
| Status (required) | `Running` | It works again. A Running loom needs no reason. |
| Reason (not for Running) (if not Running) | leave empty | Why the loom stopped |
| Notes | leave empty | Any remark you want to keep |

After you press **Save** the message is `Saved LS-0002`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

2. Operations > Beam Loading:

<!-- demo:load3 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Loading** |  |  |
| Date (Auto) | `13-11-2026` | The day the beam was put on the loom. |
| Loom (required) | `L-02` | Only looms with room for a beam are listed. |
| Beam (required) | `C-01 (108 m, client)` | Only Ready beams are listed. |
| Fitter (Knotter) | `Yusuf Demo` | The fitter earns the rate for one beam. |
| **Weavers** |  |  |
| Weavers by shift (Auto) | nothing: the program fills `Morning: Tariq Demo` | Weaver of each shift for this beam |

After you press **Save** the message is `Saved BL-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Beams ready: C-01 | -1.00 beam |
| Stock | On loom (tana, meters): C-01 | +108.00 m |
| Worker Ledger | Yusuf Demo | Earned 500.00 = 1.00 × 500.00 |

<!-- /demo -->

3. Operations > Daily Production, **Shift grid**, three mornings. Only the client's own yarn can be chosen:

<!-- demo:shifts3 -->

| Date | Shift | Loom | Beam | Weaver | Meters | Bana Lot | Bana Pounds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 13-11-2026 | Morning | L-02 | C-01 | Tariq Demo | 34.00 | C-B1 (100.00 Pounds) | 9.00 |
| 14-11-2026 | Morning | L-02 | C-01 | Tariq Demo | 33.00 | C-B1 (91.00 Pounds) | 9.00 |
| 15-11-2026 | Morning | L-02 | C-01 | Tariq Demo | 33.00 | C-B1 (82.00 Pounds) | 8.50 |

<!-- /demo -->

4. Operations > Doffing:

<!-- demo:than8 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `15-11-2026` | The day the roll was cut off the loom. |
| Loom (required) | `L-02` | Only looms with a beam are listed. |
| Beam (two-beam loom) | leave empty | Roller holding sized tana |
| Meters (required) | `100` | Length of the roll. |
| Grade (Auto) | `A` | A is good cloth. The grade can change the pay rate and the sale rate. |
| Weight (kg) | leave empty | Weight of the than in kg |
| Fault Notes | leave empty | Faults seen in the cloth |
| **Weaver shares** |  |  |
| Split Method (Auto) | nothing: the program fills `By shift meters` | How the than is shared between weavers |
| **Than that crosses a beam change** (closed group: click it to open) |  |  |
| Previous beam (than crosses a beam change) | leave empty | Earlier beam, if this than began on it |
| Meters from previous beam | leave empty | Meters of this than woven from the earlier beam |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Shares | Tariq Demo 100% |

Under the form: `Tariq Demo: 100.00 m × 12.00 = 1,200.00`

After you press **Save** the message is `Saved TH-0008`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0008 | +100.00 m |
| Stock | On loom (bana): C-01 | -25.84 Pounds |
| Worker Ledger | Tariq Demo | Earned 1,200.00 = 100.00 × 12.00 |

<!-- /demo -->

5. Operations > Beam Loading, entry `BL-0003`, **Beam Finished**. Answer as before.

<!-- demo:finish3 -->

The message is `Beam finished`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | On loom (bana): C-01 | -0.66 Pounds |
| Stock | Waste stock: C-B1 | +0.66 Pounds |

<!-- /demo -->

**What else changes.** Tariq and Yusuf earned money. Your workers are paid by you, also for job work.

**Next.** Deliver the cloth.

## Exercise 4: Job Work Delivery

**Goal.** Hand over the cloth and bill your fee.

**Where.** Sales > Job Work Delivery and Conversion Bill.

**Fill the form.**

<!-- demo:job_delivery -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Delivery** |  |  |
| Date (Auto) | `16-11-2026` | The day the client's cloth leaves. |
| Job Work Order (required) | `JW-001` | The order you are finishing. |
| Processing Charges (Auto) | leave empty: the program fills it | Printing or packing charges added |
| Credit Days (Auto) | leave empty: the program fills it | Days the client has to pay |
| Vehicle No | `DEMO-202` | The vehicle that takes it. |
| Notes | leave empty | Any remark you want to keep |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Than or Lot | `TH-0008` | Only the client's cloth is listed. |
| Meters | 100.00 | Calculated or copied by the program. Meters delivered |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Meters | 100.0 |
| Picks | 6,000.00 |
| Rate | 0.45 |
| Amount | 2,700.00 |
| Due | 01-12-2026 |

After you press **Save** the message is `Saved JD-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0008 | -100.00 m |
| Stock | Sold, awaiting dispatch: TH-0008 | +100.00 m |
| Party Ledger | Demo Job Client | Debit 2,700.00 |

<!-- /demo -->

![Job Work Delivery](screenshots/demo/job_delivery.png)

Sales > Dispatch Gatepass, tab **Gatepass**:

<!-- demo:gatepass_job -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Vehicle** |  |  |
| Date (Auto) | `16-11-2026` | The day the cloth leaves. |
| Vehicle No (required) | `DEMO-202` | The client's vehicle. |
| Driver | leave empty | Driver |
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
| Item Waiting | `JD-001: everything waiting` | Everything of this delivery. |
| Quantity (empty = all) | empty | How much; empty means all of it |

After you press **Save** the message is `Saved GP-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Sold, awaiting dispatch: TH-0008 | -100.00 m |

<!-- /demo -->

**What else changes.** The client owes you 6,000 picks × 0.45 = 2,700.

**Check it.** The cloth is now **Sold, awaiting dispatch**. It may not leave without a gatepass.

**Next.** Make the gatepass.

## Exercise 5: return the rest of the yarn

**Goal.** Give the unused yarn back.

**Where.** Operations > Job Work Orders. Click order `JW-001` in the list, press **Edit**, then press **Return yarn to client**.

**Fill the form.**

<!-- demo:client_return -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Return to client** |  |  |
| Date (Auto) | `17-11-2026` | The day the client takes the yarn back. |
| Job Work Order (required) | `JW-001 - Demo Job Client` | The order the yarn came for. |
| Lot (required) | `C-B1 (Bana, 73.50 Pounds)` | The client's lot. |
| Pounds Returned (required) | `73.5` | All that is left in the store. |
| Reason | `Order finished` | Why it goes back. |
| Vehicle No | leave empty | Vehicle that carries the yarn |

After you press **Save** the message is `Saved CYR-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: C-B1 | -73.50 Pounds |

<!-- /demo -->

**What else changes.** The client's yarn leaves your store.

**Check it.** The order adds up what came and what went. Open it again and read the text under the form:

<!-- demo:job_reconciliation -->

`Received 126.57 Pounds = in cloth 52.41 (100.00 m) + returned 73.50 + held 0.00 + wastage 0.66 (0.5%)`

<!-- /demo -->

**Next.** Check the page.

## Check the page

<!-- demo:job.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Job Client, closing balance (plus = they owe you) | **2,700.00** |
| Inventory > Yarn Stock | C-B1, Bana store | **0.00** |
| Workers and Payroll > Worker Ledger | Tariq Demo | **1,200.00** |

<!-- /demo -->

## Next

Go to [7. Printing and packing](07-processing.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/client_return.py`, `ui/pages/operations.py` (`JobOrderPage`, `ClientReturnPage`).
- Screen chapters: [Job Work Orders](../../operations/4-10-job-work-orders.md), [Job Work Delivery](../../sales/7-5-job-work-delivery-and-conversion-bill.md).
