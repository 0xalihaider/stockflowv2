#### 1. Business Purpose

Lists holds the choices of small dropdowns: Shift, Stop Reason, Grade, Yarn Type, Unit, Waste Type and Job.

##### When to use it

- To add a stop reason, a job or another choice.
- To set the hours of each shift.

##### Before you start

- Nothing else is needed.

##### Example (DEMO DATA)

Add the stop reason "Power failure": List = Stop Reason, Name = Power failure. Shift Day has 12 hours.

#### 2. UI Overview

The boxes change with the chosen list. Hours is shown for Shift, Sale Rate % of A for Grade, and Default Disposal Action for Waste Type.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **List item** | List, Code, Name, Hours, Sale Rate % of A, Default Disposal Action | Open |

List columns (lists):

| Column | What it shows |
|---|---|
| **List** | Name of the list |
| **Name** | The item |
| **Hours** | Hours of a shift |
| **Sale Rate % of A** | Price share of a grade |
| **Disposal Action** | Usual action for a waste type |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **List** | Yes | Choose from the list: Shift, Stop Reason, Grade, Yarn Type, Unit, Waste Type, Job | Which list the item belongs to | Stop Reason | Required. Cannot change after Save | The dropdown on other screens |
| **Code** | No | Text | Fixed key that entries store | Power failure | Hidden. Equal to the first name and never changes | Saved entries |
| **Name** | Yes | Text | Text that people see | Power failure | Required. Unique in its list. May be renamed | All screens |
| **Hours** | Yes | Number | Length of the shift | 12 | Required for a Shift. Above 0, at most 24 | Efficiency, expected meters |
| **Sale Rate % of A** | No | Number | Price of this grade compared with grade A | 80 | Only for a Grade. May stay empty | Stored only. See section 14 |
| **Default Disposal Action** | No | Choose from the list: Sell, Reuse, Give away, Write off, Return to client | Usual way to get rid of this waste | Sell | Only for a Waste Type. May stay empty | Stored only. See section 14 |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Lists** and press **New**.
2. Choose the **List** and type the **Name**.
3. Type the hours for a shift.
4. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Renaming an item to mean something else. Old entries would show the new name. Add a new item instead.

#### 6. Business Logic

- Entries store the code, so a new name appears on old entries too.
- The last active item of a list cannot be deactivated.

#### 7. Calculations and Validations

- The hours of all active shifts together give the hours of a day in the loom speed.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| List item | One record |
| Other screens | The item appears in the dropdown |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.lists` |
| Record type | `list_item` |
| Rules | `src/stockflow/services/masters.py` (`_finish_list_item`, `_before_list_item`) |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_lists.py`, `tests/test_lists_page.py` |

#### 10. Module Dependencies

- **Feeds:** Daily Production, Doffing, Loom Status Board, Employees, Contract Rate Card, Bora Entry, Waste Stock and Waste Disposal.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | The item is there. It may be inactive: reactivate it |
| `must be above 0 and at most 24` | Correct the hours |
| `is the last active item of its list` | Add another item first |
| `cannot be changed` | The list and the code of a saved item are fixed |

#### 12. Edge Cases

- Two shifts of 12 hours give a full day of 24 hours.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Add a stop reason | It appears in Daily Production |
| Deactivate the last grade | Refused |

#### 14. Known Issues

- Sale Rate % of A and Default Disposal Action are stored, but no entry form uses them today. Type the rate and the action on the entry.
- On some grids and on the than label the code is shown instead of a changed name.

#### 15. Change-Impact Analysis

Shift hours change efficiency figures. Jobs change which rates of the Contract Rate Card apply.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
