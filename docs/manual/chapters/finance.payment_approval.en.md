#### 1. Business Purpose

Payment Approval is where a Manager or the Owner says yes or no to a payment invoice.

##### When to use it

- A payment invoice waits for a decision.

##### Before you start

- The feature **Payment Authorization** is on.
- Your role may approve. An Accountant may accept a signed paper made by someone else, but cannot approve without a signed paper and cannot approve their own invoice.
- The PC is online and signed in.

##### Example (DEMO DATA)

PI-0001 for Rs 50,000 to Demo Yarn Supplier is Awaiting Approval. The Manager presses **View signed copy**, sees the signature and presses **Approve signed invoice**. The status is now Approved.

#### 2. UI Overview

List columns:

| Column | What it shows |
|---|---|
| **Invoice No** | Number of the payment invoice |
| **Date** | Invoice date |
| **Recipient** | Who gets the money |
| **Type** | Recipient type |
| **Category** | Kind of payment |
| **Amount** | Rupees to pay |
| **Purpose** | Why it is paid |
| **Created by** | Who made the request |
| **Verification** | State of the signed copy |
| **Status** | Current status |

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **View signed copy** | Opens the photo or scan of the signed paper |
| **Approve signed invoice** | Approves on the strength of the signed paper. You must open the copy first |
| **Approve Payment** | Approves without a signed paper. Not for an Accountant |
| **Reject** | Refuses the request. Asks for a reason |
| **Request new copy** | Asks for a clearer or correct signed paper. Asks for a reason |

#### 5. Step-by-Step Workflow

1. Open **Finance > Payment Approval**. The filter **Status** can show "Waiting for a decision".
2. Select the invoice and check recipient, amount and purpose.
3. Press **View signed copy** if there is one.
4. Press **Approve signed invoice** or **Approve Payment**, or press **Reject** or **Request new copy** and type a reason.
5. Tell the accountant. The payment is recorded on the usual screen.

##### Change, cancel or delete

- A decision is not edited. A wrong approval that is not paid yet can be cancelled in Payment Invoices with a reason.

##### Common mistakes

- Approving without comparing the amount with the bill.
- Working offline. A decision needs the server.

#### 6. Business Logic

- Approving moves no money. It only allows one matching payment.
- The invoice list is the same as in Payment Invoices, with decision buttons instead of entry buttons.

#### 7. Calculations and Validations

Nothing is calculated.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Payment invoice | Status Approved or Rejected, or back to waiting for a signed copy |
| Money books | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.payment_approval` |
| Rules | `src/stockflow/services/payment_auth.py` |
| Screen | `src/stockflow/ui/pages/payment_auth.py` (`PaymentInvoicesPage` in approval mode) |
| Tests that use it | `tests/test_payment_auth.py` |

#### 10. Module Dependencies

- **Needs:** Payment Invoices, Roles and Permissions, Feature Control.
- **Feeds:** Make Payment, Daily Expenses, Advances and Loans, Pay Worker, Sales Return.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `has no uploaded signed invoice waiting for approval` | Use Approve Payment, or ask for the signed copy |
| `An accountant cannot approve this; a Manager or the Owner decides` | Ask a Manager or the Owner |
| `a decision needs the server` | Connect to the internet and sign in |
| `is already …` | Someone else decided. Refresh the list |

#### 12. Edge Cases

- With the feature off, the menu is not shown and payments work without approval.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Sign in as Accountant and press Approve Payment | Refused |
| Approve while offline | Refused with "a decision needs the server" |

#### 14. Known Issues

- This screen is separate from the approval list for large expenses, large advances, over-receipts and credit overrides.

#### 15. Change-Impact Analysis

A change in who may approve must be made in the program and on the server together.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** A real approval against a server.
