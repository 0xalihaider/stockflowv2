# 4. Sizing and Beams

**Sizing** covers tana yarn with a kind of glue (size) so that it does not break on the loom. The sizing unit winds it on a big roller, the **beam**. A beam holds the tana threads for many rolls of cloth. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Sizing Input

**Goal.** Send 4 bags of tana and order 3 beams.

**Where.** Operations > Sizing Input.

**Fill the form.**

<!-- demo:sizing_input -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Order** |  |  |
| Date (Auto) | `04-11-2026` | The day the yarn leaves. |
| Sizing Party (required) | `Demo Sizing Works` | The sizing unit. Its rate per beam is copied. |
| Quality (required) | `30×30 / 76×68 / 63"` | The cloth the beams are for. It gives the number of ends. |
| Job Work Order | leave empty | Job Work Order this entry belongs to |
| **Beams and rate** |  |  |
| Total Ends (Auto) | leave empty: the program fills it | Tana threads; per inch |
| Beam Length (m) (required) | `540` | Tana meters on one beam. |
| No. of Beams (required) | `3` | How many beams you ordered. |
| Sizing Rate (Auto) | leave empty: the program fills it | Sizing charge per beam or per Pound |
| Rate Basis (Auto) | nothing: the program fills `Per beam` | Whether the rate is per beam or per Pound |
| **Transport** |  |  |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |
| Driver | leave empty | Name of the vehicle driver |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Yarn Lot | `T-01 (500.00 Pounds)` | The tana lot you send. |
| Bags Sent | `4` | 4 bags of 100 Pounds. |
| Weight (Pounds, part bags) | empty | Yarn sent, in Pounds |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Count | 30 |
| Yarn Type | Cotton |
| Owner | own |
| Total Bags | 4.00 |
| Total Weight (Pounds) | 400.00 |
| Yarn Needed (Pounds) | 336.61 |
| Spare (Pounds) | 63.39 |
| Expected Cloth per Beam (m) | 500.00 |
| Expected Bill | 18,000.00 |

After you press **Save** the message is `Saved SI-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | At sizing: T-01 | +400.00 Pounds |
| Stock | Tana store: T-01 | -400.00 Pounds |

<!-- /demo -->

![Sizing Input](screenshots/demo/sizing_input.png)

**What else changes.** The yarn moves from the Tana store to **At sizing**. It is still yours.

**Check it.** The form says that 336.61 Pounds are needed. You send 400, so about 63 should come back or be wasted.

**Next.** Receive the beams.

## Exercise 2: Sizing Output

**Goal.** Receive the 3 beams, the unused yarn and the bill.

**Where.** Operations > Sizing Output, tab **From sizing**.

**Fill the form.**

<!-- demo:sizing_output -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `06-11-2026` | The day the beams came back. |
| Sizing Input (required) | `SI-001 - Demo Sizing Works` | Which sizing order this belongs to. |
| Returned Yarn (Pounds) | `55` | Yarn the sizing unit did not use and gave back. |
| Close Sizing Input? (Auto) | nothing: the program fills `ticked` | Tick when nothing more will come back |
| **Bill** |  |  |
| Sizing Bill (Auto) | leave empty: the program fills it | Sizing factory's bill amount |
| Due Date (Auto) | leave empty: the program fills it | Last date to pay |
| **Shortage and transport** |  |  |
| Claim unreturned yarn | leave unticked | Claim the missing yarn from the sizing factory |
| Claim Amount (Auto) | leave empty: the program fills it | Amount claimed for missing yarn |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Line 2 | Line 3 | Why |
| --- | --- | --- | --- | --- |
| Beam No | `BM-01` | `BM-02` | `BM-03` | The number chalked on the beam. It must be new. |
| Ends | `4788` | `4788` | `4788` | Tana threads; per inch |
| Length (m) | `540` | `540` | `540` | Tana length on the beam, in meters |
| Weight (Pounds) | `125` | `125` | `125` | Weight with size on it, so more than the yarn in it. |
| Yarn in Beam | 112.20 | 112.20 | 112.20 | Calculated or copied by the program. Raw yarn in the beam, without size |
| Pick-up % | 11.40 | 11.40 | 11.40 | Calculated or copied by the program. Weight added by size |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Wastage (Pounds) | 8.39 |
| Wastage % | 2.10 |
| Expected Bill | 18,000.00 |
| Claim | 0.00 |
| Due Date | 21-11-2026 |

After you press **Save** the message is `Saved SO-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | At sizing: T-01 | -400.00 Pounds |
| Stock | Beams ready: BM-01 | +1.00 beam |
| Stock | Beams ready: BM-02 | +1.00 beam |
| Stock | Beams ready: BM-03 | +1.00 beam |
| Stock | Tana store: T-01 | +55.00 Pounds |
| Stock | Waste stock: T-01 | +8.39 Pounds |
| Party Ledger | Demo Sizing Works | Credit 18,000.00 |

<!-- /demo -->

![Sizing Output](screenshots/demo/sizing_output.png)

**What else changes.** Three beams are Ready. The missing yarn became waste. The bill of 3 × 6,000 is on the ledger.

**Check it.** 400 sent − 336.61 in beams − 55 returned = 8.39 Pounds waste, or 2.10 %. Up to 3 % gives no alert.

**Next.** Buy one ready beam.

## Exercise 3: Direct Beam Receipt

**Goal.** Buy a beam that is already sized.

**Where.** Operations > Direct Beam Receipt.

**Fill the form.**

<!-- demo:direct_beam -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `07-11-2026` | The day the beam came. |
| From Party (required) | `Demo Sizing Works` | Who sold you the ready beam. |
| Owner (Auto) | `Own (bought)` | You bought it, so it is yours. |
| Job Work Order | leave empty | Job Work Order this entry belongs to |
| Quality (required) | `30×30 / 76×68 / 63"` | The cloth it is for. |
| **Price and transport** |  |  |
| Rate per beam | `15000` | Price of one beam. |
| Amount (Auto) | leave empty: the program fills it | Supplier bill for bought beams |
| Vehicle No | leave empty | Number of the vehicle that carried the goods |
| Driver | leave empty | Name of the vehicle driver |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Beam No | `DB-01` | Roller holding sized tana |
| Ends | `4788` | Tana threads; per inch |
| Length (m) | `216` | Tana length on the beam, in meters |
| Count | `30` | Yarn thickness; higher = finer |
| Weight (Pounds) | `50` | Weight of sized yarn on the beam, in Pounds |
| Yarn in Beam | 44.88 | Calculated or copied by the program. Raw yarn in the beam, without size |
| Pick-up % | 11.40 | Calculated or copied by the program. Weight added by size |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Bill Amount | 15,000.00 |
| Due Date | 22-11-2026 |

After you press **Save** the message is `Saved DB-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Beams ready: DB-01 | +1.00 beam |
| Party Ledger | Demo Sizing Works | Credit 15,000.00 |

<!-- /demo -->

![Direct Beam Receipt](screenshots/demo/direct_beam.png)

**What else changes.** One more beam is Ready, and you owe its price.

**Check it.** The beam stays in stock for the whole course. You will see it in the reports.

**Next.** Check the page.

## Check the page

<!-- demo:sizing.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Yarn Stock | T-01, Tana store | **155.00** |
| Inventory > Waste Stock and Waste Disposal | Sizing waste, Pounds | **8.39** |
| Inventory > Beam Stock | Beams with status Ready | **4.00** |
| Finance > Party Ledger | Demo Sizing Works, closing balance | **-33,000.00** |

<!-- /demo -->

## Next

Go to [5. Weaving](05-weaving.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/sizing.py` and the settings `sizing wastage alert` (3 %).
- Screen chapters: [Sizing Input](../../operations/4-3-sizing-input.md), [Sizing Output](../../operations/4-4-sizing-output.md), [Direct Beam Receipt](../../operations/4-5-direct-beam-receipt.md).
