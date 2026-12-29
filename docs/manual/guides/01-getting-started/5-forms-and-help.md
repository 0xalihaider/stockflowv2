# Forms and help

## Filling in a form

1. Press **New** if the form shows another record.
2. Fill in the fields from top to bottom. Related fields stand together under a heading.
3. If the entry has lines (for example several yarn lots), add a line for each.
4. Look at **Calculated (automatic)**. StockFlow works these figures out while you type. You cannot type in them.
5. Attach a photo if the screen offers it: JPG, PNG, WebP, BMP or PDF.
6. Press **Save**.

| Mark | Meaning |
| --- | --- |
| Red **\*** | Required. The entry cannot be saved without it. |
| **Auto** | Filled in for you: calculated, or a default when you leave it blank. |
| A grey note, such as "for cheques" | Needed only in that case |
| No mark, or "Optional" | You may leave it empty |

Rare fields are in a closed group, such as "Advanced specifications". Click the group's heading to open it.

## What happens when you press Save

| You see | Meaning | What to do |
| --- | --- | --- |
| **Saved BE-0001** | The entry is stored on this PC and has its number. The form is empty again. | Go on with the next entry. |
| **Fill in: Supplier, ...** and red text under fields | Something required is missing. Nothing was saved. | Fill in the named fields. |
| **Save anyway?** | Something looks unusual, but it is allowed. | Read it. Press **Yes** only if the figures are right. |
| Another message in the form | A rule was broken, for example more cloth than is in stock. Nothing was saved. | Correct the entry. |

![The Save anyway question](screenshots/save_anyway_popup.png)

A line that starts with **Check:** while you type is the same kind of warning, shown early.

Your typing stays on the screen when a save is refused. The Save button is switched off while an entry is being saved, so a
double click does not make two entries.

## Changing a saved record

Open the row and press **Edit** in the Detail View. The form is filled in, and its title changes to "Edit ...". For an entry
you must also give a **Reason for change**. If someone else changed the entry in the meantime, StockFlow refuses your copy and
asks you to reload.

Read [Edit, cancel and delete](../erp-fundamentals/4-edit-cancel-delete.md) before you change anything that is already used.

## Help on every field

- Click the **ⓘ** beside a field or in a column heading.
- Or press **F1** while the cursor is in the field.
- Or hold the mouse over the label to read the first sentence.

The help window gives the meaning in English and Urdu, an example, where the figure is used, the formula, and whether you may
edit it. Which language comes first is set for each user. The Owner can change the texts in
[Field Help](../../admin/12-5-field-help.md). The same information is in the
[Field reference](../field-reference/index.md).

A few calculated fields and Admin screens have no help icon yet.

## Values you will often type

| Kind | How StockFlow treats it |
| --- | --- |
| Date | Shown as day-month-year, for example 05-01-2027 |
| Yarn weight | Stored in **pounds** (lbs) |
| Cloth length | Stored in **metres** |
| Money | Rupees (Rs) |
| Yarn rate | Rupees **per 10 pounds**, as in the yarn market |

## Source and verification

- **Verified** (source read): `src/stockflow/ui/pages/document_page.py` (`save`, `run`, `_mark_missing`),
  `document_layout.py`, `master_page.py`, `src/stockflow/ui/field_help.py`, `src/stockflow/ui/attach_photo.py`.
- **Known limits** (from `docs/plan/STATUS.md`): the Urdu texts have not been checked by a translator.
