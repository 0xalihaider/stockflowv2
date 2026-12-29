#### 1. Business Purpose

The register lists every dispatch gatepass with its vehicle and the time it left. It is a reading screen for the gate and the office.

##### When to use it

- To see which vehicles have not left yet.
- To print the gate report of the day.
- To look up an old version 2 gatepass.

##### Before you start

- Gatepasses were saved in **Dispatch Gatepass**.

##### Example (DEMO DATA)

The guard ticks **Not yet left the gate** and sees DG-0002 with vehicle LEB-5678. The vehicle is still in the yard.

#### 2. UI Overview

List columns:

| Column | What it shows |
|---|---|
| **Gatepass** | Number of the gatepass |
| **Date** | Date of the gatepass |
| **Vehicle** | Number plate |
| **Driver** | Name of the driver |
| **Carries** | Numbers of the sales and deliveries on the gatepass |
| **Left Gate** | Time from the Left Gate entry. Empty means the vehicle has not left |

#### 3. Field-by-Field Explanation

This screen has no entry boxes. The list columns are explained in section 2.

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Print** | Prints the rows that are on the screen as a "Gate report" |
| **Not yet left the gate** | Shows only rows with an empty Left Gate |
| **Old gatepasses** | Shows the gatepasses of version 2, inward and outward, instead of the dispatch gatepasses |

#### 5. Step-by-Step Workflow

1. Open **Sales > Gatepass Register**.
2. Tick **Not yet left the gate** to see waiting vehicles.
3. Press **Print** for a paper copy.

##### Change, cancel or delete

Nothing is entered or changed here. Correct a gatepass in **Dispatch Gatepass**.

##### Common mistakes

- Ticking **Old gatepasses** and then looking for a new gatepass. Untick it first.

#### 6. Business Logic

- The rows are sorted by date, newest first.
- Old gatepasses have no Left Gate time, so all of them stay when both boxes are ticked.

#### 7. Calculations and Validations

Nothing is calculated.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| All books | No change. The screen only reads |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `sales.gatepass_register` |
| Screen | `src/stockflow/ui/pages/gate_register.py` (`GateRegisterPage`) |
| Reads | `document` (types `dispatch_gatepass`, `gate_left`), `gatepass` for old records |
| Tests that use it | `tests/test_legacy_gatepasses.py` |

#### 10. Module Dependencies

- **Needs:** Dispatch Gatepass.
- **Related:** Reports > Stock has Gate: Daily Dispatch Register, Gate: Pending Exits and Gate: Awaiting Dispatch.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `(no messages)` | The screen only reads. An empty table means there is no matching gatepass |

#### 12. Edge Cases

- A cancelled gatepass is not listed.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Save a gatepass and open the register | The row is there with an empty Left Gate |
| Record Left Gate and open the register again | The time is shown |

#### 14. Known Issues

- The screen has no date filter, no search box and no Excel button. Use the Gate reports for those.

#### 15. Change-Impact Analysis

The screen depends on the names of the gatepass fields. A renamed field would leave a column empty.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** The printed gate report was not checked on paper.
