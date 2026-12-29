# What each entry does to stock

A plus is goods in, a minus is goods out. The figures are DEMO DATA from saved entries.

## Yarn and beams

| Entry | Movement | Demo figures |
|---|---|---|
| Bora Entry | + tana store or bana store, by the **weighed** Pounds | +500 tana, +500 bana |
| Yarn Purchase Return | − the store of the lot | −50 bana |
| Client Yarn Return | − the lot's own store first, then the other store | |
| Sizing Input | − tana store, + at sizing | −500, +500 |
| Sizing Output, closed | − at sizing; + beams; + tana store (returned); + waste | −500; +2 beams; +38; +13.18656 |
| Direct Beam Receipt, client beams | + beams ready | +1 beam |
| Yarn Use Change | − one store, + the other | −40 bana, +40 tana |

## Weaving

| Entry | Movement | Demo figures |
|---|---|---|
| Beam Loading | − beams ready; + on loom by the beam length | −1 beam; +1,080 m |
| Beam Transfer | From one loom to another. Totals stay the same | |
| Daily Production | − on loom: meters × (1 + crimp); − bana store; + bana on loom | 500 m: −540 m; −102.5; +102.5 |
| Bana Issue (when Daily Production is off) | − bana store; + bana on loom | |
| Doffing | + grey cloth; − bana on loom: meters × bana per meter | +100 m; −19.52096 |
| Beam Finished | − all tana left; − all bana left; + waste, or + tana store if the end is reused | 864 m left, reused: +179.52538 tana store; +2.95808 bana waste |
| Loom Status, Job Work Order, Attendance | None | |

With Daily Production switched off, Doffing takes the tana off the beam.

## Processing and packing

| Entry | Movement | Demo figures |
|---|---|---|
| Send for Processing | − grey cloth or printed; + at processor. Whole thans only | −200 m; +200 m |
| Receive, not closing | − at processor; + printed or packed; returned cloth goes back to grey | 120 good, 20 returned: −140; +120; +20 grey |
| Receive, closing | The same, and the rest leaves as loss | 50 good, 3 rejected, 2 fents: −60; +53 printed; +2 fents. Loss 5 m |
| In-house Packing | − cloth; + packed; + fents | −100 m; +39 pieces; +1 m fents |
| Unpack | − packed; + the thans it came from, or + a new printed lot | −4 pieces; +10 m grey |
| Repack | − packed; + new packed lot and fents | |

In the packing example 39 × 2.5 + 1 = 98.5 m. The other 1.5 m is cutting loss and leaves the book.

## Sales

| Entry | Movement | Demo figures |
|---|---|---|
| Sales Invoice, Other Sales | − the stock; + sold, awaiting dispatch | −900 m; +900 m |
| Dispatch Gatepass | − sold, awaiting dispatch | −900 m |
| Left Gate mark | None | |
| Sales Return | + the stock | +10 pieces |
| Job Work Delivery | − client cloth; + sold, awaiting dispatch | |

With Dispatch Gatepass switched off, the invoice takes the goods out at once.

## Than tools, waste and corrections

| Entry | Movement | Demo figures |
|---|---|---|
| Regrade | − and + the same meters in another grade | 0 in total |
| Split | − the than; + the pieces. The cut loss leaves | 100 m into 60 + 38, loss 2: −2 m |
| Mark as Fent | − grey cloth; + fents | −100; +100 |
| Waste: write off, give away, return to client | − waste | −3 |
| Waste: reuse | − waste; + bana store | −5; +5 |
| Waste: sell | − waste; + sold, awaiting dispatch. An Other Sale is made by itself | −5; +5 |
| Stock Adjustment | + or − the difference | counted 390, system 397.5: −7.5 |
| Opening Stock | + the place | +1,000 tana |

**With Waste Tracking switched off,** waste still enters the book, and the same save writes it off. The balance stays 0.

## Cancel

Nothing is deleted. The program adds a mirror line for each line, with the opposite sign and the date of the entry. Both
together are zero.

A cancel is refused when:

| Reason | Example of the message |
|---|---|
| Another entry uses the goods | `cannot change: already used by PR-0001, SI-001, SO-001` |
| The month is locked | `2026-11 is locked; the Owner must unlock it first` |
| Another payment paid the bill | `the bill is already paid by another entry; cancel that first` |
| Stock would go below zero | `only 500.00 Pounds of this lot are in the Bana store` |

**Rule:** cancel from the end of the chain back to the start. To cancel a Bora Entry, first cancel the production, the
Sizing Output and the Sizing Input that used it.

## Edit

An edit is a cancel and a new save in one step, with a reason. Example (DEMO DATA), an invoice of two thans changed to one:

| Step | Grey cloth | Sold, awaiting dispatch | Ledger |
|---|---|---|---|
| First save | −200 | +200 | 50,000 debit |
| Mirror lines | +200 | −200 | 50,000 credit |
| New lines | −100 | +100 | 26,000 debit |
| **Result** | **−100** | **+100** | **26,000 debit** |

[Stock Movement History](../../inventory/6-10-stock-movement-history.md) shows all of these lines. That is normal and not a
double entry.

Entries that cannot be edited, only cancelled and entered again, include Pay Worker and Final Settlement. An adjustment of
cloth at a processor cannot be changed after a later receipt of that issue.

## Protection against minus stock

At save the program checks every item it touched. If any would fall below zero, the whole entry is refused. The one
exception is tana **on a loom**: a beam can give a little more cloth than calculated.

## Source and verification

- `services/ops/`: `purchase.py`, `sizing.py`, `weaving.py`, `processing.py`, `receipt.py`, `packing.py`, `unpack.py`,
  `sales.py`, `than_tools.py`, `waste.py`, `inventory.py`, `opening.py`; `base.py`: `check_not_negative`;
  `service.py`; `posting.py`: `reverse`.
- **Verified:** rows with demo figures, the refusals and the edit example were run. **Read in the source, not
  run:** rows without figures.
