#### 1. Business Purpose
Records yarn bags (bora) arriving at the factory: own yarn bought from a supplier, or a job-work client's yarn. It
creates the yarn **lots** that later steps draw from, and for own yarn the supplier's bill.

##### Real-world purpose
A lorry reaches the gate with bags of yarn and the supplier's bill or challan. Three things must be recorded at
once: **what arrived** (lots and weight), **what we owe** (the bill) and **what we already paid**. One Bora Entry
does all three, so the store book and the supplier's account cannot drift apart.

For a job-work client the same lorry brings yarn that is **not ours**: it is stocked under the client's name and no
bill is made.

##### Where it sits in the module
Bora Entry is the start of the chain: **Bora Entry** → Sizing Input → Sizing Output → Beam Loading → Daily
Production → Doffing. Side paths from it: Yarn Purchase Return (send yarn back), Bana Issue (weft to a loom), Yarn
Use Change and Waste reuse (Inventory).

##### When to use it, before you start and common mistakes

- **When to use it:** Yarn arrives at the factory, bought by you or sent by a job work client.
- **Before you start:** The supplier or client exists in **Masters > Parties**. For client yarn, open the Job Work Order first.
- **Example (DEMO DATA):** Demo Yarn Supplier delivers 5 bags of 100 Pounds, count 30, use Tana, at Rs 3,000 per 10 Pounds. The bill is 500 ÷ 10 × 3,000 = Rs 150,000 and lot T-031 holds 500 Pounds.

Common mistakes:

- Typing the rate per Pound in the box for the rate per 10 Pounds. Compare with the calculated Rate per Bag.
- Leaving Owner on Own for yarn of a client. The stock would then count as yours.
- Pressing "Save anyway" on the repeated-invoice warning without comparing the two entries.

#### 2. UI Overview
Left: saved entries with Search, From, To, Party and Status filters, Columns, Excel, PDF, Print. Right: form **New Bora
Entry** / **Edit Bora Entry**: header fields, line grid with Add line and Remove line, totals, photo, and Save, New,
Cancel entry. A click on a list row opens the Detail View: tabs Summary, Lines, Effects, Linked entries, Attachments,
History; buttons Prev, Next, Print / PDF, Edit, Cancel entry.

![With saved entries](screenshots/bora_entry_data.png)
![Detail View](screenshots/bora_entry_detail.png)
![Dropdown](screenshots/bora_entry_dropdown.png)
![Warning popup](screenshots/save_anyway_popup.png)

##### The screen in parts
| Part | What it is for |
|---|---|
| List (left) | Every saved entry. Search, From, To, Party and Status narrow it |
| Header form (right, top) | Facts true for the whole delivery: who, when, whose yarn, transport, money |
| Line grid | One row per lot |
| Totals under the grid and summary rows | Calculated; nothing to type |
| Photo | A picture of the supplier's bill or the weighbridge slip |
| Buttons | Save, New, Cancel entry, Add line, Remove line |

#### 3. Field-by-Field Explanation
| Field | Entered | Rules | Used for |
|---|---|---|---|
| Date | Manual; today by default | A date | Bill, due date, stock date |
| Supplier | Dropdown from Parties | Own: Supplier or Job Work Client. Client: Job Work Client only | Bill, ledger, lot |
| Owner | Own (default) / Client (job work) | Decides whether rate and bill exist | Stock ownership |
| Job Work Order | Optional dropdown | Open, Owner = Client, same client | Job reconciliation |
| Invoice No, Vehicle No, Driver Name, Driver Phone, Notes | Manual, optional | Free text, no duplicate check | Reference |
| Credit Days | Manual; blank = party's days | 0 or more | Due Date = Date + Credit Days |
| Paid Now | Manual, optional | Not above the bill | Creates a payment |
| Paid From | Accounts dropdown | Required when Paid Now > 0 | Cash/bank |
| Claim from supplier | Checkbox | Only if own yarn is short | Creates a Debit Note |
| Yarn Type | Line dropdown | Cotton, PC, Polyester, Other | Lot |
| Count | Line, manual | Above 0 | Lot; must match quality later |
| Use | Line dropdown | Tana or Bana | Tana or Bana store |
| Lot No | Line, manual or blank | Blank = next T-### / B-###; unused | Lot identity |
| Bags | Line, manual | Above 0 | Bill Pounds |
| Pounds/Bag | Line; blank = setting `weight_per_bag_lbs` (100) | Above 0 | Bill Pounds |
| Bill Pounds | Calculated | Bags × Pounds/Bag | Bill amount |
| Weighed Pounds | Line; blank = Bill Pounds | Above 0 | Weight that enters stock |
| Short / Excess | Calculated | Weighed − Bill (negative = short) | Warning, claim |
| Rate per 10 Pounds | Line, manual | Required for Own; 0 for Client | Bill and lot cost |

Calculated summary rows: Total Bags, Total Weight (Pounds), Short / Excess (Pounds), Bill Amount, Claim, Debit Note, Due
Date, Gatepass (filled only while `legacy_gatepasses` is on).

##### What each field means and how to fill it
| Field | How to fill it | Why it matters |
|---|---|---|
| Date | The day the yarn arrived, not the day you type it | Starts the credit days and the age of the lot |
| Supplier | Pick the party. If missing, add it in Masters > Parties first. For client yarn only Job Work Clients are accepted | The money and the ownership are tied to this party |
| Owner | Leave **Own** for bought yarn. Choose **Client (job work)** when the yarn stays the client's | A wrong choice gives the factory stock and a bill it should not have |
| Job Work Order | Only for client yarn. Choose the client's open order | Links the yarn to the order for reconciliation and client returns |
| Invoice No | Copy the supplier's bill or challan number exactly | The only link to the supplier's paper. The app warns when the same supplier already has this number, and you decide (PD-98) |
| Vehicle No, Driver Name, Driver Phone | From the lorry | Reference in disputes |
| Credit Days | Leave blank to use the party's days | Sets the Due Date and so Payables |
| Paid Now | Only money handed over now | Creates a real payment; do not enter the same money again in Make Payment |
| Paid From | The cash or bank account used | That account's balance goes down |
| Claim from supplier | Tick when you will deduct short weight from the supplier | Creates a Debit Note that reduces what you owe |
| Notes | Anything worth remembering | Free text |
| Yarn Type, Count | From the bag label | Count decides which sizing and qualities the lot suits |
| Use | **Tana** (warp) or **Bana** (weft) | Decides the store, and only Tana lots can be sized |
| Lot No | Leave blank for the next T-### or B-###, or type your own | Every later entry picks the lot by this number |
| Bags, Pounds/Bag | Bags delivered; weight of one bag | Gives Bill Pounds, the weight you are charged for |
| Weighed Pounds | Your own scale reading; blank if not weighed | Gives the weight that really enters stock |
| Rate per 10 Pounds | As printed on the supplier's bill | Gives the amount and the lot cost |

##### Every box at a glance

Read from the running form on 29-12-2026. A red star (*) on the form means the box must be filled. **Auto** means StockFlow fills it.
A box that the table calls closed at first is under a heading that you click to open.

| Box | Part of the form | Must fill? | Type | What it is |
|---|---|---|---|---|
| **Date** | Purchase | Filled by the app, can be changed | Date | Date of the entry |
| **Supplier** | Purchase | Yes | Choose from the list | Supplier or job-work client who sent the yarn |
| **Owner** | Purchase | No | Choose from the list: Own, Client (job work) | Whose goods these are: our own or a job-work client's |
| **Job Work Order** | Purchase | No | Choose from the list | Job Work Order this entry belongs to |
| **Invoice No** | Purchase | No | Text | Supplier's own bill or challan number |
| **Vehicle No** | Payment and transport | No | Text | Number of the vehicle that carried the goods |
| **Driver Name** | Payment and transport | No | Text | Name of the vehicle driver |
| **Driver Phone** | Driver phone and credit days (closed at first) | No | Text | Driver's phone number |
| **Credit Days** | Driver phone and credit days (closed at first) | No | Number | Days allowed to pay this bill |
| **Paid Now** | Payment and transport | No | Number | Money paid at the time of entry |
| **Paid From** | Payment and transport | Only if paid now | Choose from the list | Cash or bank account that paid |
| **Claim from supplier** | Payment and transport | No | Tick box | Claim the short weight from the supplier |
| **Notes** | Payment and transport | No | Text | Any remark you want to keep |

Columns of the lines:

| Column | Type | What it is |
|---|---|---|
| **Yarn Type** | Choose from the list: Cotton, PC, Polyester, Other | Material of the yarn |
| **Count** | Number | Yarn thickness; higher = finer |
| **Use** | Choose from the list: Tana, Bana | Whether the yarn is for tana or bana |
| **Lot No** | Text | One batch of yarn from one bill |
| **Bags** | Number | Yarn bag, usually 100 Pounds |
| **Pounds/Bag** | Number | Weight of one bag in Pounds |
| **Total Pounds** | Calculated or linked, read only | Weight the supplier charges for. Formula: Bags × Pounds per bag |
| **Weighed Pounds** | Number | Weight found on our scale |
| **Short / Excess** | Calculated or linked, read only | Difference from the billed weight; minus means short. Formula: Weighed Pounds − Bill Pounds |
| **Rate per 10 Pounds** | Number | Price of 10 Pounds of yarn |
| **Rate per Bag** | Number | Price of one bag. Formula: Amount ÷ Bags |
| **Amount** | Number | Amount of this line. Formula: Bill Pounds ÷ 10 × Rate per 10 Pounds |

The line grid also shows two calculated columns: **Total Pounds** = bags × Pounds per bag + loose Pounds, and **Rate per Bag** = what one
bag costs at the typed rate. The boxes under **Driver phone and credit days** are closed at first. Click the heading to open them.

**List columns:** **No** (number of the entry), **Date**, **Party** (blank when the entry has none), **Status**, **Sync**
(Not yet synced, Synced, Refused or Conflict).

#### 4. Buttons and Actions
Add line adds an empty row; Remove line removes the selected one. At least one line is required. Each line is one lot
with its own `id`, stored in `document.data.lines[]`; view `yarn_lot` is built from these lines. Stock is posted per
line; the bill is the sum of line amounts. A lot number cannot repeat in the form or the database.

##### Every control
| Control | When to use | Result |
|---|---|---|
| Add line | Once per lot | An empty row; totals follow as you type |
| Remove line | A row added by mistake | Row removed from the form only |
| Save | Form complete | Validation, warnings, then one transaction |
| New | Start the next delivery | Form cleared; unsaved typing is lost |
| Cancel entry | The entry should never have existed | Stock, bill and ledger reversed; record kept; reason required |
| Dropdowns | Supplier, Owner, Job Work Order, Paid From, Yarn Type, Use | Only valid records are offered |
| Claim from supplier | Short weight | Checkbox; refused when nothing is short |
| Photo | Attach the bill | Stored with the entry |
| List row click | Read an entry | Detail View with History and Effects |

##### Line-level behaviour
- Bill Pounds and Short / Excess recalculate as you type Bags, Pounds/Bag or Weighed Pounds.
- Weighed Pounds left blank is stored as equal to Bill Pounds. When the entry is reopened the box is shown blank again, so
  changing Bags changes the weight too.
- Two lines may have the same yarn and count; they are still separate lots with separate numbers.
- Each line keeps a hidden identifier. An edit keeps that identifier, so later entries stay attached to the lot.

#### 5. Step-by-Step Workflow
1. Open Operations → Bora Entry. Press New if an old entry is shown.
2. Set Date, Supplier, Owner; for client yarn choose the Job Work Order.
3. Add line for each lot: Yarn Type, Count, Use, Bags, Rate per 10 Pounds, and Weighed Pounds if weighed.
4. Optionally enter Paid Now with Paid From, or tick Claim from supplier.
5. Attach a photo if needed, press Save, answer the warning popup if shown.
6. The entry gets a number (BE-0001), shows as Saved, and uploads when online.

##### Walk-through with real figures [R]
**Goal:** a supplier delivers 5 bags of warp and 5 bags of weft at 3,000 per 10 Pounds, on credit.

1. Press **New**. Set the delivery date and pick the supplier. Owner stays Own.
2. Type the Invoice No after searching the list for it.
3. **Add line**: Cotton, count 30, Tana, 5 bags. Bill Pounds shows 500 when Pounds/Bag is left blank (100).
4. Type the rate 3000. The line amount is 500 ÷ 10 × 3000 = 150,000.
5. **Add line** again for Bana with the same figures.
6. Press **Save**. Result: two lots, Tana store +500 Pounds, Bana store +500 Pounds, the supplier is owed 300,000.

**Variation, short weight:** the scale shows 480 Pounds for one lot. Type 480 in Weighed Pounds. On Save the warning
appears. Answer Yes to continue. Stock is 480, the bill stays 150,000. Tick **Claim from supplier** to raise Debit
Note DN-001 for 20 Pounds × 300 = 6,000.

**Variation, client yarn:** Owner = Client, pick the client and the order, leave the rate 0. Stock enters under the
client; no bill, no ledger line.

##### After saving
The list shows the new number. Payables shows the bill with its due date. Yarn Stock shows the lots. The entry
waits in the upload queue until the PC is online.

#### 6. Business Logic
- Bill Pounds = Bags × Pounds/Bag. Amount = Bill Pounds ÷ 10 × Rate per 10 Pounds (billed, never weighed weight).
- Lot cost per Pound = Amount ÷ Weighed Pounds, so short weight makes the yarn dearer.
- Warning when |Short / Excess| is above `weight_tolerance_pct` (default 1%) of Bill Pounds.
- Claim = short Pounds × rate ÷ 10, over short lines only.
- Bill and ledger credit only when the bill is above 0. With Paid Now = 0, earlier supplier advances are applied.
- Paid Now makes a real Make Payment entry; any part above the bill balance is an advance. With setting
  `paid_now_needs_payment_permission`, users who cannot make payments do not see the two fields.
- An edit keeps the old Bill Pounds if Bags and Pounds/Bag did not change.

Runtime [R]: 2 lines of 5 bags at 3000 → 500 Pounds Tana, 500 Pounds Bana, supplier credit 300,000. Weighed 480 against 500
with claim → stock 480, bill 150,000, claim 6,000, Debit Note DN-001.

##### Why the rules are so
- The supplier is paid on **billed** weight; the store holds **weighed** weight. Keeping both lets a claim be made
  and keeps the stock honest.
- Client yarn has no rate because the factory never pays for it; a rate would inflate stock value and debts.
- Advances are applied only when nothing was paid now, and the claim amount is held back from them.

#### 7. Calculations and Validations
##### Calculations
| Value | Formula |
|---|---|
| Bill Pounds | Bags × Pounds/Bag |
| Short / Excess | Weighed Pounds − Bill Pounds |
| Line amount | Bill Pounds ÷ 10 × Rate per 10 Pounds |
| Rate per Pound | Rate per 10 Pounds ÷ 10 |
| Cost per Pound of the lot | Amount ÷ Weighed Pounds |
| Claim | Sum over short lines of short Pounds × Rate per 10 Pounds ÷ 10 |
| Due Date | Date + Credit Days |

Example [R]: 500 billed, 480 weighed, rate 3000 → amount 150,000, cost per Pound 312.50, claim 6,000.

##### All checks (source: `BoraEntry.build`)
| Check | Message |
|---|---|
| At least one line | `lines: add at least one line` |
| Job Work Order matches client yarn | `order_id: is not this client's order` |
| Own yarn has a rate | `rate_per_10: our own yarn needs a rate` |
| Client yarn has no rate | `rate_per_10: job work yarn has no rate` |
| Lot number unused | `lot_no: lot <no> is already used` |
| Paid Now not above bill | `paid_now: cannot be more than the bill (<amount>)` |
| Claim needs short own yarn | `claim_supplier: there is no short weight of our own yarn to claim` |
| Payment right, when the setting is on | `Your role cannot make payments; leave Paid Now empty` |
| Warning only: weight difference above tolerance | `lot <no>: weighed <w> lbs against <b> billed, short\|excess <d> lbs` |

#### 8. Data Flow
Screen form → `DocumentService.save` (permission, switch, locks) → the type's `build` (validation and calculation) → one SQLite transaction: `document` + postings + `outbox` + audit → sync worker → RPC `sf_save_document` → `private.doc_<type>` checks everything again on the server.

| Entry type | Server function | Server tables written |
|---|---|---|
| `bora_entry` | `private.doc_bora_entry` `supabase/migrations/20270120000000_debit_note.sql:59` | `bill` (via `post_bill`), `bill_allocation` (via `post_allocation`), `gatepass` (via `post_gatepass`), `ledger_line` (via `post_ledger`), `stock_movement` (via `post_movement`) |

**What one Save writes** [S]
| Record | When |
|---|---|
| `document` (with the lines inside `data`) | Always |
| `stock_movement`, one per line | Always |
| `bill` and `ledger_line` (supplier credit) | Bill above 0 |
| Payment and `cash_line` | Paid Now above 0 |
| `bill_allocation` | Payment or advance applied |
| Debit Note | Claim ticked |
| `gatepass` | Only while legacy gatepasses are on |
| `outbox`, audit log | Always |

**Who reads it next:** view `yarn_lot` feeds Sizing Input, Daily Production, Bana Issue, returns and Yarn Stock.

#### 9. Technical Mapping
| Part | Location |
|---|---|
| Screen | `ui/pages/operations.py`: `SPECS["bora_entry"]`, `BoraPage`; base `ui/pages/document_page.py` |
| Rules | `services/ops/purchase.py`: `BoraEntry.build`, `next_lot_no` |
| Formulas | `domain/formulas.py`: `bora_bill_lbs`, `bora_amount`, `short_excess`, `due_date` |
| Server | `sf_save_document` → `private.doc_bora_entry` |
| Tables | `document`, `stock_movement`, `bill`, `ledger_line`, `bill_allocation`, `outbox`; view `yarn_lot` |
| Permission | `operations.bora_entry` |

**Field to stored value** (generated from source; a dash means no local view reads the key):

| Entry type | Screen field | Stored key | Local view columns | Status |
|---|---|---|---|---|
| `bora_entry` | Date | `date` | - | Confirmed from source |
| `bora_entry` | Supplier | `party_id` | - | Confirmed from source |
| `bora_entry` | Owner | `owner` | `yarn_lot.owner` | Confirmed from source |
| `bora_entry` | Job Work Order | `order_id` | `yarn_lot.order_id` | Confirmed from source |
| `bora_entry` | Invoice No | `invoice_no` | - | Confirmed from source |
| `bora_entry` | Vehicle No | `vehicle_no` | - | Confirmed from source |
| `bora_entry` | Driver Name | `driver_name` | - | Confirmed from source |
| `bora_entry` | Driver Phone | `driver_phone` | - | Confirmed from source |
| `bora_entry` | Credit Days | `credit_days` | - | Confirmed from source |
| `bora_entry` | Paid Now | `paid_now` | - | Confirmed from source |
| `bora_entry` | Paid From | `paid_from` | - | Confirmed from source |
| `bora_entry` | Claim from supplier | `claim_supplier` | - | Confirmed from source |
| `bora_entry` | Notes | `notes` | - | Confirmed from source |
| `bora_entry` | Yarn Type (line) | `yarn_type` | `yarn_lot.yarn_type` | Confirmed from source |
| `bora_entry` | Count (line) | `count` | `yarn_lot.count` | Confirmed from source |
| `bora_entry` | Use (line) | `use` | `yarn_lot.use` | Confirmed from source |
| `bora_entry` | Lot No (line) | `lot_no` | `yarn_lot.lot_no` | Confirmed from source |
| `bora_entry` | Bags (line) | `bags` | `yarn_lot.bags` | Confirmed from source |
| `bora_entry` | Pounds/Bag (line) | `lbs_per_bag` | `yarn_lot.lbs_per_bag` | Confirmed from source |
| `bora_entry` | Bill Pounds (line) | `bill_lbs` | - | Confirmed from source |
| `bora_entry` | Weighed Pounds (line) | `weighed_lbs` | - | Confirmed from source |
| `bora_entry` | Short / Excess (line) | `short_excess_lbs` | - | Confirmed from source |
| `bora_entry` | Rate per 10 Pounds (line) | `rate_per_10` | `yarn_lot.rate_per_10` | Confirmed from source |

#### 10. Module Dependencies
Gets: Parties, Accounts, Job Work Orders, Settings. Gives: lots to Sizing Input, Daily Production, Bana Issue, Yarn
Purchase Return and Yarn Stock; bills to Payables; ledger lines to Party Ledger.

##### Relationships
| Module | Relationship |
|---|---|
| Masters | Parties, accounts, settings (bag weight, tolerance) |
| Operations | Lots used by Sizing Input, Daily Production, Bana Issue; returned by Yarn Purchase Return |
| Inventory | Yarn Stock, Use Change, Stock Adjustment |
| Finance | Payables, Party Ledger, Cash and Bank |
| Reports | Purchase and stock figures |

#### 11. Error Handling
| Case | Result |
|---|---|
| No lines | `lines: add at least one line` |
| Lot already used | `lot_no: lot T-031 is already used` |
| Own yarn, rate 0 | `rate_per_10: our own yarn needs a rate` |
| Paid Now above bill | `paid_now: cannot be more than the bill (150,000.00)` |
| Short weight | Popup `lot T-092: weighed 480 lbs against 500 billed, short 20 lbs` |
| Cancel after lot was used | `entry: cannot change: already used by ...` |

##### How failures behave
A refused Save writes nothing. The message appears under the form and names the field. A warning opens **Save
anyway?**; answering No leaves the form as typed. If the server later refuses the upload, the entry appears in Sync
Conflicts and is settled there.

#### 12. Edge Cases
| Edge case | What happens | Evidence |
|---|---|---|
| Save pressed twice | One entry only: the form holds one `post_id` | [S] |
| Weighed above Bill (excess) | Stock takes the excess, bill unchanged, warning above tolerance | [S] |
| Same supplier invoice twice | Both saved; see Known Issues | [R] |
| Edit changes Bags after part of the lot was used | Refused if a later entry would be left without stock | [S] |
| Supplier has an advance | Advance set against the new bill when Paid Now is 0 | [S] |
| Offline | Saved locally, uploaded later | [S] |
| Two PCs offline with no PC code | Same entry number possible; the server refuses the second | [S] |

#### 13. Testing Scenarios
| # | Do | Expect |
|---|---|---|
| 1 | Own, 5 bags × 100 at 3000 | Stock +500 Pounds, bill 150,000 |
| 2 | Weighed 480 | Warning; stock 480; bill unchanged |
| 3 | Same, claim ticked | Debit Note 6,000 |
| 4 | Client owner with a rate | Refused: `job work yarn has no rate` |
| 5 | Paid Now 10,000 | Payment entry, cash out, bill part paid |
| 6 | Cancel unused entry | Stock and ledger return |

Automated tests: `tests/test_bora_v3.py`.

##### Further scenarios
| # | Do | Expect |
|---|---|---|
| 7 | No lines, Save | `lines: add at least one line` |
| 8 | Two lines with the same Lot No | Second refused |
| 9 | Same Invoice No again | Warning `already has invoice ...`; saved only after Save anyway (PD-98) |
| 10 | Paid Now above the bill | Refused with the bill amount |

#### 14. Known Issues
##### Duplicate supplier invoice risk
**Changed in version 0.2.0** [R]: when you save an Invoice No that the same supplier or client already has on another
Bora Entry, StockFlow warns `looks like a repeat: ... already has invoice ... from this party`. Capital letters and spaces at the
ends make no difference. You can still press Save anyway, because one invoice may arrive on several lorries.

**What a real repeat would do:** Payable to the supplier too high, the same bill paid twice, and yarn in stock that is not
in the store. Open the first entry and compare it before you save.

| ID | Issue | Status |
|---|---|---|
| PD-98 | Warn, block or allow a repeated supplier invoice | Built as a warning; the client has not confirmed it |

Limitations: no printed Bora challan; lists are printed only; a shared PC keeps another user's queued entries until
that user signs in.

**Fixed in version 0.2.0 (P2)** [R]: after a cancel, older versions showed internal IDs instead of lot and beam numbers in the
Effects tab. The numbers are now shown.

![Effects tab before the fix of P2](screenshots/bora_entry_cancelled_effects.png)

#### 15. Change-Impact Analysis
A line key change affects view `yarn_lot` (local migrations), the server function, edit/reload of old entries, stock
reports and lot cost. An amount formula change affects bills, ledger, claims, purchase returns and sizing claim values.
Change the Python and server SQL together and regenerate `zz_parity_test.sql`.

##### Before changing this screen
| If you change | Also check |
|---|---|
| A line key | View `yarn_lot`, `private.doc_bora_entry`, `next_lot_no`, returns, old entries |
| The amount formula | Bill, ledger, claim, purchase return, sizing claim |
| The tolerance rule | Warning text, tests, Settings help |
| Adding a duplicate rule | Needs a business decision first; local service and server must agree |

#### 16. Verification Status
**Needs Verification [NV]. Not yet checked:** Upload to the real server; photo upload; list Print output; screen behaviour for Manager, Accountant and Viewer;
export content with hidden cost fields.

| Area | State |
|---|---|
| Source read | Yes [S] |
| Run on a local database | Yes, main and error cases [R] |
| Screen seen | Owner screenshots [U] |
| Server, other roles, printing | Not verified |
| Fully Verified | **No** |
