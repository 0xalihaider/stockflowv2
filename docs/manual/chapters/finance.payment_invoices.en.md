#### 1. Business Purpose

A payment invoice is a request to pay money. No money should leave the company without one that is approved. It covers salaries, advances, reimbursements, supplier, contractor, sizing, processing, packing, job work and transport payments, expenses paid from an account, and customer refunds. Money received is not affected.

##### When to use it

- The feature **Payment Authorization** is on in Feature Control, and you want to pay someone. The feature is off at first, and then this menu is not shown.

##### Before you start

- The feature is switched on by the Owner.
- The recipient exists as a party or an employee. A typed name is accepted only for the categories Expense and Reimbursement.

##### Example (DEMO DATA)

Demo Yarn Supplier must get Rs 50,000. The accountant creates payment invoice PI-0001 with the category Supplier payment. A Manager approves it. The accountant then saves a Make Payment entry of exactly Rs 50,000 for the same supplier, and PI-0001 shows Paid.

#### 2. UI Overview

List columns:

| Column | What it shows |
|---|---|
| **Invoice No** | PI-0001, or PI-A-0001 on a PC with the code A |
| **Date** | Invoice date |
| **Recipient** | Who gets the money |
| **Type** | Recipient type |
| **Category** | Kind of payment |
| **Amount** | Rupees to pay |
| **Purpose** | Why it is paid |
| **Created by** | Who made the request |
| **Verification** | State of the signed copy |
| **Status** | One of the eight statuses in section 6 |

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

##### The window for a new payment invoice

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Invoice date** | Yes | Date | Day of the request | 29-12-2026 | Starts on today | Printed invoice |
| **Recipient type** | Yes | List: Employee, Supplier, Contractor, Customer, Transporter, Other | What kind of person or firm is paid | Supplier | Decides which names are offered | Matching with the payment |
| **Recipient** | Yes | List, or typed for Expense and Reimbursement | Who gets the money | Demo Yarn Supplier | Must be chosen from the list for the other categories | Must equal the party or worker of the payment |
| **Category** | Yes | List: Supplier payment, Contractor payment, Salary, Advance, Reimbursement, Expense, Refund, Other | Decides which screen may use the approval | Supplier payment | Required | See the table in section 6 |
| **Amount** | Yes | Number, at most 2 decimals | Rupees to pay | 50000 | Above 0 | Must equal the amount of the payment |
| **Purpose** | Yes | Text | Why the money is paid | Yarn bill BE-0001 | Required | Printed invoice |
| **Payment method** | Yes | List: Cash, Bank transfer, Cheque | How it will be paid | Bank transfer | Starts with the first choice | Printed invoice |
| **Reference** | No | Text | A bill number or other note | BE-0001 | May stay empty | Printed invoice |
| **Remarks** | No | Text | Anything else | Urgent | May stay empty | Printed invoice |
| **Authorized by (owner)** | No | Text | Name of the person who signs | Demo Owner | May stay empty | Printed invoice |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **View signed copy** | Opens the attached signed paper |
| **New** | Opens the window for a new payment invoice |
| **Edit** | Changes an invoice that is still Draft or Pending Verification |
| **Print** | Prints the invoice for signature. The status becomes Awaiting Signed Invoice |
| **Attach signed copy** | Adds a photo or scan of the signed paper: JPG, PNG, WebP, BMP or PDF |
| **Cancel invoice** | Asks for a reason and cancels the request |
| **Save** | In the window: checks the boxes and sends the request. Status Pending Verification |
| **Save as draft** | In the window: keeps the request with you. Status Draft |
| **Cancel** | In the window: closes it without saving |

#### 5. Step-by-Step Workflow

1. Open **Finance > Payment Invoices** and click **New**.
2. Enter the date, recipient type, recipient, category, amount, purpose and payment method.
3. Click **Save**. The status is **Pending Verification**. **Save as draft** keeps it with you instead.
4. For the owner's signature click **Print**, get the paper signed, then **Attach signed copy** and confirm. The status becomes **Awaiting Approval**.
5. An approver decides on the **Payment Approval** screen. A Manager or the Owner can also approve without a signed paper.
6. After **Approved**, record the money on the usual screen: Make Payment, Daily Expenses, Advances and Loans, Pay Worker, Final Settlement or Sales Return. The invoice then shows **Paid**.

##### Change, cancel or delete

- **Change:** only while the status is Draft or Pending Verification. To change an approved one, cancel it and make a new one.
- **Cancel:** press **Cancel invoice** and type a reason.
- **Delete:** not possible.

##### Common mistakes

- Paying a slightly different amount from the approved one. The payment is refused.
- Choosing the wrong category. The payment screen does not find the approval.
- Thinking that uploading a photo approves the invoice. It approves nothing.

#### 6. Business Logic

- Statuses: Draft, Pending Verification, Awaiting Signed Invoice, Awaiting Approval, Approved, Rejected, Paid, Cancelled.
- Supplier payment, Contractor payment and Other are used by Make Payment. Expense and Reimbursement are used by Daily Expenses. Refund is used by Sales Return, Advance by Advances and Loans, and Salary by Pay Worker and Final Settlement.
- Each approval pays one entry only.
- Invoices for employees are shown only to people who may see salaries, and to the person who made them.
- A second open invoice for the same recipient, amount and category asks you to confirm.

#### 7. Calculations and Validations

- Recipient and amount of the payment must equal those of an approved invoice of the right category.
- The amount must be above 0 with at most 2 decimals.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Money books | No change. Money moves only when the payment entry is saved |
| Payment invoice | Status changes and the history of who did what |
| Payment entry | Linked to the invoice, which becomes Paid |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `finance.payment_invoices` |
| Rules | `src/stockflow/services/payment_auth.py` (`PaymentAuthService`, `claim`) |
| Screen | `src/stockflow/ui/pages/payment_auth.py` (`PaymentInvoicesPage`) |
| Guide for the owner | `docs/PAYMENT_AUTHORIZATION.md` |
| Tests that use it | `tests/test_payment_auth.py` |

#### 10. Module Dependencies

- **Needs:** Parties, Employees, Feature Control.
- **Feeds:** Payment Approval, Make Payment, Daily Expenses, Advances and Loans, Pay Worker, Sales Return.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `choose the recipient from the list for …` | Pick a saved party or employee, or change the category |
| `enter an amount above 0, with at most 2 decimals` | Correct the amount |
| `it can be edited only before it is printed` | Cancel it and make a new one |
| `print the invoice first; a decided invoice takes no new copy` | Print before attaching, or make a new invoice |
| `Payment authorization is switched off in Feature Control` | Ask the Owner to switch it on |
| `no approved payment invoice for this recipient and amount. Create one under Finance > Payment Invoices` | Seen on the payment screen. Create the invoice and have it approved |

#### 12. Edge Cases

- Creating, printing and uploading work offline. Approval needs internet.
- Two PCs without a PC code can give the same number offline.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save a payment with no approved invoice while the feature is on | Refused |
| Approve an invoice, then pay the same amount to the same recipient | Saved, and the invoice shows Paid |
| Try to pay again with the same invoice | Refused |

#### 14. Known Issues

- The feature is off by default. The final decision about its use is with the client (PD-100).

#### 15. Change-Impact Analysis

Switching the feature on affects all six screens that pay money. Tell the office before you do it.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** A real approval against a server and the printed invoice on paper.
