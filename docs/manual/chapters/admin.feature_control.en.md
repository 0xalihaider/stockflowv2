**Purpose:** switches whole parts of StockFlow on or off, such as Processing, Cheques or Payment Authorization. **When to use it:** your factory does not use a part, or starts to use it. **Before you start:** you are the Owner. Switching off needs internet.

**Example (DEMO DATA):** the factory pays only in cash and by transfer, so the Owner checks for open cheques and switches Cheques off.

| Part of the screen | Meaning |
|---|---|
| Feature, Description, تفصیل | Name and explanation in English and Urdu |
| Status | On or off |
| Depends on | Another feature that must be on first |
| When off | What StockFlow does while the feature is off |
| Check | Lists open records that stop a switch-off |
| Turn on, Turn off | Changes the switch |
| Old (version 2) behaviour, normally off | Retired ways of working. Leave them off |

**Common mistakes:** expecting the menu to change at once. It changes at the next sign-in. **Edit, cancel or delete:** switching off deletes nothing. Old entries stay readable. **Related modules:** all modules. Payment Invoices and Payment Approval appear only with Payment Authorization on.

Every switch with its default: [Switches and shipped defaults](../guides/administration/switches-and-settings.md). Steps: [Feature Control](../guides/administration/feature-control.md).
