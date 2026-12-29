#### 1. Business Purpose

Looms lists each weaving machine with its type, width, speed and usual weavers.

##### When to use it

- At the start, for every loom.
- When a loom gets another speed or other weavers.

##### Before you start

- Weavers exist in **Employees**, and shifts in **Masters > Lists**.

##### Example (DEMO DATA)

Loom 5 is a Normal Power Loom, 72 inches wide, RPM 144. For quality Q-01 (2,677 picks per meter) the highest output is 144 × 60 ÷ 2,677 = 3.23 m per hour.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Loom** | Loom No, Loom Type, Loom Width (in), Double Beam?, Hall / Shed | Open |
| **Machine settings** | RPM, Efficiency Target % | Closed. Click the heading to open it |
| **Weavers** | Weavers by Shift | Open |
| **Expected output** | Speed for Quality, Max Meters per Hour, Expected Meters per Day (shift hours) | Open |

List columns (looms):

| Column | What it shows |
|---|---|
| **Loom No** | Number |
| **Type** | Loom type |
| **Double Beam?** | Yes or No |
| **RPM** | Speed |
| **Hall** | Place |
| **Weavers by Shift** | Names for each shift |
| **Status** | Running, stopped, idle or repair. It comes from the loading and status entries |
| **Current Beam** | Beam that is on the loom now |
| **Current Quality** | Quality of that beam |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Loom No** | Yes | Text | Number painted on the loom | 5 | Required. Must be unique among active looms | All weaving screens |
| **Loom Type** | Yes | Choose from the list: Normal Power Loom, Automatic Loom, Air Jet | Kind of loom | Normal Power Loom | Required. Choosing it fills RPM and target from Settings | Rate card, reports |
| **Loom Width (in)** | Yes | Number | Working width in inches | 72 | Required. Above 0 | Check at Beam Loading |
| **Double Beam?** | No | Tick box | The loom can carry two beams | Not ticked | Starts not ticked | Beam Loading allows a second beam |
| **RPM** (closed group) | No | Number | Turns per minute | 144 | Empty = default of the loom type. Air Jet has no default, so type it | Efficiency |
| **Hall / Shed** | No | Text | Place in the factory | Hall A | May stay empty | Loom Status Board |
| **Weavers by Shift** | No | One worker list for each shift | Usual weavers of each shift | Day: Demo Weaver 1 | May stay empty | Filled in Daily Production |
| **Efficiency Target %** (closed group) | No | Number | Goal for this loom | 80 | Empty = target of the loom type | Loom Efficiency report |
| **Speed for Quality** | No | Choose from the list | Choose a quality to see the speed. It is not saved | Q-01 | Only for the two values below | — |
| **Max Meters per Hour** | Calculated | Calculated, read only | Highest output for that quality | 3.23 | RPM × 60 ÷ picks per meter | Planning |
| **Expected Meters per Day (shift hours)** | Calculated | Calculated, read only | Output with the target and the shift hours | 62.0 | Max per hour × hours of all shifts × target | Planning |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Machine settings** | Heading of a closed group. Click it to open or close the group |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Looms** and press **New**.
2. Type **Loom No**, choose **Loom Type** and type **Loom Width (in)**.
3. Tick **Double Beam?** if two beams fit.
4. Choose the weavers for each shift.
5. Open **Machine settings** if RPM or target differ from the type.
6. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Leaving a wrong RPM. All efficiency figures are then wrong.
- Trying to change the status here. Use the Loom Status Board.

#### 6. Business Logic

- Status, current beam and quality are never typed here.
- Weavers can still be changed on each production entry.

#### 7. Calculations and Validations

- Max meters per hour = RPM × 60 ÷ (PPI × 39.37).
- Expected per day = max per hour × total shift hours × target ÷ 100.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Loom record | Machine data and weavers |
| Stock and money books | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.looms` |
| Record type | `loom` |
| Rules | `src/stockflow/services/masters.py` (`loom_speed`, `loom_defaults`) |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_looms_v3.py`, `tests/test_loom_board.py` |

#### 10. Module Dependencies

- **Needs:** Employees, Lists (Shift), Settings.
- **Feeds:** Beam Loading, Daily Production, Doffing, Loom Status Board, Reports > Production, Dashboard.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | Another active loom has this number |
| `rpm required` | Type the RPM. The type has no default |
| `weaver not found` | Choose an active worker |

#### 12. Edge Cases

- A loom type without an efficiency target shows no expected meters per day.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Choose Normal Power Loom on a new loom | RPM is filled with 144, unless Settings has another value |
| Save the same Loom No twice | Refused |

#### 14. Known Issues

- It is not decided yet whether a double-beam loom weaves one cloth from two beams (PD-82).

#### 15. Change-Impact Analysis

A new RPM changes efficiency figures of later reports, also for old dates.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
