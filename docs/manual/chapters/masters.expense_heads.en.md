#### 1. Business Purpose

Expense Heads are the names under which costs are collected, such as Electricity or Rent.

##### When to use it

- At the start, to check the ready-made list.
- When a new kind of cost appears.

##### Before you start

- Nothing else is needed.

##### Example (DEMO DATA)

Head Name "Canteen", Group Variable, Include in Cost per Meter ticked.

#### 2. UI Overview

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Expense head** | Head Name, Group, Include in Cost per Meter | Open |

List columns (expense heads):

| Column | What it shows |
|---|---|
| **Head Name** | Name |
| **Group** | Fixed or Variable |
| **In Cost per Meter** | Yes or No |
| **Active** | Yes, or No after Deactivate |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, filters Active, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Head Name** | Yes | Text | Name of the cost | Canteen | Required. Unique | Daily Expenses, Purchase Bills |
| **Group** | Yes | Choose from the list: Fixed, Variable | Fixed = the same each month. Variable = grows with production | Variable | Required | Information in reports |
| **Include in Cost per Meter** | No | Tick box | The cost counts in the Monthly Cost Sheet | Ticked | Starts ticked | Cost per meter |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next record. Typing that is not saved is lost |
| **Deactivate** | Shown on a saved record. Hides it from new entries. The button then reads Reactivate |

#### 5. Step-by-Step Workflow

1. Open **Masters > Expense Heads** and press **New**.
2. Type the name, choose the group and decide if it counts in the cost.
3. Press **Save**.

##### Change, cancel or delete

- **Change:** click the row, press **Edit** in the Detail View, change the boxes and press **Save**.
- **Stop using:** open the record and press **Deactivate**. Old entries keep the name. **Reactivate** brings it back.
- **Delete:** not possible. Nothing in StockFlow is deleted.

##### Common mistakes

- Making two heads for the same cost.
- Including private costs of the owner in the cost per meter.

#### 6. Business Logic

- "Bad debts – workers" is used by StockFlow itself for written-off advances. Do not rename or deactivate it.

#### 7. Calculations and Validations

Nothing is calculated here.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Expense head | One record |
| Monthly Cost Sheet | One line for each head that counts |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `masters.expense_heads` |
| Record type | `expense_head` |
| Rules | `src/stockflow/services/masters.py` |
| Screen | `src/stockflow/ui/pages/master_page.py` |
| Tests that use it | `tests/test_masters.py` |

#### 10. Module Dependencies

- **Feeds:** Daily Expenses, Payables (Purchase Bills), Monthly Cost Sheet, Reports > Finance (Expenses by Head).

#### 11. Error Handling

| Message | What to do |
|---|---|
| `… already exists` | Use the head that is there |

#### 12. Edge Cases

- A deactivated head stays on old entries and in old cost sheets.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Untick Include in Cost per Meter | Its costs leave the cost per meter of open months |

#### 14. Known Issues

- If the head "Bad debts – workers" is missing, a write-off is refused.

#### 15. Change-Impact Analysis

The tick changes the cost per meter of every open month that has this cost.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
