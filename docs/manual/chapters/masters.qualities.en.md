#### 1. Business Purpose

Quality Master holds the recipe of each cloth: yarn counts, threads per inch and width. From it StockFlow calculates yarn need, picks and weight.

##### When to use it

- Before you size, weave, buy or sell a new cloth.

##### Before you start

- You know the count, EPI, PPI and width of the cloth.
- Sale rates can be changed only by a user with the right (by default the Owner).

##### Example (DEMO DATA)

Reference cloth Q-01: tana count 30, bana count 30, EPI 76, PPI 68, width 63 inches. The name is made by itself: `30×30 / 76×68 / 63"`. With crimp 8 % and 5 % and wastage 3 % it has 4,788 ends, a reed width of 66.15 inches, 0.2244 Pounds of tana and 0.1952 Pounds of bana per meter, 0.4322 Pounds of yarn per meter with wastage, 2,677 picks per meter and a GSM of 119.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Fabric** | Quality Name, EPI, PPI, Width (in), Weave | Open |
| **Warp (tana) and weft (bana)** | Tana Count, Tana Yarn Type, Bana Count, Bana Yarn Type | Open |
| **Advanced specifications** | Tana Crimp %, Bana Crimp %, Wastage %, Reed Count, Ends per Dent, Selvedge Ends, Standard Than Length (m) | Closed. Click the heading to open it |
| **Sale rates** | Standard Sale Rate Grey (per m), Standard Sale Rate Printed (per m), Standard Sale Rate Packed (per pc), Conversion Rate (per pick) | Open |
| **Calculated values** | Total Ends, Reed Width (in), Tana Pounds per meter, Bana Pounds per meter, Yarn per meter incl. wastage, Picks per meter, GSM, Expected Meters per Day (24h), Contract Rates, Latest Cost per Meter | Closed. Click the heading to open it |

List columns (qualities):

| Column | What it shows |
|---|---|
| **Code** | Number of the quality, given by the app |
| **Quality** | Name |
| **Total Ends** | Calculated ends |
| **GSM** | Weight |
| **Yarn Pounds/m** | Yarn per meter with wastage |
| **Grey Rate** | Standard grey price |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Quality Name** | Filled by the app, can be changed | Text | Name of the cloth | 30×30 / 76×68 / 63" | Empty = made from the recipe. Must be unique among active qualities | All cloth screens |
| **Tana Count** | Yes | Number | Count of the warp yarn. A higher count is a finer yarn | 30 | Required. A warning outside 6 to 120 | Yarn per meter, sizing check |
| **Tana Yarn Type** | Yes | Choose from the list: Cotton, PC, Polyester, Other | Fibre of the warp | Cotton | Required | Information |
| **Bana Count** | Yes | Number | Count of the weft yarn | 30 | Required. A warning outside 6 to 120 | Bana need |
| **Bana Yarn Type** | Yes | Choose from the list: Cotton, PC, Polyester, Other | Fibre of the weft | Cotton | Required | Information |
| **EPI** | Yes | Number | Ends per inch: warp threads in one inch of width | 76 | Required. A warning outside 20 to 200 | Total Ends |
| **PPI** | Yes | Number | Picks per inch: weft threads in one inch of length | 68 | Required. A warning outside 20 to 200 | Picks, loom speed, job work bill |
| **Width (in)** | Yes | Number | Width of the finished cloth in inches | 63 | Required. Above 0 | Total Ends, GSM |
| **Weave** | Yes | Choose from the list: Plain, Twill, Satin, Dobby, Other | Pattern of the weave | Plain | Required | Information |
| **Tana Crimp %** (closed group) | Yes | Number, starts at 8 | Extra warp length lost in the bends of the weave | 8 | Required. Starts from Settings | Tana per meter |
| **Bana Crimp %** (closed group) | Yes | Number, starts at 5 | Extra weft length lost in the bends | 5 | Required. Starts from Settings | Reed width, bana per meter |
| **Wastage %** (closed group) | Yes | Number, starts at 3 | Extra yarn for waste | 3 | Required. Starts from Settings | Yarn per meter incl. wastage |
| **Reed Count** (closed group) | No | Number | Number of the reed | 72 | May stay empty | Information |
| **Ends per Dent** (closed group) | No | Number | Threads in one gap of the reed | 2 | May stay empty | Information |
| **Selvedge Ends** (closed group) | No | Number | Extra threads for the cloth edges | 40 | Empty = 0 | Added to Total Ends |
| **Standard Than Length (m)** (closed group) | No | Number | Usual length of one than (cloth roll) | 100 | May stay empty | Shown in the quality panel |
| **Standard Sale Rate Grey (per m)** | No | Number | Normal grey price | 250 | May stay empty | Filled in Sales Invoice |
| **Standard Sale Rate Printed (per m)** | No | Number | Normal printed price | 400 | May stay empty | Filled in Sales Invoice |
| **Standard Sale Rate Packed (per pc)** | No | Number | Normal price of one packed unit | 900 | May stay empty | Filled in Sales Invoice |
| **Conversion Rate (per pick)** | No | Number | Normal job work fee | 0.10 | May stay empty | Shown in the quality panel. The rate of an order is typed on the order |
| **Total Ends** (closed group) | Calculated | Calculated, read only | All warp threads | 4,788 | EPI × width + selvedge ends | Sizing Input |
| **Reed Width (in)** (closed group) | Calculated | Calculated, read only | Width in the loom before the cloth shrinks | 66.15 | Width × (1 + bana crimp) | Bana per meter |
| **Tana Pounds per meter** (closed group) | Calculated | Calculated, read only | Warp yarn in one meter | 0.2244 | Ends × 1.0936 × (1 + tana crimp) ÷ (840 × tana count) | Yarn need |
| **Bana Pounds per meter** (closed group) | Calculated | Calculated, read only | Weft yarn in one meter | 0.1952 | PPI × 39.37 × reed width ÷ 36 ÷ (840 × bana count) | Yarn need, bana wastage |
| **Yarn per meter incl. wastage** (closed group) | Calculated | Calculated, read only | All yarn for one meter | 0.4322 | (Tana + bana) × (1 + wastage) | Planning |
| **Picks per meter** (closed group) | Calculated | Calculated, read only | Weft threads in one meter | 2,677 | PPI × 39.37 | Pick counter, loom speed |
| **GSM** (closed group) | Calculated | Calculated, read only | Weight of one square meter in grams | 119 | (Tana + bana) × 453.59 ÷ (width × 0.0254) | Weight check in Doffing |
| **Expected Meters per Day (24h)** (closed group) | Calculated | Calculated, read only | Meters one loom should make in 24 hours, for each loom type | Normal Power Loom 62.0 at 80 % | Needs PPI, the default RPM and an efficiency target in Settings | Planning |
| **Contract Rates** (closed group) | Calculated | Text, read only | Rates of today from the Contract Rate Card for this quality, one line for each job, basis, grade and loom type | Weaver, per meter: 2.50 | Shown only with the right to see pay and while Contract Pay is on | Information |
| **Latest Cost per Meter** (closed group) | Calculated | From another record, read only | Newest cost per meter from the Monthly Cost Sheet | 240 | Empty until a cost sheet has figures. Needs the right to see costs. It is one figure for the whole factory | Information |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Advanced specifications** | Heading of a closed group. Click it to open or close the group |
| **Calculated values** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Quality Master** and press **New**.
2. Type the two counts and yarn types, EPI, PPI, width and weave.
3. Leave **Quality Name** empty to get the standard name.
4. Open **Advanced specifications** to change crimp and wastage.
5. Type the sale rates if you may.
6. Open **Calculated values** and compare the GSM with a real sample.
7. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Mixing up EPI and PPI.
- Typing the width in centimeters. It must be inches.
- Changing the recipe of a cloth that is in production. Make a new quality instead.

#### 6. Business Logic

- The line under the form "Check: …" warns about unusual values. You can still save.
- A quality with stock cannot be deactivated.
- Contract rates and cost are only shown here. They are changed on their own screens.

#### 7. Calculations and Validations

- All formulas are in the table of section 3. They were run for Q-01 with the program's own functions, and the results are those of the example.
- Expected meters per day = RPM × 60 × 24 × target % ÷ picks per meter. With RPM 144 and 80 %: 144 × 60 ÷ 2,677 × 24 × 0.80 = 62.0 m.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Quality record | Recipe and rates |
| Stock and money books | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.qualities` |
| Record type | `quality` |
| Rules | `src/stockflow/services/masters.py` (`quality_values`, `quality_name`), `src/stockflow/domain/formulas.py` (F-01 to F-06) |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_masters.py`, `tests/test_quality_contract_rates.py`, `tests/test_formulas.py` |

#### 10. Module Dependencies

- **Needs:** Lists (Yarn Type), Settings (crimp, wastage, RPM, targets).
- **Feeds:** Sizing Input, Beam Loading, Daily Production, Doffing, Job Work Orders, Sales Invoice, Monthly Cost Sheet, Contract Rate Card.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | The same recipe is saved. Use it, or type another name |
| `this quality still has stock` | Sell or use the stock before you deactivate |
| `must be above 0` | Correct the number |
| `your role cannot set this` | Only a user with the right changes the rates |

#### 12. Edge Cases

- Two cloths with the same recipe but another weave need different names. Type the name yourself.
- Air Jet has no default RPM, so it shows no expected meters until you set one.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Enter Q-01 as in the example | The calculated values are those shown there |
| Save the same recipe again | Refused, because the name exists |

#### 14. Known Issues

- Reed Count, Ends per Dent and Standard Than Length are information. No calculation uses them.

#### 15. Change-Impact Analysis

The recipe is used by yarn checks, bana wastage, efficiency, job work bills and cost. Change it with care.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
