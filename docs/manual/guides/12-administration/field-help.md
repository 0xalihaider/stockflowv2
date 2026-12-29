# Field Help

Every field can have a help text, opened with the ⓘ sign beside it. **Admin > Field Help** lets the Owner change these texts, in English and Urdu. It works offline.

![The Field Help screen](screenshots/admin_field_help_0.png)

## The list

| Column | Meaning |
| --- | --- |
| Module, Screen | Where the field is |
| Field key | The fixed name of the field, for example `bora_entry.invoice_no` |
| Label (English), Label (Urdu) | The name on the screen |
| Help (English), Help (Urdu) | The text users read |
| Example, Used in | Extra lines in the help |
| Status | Default, Edited, or what is missing |
| Text stamp | A mark that protects newer texts during import |

Tick **Missing help** to see only fields without an English or Urdu text.

## Change one text

1. Select the field and press **Edit**, or double-click it.
2. Change Help (English), Help (Urdu), Example or Used in.
3. Press Save.

The formula is shown but cannot be changed. An English or Urdu text that ships with the program cannot be left empty. Use Reset instead.

| Button | What it does |
| --- | --- |
| History | Lists every version, with time and author |
| Reset to default | Goes back to the shipped text. Earlier versions stay in the history. |
| Import | Reads back an Excel sheet |

## Give the texts to a translator

1. Press the Excel button of the list. It saves the rows that are shown.
2. Send the sheet to the translator. They fill in Help (Urdu). They must not change **Field key** or **Text stamp**.
3. Press **Import** and choose the returned sheet.
4. Read the message. It says how many fields changed, which keys are unknown, and which were kept because somebody edited them after the sheet was made.

An empty cell leaves the text as it is.

!!! warning "Keep the Text stamp column"

    The stamp stops an old sheet from replacing a newer edit. If the column is missing or empty, that protection is gone.

A user never sees help for a field that is hidden from them.

The shipped Urdu texts still need to be checked by a translator.

## Source and verification

- **Verified** by reading: `ui/pages/field_help.py`, `services/field_help_service.py`; migration 20270138.
- **Conflict found:** `docs/plan/STATUS.md` says that importing an old sheet overwrites newer edits. The text stamp now prevents this.
