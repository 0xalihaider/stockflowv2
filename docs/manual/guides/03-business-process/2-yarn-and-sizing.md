# 2. Yarn and sizing

**Tana** is the warp: the threads along the length of the cloth. **Bana** is the weft: the threads across it. Before weaving, tana
is coated with starch and wound on a **beam**. This is called **sizing**, and an outside sizing unit usually does it.

```mermaid
flowchart LR
    A["Supplier"] -- "Bora Entry" --> T["Tana store"]
    A -- "Bora Entry" --> B["Bana store"]
    T -- "Sizing Input" --> Z["At sizing"]
    Z -- "Sizing Output" --> R["Beams ready"]
    Z -- "returned yarn" --> T
    Z -- "loss" --> W["Waste: sizing"]
    A -- "Direct Beam Receipt" --> R
```

## Bora Entry

A **bora** is a sack or bag of yarn.

| | |
| --- | --- |
| Problem | How much yarn came, from whom, at what price, and is the weight right? |
| Input | Supplier, invoice number and date from the supplier's paper. Per line: tana or bana, count, bags, pounds per bag, weighed pounds and rate per 10 pounds. |
| Save writes | `stock_movement`: + tana store or + bana store, in **weighed** pounds. For own yarn also `bill` (payable) and `ledger_line` (credit). An earlier advance to this supplier is used at once (`bill_allocation`). |
| Children | **Paid Now** makes a Payment. A short weight claim makes a Debit Note. |
| Next | Sizing Input for tana; Daily Production for bana |
| Edit or cancel | Blocked once a lot has been used, or its bill paid by another entry |
| Seen in | Yarn Stock, Payables, Party Ledger, Yarn Stock and Ageing report, "Pending Boras" card |

Yarn received for a job work client has no rate, no bill and no ledger line. See [Job work](8-job-work.md).

StockFlow warns when the supplier's invoice number was used before, and when the weighed pounds differ from bags × weight by more than
the tolerance.

## Yarn Purchase Return

| | |
| --- | --- |
| Problem | Bad yarn goes back, and we must not pay for it. |
| Input | The Bora Entry it came from, the lot, the pounds and a reason |
| Save writes | `stock_movement`: − store. `ledger_line`: debit. The amount is allocated to that entry's bill. What is left over becomes an advance. |
| Edit or cancel | Everything is reversed. The yarn is in the store again. |
| Seen in | Yarn Stock, Payables, Party Ledger |

## Sizing Input

| | |
| --- | --- |
| Problem | Yarn has left the factory. It is still ours, and we need to know who has it. |
| Input | Sizing unit, tana lot, weight, quality, ends, beam length, number of beams and rate |
| Save writes | `stock_movement`: − tana store, + at sizing. No money yet. |
| Next | Sizing Output |
| Edit or cancel | Blocked once a Sizing Output exists |
| Seen in | Yarn Stock, "Pending Sizings" card |

StockFlow calculates how much yarn the beams should need, and warns when you send too little.

## Sizing Output

| | |
| --- | --- |
| Problem | Beams came back. Did all the yarn come back too, and what do we owe the sizing unit? |
| Input | The Sizing Input; each beam's number, length and weights; the yarn returned; whether the order is finished |
| Save writes | `stock_movement`: − at sizing, + beams ready (1 each), + tana store for returned yarn, + waste (sizing) for the loss. `bill` (payable) and `ledger_line` (credit) for the sizing charge. |
| Children | A claim for yarn that did not come back makes a Debit Note. |
| Next | Beam Loading |
| Edit or cancel | Blocked once a beam is loaded or the bill is paid |
| Seen in | Beam Stock, Waste Stock, Payables, Sizing Wastage report |

> Sizing loss = pounds sent − pounds in the beams − pounds returned

Example (DEMO DATA): 1,000 pounds were sent. The beams hold 960 and 15 came back. The loss is 1,000 − 960 − 15 = **25 pounds**, or 2.5 %.
The alert limit starts at 3 %, so this is accepted without an alert.

The loss is calculated when the order is **closed**. Before that, the rest is still "at sizing".

## Direct Beam Receipt

| | |
| --- | --- |
| Problem | Some factories buy beams that are already sized. |
| Input | Supplier, sizing unit or job work client; quality; each beam's number and length; the rate if it is bought |
| Save writes | `stock_movement`: + beams ready. For own beams also `bill` and `ledger_line` (credit). |
| Next | Beam Loading |
| Edit or cancel | Blocked once a beam is loaded |
| Seen in | Beam Stock, Payables |

## Use change

Tana yarn can be used as bana and the other way round. [Yarn Use Change](../../inventory/6-7-yarn-use-change.md) moves pounds between
the two stores. No money changes.

Screens: [Bora Entry](../../operations/4-1-bora-entry.md), [Yarn Purchase Return](../../operations/4-2-yarn-purchase-return.md),
[Sizing Input](../../operations/4-3-sizing-input.md), [Sizing Output](../../operations/4-4-sizing-output.md),
[Direct Beam Receipt](../../operations/4-5-direct-beam-receipt.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/purchase.py`, `purchase_return.py`, `sizing.py`,
  `direct_beam.py`, `inventory.py`; the alert limits in `src/stockflow/domain/settings.py`.
- **Verified** (run): the recorded lines of 251 Bora Entries, 158 Sizing Inputs, 155 Sizing Outputs, 5 Direct Beam Receipts
  and 6 returns made by the tests. The sizing example is arithmetic done by hand.
