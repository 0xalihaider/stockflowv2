# 3. Weaving

```mermaid
flowchart LR
    R["Beams ready"] -- "Beam Loading" --> L["On loom<br/>warp, metres"]
    B["Bana store"] -- "Daily Production" --> LB["On loom<br/>bana, pounds"]
    L -- "Daily Production<br/>uses warp" --> C["Woven,<br/>still on the loom"]
    C -- "Doffing" --> G["Grey cloth<br/>thans"]
    LB -- "Doffing" --> G
    G -. "earnings" .-> W["Worker ledger"]
    L -- "Beam Finished" --> X["Waste: beam ends,<br/>or a tana lot"]
    LB -- "Beam Finished" --> Y["Waste: bana"]
```

## Beam Loading

| | |
| --- | --- |
| Problem | Which beam is on which loom, who weaves it, and when will it end? |
| Input | A Ready beam, a loom, the date, weavers for each shift, and the fitter |
| Save writes | `stock_movement`: − beams ready, + on loom, in metres. If the fitter has a rate per beam, `worker_line`: earned. |
| Next | Daily Production, Doffing |
| Edit or cancel | Blocked once production or doffing exists for this loading |
| Seen in | Loom Status Board, Beam Stock, Beam Report |

A loom takes one beam, or two if it is marked as a double-beam loom. A loom in Repair takes none.

**Beam Transfer** moves a partly woven beam to another loom, with its bana. It needs a reason.

## Daily Production

| | |
| --- | --- |
| Problem | How much did each loom weave in each shift, and why did it stop? |
| Input | Loom, date, shift, metres, bana pounds, weaver, stop minutes and reason |
| Save writes | `stock_movement`: − on loom (warp, in metres); − bana store, + on loom (bana, in pounds). Normally no money. |
| Next | Doffing |
| Edit or cancel | Blocked once a doffing depends on it |
| Seen in | Loom Status Board, Daily Production, Loom Efficiency, Weaver Performance and Stop Analysis reports |

There is one entry per loom, date and shift. StockFlow refuses more metres than the loom can weave in that time, and more than the beam still
holds.

The warp used is a little more than the cloth woven, because the threads bend over and under each other. This difference is the **tana crimp**. It
starts at 8 %, so 100 metres of cloth use 108 metres of warp.

!!! note "Production does not make cloth stock"
    The metres are still on the loom. Grey cloth stock begins at doffing.

**If Daily Production is switched off**, Doffing takes the warp itself, and [Bana Issue](../field-reference/bana-issue.md) moves
bana to the loom.

## Doffing

**Doffing** means cutting the finished cloth off the loom. Each piece is a **than** and gets its own number.

| | |
| --- | --- |
| Problem | What cloth do we have, how good is it, and who wove it? |
| Input | Loom, metres, grade, optional weight. The weavers come from the loading and Daily Production. |
| Save writes | `stock_movement`: + grey cloth, − on loom (bana used). For contract weavers `worker_line`: earned. |
| Next | Sale, Send for Processing, In-house Packing, Than Tools |
| Edit or cancel | Blocked once the than has been sold, sent or changed. The change in pay is written as an adjustment. |
| Seen in | Cloth Stock, Contract Earnings, "Meters This Month" card, cost per metre |

> Earning = metres of the weaver × rate for the quality and grade

Example (DEMO DATA): a than of 100 metres was woven by two weavers, 60 and 40 metres, at Rs 20 per metre. They earn 60 × 20 = **Rs 1,200**
and 40 × 20 = **Rs 800**.

If no weaver is recorded, StockFlow warns that nobody earns.

Mistakes in grade or length are corrected with [Than Tools](../../inventory/6-6-than-tools.md): regrade, split, or mark as fent. A
regrade can also write an earning adjustment.

## Beam Finished

| | |
| --- | --- |
| Problem | The beam is empty. How much yarn was wasted on it? |
| Input | The loading; the weight of the yarn left on the beam; whether that yarn is reused |
| Save writes | `stock_movement`: − on loom (warp and bana). The beam end goes to + waste (beam ends), or to + tana store as a new lot if it is reused. Extra bana goes to + waste (bana). |
| Next | The loom is free for the next beam. |
| Edit or cancel | The beam is on the loom again. Blocked if the loom or the reused yarn has been used since. |
| Seen in | Waste Stock, Bana Wastage per Beam, Beam-end Yarn and Beam Report |

StockFlow refuses while the beam still has cloth that was not doffed. An exception is a last than that crosses over to the next beam.

## Loom status

The [Loom Status Board](../../operations/4-9-loom-status-board.md) shows each loom. You type only Stopped, Repair or Running, with a time and a
reason. This writes no book. It gives the downtime in the Stop Analysis report.

Screens: [Beam Loading](../../operations/4-6-beam-loading.md), [Daily Production](../../operations/4-7-daily-production.md),
[Doffing](../../operations/4-8-doffing.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/weaving.py`, `weaving_checks.py`, `earnings.py`,
  `than_tools.py`, `queries.py`.
- **Verified** (run): the recorded lines of 165 loadings, 407 production entries, 201 doffings and 42 finished beams made by
  the tests. The two pay figures are arithmetic done by hand.
