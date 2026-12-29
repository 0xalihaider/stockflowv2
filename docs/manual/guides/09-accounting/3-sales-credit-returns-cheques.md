# Sales, credit, returns and cheques

## Invoice total

**Formula:** total = subtotal − discount + freight + other charges + tax (F-22).
Tax = (subtotal − discount) × tax percentage. The normal tax setting is 0. The percentage is kept on the saved invoice.

Example (DEMO DATA):

| Line | Quantity | Rate | Amount |
|---|---|---|---|
| Packed pieces | 40 | 900 | 36,000 |
| Printed cloth | 100 m | 300 | 30,000 |
| Subtotal | | | 66,000 |
| Discount | | | −2,000 |
| Freight | | | +500 |
| **Total** | | | **64,500** |

The ledger gets a debit of 64,500 and a bill of 64,500 is made. In reports, **sales** are 64,000: after discount, without
freight, other charges and tax.

## Gross profit on the invoice

**Formula:** gross profit = subtotal − discount − cost of goods.

Example: 66,000 − 2,000 − 48,178.39 = **15,821.61**. The cost is 40 × 608.626466 + 100 × 238.333333. If the cost of any
line is not known, the gross profit is blank. The invoice shows whether the cost was final or provisional.

## Credit limit

**Balance after the sale** = party balance + invoice total − money received now (F-27).

| Case | Result |
|---|---|
| Limit 0 | The party buys for cash only: the whole total must be received now |
| Balance after the sale ≤ limit | Allowed |
| Above the limit, party set to **warn** | A question is asked. **Any user who can sell may answer Yes** |
| Above the limit, party set to **block** | The Owner must give a reason. For other users the invoice waits for the Owner's approval and posts nothing |
| An invoice is overdue by more than 60 days (setting) | Treated like a sale above the limit |

Example: limit 10,000, sale 15,000 → "the balance would be 15,000.00, over the credit limit of 10,000.00".

!!! warning "Available credit counts what we owe as used"
    Available = limit − the **size** of the balance (F-26). With a limit of 500,000 and a balance of 154,100 Dr, 345,900 is
    left. With a balance of 50,000 **Cr**, 450,000 is shown as left, not 550,000. The check at saving uses the real sign.

## Sales return

**Formula:** return amount = quantity × invoice rate × (subtotal − discount) ÷ subtotal × (1 + tax %).

Example: 10 pieces of the invoice above.

1. 10 × 900 = 9,000.
2. Share of the discount kept: 64,000 ÷ 66,000 = 0.969697.
3. 9,000 × 0.969697 = **8,727.27**.
4. Ledger credit 8,727.27. The buyer's balance goes from 64,500 to 55,772.73. The 10 pieces are back in packed stock.

Freight is not returned. If the invoice is already paid, the rest becomes an advance or is refunded, as you choose. Only
goods that have left on a gatepass can be returned. Goods still waiting are corrected on the invoice itself.

## Cheques

A cheque changes the **ledger when it is recorded** and the **bank when it is cleared**.

DEMO DATA: the buyer owes 55,772.73 and the bank has 550,000.

| Step | Party balance | Bank |
|---|---|---|
| Receipt of 30,000 by cheque | 25,772.73 | 550,000 |
| Marked Cleared | 25,772.73 | 580,000 |
| Marked Bounced, charge 500 | 56,272.73 | 550,000 |

After the bounce the invoice is open again for 30,000. The charge of 500 is only in the ledger: it is not on an invoice, so
it is not in *Receivables* or aging.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Deposited
    Pending --> Cleared
    Pending --> Bounced
    Pending --> Cancelled
    Deposited --> Cleared
    Deposited --> Bounced
    Deposited --> Cancelled
    Cleared --> Bounced
```

## Job work (conversion) bill

We weave the client's yarn and bill the work (F-21). The order holds the rate basis.

| Basis | Formula | 1,000 m, 68 PPI |
|---|---|---|
| Per meter | meters × rate | 1,000 × 30 = **30,000** |
| Per pick, by meter | meters × PPI × rate | 1,000 × 68 × 0.45 = **30,600** |
| Per pick, by yard | meters × 1.0936 × PPI × rate | 1,000 × 1.0936 × 68 × 0.45 = **33,464.16** |

PPI is picks per inch. The two pick bases use the trade way of counting: PPI times length, not the real number of picks.
Agree the basis with the client before the first bill.

Allowed wastage: wastage = received − in cloth − returned − held; percentage = wastage ÷ (received − held) (F-35).
1,000 − 850 − 20 − 100 = **30** Pounds; 30 ÷ 900 = **3.33%**.

## Source and verification

- `services/ops/sales.py`: `credit_problem`, `_Sale`, `SalesReturn`; `services/ops/finance.py`: `ChequeStatus`;
  `services/ops/inventory.py`: `JobWorkDelivery`; `domain/formulas.py`.
- **Verified:** invoice, return, limit question, cheque table and all formulas were run. **Not run:** an invoice with tax,
  the Block setting with approval, and a saved job work bill; these rules were read in the source.
