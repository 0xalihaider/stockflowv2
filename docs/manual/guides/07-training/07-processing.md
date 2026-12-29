# 7. Printing and Packing

A **processor** is an outside factory that prints or packs your cloth. **Fents** are short pieces that are left over. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Send for Processing

**Goal.** Send three thans to the printer.

**Where.** Processing > Send for Processing.

**Fill the form.**

<!-- demo:issue -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Issue** |  |  |
| Date (Auto) | `13-11-2026` | The day the cloth goes. |
| Process (required) | `Printing` | What is done to the cloth. |
| Processor (required) | `Demo Print House` | Who does it. |
| Expected Back | `20-11-2026` | After this date the cloth is shown as late. |
| **What to make** |  |  |
| Design | `D-101 Blue Leaf` | The design to print. Its standard rate is copied. |
| Colour Way | leave empty | Colour way of the design |
| Output Spec (packing) | leave empty | Piece length and packing asked for |
| **Charge and transport** |  |  |
| Rate (Auto) | leave empty: the program fills it | Processing rate agreed |
| Charge Basis (Auto) | leave empty: the program fills it | What the rate is charged per |
| Vehicle No | `DEMO-303` | The vehicle that takes it. |
| Driver | leave empty | Driver of the vehicle |
| Notes | leave empty | Any note about this entry |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Line 2 | Line 3 | Why |
| --- | --- | --- | --- | --- |
| Than / Lot | `TH-0001 · 100.00 m A · 30×30 / 76×68 / 63"` | `TH-0002 · 100.00 m A · 30×30 / 76×68 / 63"` | `TH-0003 · 100.00 m A · 30×30 / 76×68 / 63"` | Three grey rolls of 100 m. **Pick cloth...** adds many at once. |
| Meters (blank = all) | empty | empty | empty | Meters sent; blank sends all that is in stock |
| Stage | Grey | Grey | Grey | Calculated or copied by the program. Grey or printed cloth |
| Grade | A | A | A | Calculated or copied by the program. Grade of the cloth |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Thans | 3.00 |
| Printed Lots | 0.00 |
| Meters Sent | 300.0 |
| Expected charge, from | 8,460.00 |
| Expected charge, to | 9,000.00 |

After you press **Save** the message is `Saved PI-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | At processor: TH-0001 | +100.00 m |
| Stock | At processor: TH-0002 | +100.00 m |
| Stock | At processor: TH-0003 | +100.00 m |
| Stock | Grey cloth: TH-0001 | -100.00 m |
| Stock | Grey cloth: TH-0002 | -100.00 m |
| Stock | Grey cloth: TH-0003 | -100.00 m |

<!-- /demo -->

![Send for Processing](screenshots/demo/issue.png)

**What else changes.** Grey stock falls by 300 m. The cloth is **At processor** and still yours.

**Check it.** Processing > Stock at Processors and Reconciliation shows 300 m at Demo Print House.

**Next.** Receive it.

## Exercise 2: Receive from Processing

**Goal.** Receive the printed cloth and the bill.

**Where.** Processing > Receive from Processing.

**Fill the form.**

<!-- demo:process_receipt -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `17-11-2026` | The day it came back. |
| Against Issue (required) | `PI-0001 - Demo Print House` | Which lot of cloth this is. |
| Quality (Auto) | leave empty: the program fills it | Which cloth quality came back |
| **Output** |  |  |
| Good Output (m or pieces) | `285` | Good printed meters. |
| Rejected Output (m or pieces) | `5` | Printed, but with faults. |
| Returned Unprocessed (m) | leave empty | Meters sent back without processing |
| Fents / Cut Pieces (m) | `4` | Short cut pieces. |
| Packing Spec (pieces) | leave empty | Piece length and packing of the goods |
| Close this issue | tick the box | Nothing more will come. The missing meters become the loss. |
| **Bill** |  |  |
| Processor Bill (blank = from rate) (Auto) | leave empty: the program fills it | Processor's bill amount |
| Bill No | `DPH-77` | The number on the printer's bill. |
| Due Date (Auto) | leave empty: the program fills it | Date the bill is to be paid |
| **Claim and notes** |  |  |
| Claim from processor | leave unticked | Charge the processor for loss above the allowance |
| Claim Amount (Auto) | leave empty: the program fills it | Amount claimed by debit note |
| Notes | leave empty | Any note about this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Meters Sent | 300.0 |
| Received Before | 0.00 |
| Still at Processor | 300.00 |
| Received Now (m) | 294.00 |
| Length Loss (m) | 6.00 |
| Loss % | 2.00 |
| Bill from Rate | 8,700.00 |
| Processor Bill | 8,700.00 |
| Claim | 0.00 |

After you press **Save** the message is `Saved PR-P-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | At processor: TH-0001 | -100.00 m |
| Stock | At processor: TH-0002 | -100.00 m |
| Stock | At processor: TH-0003 | -4.00 m |
| Stock | At processor: TH-0003 | -5.00 m |
| Stock | At processor: TH-0003 | -6.00 m |
| Stock | At processor: TH-0003 | -85.00 m |
| Stock | Fents: PL-0001-F | +4.00 m |
| Stock | Printed cloth: PL-0001 | +285.00 m |
| Stock | Printed cloth: PL-0001-B | +5.00 m |
| Party Ledger | Demo Print House | Credit 8,700.00 |

<!-- /demo -->

![Receive from Processing](screenshots/demo/process_receipt.png)

**What else changes.** New lots of printed cloth and fents. You owe the printer 8,700.

**Check it.** 300 sent − 285 good − 5 rejected − 4 fents = 6 m loss, or 2 %. The bill is (285 + 5) × 30. Loss and fents are not billed.

**Next.** Pack a part of it.

## Exercise 3: In-house Packing

**Goal.** Cut 200 m into pieces of 2.5 m and pack them.

**Where.** Processing > In-house Packing.

**Fill the form.**

<!-- demo:packing -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Packing** |  |  |
| Date (Auto) | `18-11-2026` | The day of packing. |
| Packing Spec | `Suit 2.5 m` | It fills the piece length and the pieces per pack. |
| Piece Length (m) (required) | `2.5` | The length of the spec. |
| Pieces per Pack (Auto) | leave empty: the program fills it | Pieces in one pack |
| Pieces Packed (required) | `78` | Finished pieces. |
| Count the Lot in (Auto) | nothing: the program fills `Pieces` | Unit the lot is counted in |
| **Offcuts, material and notes** |  |  |
| Fents (m) | `3` | Cut ends that are kept. |
| Packing Material Cost | `390` | 78 pieces × Rs 5 for bags and labels. |
| Carton / Bale Nos | leave empty | Carton or bale numbers |
| Notes | leave empty | Any remark you want to keep |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Why |
| --- | --- | --- |
| Than / Lot | `PL-0001 · 285.00 m A · 30×30 / 76×68 / 63"` | The good printed lot. |
| Meters (blank = all) | `200` | You take only part of the lot. |
| Stage | Printed | Calculated or copied by the program. Grey or printed cloth |
| Grade | A | Calculated or copied by the program. Quality grade of the cloth |

The second list, the workers who did it:

| Column | Line 1 | Why |
| --- | --- | --- |
| Packer | `Kamal Demo` | The packer earns the rate for each piece. |
| Pieces | `78` | Must not be more than the pieces packed. |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Meters Taken | 200.0 |
| Meters Used | 195.0 |
| Loss (m) | 2.00 |

After you press **Save** the message is `Saved IP-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Fents: PK-0001-F | +3.00 m |
| Stock | Packed goods: PK-0001 | +78.00 pcs |
| Stock | Printed cloth: PL-0001 | -200.00 m |
| Worker Ledger | Kamal Demo | Earned 1,170.00 = 78.00 × 15.00 |

<!-- /demo -->

![In-house Packing](screenshots/demo/packing.png)

**What else changes.** Printed cloth became packed pieces. The packer earned 78 × 15.

**Check it.** 78 × 2.5 = 195 m used, 3 m fents, 2 m loss: together 200 m.

**Next.** Open two packs.

## Exercise 4: Unpack

**Goal.** Two bags are torn. Open them.

**Where.** Processing > Unpack / Re-process.

**Fill the form.**

<!-- demo:unpack -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Unpack** |  |  |
| Date (Auto) | `19-11-2026` | The day the pieces were opened. |
| Packed Lot (required) | `PK-0001` | The packed lot. |
| Pieces / Packs to Open (required) | `2` | How many pieces you open. |
| Reason (required) | `Torn bags` | Kept in the history. |
| Pack again now | leave unticked | Pack the cloth again in this entry |
| **Repacking** |  |  |
| New Piece Length (m) (if repacking) | leave empty | Length of one new piece in meters |
| New Pieces Packed (if repacking) | leave empty | Pieces packed again |
| Fents (m) | leave empty | Short leftover lengths, in meters |
| Packing Material Cost | leave empty | Poly bags, cartons and labels |
| Notes | leave empty | Any note about this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Meters Opened | 5.0 |
| Loss (m) | 0.00 |

After you press **Save** the message is `Saved UR-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Packed goods: PK-0001 | -2.00 pcs |
| Stock | Printed cloth: PL-0002 | +5.00 m |

<!-- /demo -->

![Unpack](screenshots/demo/unpack.png)

**What else changes.** 2 pieces became 5 m of loose printed cloth, in a new lot.

**Check it.** The packer keeps the pay for the work.

**Next.** Check the page.

## Check the page

<!-- demo:processing.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Cloth Stock > Grey | Grey cloth in stock, meters | **400.00** |
| Inventory > Cloth Stock > Printed | Printed cloth in stock, meters | **95.00** |
| Inventory > Cloth Stock > Packed | Packed pieces in stock | **76.00** |
| Inventory > Cloth Stock > Fents | Fents in stock, meters | **7.00** |
| Finance > Party Ledger | Demo Print House, closing balance | **-8,700.00** |
| Workers and Payroll > Worker Ledger | Kamal Demo | **1,170.00** |

<!-- /demo -->

## Next

Go to [8. Selling](08-sales.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/processing.py`, `packing.py`, `unpack.py`.
- Screen chapters: [Send for Processing](../../processing/5-1-send-for-processing.md), [Receive from Processing](../../processing/5-2-receive-from-processing.md), [In-house Packing](../../processing/5-3-in-house-packing.md), [Unpack](../../processing/5-4-unpack-re-process.md).
