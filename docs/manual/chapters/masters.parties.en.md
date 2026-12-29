#### 1. Business Purpose

Parties is the address book of every firm or person you trade with: suppliers, buyers, sizing units, job work clients, processors and transporters. The credit rules of each party are set here.

##### When to use it

- Before the first bill or sale with a new firm.
- When credit limit, credit days or address change.

##### Before you start

- Nothing else is needed. Do it early, because most screens ask for a party.
- Credit limits need the right "Credit limits" (menu key `masters.credit_limits`, Edit). Opening balances need the right for manual ledger entries.

##### Example (DEMO DATA)

Demo Buyer A is a Company with the role Buyer, credit limit Rs 100,000, credit days 30 and over-limit action Warn. At the start it owed you Rs 5,000: Opening Balance 5000, side Receivable, as of 01-12-2026.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Party** | Party Name, Party Type, Roles | Open |
| **Contact** | Contact Person, Phone, Address, City | Open |
| **Tax numbers, delivery and rates** | Delivery Addresses, NTN, STRN, CNIC, Over-limit Action, Block if overdue more than (days), Sizing Rate per Beam, Grey Sale Rate per Meter, Printed Sale Rate per Meter, Packed Sale Rate per Meter, Printing Rate per Meter, Packing Rate per Piece, Conversion Rate per Pick | Closed. Click the heading to open it |
| **Balance and credit** | Opening Balance, Opening Balance Side, Opening As Of, Reason for Change, Credit Limit (Rs), Credit Days | Open |

List columns (parties):

| Column | What it shows |
|---|---|
| **Code** | Number of the party. "Waiting for sync" until the server gives it |
| **Party Name** | Name |
| **Type** | Company or Person |
| **City** | Town |
| **Credit Limit (Rs)** | Limit |
| **Current Balance** | + they owe you, − you owe them |
| **Available Credit** | Limit − size of the balance |
| **Cloth Held (m)** | Meters of your cloth at this party, for example at a processor |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Party Name** | Yes | Text | Name of the firm or person | Demo Buyer A | Required. Must be unique among active parties | All screens with a party |
| **Party Type** | Yes | Choose from the list: Company, Person. Starts filled | Company or person | Company | Required. Starts as Company | Information |
| **Roles** | Yes | Tick one or more | What the party does for you. One party can have several | Buyer | Required, at least one | Decides on which screens the party is offered |
| **Contact Person** | No | Text | Who to call | Demo Manager | May stay empty | Detail View |
| **Phone** | No | Text | Phone number | 0300-0000000 | May stay empty | Detail View |
| **Address** | No | Text | Main address | Demo Market | May stay empty | Detail View |
| **Delivery Addresses** (closed group) | No | Text, one per line | Other places for delivery, one per line | Demo Store 2 | May stay empty | Detail View |
| **City** | No | Text | Town | Demo City | May stay empty | List |
| **NTN** (closed group) | No | Text | Tax number | 0000000-0 | May stay empty | Detail View |
| **STRN** (closed group) | No | Text | Sales tax number | 00-00-0000-000-00 | May stay empty | Detail View |
| **CNIC** (closed group) | No | Text | Identity card number of a person | 00000-0000000-0 | May stay empty | Detail View |
| **Opening Balance** | No | Number, starts at 0 | Amount open on the day you start with StockFlow | 5000 | Starts at 0 | Party Ledger |
| **Opening Balance Side** | No | Choose from the list: Receivable, Payable. Starts filled | Receivable = they owe you. Payable = you owe them | Receivable | Starts as Receivable | Party Ledger |
| **Opening As Of** | No | Date, may be empty | Date of the opening balance | 01-12-2026 | May stay empty | Party Ledger |
| **Reason for Change** | No | Text | Why the opening balance changes | Old book checked again | Required when a saved opening balance changes | Audit Log |
| **Credit Limit (Rs)** | No | Number, starts at 0 | Highest balance allowed | 100000 | Starts at 0. For a buyer 0 means cash only | Credit check in sales |
| **Credit Days** | No | Number, starts at 0 | Days until a bill is due | 30 | Starts at 0 | Due dates of sales and bills |
| **Over-limit Action** (closed group) | No | Choose from the list: Warn, Block. Starts filled | Warn = a warning only. Block = a reason or an approval is needed | Warn | Starts from Settings | Credit check in sales |
| **Block if overdue more than (days)** (closed group) | No | Number | Oldest unpaid invoice that is still accepted | 30 | Empty = the value in Settings | Credit check in sales |
| **Sizing Rate per Beam** (closed group) | No | Number | Usual rate of a sizing unit | 1500 | May stay empty | Filled in Sizing Input |
| **Grey Sale Rate per Meter** (closed group) | No | Number | Special grey price for this buyer | 245 | Empty = rate of the quality | Filled in Sales Invoice for grey cloth |
| **Printed Sale Rate per Meter** (closed group) | No | Number | Special printed price | 400 | May stay empty | Stored only. See section 14 |
| **Packed Sale Rate per Meter** (closed group) | No | Number | Special packed price | 900 | May stay empty | Stored only. See section 14 |
| **Printing Rate per Meter** (closed group) | No | Number | Usual price of a printer | 45 | May stay empty | Stored only. See section 14 |
| **Packing Rate per Piece** (closed group) | No | Number | Usual price of a packer | 12 | May stay empty | Stored only. See section 14 |
| **Conversion Rate per Pick** (closed group) | No | Number | Usual job work fee | 0.10 | May stay empty | Stored only. See section 14 |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Tax numbers, delivery and rates** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Parties** and press **New**.
2. Type **Party Name** and tick the **Roles**.
3. Fill Contact, then **Credit Limit** and **Credit Days**.
4. Type an opening balance if there was one on your first day.
5. Open **Tax numbers, delivery and rates** if you need these boxes.
6. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Forgetting a role. A processor without the role Printer is not offered in Send for Processing.
- Leaving a buyer's credit limit at 0 and then selling on credit.
- Making the same firm twice with another spelling. Search first.
- Choosing the wrong side of the opening balance.

#### 6. Business Logic

- Rates and credit boxes are read only for a user without the right to change them.
- The balance is never typed. It is counted from the Party Ledger.
- The credit check runs only while the feature **Credit Limits** is on.

#### 7. Calculations and Validations

- Available credit = credit limit − the size of the balance. A balance that you owe uses the limit too.
- Current balance = opening balance + debits − credits.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Party record | Name, roles, credit rules and rates |
| Party ledger | The opening balance as first line |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.parties` |
| Record type | `party` |
| Rules | `src/stockflow/services/party_service.py` |
| Screen | `src/stockflow/ui/pages/parties.py`, `src/stockflow/ui/pages/master_page.py` |
| Server | `supabase/migrations/*_foundation.sql` and later files |
| Tests that use it | `tests/test_party_master.py`, `tests/test_masters.py` |

#### 10. Module Dependencies

- **Feeds:** Bora Entry, Sizing Input, Send for Processing, Job Work Orders, Sales Invoice, Other Sales, Payables, Receivables, Party Ledger, Make Payment, Receive Payment.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | Search for the party. It is already in the list |
| `choose at least one of …` | Tick a role |
| `say why the opening balance changes` | Type the Reason for Change |
| `must be 0 or more` | Type a positive number and use the side box |
| `your role cannot set this` | Ask the Owner for the right |

#### 12. Edge Cases

- One firm that both sells to you and buys from you needs only one record with both roles.
- A deactivated party keeps its ledger and its old entries.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save a party with the role Buyer only | It is offered in Sales Invoice, not as supplier in Bora Entry |
| Set the limit to 0 and sell on credit | "the party buys for cash only" |

#### 14. Known Issues

- The rates Printed Sale, Packed Sale, Printing, Packing and Conversion are stored, but no entry form fills them in today. Type those rates on the entry itself.
- The code is given by the server, so a party made offline has no code until it is synced.

#### 15. Change-Impact Analysis

Credit days change the due dates of new bills only. The credit limit changes the check of every new sale.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
