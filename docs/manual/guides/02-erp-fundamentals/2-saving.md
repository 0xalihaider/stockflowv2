# Saving an entry

When you press **Save**, StockFlow does all of this as one step.

```mermaid
flowchart TD
    A["You press Save"] --> B{"Allowed?<br/>role, feature switch, locked month"}
    B -- no --> X["Refused. Nothing is saved."]
    B -- yes --> C{"Correct?<br/>required fields, stock, limits"}
    C -- "a rule is broken" --> X
    C -- "unusual" --> Q["Save anyway?"]
    Q -- No --> X
    Q -- Yes --> E
    C -- fine --> E["One transaction"]
    E --> F["The document and its number"]
    E --> G["Lines in the books"]
    E --> H["Audit log"]
    E --> I["A copy in the upload queue"]
```

A **transaction** is a group of changes that are kept together or not at all. If the power fails half-way, the database goes
back to the moment before you pressed Save. You never get an invoice without its stock, or a payment without its cash.

## Example: buying yarn (DEMO DATA)

You buy 10 bags of tana yarn, 100 pounds each, from "Example Yarn Traders" at Rs 3,500 per 10 pounds.

- Weight: 10 × 100 = **1,000 pounds**
- Amount: 1,000 ÷ 10 × 3,500 = **Rs 350,000**

You make one Bora Entry. The save writes this:

| Where | What is written | Table in the database |
| --- | --- | --- |
| The entry | BE-0001 with one yarn lot | `document` |
| Stock | +1,000 pounds in the tana store | `stock_movement` |
| Bill | Payable, Rs 350,000, with a due date | `bill` |
| Party ledger | Credit Rs 350,000 | `ledger_line` |
| Audit log | Who created it, and when | `audit_log` |
| Upload queue | One entry for the server | `outbox` |

You do **not** make a separate bill or a stock entry. Doing so would count the purchase twice.

## Documents that make other documents

Sometimes one save makes a second document in the same step. It is called a **child**.

| You do this | StockFlow also makes |
| --- | --- |
| Bora Entry with **Paid Now** | A Payment |
| Bora Entry or Sizing Output with a claim | A Debit Note |
| Sales Invoice with **Received Now** | A Receipt |
| Waste Disposal with the action **Sell** | An Other Sale |
| Pay Worker, more than is owed | An Advance |

Change or cancel the **parent**. A child refuses with "was made by another entry; change that one". There is one exception: when
you cancel an Other Sale that was made by a Waste Disposal, the Waste Disposal is cancelled with it.

## Warnings and refusals

- A **refusal** protects the books, and you cannot pass it. Example: loading a beam that is already on a loom.
- A **warning** asks "Save anyway?". Example: the weighed yarn differs from bags × weight by more than the tolerance.
- An **approval request** saves the entry, but it waits for the Owner. Until then it changes no book. See
  [Record statuses](../business-process/record-statuses.md).

## Calculated before you save

The figures under **Calculated (automatic)** come from the same code that saves. So what you see is what will be written.

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/service.py` (`save`, `preview`), `purchase.py`,
  `src/stockflow/services/approvals.py`.
- **Verified** (run): the automated posting tests were run on temporary databases, and the lines written by each kind of
  entry were recorded.
