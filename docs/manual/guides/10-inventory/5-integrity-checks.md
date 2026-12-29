# Integrity checks

The Integrity Check reads the books and looks for figures that cannot be right. It changes nothing.
Screen: [Integrity Check](../../admin/12-7-integrity-check.md). By default the Owner and the Accountant can open it.

There are two runs:

| Run | Looks at | When |
|---|---|---|
| On this PC | The entries on this PC | When you start it |
| On the server | All entries of all PCs | Every night if the server is set up for it, or on demand. The Dashboard card shows this result |

## The 21 checks

| Check | It passes when | A finding usually means |
|---|---|---|
| Stock never negative | No item at any place is below zero | Entries from two PCs used the same stock |
| Stock changed only by its own entries | Each place got lines only from entry types that belong there | A program fault. Tell the developer |
| Every than is doffed once | One doffing for each than | The same, or a sync fault |
| Beams against their length | A beam is ready or on a loom, and never longer than made | Wrong beam length |
| Grey cloth by place and by than | Both sums are equal | Program fault |
| Cancelled and edited entries add to zero | Each mirror line matches its line | Program or sync fault |
| Bills paid within their total | Paid ≤ total | Two PCs paid the same bill |
| Payments against bills | Allocated ≤ the payment | Two PCs used the same advance |
| Account transfers | Out = in | Program fault |
| Bills agree with the party ledger | Bills and ledger lines of an entry are equal | Program or sync fault |
| Cash and bank accounts | Every line belongs to a known account | An account is not downloaded yet |
| Worker balances agree with their entries | Ledger lines are what the entries should make | Program or sync fault |
| Earnings agree with doffing | Shares add to 100% and earning = meters × share × rate | Wrong share, or a changed than |
| Closed sizing orders add up | Sent = beams + returned + wastage | Open the Sizing Output |
| Bana of finished beams is used up | Nothing left on a finished beam | Open the Beam Finished entry |
| Finished beams add up | Loaded length = used + beam end | Open the beam |
| Doffing has Daily Production | A than has production since the last doffing | Production was not entered |
| Cloth sent for processing is all accounted for | Sent = received + loss + still out | Open the issue |
| Packed lots against their entries | Cloth taken = pieces × length + fents + loss | Open the packing entry |
| Moves between places lose nothing | Use change, split and disposal add up | **See the false alarm below** |
| Sold against dispatched | Sold = dispatched + waiting | Open the invoice |

!!! warning "Known false alarm: waste that was sold"
    After a Waste Disposal with the action **Sell**, the check *Moves between places lose nothing* shows a finding such as
    "WD-001 does not add up" with the sold Pounds. The stock is right. The waste is moved by the Other Sale that belongs to
    the disposal, and the check looks only at the disposal itself. It was seen in two demo runs on the PC. The server
    function has the same rule in its source; it was not run. Do not "repair" the stock with an adjustment.

If a figure is hidden from you by Field Visibility, the check says that its figures are withheld.

## What to do with a finding

```mermaid
flowchart TD
    A[Finding] --> B{Sold waste, and only that?}
    B -- Yes --> C[Known false alarm. Note it]
    B -- No --> D[Finish the sync and run again]
    D --> E{Still there?}
    E -- No --> F[Done]
    E -- Yes --> G[Open the record named in the finding]
    G --> H{Wrong entry?}
    H -- Yes --> I[Correct or cancel that entry with a reason]
    H -- No --> J[Send check name, rule, entry number and difference to the developer]
```

Do not change the database by hand.

## Reconciliation by formula

You can check the main chains yourself. DEMO DATA:

| Chain | Formula | Figures |
|---|---|---|
| Tana | Bought = in beams + returned + wastage | 500 = 448.81344 + 38 + 13.18656 |
| Bana | Bought = in cloth + wastage + on looms + in store | 500 = 273.29342 + 9.79042 + 3.91617 + 213 |
| Processing | Sent = good + rejected + loss | 500 = 474 + 6 + 20 |
| Grey cloth | Doffed = sent + sold + in stock | 1,400 = 500 + 900 + 0 |
| Printed | Received = packed from it + in stock | 480 = 200 + 280 |

The bana figures can differ in the last decimals, because each than is rounded to 6 decimals.

For client yarn use the report *Job Work Reconciliation* in
[wastage reports](../reports-dashboards/3-production-wastage-processing-reports.md).

## Source and verification

- `services/reconciliation.py` (21 checks); `supabase/migrations/20270169000000_inventory_integrity.sql`:
  `private.check_moves_net`.
- **Verified:** all 21 checks ran on demo databases. A full demo from purchase to payment passed all of them. The false
  alarm was reproduced, and it went away when the sale was cancelled.
- **Inferred:** the column "usually means" is a reading of the rules, not of real cases. **Not verified:** a run on a server.
