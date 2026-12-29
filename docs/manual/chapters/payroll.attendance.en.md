#### 1. Business Purpose

Attendance marks for each day who worked, who was absent, and overtime hours. The Salary Sheet reads its days and overtime from here.

##### When to use it

- Every day, once.

##### Before you start

- The feature **Attendance Register** is on.
- Workers exist in **Employees**.

##### Example (DEMO DATA)

On 29-12-2026 Demo Guard is Present from 08:00 to 20:00 with 2 overtime hours. Demo Helper is Half day.

#### 2. UI Overview

A new day opens with every active salary worker already marked Present. You change only the others. If the date is already saved, that entry opens.

On every form a red star (*) marks a required box, **Auto** marks a box StockFlow fills, and a box with no mark is optional. The ⓘ button beside a label opens its help.

| Part of the form | Boxes | Open or closed at first |
|---|---|---|
| **Day** | Date | Open |

List columns (Attendance):

| Column | What it shows |
|---|---|
| **No** | Number of the entry, given by StockFlow at Save |
| **Date** | Date of the entry |
| **Party** | The party of the entry. On a payroll entry it shows the worker. It is blank when the entry has neither |
| **Status** | State of the entry, for example Saved, Pending approval or Cancelled |
| **Sync** | Not yet synced, Synced, Refused or Conflict |

Tools above the list: search box, From and To dates, filters Party, Status, Columns, Excel, PDF and Print.

#### 3. Field-by-Field Explanation

##### The boxes of the form

| Box | Must fill? | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|---|
| **Date** | Filled by the app, can be changed | Date, starts on today | The day that is marked | 29-12-2026 | One entry for each day. The date of a saved day cannot change | Salary Sheet |

##### The lines (one row for each item)

| Column | Type | Meaning | Example (DEMO DATA) | If empty, and checks | Used later |
|---|---|---|---|---|---|
| **Worker** | Choose from the list | The worker | Demo Guard | Required. Each worker once | Salary Sheet |
| **Status** | Choose from the list: Present, Absent, Leave, Half day, Holiday | Mark of the day | Present | Required. Starts as Present | Days Present |
| **In (HH:MM)** | Text | Time of arrival | 08:00 | May stay empty. Must be HH:MM | Information |
| **Out (HH:MM)** | Text | Time of leaving | 20:00 | May stay empty. Must be HH:MM | Information |
| **Overtime Hours** | Number. Added up under the grid | Extra hours worked | 2 | Empty = 0. At most 24 | Overtime Hours on the Salary Sheet |

#### 4. Buttons and Actions

| Button | What it does |
|---|---|
| **Add line** | Adds an empty line |
| **Remove line** | Removes the selected line from the form |
| **Save** | Checks the form, shows warnings ("Save anyway?"), then saves in one step. If something is wrong, nothing is saved and the message says why |
| **New** | Clears the form for the next entry. Typing that is not saved is lost |
| **Cancel entry** | Shown on a saved entry. Asks for a reason and reverses everything the entry posted. The entry stays in the list as Cancelled |

#### 5. Step-by-Step Workflow

1. Open **Workers and Payroll > Attendance**. Today is shown with all salary workers Present.
2. Change the **Status** of those who were not present.
3. Type **Overtime Hours** where needed.
4. Remove workers you do not want to mark, or add a contract worker with **Add line**.
5. Press **Save**.

##### Change, cancel or delete

- **Change:** choose the date. The saved day opens. Correct it, type a **Reason for change** and press **Save**.
- **Cancel:** press **Cancel entry** and type a reason.
- **Refused:** a change of the date. Cancel the day and enter the other one.
- **Delete:** not possible.

##### Common mistakes

- Leaving absent workers on Present. The first marking is Present for all.
- Thinking that In and Out calculate overtime. They do not. Type the hours.

#### 6. Business Logic

- Attendance posts to no book. It only gives numbers to the Salary Sheet.
- How many days each mark counts is set in Settings ("Days counted per attendance mark").

#### 7. Calculations and Validations

- Default values: Present 1, Half day 0.5, Holiday 1, Leave 0, Absent 0.
- Days Present of the month = sum of these values.

#### 8. Data Flow

| Book or record | Effect |
|---|---|
| Attendance entry | One document for each day |
| Salary Sheet | Days Present and Overtime Hours are filled from it |
| Money books | No change |

#### 9. Technical Mapping

| Item | Where in the source |
|---|---|
| Menu key | `payroll.attendance` |
| Entry type | `attendance` |
| Rules | `src/stockflow/services/ops/attendance.py` |
| Screen | `src/stockflow/ui/pages/attendance.py` |
| Tests that use it | `tests/test_accept_py.py`, `tests/test_accept_py_pages.py` |

#### 10. Module Dependencies

- **Needs:** Employees.
- **Feeds:** Salary Sheet.

#### 11. Error Handling

| Message | What to do |
|---|---|
| `mark at least one worker` | Add a line |
| `enter a time as HH:MM` | Type for example 08:00 |
| `a day has 24 hours` | Lower the overtime hours |
| `this day is already entered as …: edit that one` | Open the saved day |
| `… is listed twice` | Remove one line |

#### 12. Edge Cases

- If no day of the month is marked, the Salary Sheet starts with the full working days of the worker.
- With the feature off, the menu is not used and the days are typed on the Salary Sheet.

#### 13. Testing Scenarios

Practise these only on a training copy, never on real data.

| Action | Expected result |
|---|---|
| Mark a worker Half day once and Present on all other days | Days Present is half a day lower |
| Open the same date again | The saved day opens and no second entry is made |

#### 14. Known Issues

- A month that is marked only in part gives too few days. Check Days Present on the Salary Sheet.

#### 15. Change-Impact Analysis

A change of a past day does not change a Salary Sheet that is already posted.

#### 16. Verification Status

- **Verified on screen:** the boxes, marks, groups, buttons, tabs and list columns were read from the real widgets on an empty throw-away database (program version 0.2.0, 29 December 2026, Owner role).
- **Verified in source:** rules, calculations, checks and messages were read in the files of section 9.
- **Not verified:** printing on paper, and saving through a real server.
