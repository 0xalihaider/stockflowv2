#### 1. Business Purpose

This screen has three small lists for processing: Process Types (what is done, for example Printing or Packing), Designs (print patterns) and Packing Specs (how cloth is cut and packed).

##### When to use it

- Before you send cloth to a printer or packer for the first time.
- When you use a new design or a new kind of pack.

##### Before you start

- The feature **Processing** is on.

##### Example (DEMO DATA)

Printing takes Grey in and gives Printed in meters, allowed loss 2 %, charge per meter received. Design D-101 "Demo Rose" belongs to Printing. The packing spec "Suit 5 m" has a piece length of 5 m, 1 piece per pack and 20 packs per carton.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

##### Tab: Process Types

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Process** | Name, Input Stages, Output Stage, Output Unit, Charge Basis | Open |
| **Billing and alerts** | Allowed Loss %, Normal Days, Bill per | Closed. Click the heading to open it |

List columns (process types):

| Column | What it shows |
|---|---|
| **Name** | Name of the process |
| **Input Stages** | Cloth that may go in |
| **Output Stage** | Cloth that comes out |
| **Unit** | Output unit |
| **Allowed Loss %** | Accepted loss |
| **Charge Basis** | What the processor charges for |
| **Bill per** | Receipt or Issue |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

##### Tab: Designs

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Design** | Design No, Name, Process Type | Open |
| **Colours and rate** | Colour Ways (one per line), Standard Rate | Closed. Click the heading to open it |

List columns (designs):

| Column | What it shows |
|---|---|
| **Design No** | Number of the design |
| **Name** | Name of the design |
| **Process Type** | Its process |
| **Colour Ways** | Colour versions |
| **Standard Rate** | Usual price |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

##### Tab: Packing Specs

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Packing** | Name, Piece Length (m), Pieces per Pack | Open |
| **Carton and material cost** | Packs per Carton, Material Cost per Piece | Closed. Click the heading to open it |

List columns (packing specs):

| Column | What it shows |
|---|---|
| **Name** | Name of the pack |
| **Piece Length (m)** | Meters in one piece |
| **Pieces per Pack** | Pieces in one pack |
| **Packs per Carton** | Packs in one carton |
| **Material Cost per Piece** | Material for one piece |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### Process Types: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Name** | Yes | Text | Name of the process | Printing | Required. Unique | Send for Processing |
| **Input Stages** | Yes | Tick one or more | Which cloth may go in | Grey | Required. Starts with Grey | Items offered in Send for Processing |
| **Output Stage** | Yes | Text | What comes out | Printed | Required | Stock place of the output |
| **Output Unit** | Yes | Choose from the list: m, pcs, pack, carton, bale. Starts filled | Unit of the output | m | Required. Starts as m | Receive from Processing |
| **Allowed Loss %** (closed group) | No | Number | Loss that is accepted | 2 | May stay empty. Not above 100 | Loss alert, claim |
| **Normal Days** (closed group) | No | Number | Usual days at the processor | 10 | May stay empty | Expected Back date |
| **Charge Basis** | Yes | Choose from the list: Per meter received, Per meter sent, Per piece, Lump sum. Starts filled | What the processor charges for | Per meter received | Required | Processor bill |
| **Bill per** (closed group) | Yes | Choose from the list: Receipt, Issue. Starts filled | When the bill is made | Receipt | Required. Starts from Settings | Processor bill |

##### Designs: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Design No** | Yes | Text | Number of the design | D-101 | Required. Unique | Send for Processing |
| **Name** | Yes | Text | Name of the design | Demo Rose | Required | Lists and reports |
| **Process Type** | Yes | Choose from the list: Packing, Printing | Process that uses the design | Printing | Required | Designs offered for that process |
| **Colour Ways (one per line)** (closed group) | No | Text, one per line | Colour versions | Red | May stay empty | Colour Way in Send for Processing |
| **Standard Rate** (closed group) | No | Number | Usual price for this design | 45 | May stay empty | Rate in Send for Processing |

##### Packing Specs: the boxes

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Name** | Yes | Text | Name of the pack | Suit 5 m | Required. Unique | In-house Packing, Receive from Processing |
| **Piece Length (m)** | Yes | Number | Meters in one piece | 5 | Required. Above 0 | Meters used |
| **Pieces per Pack** | Yes | Number | Pieces in one pack | 1 | Required. Above 0 | Count of packs |
| **Packs per Carton** (closed group) | No | Number | Packs in one carton | 20 | May stay empty | Count of cartons |
| **Material Cost per Piece** (closed group) | No | Number | Bag, label and box for one piece | 15 | May stay empty | Packing cost |

#### 4. Buttons and Actions

| Button | Tab | What it does |
|---|---|---|
| **Billing and alerts** | Process Types | Heading of a closed group. Click it to open or close the group |
| **Save** | Process Types | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Process Types | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Process Types | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |
| **Colours and rate** | Designs | Heading of a closed group. Click it to open or close the group |
| **Save** | Designs | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Designs | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Designs | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |
| **Carton and material cost** | Packing Specs | Heading of a closed group. Click it to open or close the group |
| **Save** | Packing Specs | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Packing Specs | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Packing Specs | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Process Types and Designs** and choose the tab.
2. Press **New** and fill the required boxes.
3. Open the closed group for billing, colours or carton details.
4. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Choosing Per meter sent when the processor bills the good meters only.
- Leaving Allowed Loss % empty. A high loss is then not marked.

#### 6. Business Logic

- StockFlow comes with the process types Printing and Packing. You can add more.
- Changes count for new entries. Saved entries keep their rate.

#### 7. Calculations and Validations

- Loss % on a receipt is compared with Allowed Loss %.
- Expected Back = date sent + Normal Days.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Master records | Process types, designs or packing specs |
| Stock and money books | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.process_types` |
| Record types | `process_type`, `design`, `packing_spec` |
| Rules | `src/stockflow/services/masters.py` |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_masters.py`, `tests/test_accept_pc.py` |

#### 10. Module Dependencies

- **Feeds:** Send for Processing, Receive from Processing, In-house Packing, Unpack / Re-process, Stock at Processors and Reconciliation, Reports > Processing.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | The name or number is used by an active record |
| `cannot be above 100` | Lower Allowed Loss % |
| `choose at least one of …` | Tick an input stage |

#### 12. Edge Cases

- With Processing switched off, the menu is not shown and old records stay readable.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Set Normal Days to 10 and send cloth | Expected Back is ten days later |

#### 14. Known Issues

- No rate is taken from the party's Printing Rate or Packing Rate. The design rate or the typed rate is used.

#### 15. Change-Impact Analysis

Charge basis and bill per decide how much and when the processor is owed.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
