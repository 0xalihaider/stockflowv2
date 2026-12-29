# 9. Correcting Stock

Stock changes only through entries. When the store and the program do not agree, you make an entry that says why. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Than Tools: split a roll

**Goal.** Cut one than into two.

**Where.** Inventory > Than Tools.

**Fill the form.**

<!-- demo:tool -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Than** |  |  |
| Date (Auto) | `24-11-2026` | The day you cut the roll. |
| Tool (required) | `Split` | Cut one roll into smaller rolls. |
| Than (required) | `TH-0007 A` | The roll. Only rolls in stock are listed. |
| New Grade (regrade) | leave empty | Grade after re-inspection |
| Cut Loss (split) | `1` | One meter was lost in cutting. |
| Reason (required) | `Buyer wants 60 m` | Kept in the history. |

The lines (press **Add line** for each one, then type in the cells):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Piece Meters (split) | `60` | `39` | Pieces plus cut loss must add up to the roll: 60 + 39 + 1 = 100. |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Meters | 100.0 |
| Grade Before | A |

After you press **Save** the message is `Saved TT-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Grey cloth: TH-0007 | -100.00 m |
| Stock | Grey cloth: TH-0007-1 | +60.00 m |
| Stock | Grey cloth: TH-0007-2 | +39.00 m |

<!-- /demo -->

![Than Tools: split a roll](screenshots/demo/tool.png)

**What else changes.** `TH-0007` is replaced by two smaller thans. One meter is gone.

**Check it.** Inventory > Cloth Stock shows a 60 m and a 39 m than.

**Next.** Use tana yarn as bana.

## Exercise 2: Yarn Use Change

**Goal.** Move yarn from the Tana store to the Bana store.

**Where.** Inventory > Yarn Use Change.

**Fill the form.**

<!-- demo:use_change -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Change of use** |  |  |
| Date (Auto) | `24-11-2026` | The day you moved the yarn. |
| Lot (required) | `T-01 (Tana)` | The tana lot. |
| Move to (required) | `Bana store` | It will be used as weft. |
| Quantity (Pounds) (required) | `20` | How much you move. |
| Reason (required) | `Too little bana yarn` | Kept in the history. |

After you press **Save** the message is `Saved YU-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: T-01 | +20.00 Pounds |
| Stock | Tana store: T-01 | -20.00 Pounds |

<!-- /demo -->

![Yarn Use Change](screenshots/demo/use_change.png)

**What else changes.** The lot is now in two stores. Its value does not change.

**Check it.** Yarn Stock shows both parts of T-01.

**Next.** Count the store.

## Exercise 3: Stock Adjustment

**Goal.** You counted lot B-01 and found less.

**Where.** Inventory > Stock Adjustment.

**Fill the form.**

<!-- demo:adjust -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Count** |  |  |
| Date (Auto) | `24-11-2026` | The day you counted. |
| Stock Place (required) | `Bana store` | Where you counted. |
| Lot | `B-01 (Bana)` | What you counted. |
| Counted Quantity (required) | `287` | What is really there. The program works out the difference. |
| Reason (required) | `Monthly count` | Kept in the history. |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| System Quantity | 289.00 |
| Difference | -2.00 |

After you press **Save** the message is `Saved ADJ-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Bana store: B-01 | -2.00 Pounds |

<!-- /demo -->

![Stock Adjustment](screenshots/demo/adjust.png)

**What else changes.** You type what you **counted**, not the difference. No money moves.

**Check it.** Inventory > Stock Movement History shows the difference with your reason.

**Next.** Throw waste away.

## Exercise 4: Waste Disposal

**Goal.** Write off 3 Pounds of waste.

**Where.** Inventory > Waste Stock and Waste Disposal, tab **Disposal**.

**Fill the form.**

<!-- demo:disposal -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Waste** |  |  |
| Date (Auto) | `24-11-2026` | The day it left. |
| Waste Type (required) | `Bana` | Which waste. |
| Owner | `Own` | Your own waste, not the client's. |
| Quantity (Pounds) (required) | `3` | How much. |
| Action (required) | `Write off` | It has no value and is thrown away. |
| **Details** |  |  |
| Receiver or Buyer (sell, give or return) | leave empty | Who receives it |
| Rate per Pound (Sell) (for Sell) | leave empty | Price per Pound when the waste is sold |
| Reuse into Lot (for Reuse) | leave empty | Bana lot it goes into |
| Reason (give away, write off) | `Dirty yarn` | Needed for a write off. |
| Notes | leave empty | Any note about this entry |

After you press **Save** the message is `Saved WD-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Stock | Waste stock: B-01 | -3.00 Pounds |

<!-- /demo -->

![Waste Disposal](screenshots/demo/disposal.png)

**What else changes.** Waste stock falls.

**Check it.** 0.40 of your own and 0.66 of the client's waste are left: 1.06 after rounding.

**Next.** Check the page.

## Check the page

<!-- demo:inventory.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Inventory > Cloth Stock > Grey | Your own grey cloth in stock, meters | **199.00** |
| Inventory > Yarn Stock | T-01, Tana store | **135.00** |
| Inventory > Yarn Stock | T-01, Bana store | **20.00** |
| Inventory > Yarn Stock | B-01, Bana store | **287.00** |
| Inventory > Waste Stock and Waste Disposal | Bana waste, your own and the client's, Pounds | **1.06** |

<!-- /demo -->

Open **Inventory > Stock Summary** to see all places on one page:

![Stock Summary at the end of the course](screenshots/demo/stock_summary.png)

## Next

Go to [10. Money](10-money.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- `src/stockflow/services/ops/than_tools.py`, `inventory.py`, `waste.py`.
- Screen chapters: [Than Tools](../../inventory/6-6-than-tools.md), [Yarn Use Change](../../inventory/6-7-yarn-use-change.md), [Stock Adjustment](../../inventory/6-8-stock-adjustment.md), [Waste](../../inventory/6-5-waste-stock-and-waste-disposal.md).
