**Purpose:** adds the people who may sign in, gives each one a role and stops people who left. **When to use it:** a person starts, changes duty, forgets the password or leaves. **Before you start:** you are the Owner, the PC is online and you signed in with internet.

**Example (DEMO DATA):** Demo Accountant gets the user name `demo.accountant`, the role Accountant and a temporary password.

| Part of the screen | Meaning |
|---|---|
| List | User Name, Full Name, Email, Role, Active, Last Login, Linked Employee, Language |
| Linked Employee, Labels, Help | The worker record of the user, the language of labels and the order of help texts. Save with **Save employee and language** |
| Email, Full Name, User Name, Phone, Role, Temporary password | Boxes for a new user. All but Phone are required |
| The sign-in already exists (made in the Supabase dashboard) | Tick only when the email was already created on the server |
| Reason | Required for every change. It goes to the Audit Log |
| Add user, Change role, Reset password, Deactivate, Refresh | The actions of the screen |

**Steps:** fill the boxes for the new user, type a reason and press **Add user**. For a change, select the user first.

**Edit, cancel or delete:** a user is never deleted. **Deactivate** stops the sign-in. Email, names and phone cannot be changed later on this screen.

**Common mistakes:** giving two people one user, and leaving a person active after they left. **Related modules:** Roles and Permissions, Field Visibility, Employees, Audit Log.

All steps in detail: [Users](../guides/administration/users.md).
