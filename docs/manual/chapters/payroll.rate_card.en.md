#### 1. Business Purpose

The Contract Rate Card holds the rates for contract work, for example Rs per meter for a weaver or Rs per beam for a fitter.

##### When to use it

- Before the first contract work is entered.
- When a rate changes: add a new rate with a new start date.

##### Before you start

- The feature **Contract Pay** is on and your role may see pay rates.
- Jobs and grades exist in **Masters > Lists**.

##### Example (DEMO DATA)

Weaver, Per meter of cloth, All qualities, grade A, Rs 2.50 from 01-12-2026. A weaver who doffs 100 m of grade A earns 100 × 2.50 = Rs 250.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Rate** | Job, Basis, Rate (Rs), Effective From | Open |
| **Applies to (blank = all)** | Quality (blank = all), Grade (blank = all), Loom Type (blank = all) | Open |
| **End date and notes** | Effective To, Notes | Closed. Click the heading to open it |

List columns (contract rates):

| Column | What it shows |
|---|---|
| **Rate No** | Number of the rate |
| **Job** | Job of the rate |
| **Basis** | What is counted |
| **Quality** | One quality, or all |
| **Grade** | One grade, or all |
| **Loom Type** | One loom type, or all |
| **Rate (Rs)** | Rupees for one unit |
| **From** | First day |
| **To** | Last day, or empty |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Job** | Yes | Choose from the list | The job this rate is for | Weaver | Required | Contract Earnings |
| **Basis** | Yes | Choose from the list: Per meter of cloth, Per piece packed, Per beam fitted, Per day. Starts filled | What is counted | Per meter of cloth | Required. Starts as Per meter of cloth | Contract Earnings |
| **Quality (blank = all)** | No | Choose from the list: All qualities | Only for one quality | All qualities | Empty = every quality | Choice of the rate |
| **Grade (blank = all)** | No | Choose from the list: All grades, A, B, Rag, Fent | Only for one grade | A | Empty = every grade | Choice of the rate |
| **Loom Type (blank = all)** | No | Choose from the list: All, Normal Power Loom, Automatic Loom, Air Jet | Only for one loom type | All | Empty = every loom type | Choice of the rate |
| **Rate (Rs)** | Yes | Number | Rupees for one meter, piece, beam or day | 2.50 | Required. Above 0 | Amount earned |
| **Effective From** | Yes | Date, may be empty | First day of the rate | 01-12-2026 | Required. Starts on today | Choice of the rate by date |
| **Effective To** (closed group) | No | Date, may be empty | Last day of the rate | — | Empty = no end. Not before Effective From | Choice of the rate by date |
| **Notes** (closed group) | No | Text | Remark | Agreed with the weavers | May stay empty | Detail View |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **End date and notes** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Contract Rate Card** and press **New**.
2. Choose **Job** and **Basis**.
3. Choose quality, grade or loom type only if the rate is not for all.
4. Type the **Rate** and **Effective From**, and press **Save**.
5. For a new price add a new rate with its own start date. Leave the old one as it is.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Typing over the old rate instead of adding a new one.
- Forgetting a rate for grade B. Doffing that grade is then refused with "no rate for …".

#### 6. Business Logic

- The most exact rate for the date is used: a rate for one quality goes before a rate for all.
- A Personal Rate Override of the worker goes before the card.
- The rate is copied into the earning line at Save, so a later rate does not change old earnings.

#### 7. Calculations and Validations

- Amount earned = quantity × rate.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Rate card | One new rate |
| Worker Ledger | No change. Earnings come from later entries |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.rate_card` |
| Record type | `rate_card` |
| Rules | `src/stockflow/services/masters.py` (`_before_rate`), `src/stockflow/services/rates.py` |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_quality_contract_rates.py` |

#### 10. Module Dependencies

- **Needs:** Lists, Quality Master, Feature Control.
- **Feeds:** Doffing, Daily Production, Beam Loading, In-house Packing, Contract Earnings, Quality Master (Contract Rates line).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `there is already a rate for this from that date` | Change the start date, or edit the existing rate |
| `cannot be before Effective From` | Correct Effective To |
| `choose from the list` | Pick an active job or grade |
| `Contract pay is switched off in Feature Control` | Ask the Owner |

#### 12. Edge Cases

- Two rates for the same work may overlap in time. The later start date is used.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save the same job, basis, quality, grade, loom type and start date twice | The second is refused |
| Add a new rate from tomorrow | Work of today still uses the old rate |

#### 14. Known Issues

- Rates for a past date do not recalculate earnings that are already saved. Edit the entry, or use an Earning Adjustment.

#### 15. Change-Impact Analysis

Rates change the pay of every contract worker and the labour cost per meter.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
