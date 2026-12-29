# Approvals

StockFlow has two separate approval systems.

| System | Question it answers | On by default |
| --- | --- | --- |
| **Approval requests** | "May this unusual entry be posted?" | Yes |
| **Payment authorization** | "May this money leave the company?" | No, it is a feature switch |

## Approval requests

### What asks for approval

| Request | When | Who can pass it |
| --- | --- | --- |
| Large expense | An expense is above **Large expense above** (default Rs 50,000) and the setting says "Needs approval" | `approve_large_expense` |
| Large advance | An advance is above **Advance needs approval above** (default Rs 20,000), also when given inside Pay Worker | `approve_advance` |
| Processor over-receipt | More cloth comes back than is at the processor plus the allowance (default 3%) | Owner only |
| Credit override | A sale breaks the credit rules of a party set to "Block" | `override_credit_limit` |

### What happens

```mermaid
flowchart LR
    A[User saves the entry] --> B{Over the limit?}
    B -- No --> P[Posted]
    B -- Yes --> C{Does the user hold the right?}
    C -- Yes --> P
    C -- No --> W[Pending: nothing is posted]
    W --> D{Owner decides}
    D -- Approve with reason --> P
    D -- Reject with reason --> R[Rejected]
```

- A **pending** entry changes nothing: no stock, no balance, no cash.
- A person who holds the right posts at once and makes no request. A credit override still needs a typed reason.
- Approving checks today's stock again. An entry that was possible yesterday may be refused today.
- Nobody approves their own request, except the Owner.
- The person who approves must be able to see every field of the entry.
- If the entry changed after the Owner opened the list, the decision is refused. Open the list again.

### Approve or reject

1. Sign in as Owner. Press **Approvals** in the status bar at the bottom. It shows the number waiting.
2. Select a request. Press **Open entry** to read it in full.
3. Type a **Reason**. It is required for both answers.
4. Press **Approve** or **Reject**.

The decision works offline and is uploaded at the next sync.

!!! warning "The queue is for the Owner only"

    The status bar button, the queue and the Dashboard card appear only for the Owner. A custom role with an approve flag can post its **own** large entries directly, but it has no queue with other people's requests.

## Payment authorization

This feature is **off** by default. When it is on, money may leave only against an approved **payment invoice**. A payment invoice is a printed request that says who is paid, how much and why. Switch it on in [Feature Control](../administration/feature-control.md).

### The way of one invoice

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingVerification: save
    PendingVerification --> AwaitingSignature: print
    AwaitingSignature --> AwaitingApproval: upload signed copy
    AwaitingApproval --> Approved: Approve signed invoice
    AwaitingApproval --> AwaitingSignature: Request new copy
    PendingVerification --> Approved: Approve Payment
    AwaitingSignature --> Approved: Approve Payment
    AwaitingApproval --> Approved: Approve Payment
    AwaitingApproval --> Rejected: Reject
    Rejected --> AwaitingApproval: new signed copy
    Approved --> Paid: matching payment saved
    Paid --> Approved: payment cancelled
```

An invoice can also be rejected before the signed copy is uploaded, and cancelled with a reason at any time before it is paid.

### Who may do what

| Step | Right needed |
| --- | --- |
| Prepare an invoice | Add on Payment Invoices |
| Change or cancel your own unsigned draft | You prepared it |
| Print | View on Payment Invoices |
| Approve signed invoice, Reject, Request new copy | **Edit** on Payment Approval |
| Approve Payment (without a signed copy) | Edit on Payment Approval, and not an accountant |
| Make the payment | The normal right of the payment screen |

An accountant can never approve directly and can never decide their own invoice. Any other person with the right may decide an invoice they prepared. By default only the Owner has Payment Approval.

Decisions need internet. StockFlow never shows an invoice as approved before the server says so.

### Which entries need an approved invoice

| Needs one | Does not need one |
| --- | --- |
| Make Payment, and Paid Now | Expense on credit (the later payment does) |
| Daily Expenses paid from an account | Cheque status changes |
| Advances and loans | Transfer between your own accounts, cash closing |
| Pay Worker and Final Settlement, when money is paid | Receipts from customers |
| Refund on a Sales Return | Salary Sheet and Contract Pay Sheet (they move no money) |

- The amount must match. The person or party must match too. For an expense or reimbursement only the amount is compared.
- One invoice pays one payment.
- Cancelling the payment makes the invoice Approved again.
- Entries made before the switch was turned on can still be corrected if the amount and the person stay the same.

!!! warning "Two PCs offline"

    Two offline PCs can both use the same approved invoice. The server accepts the first. The second goes to Sync Conflicts. If the cash was already handed over twice, StockFlow cannot bring it back. Make payments online when you can.

Screens: [Payment Invoices](../../finance/8-2-payment-invoices.md) and [Payment Approval](../../finance/8-3-payment-approval.md).

## Source and verification

- **Verified** by reading: `services/approvals.py`, `services/payment_auth.py`, `ui/pages/approvals.py`, `ui/pages/payment_auth.py`, `services/dashboard.py`; migrations 20270140, 20270142, 20270172 (`sf_decide_approval`, `private.approval_kind`), 20270197, 20270206, 20270208.
- **Conflicts found:** `docs/PAYMENT_AUTHORIZATION.md` says in one place that anyone else with the right may approve their own invoice, and in another that only the Owner may. The code follows the first. `docs/plan/STATUS.md` still says no entry type asks for approval; four do.
- **Not verified**: a real approval against a live server.
