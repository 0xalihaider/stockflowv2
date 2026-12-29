# 3. Buy Yarn

A **bora** is a bag of yarn, usually 100 Pounds. A **lot** is one batch of yarn from one bill; the program follows each lot by its number. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Bora Entry

**Goal.** Record 10 bags of yarn, half for tana and half for bana, and pay a part of the bill at once.

**Where.** Operations > Bora Entry. Press **New**.

**Fill the form.**

<!-- demo:bora -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Purchase** |  |  |
| Date (Auto) | `02-11-2026` | The day the yarn came. New forms start with today, so change it. |
| Supplier (required) | `Demo Yarn Traders` | Who sent the yarn. The bill goes on this ledger. |
| Owner | leave `Own` | Whose goods these are: our own or a job-work client's |
| Job Work Order | leave empty | Job Work Order this entry belongs to |
| Invoice No | `DYT-501` | The number on the supplier's paper. |
| **Payment and transport** |  |  |
| Paid Now | `35000` | Money given to the supplier today. |
| Paid From (if paid now) | `Demo Bank` | The account the money leaves. |
| Vehicle No | `DEMO-101` | Information for the gate. |
| Driver Name | leave empty | Name of the vehicle driver |
| Claim from supplier | leave unticked | Claim the short weight from the supplier |
| Notes | leave empty | Any remark you want to keep |
| **Driver phone and credit days** (closed group: click it to open) |  |  |
| Driver Phone | leave empty | Driver's phone number |
| Credit Days | leave empty | Days allowed to pay this bill |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Yarn Type | `Cotton` | `Cotton` | Material of the yarn |
| Count | `30` | `30` | Yarn thickness; higher = finer |
| Use | `Tana` | `Bana` | Tana goes to the Tana store, Bana to the Bana store. |
| Lot No | `T-01` | `B-01` | Your name for this batch. It must be new. |
| Bags | `5` | `5` | Yarn bag, usually 100 Pounds |
| Pounds/Bag | `100` | `100` | Weight of one bag in Pounds |
| Total Pounds | 500.00 | 500.00 | Calculated or copied by the program. Weight the supplier charges for |
| Weighed Pounds | empty | empty | Leave it empty when your scale agrees with the bill. |
| Short / Excess | 0.00 | 0.00 | Calculated or copied by the program. Difference from the billed weight; minus means short |
| Rate per 10 Pounds | `3500` | `3200` | Yarn is priced per 10 Pounds. Rate per Bag and Amount follow. |
| Rate per Bag | leave 35,000.00 | leave 32,000.00 | Price of one bag |
| Amount | leave 175,000.00 | leave 160,000.00 | Amount of this line |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Total Bags | 10.00 |
| Total Weight (Pounds) | 1,000.00 |
| Short / Excess (Pounds) | 0.00 |
| Bill Amount | 335,000.00 |
| Claim | 0.00 |
| Due Date | 02-12-2026 |

After you press **Save** the message is `Saved BE-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: B-01 | +500.00 Pounds |
| Stock | Tana store: T-01 | +500.00 Pounds |
| Party Ledger | Demo Yarn Traders | Credit 335,000.00 |
| Party Ledger | Demo Yarn Traders | Debit 35,000.00 |
| Cash and Bank Book | Demo Bank | Out 35,000.00 |

<!-- /demo -->

![Bora Entry](screenshots/demo/bora.png)

**What else changes.** Yarn Stock, Party Ledger, Payables, Cash and Bank Book. The part payment became its own entry, `PAY-0001`.

**Check it.** Finance > Party Ledger, Demo Yarn Traders: 335,000 minus 35,000 leaves 300,000 to pay.

**Next.** Send bad yarn back.

## Exercise 2: Yarn Purchase Return

**Goal.** 50 Pounds of bana are weak and go back.

**Where.** Operations > Yarn Purchase Return.

**Fill the form.**

<!-- demo:yarn_return -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Return** |  |  |
| Date (Auto) | `03-11-2026` | The day the yarn goes back. |
| Supplier | `Demo Yarn Traders` | Choose the supplier first; the next list then shows only their entries. |
| Against Bora Entry (required) | `BE-0001 02-11-2026` | The purchase you are returning from. |
| Lot (required) | `B-01 Cotton 30s (500.00 Pounds)` | Only lots of that entry with yarn left are listed. |
| Bags Returned | leave empty | Number of bags returned |
| Pounds Returned (Auto) | `50` | Half a bag goes back, so type Pounds, not bags. |
| Reason (required) | `Weak yarn` | Printed on the return challan. |
| **Transport** |  |  |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |
| Driver | leave empty | Name of the vehicle driver |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Weight Returned (Pounds) | 50.00 |
| Rate per Pound | 320.00 |
| Return Amount | 16,000.00 |

After you press **Save** the message is `Saved YR-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: B-01 | -50.00 Pounds |
| Party Ledger | Demo Yarn Traders | Debit 16,000.00 |

<!-- /demo -->

![Yarn Purchase Return](screenshots/demo/yarn_return.png)

**What else changes.** Bana stock falls. The bill falls by the same value, so you owe less.

**Check it.** You can press **Print challan** for the driver.

**Next.** Check the whole page.

## Check the page

<!-- demo:purchase.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Yarn Stock | T-01, Tana store | **500.00** |
| Inventory > Yarn Stock | B-01, Bana store | **450.00** |
| Finance > Party Ledger | Demo Yarn Traders, closing balance (minus = you owe them) | **-284,000.00** |
| Finance > Cash and Bank Book | Demo Bank, closing balance | **965,000.00** |

<!-- /demo -->

## Next

Go to [4. Sizing and beams](04-sizing.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/purchase.py`, `purchase_return.py`.
- Screen chapters: [Bora Entry](../../operations/4-1-bora-entry.md), [Yarn Purchase Return](../../operations/4-2-yarn-purchase-return.md).
