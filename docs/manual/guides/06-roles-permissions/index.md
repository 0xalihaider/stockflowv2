# Roles and permissions

StockFlow asks one question before every action: **may this person do this?** This section explains how the answer is made.

## The words used here

| Word | Meaning |
| --- | --- |
| User | One person who signs in. |
| Role | A named set of rights, for example Manager. Every user has exactly one role. |
| Permission | One screen plus one action, for example "Bora Entry: add". |
| Action | View, add, edit or cancel. There are no others. |
| Flag | A special right that is not tied to one screen, for example "see salaries". |
| Field Visibility | A separate rule about one field (box or column) on a screen. |
| Feature switch | Turns a whole feature on or off for the company. |
| Server | The Supabase database on the internet. It checks every entry again. |

## Three levels, checked in order

```mermaid
flowchart TD
    A[User opens a screen or presses Save] --> B{Is the feature switched on?}
    B -- No --> X[Hidden or refused for everybody]
    B -- Yes --> C{Does the role have the action?}
    C -- No --> Y[Menu hidden, button missing or save refused]
    C -- Yes --> D{Is each field allowed?}
    D -- Hidden --> Z[The field is not on the screen]
    D -- View only --> V[The field is shown but greyed]
    D -- Editable --> S[The user can type in it]
    S --> P[Saved on the PC, then checked again by the server]
    V --> P
```

1. **Feature** applies to the whole company. See [Feature Control](../administration/feature-control.md).
2. **Role** decides the screens and the actions.
3. **Field** decides single boxes, for one role or one user.

After these come rules about the entry itself. For example, a locked month or a used entry cannot be changed, whatever the role.

## Pages

| Page | Read it when you want to know |
| --- | --- |
| [Built-in roles](roles.md) | What an Owner, Manager, Accountant and Viewer can do |
| [Actions and flags](actions-and-flags.md) | What each action and each flag allows, and which rights do not exist |
| [Module by module](module-by-module.md) | The rights and special rules of every module |
| [Permission matrix](matrix.md) | The full table, generated from the program |
| [Custom roles](custom-roles.md) | How to make your own role, and what a copy does not get |
| [Approvals](approvals.md) | Who approves large expenses, advances, over-receipts, credit overrides and payments |
| [Field Visibility](field-visibility.md) | How to hide or lock one field |
| [Where rules are enforced](enforcement.md) | What the PC checks, what the server checks, and the known gaps |

## Four rules for a safe setup

- Give each person their own user. Never share a password.
- Start with the smallest role that works, and add rights when they are needed.
- Keep at least two active Owners if the business allows it. The last active Owner cannot be switched off.
- After a change, ask the person to **sign out and sign in again**. Open screens keep the old rights until then.

## Source and verification

- **Verified** by reading: `src/stockflow/domain/permissions.py`, `src/stockflow/domain/features.py`, `src/stockflow/domain/fields.py`, `src/stockflow/services/field_service.py`.
- **Not verified**: behaviour against a live server. No server was contacted for this section.
