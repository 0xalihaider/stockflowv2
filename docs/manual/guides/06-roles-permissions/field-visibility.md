# Field Visibility

A **field** is one box on a form or one column in a list. Field Visibility decides, for each field, what a person may do with it. It is separate from permissions: a permission opens the screen, a field rule changes what is on it.

## The three states

| State | On a form | In lists, details, prints and exports | When saving |
| --- | --- | --- | --- |
| **Editable** | Normal box | Shown | The typed value is saved |
| **View only** | Shown, but greyed | Shown | The old value is kept |
| **Hidden** | Not there at all. It is not greyed and there is no empty space with a lock. | Column or line is missing | The old value or a safe default is kept |

If a hidden or locked value is sent anyway, StockFlow refuses with "your role cannot change this".

## Which rule wins

StockFlow asks these questions in order. The first one that gives an answer wins.

1. Is there an **exception for this user**?
2. Is there a **rule for this role**?
3. Is another field hidden that this one would give away? Then this one is hidden too.
4. What is the **shipped default**?
    - Pay fields are hidden without the flag `view_salaries`.
    - Cost fields are hidden without the flag `view_costs_profit`. The list is in Settings.
5. Otherwise the field is Editable.

The program calls number 3 **reveals**. Example: if the rate is hidden but the total and the quantity are shown, anyone can calculate the rate. So hiding the rate also hides the total.

A rule can also open a field. If you set a cost field to Editable for a role without `view_costs_profit`, that role sees it.

## Fields you cannot hide

| Field | From whom |
| --- | --- |
| Entry number, date, status, who made it | Everybody |
| A required field that has no safe default | Everybody. Without it, nobody could save. |
| Required, pay and cost fields | The Owner |
| Money amounts | Manager and Accountant, for now. See below. |

## Money and the Manager or Accountant

!!! note "Temporary rule"

    At present you cannot hide an ordinary money amount from the **Manager** or **Accountant** role, nor from one user who has that role. StockFlow answers that money is not hidden from them for now. A rule saved earlier is kept but ignored.

The reason: when a money amount is hidden, the server must also hold back the matching bill, ledger and cash lines. Lists of what you owe would then be wrong without anyone noticing. The question is open as PD-91.

- The rule covers only the two built-in roles by name. Copies of them follow the normal rules.
- It does not open pay fields. A Manager still needs `view_salaries` to see pay.

For a Viewer or a custom role with a hidden amount, the money screens show this line: "Some entries are hidden from your role, so these figures are not complete." Believe it. Do not use those totals.

## Set a rule

You must be the Owner. This works offline and is uploaded later.

1. Open **Admin > Field Visibility**.
2. Choose the **Screen**.
3. Choose the **Role**. To make a rule for one person, choose that person in **User exception**.
4. For each field choose Editable, View only or Hidden.
5. Read the column **Set by**. It says where the present state comes from: User exception, Role rule, Hidden with another field, Default, or Not saved.
6. Press **Preview** to see the list of fields as that person gets them. It is a list, not the real form.
7. Press **Save**.

Other buttons:

| Button | What it does |
| --- | --- |
| Copy from role | Copies another role's rules for this screen. Press Save afterwards. |
| Reset | Removes the rules of the selected rows, or of the whole screen if none is selected. Press Save afterwards. |

!!! warning "Save before you change the screen or role"

    Choosing another screen, role or user drops changes that you have not saved.

![The Field Visibility screen](screenshots/admin_field_visibility_0.png)

## When it takes effect

- **Open screens** change at the next sign-in.
- **Entries and masters already on the PC** are cleaned at the next online sync. The values are removed from the local copy, and also from what the PC sent and from its own audit trail.
- **Entries not yet uploaded** are left alone until they are uploaded.
- **Bill, ledger and cash lines already on the PC** stay in the local database file. The screens hide their amounts.

If the field is opened again later, the values are downloaded again.

## What is missing

- There is no single "hide for everyone". Set each role.
- The Owner cannot choose the default value of a hidden required field. It is fixed in the program and shown in **Default if hidden**.
- No reason is asked when a rule is saved. The change itself is in the Audit Log.
- Rules do not apply to payment invoices.

## Source and verification

- **Verified** by reading: `domain/fields.py`, `services/field_service.py`, `services/field_scrub.py`, `ui/pages/field_visibility.py`; migrations 20270130, 20270137, 20270203, 20270205.
- The words shown on the screen were read in the code. The screenshot comes from the existing manual.
