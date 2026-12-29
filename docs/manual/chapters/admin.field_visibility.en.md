**Purpose:** decides for one box or column whether a role or one person may edit it, only see it, or not see it. **When to use it:** a role may open a screen but should not see one part of it, for example a rate. **Before you start:** you are the Owner.

**Example (DEMO DATA):** the role Manager gets the box Discount of the Sales Invoice as View only.

| Part of the screen | Meaning |
|---|---|
| Screen, Role, User exception | Which screen and for whom |
| Field | The box or column |
| Editable, View only, Hidden | The rule |
| Default if hidden | Value that is saved when the user cannot see a required box |
| Set by | Whether the rule comes from the program, the role or the person |
| Copy from role | Takes the rules of another role |
| Reset | Removes the rules of the selected rows, or of the whole screen, when you press Save |
| Preview | Lists what the person would see |
| Save | Stores the rules |

**Common mistakes:** trying to hide money from the Manager or the Accountant. In this version the program refuses it. If you hide money from another role, its lists and balances are incomplete, and the screen warns you. **Edit, cancel or delete:** press Reset and then Save to bring the shipped rule back. **Related modules:** Roles and Permissions, Users.

The rules in detail: [Field Visibility](../guides/roles-permissions/field-visibility.md).
