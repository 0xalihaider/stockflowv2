# Adjustments and opening stock

## Stock Adjustment

Use it when a physical count differs from the book. By default only the Owner can save one.
Screen: [Stock Adjustment](../../inventory/6-8-stock-adjustment.md).

**Formula:** difference = counted − system. The difference is posted as one movement.

Example (DEMO DATA): system 397.5, counted 390 → **−7.5** Pounds.

| You can adjust | You cannot adjust |
|---|---|
| Tana store, bana store, grey cloth, printed, packed, fents, waste (sizing, bana, beam ends), cloth at a processor | Yarn at sizing, beams, on loom, bana on loom, goods awaiting dispatch |

For the second group, correct the entry that made the figure. Yarn at sizing, for example, is corrected in the Sizing Output.

Steps:

1. Finish the sync and enter all open papers. Most differences go away here.
2. Count, and write the count with the lot number.
3. Look at the movements of the lot for a wrong entry. If you find one, correct that entry and stop.
4. Only then save the adjustment, with a reason.

An adjustment changes stock only. It makes no expense and no ledger line, although yarn or cloth is gone.

Cloth at a processor: an issue that is closed cannot be adjusted. An adjustment cannot be edited or cancelled after a later
receipt of that issue.

## Yarn Use Change

Moves Pounds of one lot between the tana store and the bana store. The total stays the same, the cost stays the same.
Screen: [Yarn Use Change](../../inventory/6-7-yarn-use-change.md).

## Than Tools

| Tool | Stock | Pay |
|---|---|---|
| Regrade | Meters stay, the grade changes | The weaver gets the difference between the two grade rates |
| Split | One than becomes two or more. Pieces + cut loss must equal the than | No change |
| Mark as Fent | The than becomes a fent lot | No change |

Screen: [Than Tools](../../inventory/6-6-than-tools.md).

## Waste Disposal

| Action | What happens |
|---|---|
| Sell | An Other Sale with a bill is made in the same save |
| Reuse | Pounds go into a bana lot |
| Give away, write off | The waste leaves. A reason is needed |
| Return to client | For client waste |

Cancel the Other Sale and the disposal is cancelled too. This was checked: the waste came back.

## Opening Stock

Opening stock is what you have on the day you start. Only the Owner enters it.
Screen: [Opening Stock](../../inventory/6-9-opening-stock.md).

| What | Fields that matter | Goes to |
|---|---|---|
| Yarn | Lot, count, use, Pounds, cost per Pound | Tana or bana store |
| Beams | Beam number, quality, length | Beams ready |
| Grey cloth | Than, meters, grade, cost per meter | Grey cloth |
| Printed, packed, fents | Lot, quantity, cost per unit | The same stage |
| Waste | Type, Pounds | Waste, our own only |
| Parties, accounts, workers | Opening balance and date on their own records | The ledgers |

Rules:

- **It closes when the first month is locked**, or when the Owner closes it in Settings.
- Enter the cost. Stock with cost 0 makes a wrong cost sheet and profit.
- A beam that is already on a loom: enter it as ready, then make a Beam Loading. Cloth already at a processor: enter it as
  grey, then make a Send for Processing.

Example (DEMO DATA): 1,000 Pounds at 290 and 100 m of grey cloth at 180 give a stock value of 290,000 and 18,000.

!!! danger "Known defect: opening tana yarn cannot be sent to sizing"
    In the source checked for this guide, a Sizing Input that uses a lot from **Opening Yarn** fails with an internal error
    (`TypeError: conversion from NoneType to Decimal is not supported`), even when the weight is typed. The opening lot has
    no "Pounds per bag" and the Sizing Input always reads it. This was seen by saving the entries directly, not on the
    screen. Until it is repaired, test this step with your own version before you go live. Do not work around it with
    invented purchases; ask the developer.

## Starting day checklist

1. Choose the first day of a month.
2. Enter masters: parties, qualities, looms, accounts, workers, with their opening balances.
3. Enter opening stock by type.
4. Compare every place on Stock Summary with your count sheet.
5. Compare *Party Balances*, *Cash and Bank* and *Worker Balances* with your old books.
6. Run the [Integrity Check](5-integrity-checks.md).
7. Only then start daily work, and do not lock the first month before all opening stock is in.

## Source and verification

- `services/ops/inventory.py`: `StockAdjustment`; `services/ops/than_tools.py`; `services/ops/waste.py`;
  `services/ops/opening.py`; `services/ops/sizing.py`: `_lots`.
- **Verified:** adjustment and its cancel, use change, all three than tools, write off, reuse, sell, opening yarn, beams,
  grey cloth, printed lot and waste, and the defect above, were run. **Read in the source:** give away, return to client and
  regrade pay.
