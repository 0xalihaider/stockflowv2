# 10. Money

To **allocate** a payment means to say which bill it pays. The program offers the oldest bill first. You can change the amounts in the list. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: a cheque from the buyer

**Goal.** Receive a part of the invoice by cheque.

**Where.** Finance > Receive Payment.

**Fill the form.**

<!-- demo:receipt1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `24-11-2026` | The day you got the cheque. |
| Party (required) | `Demo Cloth Buyer` | Who pays. Their open invoices appear in the list. |
| Amount Received (required) | `50000` | Less than the invoice: a partial payment. |
| Into Account (required) | `Demo Bank` | The account the cheque goes into. |
| **How it was received** |  |  |
| Mode (Auto) | `Cheque` | A cheque is followed in the Cheque Register. |
| Cheque No (for cheques) | `0051` | The number on the cheque. |
| Cheque Date (for cheques) | `26-11-2026` | The date written on the cheque. |
| Cheque Bank | `Demo Buyer Bank` | The bank on the cheque. |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Notes |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Invoice No | SA-0001 | Calculated or copied by the program. Invoice number |
| Invoice Date | 20-11-2026 | Calculated or copied by the program. Date of the invoice |
| Balance | 111,500.00 | Calculated or copied by the program. Still unpaid |
| Receive | leave 50,000.00 | Money of this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 50,000.00 |
| Advance from Party | 0.00 |

Under the form: `Receivable: 111,500.00`

After you press **Save** the message is `Saved RCV-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Cloth Buyer | Credit 50,000.00 |

<!-- /demo -->

![a cheque from the buyer](screenshots/demo/receipt1.png)

**What else changes.** The buyer owes less at once. The bank does **not** change yet: a cheque is only a promise.

**Check it.** Finance > Cheque Register shows the cheque as pending.

**Next.** Clear it.

## Exercise 2: the cheque is cleared

**Goal.** The bank says that the money has come.

**Where.** Finance > Cheque Register, tab **Change Status**.

**Fill the form.**

<!-- demo:cleared -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Cheque** |  |  |
| Status Date (Auto) | `26-11-2026` | The day the bank paid it. |
| Cheque (required) | `RCV-0002 cheque 0051 (50,000.00)` | Cheques that are still open are listed. |
| New Status (required) | `Cleared` | The money has really come. |
| Deposited To (if deposited) | leave empty | Account it was deposited to |
| Bounce Charge (if bounced) | leave empty | Charge for a bounced cheque |
| Notes | leave empty | Notes |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Cheque No | 51.00 |
| Amount | 50,000.00 |

After you press **Save** the message is `Saved CS-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Bank | In 50,000.00 |

<!-- /demo -->

![the cheque is cleared](screenshots/demo/cleared.png)

**What else changes.** Now 50,000 are in the bank.

**Check it.** The form shows the cheque number as `51.00`. The register shows the right number, `0051`.

**Next.** Receive cash.

## Exercise 3: two receipts in cash

**Goal.** Receive another part, and receive more than the bill.

**Where.** Finance > Receive Payment.

The buyer pays 20,000:

<!-- demo:receipt2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `25-11-2026` | The day of the money. |
| Party (required) | `Demo Cloth Buyer` | The same buyer pays again. |
| Amount Received (required) | `20000` | Another part of the same invoice. |
| Into Account (required) | `Demo Cash` | Cash goes in the cash box. |
| **How it was received** |  |  |
| Mode (Auto) | leave empty: the program fills it | Cash, bank transfer, cheque or online |
| Cheque No (for cheques) | leave empty | Number printed on the cheque |
| Cheque Date (for cheques) | leave empty | Date written on the cheque |
| Cheque Bank | leave empty | Bank of the cheque |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Notes |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Invoice No | SA-0001 | Calculated or copied by the program. Invoice number |
| Invoice Date | 20-11-2026 | Calculated or copied by the program. Date of the invoice |
| Balance | 61,500.00 | Calculated or copied by the program. Still unpaid |
| Receive | leave 20,000.00 | Money of this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 20,000.00 |
| Advance from Party | 0.00 |

Under the form: `Receivable: 61,500.00`

After you press **Save** the message is `Saved RCV-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Cloth Buyer | Credit 20,000.00 |
| Cash and Bank Book | Demo Cash | In 20,000.00 |

<!-- /demo -->

The job work client pays 5,000 for a bill of 2,700. The rest is an **advance**: money you hold for later bills.

<!-- demo:receipt3 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `25-11-2026` | The day of the money. |
| Party (required) | `Demo Job Client` | The job work client. |
| Amount Received (required) | `5000` | More than the bill of 2,700. The rest is kept as an advance. |
| Into Account (required) | `Demo Cash` | Cash. |
| **How it was received** |  |  |
| Mode (Auto) | leave empty: the program fills it | Cash, bank transfer, cheque or online |
| Cheque No (for cheques) | leave empty | Number printed on the cheque |
| Cheque Date (for cheques) | leave empty | Date written on the cheque |
| Cheque Bank | leave empty | Bank of the cheque |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Notes |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Invoice No | JD-001 | Calculated or copied by the program. Invoice number |
| Invoice Date | 16-11-2026 | Calculated or copied by the program. Date of the invoice |
| Balance | 2,700.00 | Calculated or copied by the program. Still unpaid |
| Receive | leave 2,700.00 | Money of this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 2,700.00 |
| Advance from Party | 2,300.00 |

Under the form: `Receivable: 2,700.00`

The program asks **Save anyway?** with this text; choose **Yes**: `this is more than the receivable (2,700.00); the rest is an advance`

After you press **Save** the message is `Saved RCV-0004`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Job Client | Credit 5,000.00 |
| Cash and Bank Book | Demo Cash | In 5,000.00 |

<!-- /demo -->

**What else changes.** The cash box has 25,000 more.

**Check it.** Finance > Party Ledger, Demo Job Client: you now owe them 2,300.

**Next.** A cheque that bounces.

## Exercise 4: a cheque bounces

**Goal.** See how a payment is taken back.

Finance > Receive Payment:

<!-- demo:receipt4 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Receipt** |  |  |
| Date (Auto) | `27-11-2026` | The day you got the cheque. |
| Party (required) | `Demo Cloth Buyer` | The buyer. |
| Amount Received (required) | `10000` | A second cheque. It will bounce. |
| Into Account (required) | `Demo Bank` | The bank. |
| **How it was received** |  |  |
| Mode (Auto) | `Cheque` | A cheque. |
| Cheque No (for cheques) | `0052` | Its number. |
| Cheque Date (for cheques) | `28-11-2026` | Its date. |
| Cheque Bank | leave empty | Bank of the cheque |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Notes |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Invoice No | SA-0001 | Calculated or copied by the program. Invoice number |
| Invoice Date | 20-11-2026 | Calculated or copied by the program. Date of the invoice |
| Balance | 41,500.00 | Calculated or copied by the program. Still unpaid |
| Receive | leave 10,000.00 | Money of this entry |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 10,000.00 |
| Advance from Party | 0.00 |

Under the form: `Receivable: 41,500.00`

After you press **Save** the message is `Saved RCV-0005`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Cloth Buyer | Credit 10,000.00 |

<!-- /demo -->

Finance > Cheque Register, tab **Change Status**:

<!-- demo:bounced -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Cheque** |  |  |
| Status Date (Auto) | `30-11-2026` | The day the bank refused it. |
| Cheque (required) | `RCV-0005 cheque 0052 (10,000.00)` | Cheque 0052. |
| New Status (required) | `Bounced` | The bank did not pay. The invoice is open again. |
| Deposited To (if deposited) | leave empty | Account it was deposited to |
| Bounce Charge (if bounced) | `500` | Added to what the buyer owes you. What your own bank takes is a separate expense. |
| Notes | leave empty | Notes |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Cheque No | 52.00 |
| Amount | 10,000.00 |

After you press **Save** the message is `Saved CS-002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Cloth Buyer | Debit 10,000.00 |
| Party Ledger | Demo Cloth Buyer | Debit 500.00 |

<!-- /demo -->

**What else changes.** The buyer owes the 10,000 again, and the charge of 500. The bank never changed. If your own bank also takes a fee, record it in Daily Expenses.

**Check it.** The Party Ledger of the buyer has two lines with the type *Cheque bounced*.

**Next.** Pay your own bills.

## Exercise 5: a part payment to the supplier

**Goal.** Pay 100,000 of the yarn bill.

**Where.** Finance > Make Payment.

**Fill the form.**

<!-- demo:payment1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `25-11-2026` | The day you paid. |
| Party (required) | `Demo Yarn Traders` | Who you pay. Their open bills appear in the list. |
| Amount Paying (required) | `100000` | Part of what you owe. |
| From Account (required) | `Demo Bank` | The money leaves this account. |
| **How it was paid** |  |  |
| Mode (Auto) | leave empty: the program fills it | How it is paid: cash, bank transfer or cheque |
| Cheque No (for cheques) | leave empty | Number printed on the cheque |
| Cheque Date (for cheques) | leave empty | Date written on the cheque |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Any remark you want to keep |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Bill | BE-0001 | Calculated or copied by the program. Payable / receivable |
| Date | 02-11-2026 | Calculated or copied by the program. Date of the bill |
| Balance | 284,000.00 | Calculated or copied by the program. Still unpaid on this bill |
| Pay | leave 100,000.00 | Money being paid |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 100,000.00 |
| Unallocated (advance) | 0.00 |

Under the form: `Payable to this party: 284,000.00`

After you press **Save** the message is `Saved PAY-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Yarn Traders | Debit 100,000.00 |
| Cash and Bank Book | Demo Bank | Out 100,000.00 |

<!-- /demo -->

![a part payment to the supplier](screenshots/demo/payment1.png)

**What else changes.** The bank falls. The bill stays open with 184,000.

**Check it.** Finance > Payables shows the bill as Partly Paid.

**Next.** Pay by cheque.

## Exercise 6: pay by cheque

**Goal.** Pay the sizing unit with your own cheque.

Finance > Make Payment:

<!-- demo:payment2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `26-11-2026` | The day you gave the cheque. |
| Party (required) | `Demo Sizing Works` | The sizing unit. |
| Amount Paying (required) | `18000` | The first bill, in full. |
| From Account (required) | `Demo Bank` | Your bank account. |
| **How it was paid** |  |  |
| Mode (Auto) | `Cheque` | You pay with your own cheque. |
| Cheque No (for cheques) | `000101` | The number on your cheque. |
| Cheque Date (for cheques) | `30-11-2026` | They can cash it from this date. |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Any remark you want to keep |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Bill | SO-001 | DB-001 | Calculated or copied by the program. Payable / receivable |
| Date | 06-11-2026 | 07-11-2026 | Calculated or copied by the program. Date of the bill |
| Balance | 18,000.00 | 15,000.00 | Calculated or copied by the program. Still unpaid on this bill |
| Pay | leave 18,000.00 | leave 0.00 | Money being paid |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 18,000.00 |
| Unallocated (advance) | 0.00 |

Under the form: `Payable to this party: 33,000.00`

After you press **Save** the message is `Saved PAY-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Sizing Works | Debit 18,000.00 |

<!-- /demo -->

Your bank does not change yet. When the sizing unit has taken the money, open Finance > Cheque Register, tab **Change Status**:

<!-- demo:cleared2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Cheque** |  |  |
| Status Date (Auto) | `30-11-2026` | The day the bank paid your cheque. |
| Cheque (required) | `PAY-0003 cheque 000101 (18,000.00)` | Your own cheque 000101. |
| New Status (required) | `Cleared` | Only now does the money leave your bank account. |
| Deposited To (if deposited) | leave empty | Account it was deposited to |
| Bounce Charge (if bounced) | leave empty | Charge for a bounced cheque |
| Notes | leave empty | Notes |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Cheque No | 101.00 |
| Amount | 18,000.00 |

After you press **Save** the message is `Saved CS-003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Bank | Out 18,000.00 |

<!-- /demo -->

Then pay a part of the printer's bill in cash:

<!-- demo:payment3 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `26-11-2026` | The day you paid. |
| Party (required) | `Demo Print House` | The printer. |
| Amount Paying (required) | `5000` | Part of the bill of 8,700. |
| From Account (required) | `Demo Cash` | Cash. |
| **How it was paid** |  |  |
| Mode (Auto) | leave empty: the program fills it | How it is paid: cash, bank transfer or cheque |
| Cheque No (for cheques) | leave empty | Number printed on the cheque |
| Cheque Date (for cheques) | leave empty | Date written on the cheque |
| Reference | leave empty | Bank or slip reference |
| Notes | leave empty | Any remark you want to keep |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Why |
| --- | --- | --- |
| Bill | DPH-77 | Calculated or copied by the program. Payable / receivable |
| Date | 17-11-2026 | Calculated or copied by the program. Date of the bill |
| Balance | 8,700.00 | Calculated or copied by the program. Still unpaid on this bill |
| Pay | leave 5,000.00 | Money being paid |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Allocated | 5,000.00 |
| Unallocated (advance) | 0.00 |

Under the form: `Payable to this party: 8,700.00`

After you press **Save** the message is `Saved PAY-0004`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Print House | Debit 5,000.00 |
| Cash and Bank Book | Demo Cash | Out 5,000.00 |

<!-- /demo -->

**What else changes.** Payables and both accounts.

**Check it.** Demo Sizing Works still has the bill of the ready beam, 15,000.

**Next.** Record costs.

## Exercise 7: a bill for spare parts

**Goal.** Buy something on credit that is not yarn.

**Where.** Finance > Payables, tab **Purchase Bills**.

**Fill the form.**

<!-- demo:purchase_bill -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Bill** |  |  |
| Date (Auto) | `25-11-2026` | The date on the bill. |
| Supplier (required) | `Demo Spares Store` | Who you bought from on credit. |
| Supplier Invoice No | `DSS-9` | The number on their bill. |
| Expense Head (required) | `Demo Loom Spares` | The kind of cost. |
| Description | `Shuttle parts` | What you bought. |
| Amount (required) | `6000` | The bill total. |
| **Cost month and credit days** (closed group: click it to open) |  |  |
| For Month (YYYY-MM) | leave empty | Month whose cost this belongs to |
| Credit Days | leave empty | Days allowed to pay |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Due Date | 25-12-2026 |

After you press **Save** the message is `Saved PB-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Party Ledger | Demo Spares Store | Credit 6,000.00 |

<!-- /demo -->

![a bill for spare parts](screenshots/demo/purchase_bill.png)

**What else changes.** A new payable, and a cost of November.

**Check it.** You pay it later with Make Payment, like any bill.

**Next.** Pay an expense.

## Exercise 8: a daily expense with a photo of the receipt

**Goal.** Pay the electricity bill and attach its paper.

**Where.** Finance > Daily Expenses.

Take any picture that is **not** a real paper, for example a photo of a page on which you wrote *DEMO electricity bill, Rs 12,000*. Press **Attach photo** and choose the file. The picture stays on this PC until a server is connected.

**Fill the form.**

<!-- demo:expense1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Expense** |  |  |
| Date (Auto) | `26-11-2026` | The day you paid. |
| Head (required) | `Demo Electricity` | The kind of cost. |
| Amount (required) | `12000` | What you paid. |
| Paid From (blank = on credit) | `Demo Bank` | The account the money left. |
| Description | `November bill` | A short note. |
| Paid To | `Demo Electricity Company` | Who got the money. |
| **On credit** |  |  |
| Party (on credit) (if on credit) | leave empty | Party the amount is payable to, when on credit |
| Credit Days | leave empty | Days allowed to pay |
| **Cost month and loom** (closed group: click it to open) |  |  |
| For Month (YYYY-MM) | leave empty | Month whose cost this belongs to |
| Loom | leave empty | Loom the cost is for |

After you press **Save** the message is `Saved EX-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Bank | Out 12,000.00 |

<!-- /demo -->

![a daily expense with a photo of the receipt](screenshots/demo/expense1.png)

**What else changes.** The bank falls and the cost of the month rises.

**Check it.** Click the entry in the list. The Detail View has the tab **Attachments** with the picture.

**Next.** One small expense and a transfer.

## Exercise 9: a small expense and a transfer

Finance > Daily Expenses:

<!-- demo:expense2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Expense** |  |  |
| Date (Auto) | `26-11-2026` | The day you paid. |
| Head (required) | `Demo Tea and Food` | The kind of cost. |
| Amount (required) | `500` | What you paid. |
| Paid From (blank = on credit) | `Demo Cash` | The cash box. |
| Description | leave empty | What it was for |
| Paid To | `Demo Canteen` | Who got the money. |
| **On credit** |  |  |
| Party (on credit) (if on credit) | leave empty | Party the amount is payable to, when on credit |
| Credit Days | leave empty | Days allowed to pay |
| **Cost month and loom** (closed group: click it to open) |  |  |
| For Month (YYYY-MM) | leave empty | Month whose cost this belongs to |
| Loom | leave empty | Loom the cost is for |

After you press **Save** the message is `Saved EX-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 500.00 |

<!-- /demo -->

Finance > Cash and Bank Book, tab **Account Transfer**. Bring cash from the bank for the wages:

<!-- demo:transfer -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Transfer** |  |  |
| Date (Auto) | `28-11-2026` | The day you took the cash from the bank. |
| From Account (required) | `Demo Bank` | The money leaves here. |
| To Account (required) | `Demo Cash` | The money comes here. |
| Amount (required) | `50000` | For the wages. |
| Notes | leave empty | Notes |

After you press **Save** the message is `Saved AT-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Bank | Out 50,000.00 |
| Cash and Bank Book | Demo Cash | In 50,000.00 |

<!-- /demo -->

**What else changes.** A transfer is neither income nor cost.

**Next.** Check the page.

## Check the page

<!-- demo:money.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Party Ledger | Demo Cloth Buyer | **42,000.00** |
| Finance > Party Ledger | Demo Job Client (minus = you hold their advance) | **-2,300.00** |
| Finance > Party Ledger | Demo Yarn Traders | **-184,000.00** |
| Finance > Party Ledger | Demo Sizing Works | **-15,000.00** |
| Finance > Party Ledger | Demo Print House | **-3,700.00** |
| Finance > Party Ledger | Demo Spares Store | **-6,000.00** |
| Finance > Cash and Bank Book | Demo Bank | **835,000.00** |
| Finance > Cash and Bank Book | Demo Cash | **169,820.00** |

<!-- /demo -->

## Next

Go to [11. Workers and pay](11-payroll.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run. The attached picture was drawn by the script.
- `src/stockflow/services/ops/finance.py`, `purchase.py`.
- Screen chapters: [Receive Payment](../../finance/8-6-receive-payment.md), [Make Payment](../../finance/8-4-make-payment.md), [Cheque Register](../../finance/8-8-cheque-register.md), [Daily Expenses](../../finance/8-10-daily-expenses.md).
