# Inventory

This guide explains where goods can be, how each entry moves them, how stock is measured and valued, and how the program
checks itself.

## The one rule

**Stock is the sum of its movements.** A **movement** is one line: a place, an item, a quantity with plus or minus, a unit,
an owner, a date and the entry that made it. No stock figure is typed or stored.

`stock at a place = Σ of the movement quantities at that place`

So every figure can be traced. Open [Stock Movement History](../../inventory/6-10-stock-movement-history.md) and you see the
lines behind it.

## From yarn to customer

```mermaid
flowchart LR
    Y[Yarn stores<br/>tana and bana] -->|Sizing Input| Z[At sizing]
    Z -->|Sizing Output| R[Beams ready]
    R -->|Beam Loading| L[On loom]
    Y -->|Daily Production| B[Bana on loom]
    L -->|Daily Production| X[Used in cloth]
    B -->|Doffing| X
    X -->|Doffing| G[Grey cloth]
    G -->|Send for Processing| P[At processor]
    P -->|Receive| T[Printed]
    P -->|Receive| K[Packed]
    P -->|Receive| F[Fents]
    T -->|In-house Packing| K
    G -->|Sales Invoice| S[Sold, awaiting dispatch]
    T -->|Sales Invoice| S
    K -->|Sales Invoice| S
    S -->|Dispatch Gatepass| O[Left the factory]
```

"Used in cloth" is not a place. The yarn leaves the stock book there, and the cloth enters it at doffing.

## Pages

| Page | Contents |
|---|---|
| [Stock places and cloth stages](1-stock-places.md) | The 13 places, owners, units |
| [What each entry does to stock](2-movements-by-entry.md) | Every document, its cancel and its edit |
| [Units and value](3-units-and-value.md) | Pounds, kg, meters, pieces, cost |
| [Adjustments and opening stock](4-adjustments-and-opening.md) | Counting, starting figures, use change, than tools, waste |
| [Integrity checks](5-integrity-checks.md) | The 21 checks and what to do |

## Screens

| Screen | Shows |
|---|---|
| [Stock Summary](../../inventory/6-1-stock-summary.md) | One tile for each place |
| [Yarn Stock](../../inventory/6-2-yarn-stock.md) | Each yarn lot |
| [Beam Stock](../../inventory/6-3-beam-stock.md) | Each beam |
| [Cloth Stock](../../inventory/6-4-cloth-stock.md) | Grey, printed, packed, fents, where-is |
| [Waste](../../inventory/6-5-waste-stock-and-waste-disposal.md) | Waste by type, and disposal |

![Stock Summary](screenshots/inv_stock_summary.png)

## Source and verification

- `services/inventory/stock.py`, `cloth.py`; `services/books.py`: `stock_balance`; `services/posting.py`: `movement`;
  `services/reconciliation.py`.
- **Verified:** the movements in this guide are the output of saving demo entries on throw-away databases (DEMO DATA).
- **Not verified:** the same figures after a sync with a server.
