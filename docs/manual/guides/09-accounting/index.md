# Accounting and formulas

This guide explains every balance and formula that StockFlow uses. Each one has the formula, plain words, a worked
example, and the screen where you can check it.

## The four books

A **book** is a list of plus and minus lines. A balance is always the sum of the lines. It is never typed and never
stored.

| Book | One line is | Balance | Positive means |
|---|---|---|---|
| Stock book | A quantity at one place | Σ quantity | The goods are there |
| Party ledger | A debit or a credit of one party | Σ debit − Σ credit | The party owes us |
| Cash and bank book | Money in or out of one account | Opening + Σ in − Σ out | There is money in the account |
| Worker ledger (khata) | An amount of one worker | Σ amount, with its sign | We owe the worker |

!!! warning "The sign is not the same in every book"
    A plus in the party ledger means **they owe us**. A plus in the worker ledger means **we owe them**.

## One save, all books

```mermaid
flowchart LR
    U[User presses Save] --> T[One transaction]
    T --> D[Entry]
    T --> S[Stock lines]
    T --> P[Ledger lines]
    T --> M[Cash lines]
    T --> W[Worker lines]
    T --> A[Audit record]
    T --> O[Waiting list for upload]
```

Either everything is saved or nothing. A cancel does not delete lines. It adds the same lines with the opposite sign, so
that both add to zero. An edit cancels the old lines and adds new ones. An entry in a locked month cannot be changed.

## Pages

| Page | Contents |
|---|---|
| [Balances and ledgers](1-balances-and-ledgers.md) | Debit, credit, Dr and Cr, opening and closing, accounts, workers |
| [Bills, payments and allocation](2-bills-payments-allocation.md) | Partial payments, advances, due dates, debit notes |
| [Sales, credit, returns and cheques](3-sales-credit-returns-cheques.md) | Invoice total, tax, credit limit, returns, bounced cheques, job work bills |
| [Cloth and production formulas](4-cloth-and-production-formulas.md) | Yarn per meter, GSM, sizing, efficiency, wastage |
| [Worker pay](5-worker-pay.md) | Rates by quality, contract earnings, salary, advances, settlement |
| [Cost and profit](6-cost-and-profit.md) | Cost per meter, printed and packed cost, profit |
| [Rounding and words with two meanings](7-rounding-and-terms.md) | Decimals, and terms that differ between modules |

## Which month a figure belongs to

| Figure | Belongs to |
|---|---|
| Ledger, stock, cash and worker lines | The entry date |
| Expenses in the Cost Sheet | The field **For Month**, not the payment date |
| Contract earnings | The doffing date, not the day of payment |
| Salary | The month of the Salary Sheet |

## Source and verification

- `domain/formulas.py`, `domain/money.py`, `domain/pay.py`, `services/books.py`, `services/posting.py`.
- **Verified:** every number in this guide was produced by the real functions, or by saving demo entries on a throw-away
  database. All names are DEMO DATA.
- **Not verified:** that the server gives the same figures. The project has its own tests for that.
