# Record statuses

A status tells you where a record stands. Most statuses in StockFlow are **not typed**: they are worked out from other entries, so they cannot disagree
with the books.

A record can have up to three kinds of status at the same time.

| Kind | Question | Example |
| --- | --- | --- |
| Entry status | Does this entry count? | Saved, Pending approval, Cancelled |
| Sync status | Has the server accepted it? | Not yet synced, Synced, Refused |
| Work status | How far is the work? | Partly dispatched, Closed |

In the tables below, "may edit" always means: a person whose role allows it, with a reason.

## 1. Every entry

```mermaid
stateDiagram-v2
    [*] --> Saved: Save
    [*] --> Pending: Save above a limit
    Pending --> Saved: Owner approves
    Pending --> Rejected: Owner rejects
    Pending --> Cancelled: Cancel
    Saved --> Saved: Edit with a reason
    Saved --> Cancelled: Cancel with a reason
    Rejected --> [*]
    Cancelled --> [*]
```

| Status | Meaning | Who sets it | Allowed | Blocked | Stock and money | Can it be undone? |
| --- | --- | --- | --- | --- | --- | --- |
| **Saved** (stored as `active`) | A normal entry. Many entries show a work status here instead. | Anyone who may add | Edit, cancel, use in later entries | Change after use, or in a locked month | Full effect | Yes, by cancelling |
| **Pending approval** (`pending`) | It needs a decision first. | StockFlow, when a limit is passed | Approve, reject, edit, cancel | Use in later entries | **None** until approved | Yes |
| **Rejected** (`cancelled`, with the name of the person who decided) | The request was refused. | The Owner | Read | Everything else | None | No. Enter it again. |
| **Cancelled** (`cancelled`) | The entry no longer counts. | Anyone who may cancel | Read, print | Edit, cancel again | Reversed to zero | No. Enter it again. |

### What needs approval

| Request | When | Starting limit |
| --- | --- | --- |
| Large expense | An expense above the limit | Rs 50,000 |
| Large advance | An advance, or overpaid wages, above the limit | Rs 20,000 |
| Over-receipt | A processor returns more than was sent, above the allowance | 3 % |
| Credit override | A sale that the credit check **blocks** | The party's own limit |

A person who has the right for that request does not need approval. The Owner opens the list with **Approvals** in the status bar, types a reason and presses
**Approve** or **Reject**.

## 2. Sync status

```mermaid
stateDiagram-v2
    [*] --> NotYetSynced: Save
    NotYetSynced --> Synced: Server accepts
    NotYetSynced --> Refused: A rule on the server
    NotYetSynced --> Conflict: Changed on another PC
    Refused --> NotYetSynced: Owner sends again
    Conflict --> NotYetSynced: Owner sends again
    Refused --> Cancelled: Owner cancels
    Conflict --> Cancelled: Owner cancels
    Synced --> NotYetSynced: A new edit
```

| Shown | Stored | Meaning | Counts in totals here? | Who acts |
| --- | --- | --- | --- | --- |
| **Not yet synced** | `pending` | Saved on this PC, waiting to upload | Yes | Nobody. It goes by itself. |
| **Synced** | `synced` | The server has it | Yes | Nobody |
| **Refused** | `rejected` | The server refused it because of a rule | **No** | The Owner, in Sync Conflicts |
| **Conflict** | `conflict` | Somebody changed the same record elsewhere | **No** | The Owner, in Sync Conflicts |

A refused or conflicting entry cannot be edited or cancelled in the normal way. Entries that wait behind it are also left out of the totals.

The upload queue (table `outbox`) has its own states: `pending`, `retry` (it failed for a technical reason and is tried again), `done`, `rejected`, `conflict` and
`cancelled`. A photo (table `attachment`) is `pending`, `uploaded` or `failed`.

## 3. Bills

This applies to bills we must pay and bills others must pay.

```mermaid
stateDiagram-v2
    [*] --> Unpaid
    Unpaid --> PartlyPaid: Part is allocated
    Unpaid --> Paid: All is allocated
    PartlyPaid --> Paid: The rest is allocated
    Paid --> PartlyPaid: A payment is cancelled
    PartlyPaid --> Unpaid: A payment is cancelled
    Unpaid --> Cancelled: The entry is cancelled
```

| Status | Meaning | How it is reached | What is possible |
| --- | --- | --- | --- |
| **Unpaid** | Nothing is set against it | The entry is saved | Pay it; change or cancel its entry |
| **Partly Paid** | Some money, a return or a claim is set against it | An allocation smaller than the bill | Pay the rest. Its entry cannot be changed while **another** entry pays it. |
| **Paid** | The balance is 0 | Allocations equal the bill | To reopen it, cancel the payment |
| **Cancelled** | Its entry was cancelled | Cancel | Nothing. The balance is 0. |
| **Refused** | The server refused its entry | Sync | The Owner settles it. The balance counts as 0. |

**Overdue** is not a separate status. It is a mark on an Unpaid or Partly Paid bill whose due date has passed. The filters of Payables and Receivables offer it as a choice.

A bill status changes nothing in the books. The payment does.

## 4. Cheques

```mermaid
stateDiagram-v2
    [*] --> Pending: Payment or receipt by cheque
    Pending --> Deposited
    Pending --> Cleared
    Pending --> Bounced
    Pending --> Cancelled
    Deposited --> Cleared
    Deposited --> Bounced
    Deposited --> Cancelled
    Cleared --> Bounced
    Bounced --> [*]
    Cancelled --> [*]
```

| Status | Meaning | Effect on money |
| --- | --- | --- |
| **Pending** | The cheque was written or received | The party ledger and the bill changed when it was entered. The bank has not. |
| **Deposited** | It was given to the bank | None |
| **Cleared** | The bank paid it | The bank account changes |
| **Bounced** | The bank refused it | The ledger is reversed and the bills are open again. If it had been cleared, the bank is reversed too. A bounce charge can be added for a **received** cheque. |
| **Cancelled** | The cheque will not be used | The ledger is reversed and the bills are open again |

- Changed in the [Cheque Register](../../finance/8-8-cheque-register.md) by anyone who may add there (Owner and Accountant by default).
- The date may not be before the last step.
- A wrong step is not edited. Only the Owner can cancel it, and the cheque then has its earlier status again.

## 5. Goods

### Sizing order

| Status | Meaning | Reached by |
| --- | --- | --- |
| **Open** | Yarn sent, nothing back | Sizing Input |
| **Partly received** | Some beams are back | A Sizing Output that does not close |
| **Closed** | Finished; the loss is worked out | A Sizing Output with "close" |

Cancelling the closing Sizing Output opens the order again. A closed order takes no further output.

### Beam

```mermaid
stateDiagram-v2
    [*] --> Ready: Sizing Output, Direct Beam Receipt, Opening
    Ready --> OnLoom: Beam Loading
    OnLoom --> Finished: Beam Finished
    Finished --> OnLoom: Beam Finished is cancelled
    OnLoom --> Ready: Beam Loading is cancelled
```

| Status | Stock place | Allowed |
| --- | --- | --- |
| **Ready** | Beams ready | Load it |
| **On loom** | On loom | Production, doffing, transfer, finish |
| **Finished** | None | Read. Its last than may still cross to the next beam. |

A Beam Transfer changes the loom, not the status.

### Loom

| Status on the board | Meaning | How |
| --- | --- | --- |
| **Idle** | It never had a beam | Automatic |
| **Running** | It has a beam | Automatic, or typed |
| **Beam change** | It had a beam, and now has none | Automatic |
| **Stopped** | Standing still, with a reason | Typed |
| **Repair** | Cannot work. It accepts **no new beam**. | Typed |

The last typed Stopped or Repair wins until someone records Running. These statuses change no stock and no money.

### Processing issue

| Status | Meaning | Reached by |
| --- | --- | --- |
| **Open** | Everything is still at the processor | Send for Processing |
| **Partly received** | Some is back | A receipt that does not close |
| **Closed** | Finished, loss known | A receipt that closes it, or everything has come back |

A receipt itself shows **Closed the issue** or **Saved**. Cancel the closing receipt to open the issue again. An adjustment "at processor" is refused while the issue is closed.

### Sale and delivery

| Status | Meaning | Reached by |
| --- | --- | --- |
| **Not dispatched** | All goods are in "sold awaiting dispatch" | The invoice or delivery |
| **Partly dispatched** | A part has left | A gatepass for less than everything |
| **Dispatched** | All has left | Gatepasses for everything, or the gatepass feature is off |

The bill has its own status. A sale can be Dispatched and Unpaid.

### Dispatch Gatepass

| Status | Meaning | Reached by |
| --- | --- | --- |
| **Not left** | The paper is made, the guard has not ticked it | Saving the gatepass |
| **Left gate 14:20** | It left at that time | The guard's tick |

Stock changes when the gatepass is **saved**, not at the tick. Only the Owner can cancel a tick.

### Job Work Order

| Status | Meaning | Reached by |
| --- | --- | --- |
| **Open** | Nothing delivered yet | Saving the order |
| **Partly delivered** | Less than the ordered metres | Deliveries |
| **Delivered** | The ordered metres or more | Deliveries |
| **Closed** | Finished | Ticking **Closed**. Refused while the client's yarn or cloth is here. |

An order can be opened again by editing it and removing the tick.

## 6. Workers

| Record | Status | Meaning |
| --- | --- | --- |
| Salary Sheet, Contract Pay Sheet | **Unpaid**, **Partly paid**, **Paid** | How much of the sheet has been paid with Pay Worker |
| Advance or loan | **Open** | Part or all is still to be recovered |
| | **Recovered** | All was taken from pay |
| | **Written off** | The Owner gave up the rest |
| Pay Worker | **Paid** | Money was given |
| Final Settlement | **Settled**, **Balance pending** | Whether anything is still open |
| Attendance line | Present, Absent, Leave, Half day, Holiday | One value per worker and day |

These follow the worker ledger. If a Pay Worker is cancelled, the sheet and the advances go back to their earlier status by themselves. If you may not see salaries, some of these show only **Saved**.

## 7. Payment invoice

This exists only when payment authorization is switched on.

```mermaid
stateDiagram-v2
    [*] --> Draft
    [*] --> PendingVerification
    Draft --> PendingVerification: Save as complete
    Draft --> AwaitingSignedInvoice: Print
    PendingVerification --> AwaitingSignedInvoice: Print
    AwaitingSignedInvoice --> AwaitingApproval: Upload the signed copy
    AwaitingApproval --> AwaitingSignedInvoice: Ask for a new copy
    AwaitingApproval --> Approved: Approve
    PendingVerification --> Approved: Approve directly
    AwaitingSignedInvoice --> Approved: Approve directly
    AwaitingApproval --> Rejected: Reject
    Rejected --> AwaitingApproval: Upload a new signed copy
    Approved --> Paid: Used by a payment
```

| Status | Meaning | Who moves it on |
| --- | --- | --- |
| **Draft** | Not complete | The person who prepared it |
| **Pending Verification** | Complete, not printed. It can still be edited. | The person who prepared it |
| **Awaiting Signed Invoice** | Printed. It can no longer be edited. | Whoever uploads the signed copy |
| **Awaiting Approval** | The signed copy is there | A person with Payment Approval rights |
| **Approved** | One payment may use it, for the same recipient and amount | The cashier |
| **Rejected** | Refused, with a reason | Whoever uploads a new signed copy. It then waits for approval again. |
| **Paid** | A payment uses it | Cancelling that payment makes it Approved again |
| **Cancelled** | Withdrawn, with a reason | Nobody |

- A decision needs the server. It cannot be made offline.
- An Accountant cannot approve their own invoice, and cannot approve directly without a signed copy.
- It can also be rejected before the signed copy arrives. It can be cancelled at any time until it is paid.
- The invoice changes **no** money. The payment does.

## 8. Masters, users and months

| Record | Status | Effect | Who |
| --- | --- | --- | --- |
| Master | **Active** / **Inactive** | Inactive ones cannot be chosen. Old entries keep the name. | Who may edit the master |
| User | **Active** / **Inactive** | Inactive people cannot sign in. An open program signs them out at its next sync. | The Owner |
| Feature | **On** / **Off** | Off: no new entries. Saved ones stay readable. | The Owner |
| Month | **Open** / **Locked** | Locked: nothing can be saved, edited or cancelled with a date in it | The Owner |
| Integrity Check | **Pass** / **Fail** | None. It only reports. | Runs on request, or on the server |

All of these can be turned back. Switching a feature off is refused while open records need it, for example cloth at a processor.

## 9. Retired

The old inward and outward gatepasses (from an earlier version) had the statuses Pending, Returned and Voided. The feature is off by default. Old records stay readable.

## Source and verification

- **Verified** (source read): `document.status` check in `src/stockflow/infrastructure/db/migrations/`; views `sizing_order` and `beam` in
  `0019_documents.sql` and `0055_opening_stock.sql`; `status_text` in the files of `src/stockflow/services/ops/`; `bill_state` and
  `cheque_state` in `src/stockflow/services/books.py`; `loom_board` in `src/stockflow/services/ops/queries.py`;
  `src/stockflow/services/approvals.py`, `payment_auth.py`, `conflict_service.py`;
  `supabase/migrations/20270208000000_payment_invoice_add_permission.sql`.
- **Verified** (run): `tests/test_approval_requests.py`, `tests/test_accept_s8.py`, and saves in the states active and pending.
- **Not verified**: payment invoice decisions and sync refusals against a real server.
