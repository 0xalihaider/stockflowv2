# Server deployment checklist: migrations 20270193 to 20270203

**Each step on a real project needs the owner's approval.** STATUS.md records that another session found migrations up
to 20270199 already applied to project `pxaylcnpmfnvkeajyaiu` (read-only check, 28 Dec); 20270200 is not. Not
re-verified here. Released files are never edited.

| Migration | Changes | Undo (forward migration only; released files are never edited) |
| --- | --- | --- |
| 0193 weaving checks | a switch, settings, 2 helper functions, beam loading and transfer functions replaced | switch off; restore the previous function bodies |
| 0194, 0195 adjustment guards | one trigger each | drop the trigger |
| 0196 rate per bag | field definitions | leave; harmless |
| 0197 payment authorization | new table, functions, triggers, permission rows, switch off | keep the switch off; drop `document_payment_authorization` trigger |
| 0198 Pounds | message texts inside existing functions | restore texts |
| 0199 sign-in limiter | one service-role function | drop it after the old `name-sign-in` is back |
| 0200 lines held | one read-only function | drop it; PCs then leave their books as they are |
| 0201 temporary password | two columns, role functions, 4 functions, a trigger on `auth.users`, 4 policies | restore `current_app_role()`, drop the trigger |
| 0202 name sign-in limit | one private table, two service-role functions | put the old `name-sign-in` back first |
| 0203 money visible | two helper functions, `field_state` replaced; no data changed | restore the `field_state` body of 0137 |

Order: by file number; 0197 before 0198 as numbered. The full chain applies on an empty PostgreSQL 16 and the SQL
suite passes (rerun 29 Dec on this PC, with 0203). Not tested: applying 0193 to 0200 over a copy of the development project's data.

## Steps
1. Back up the project (`tools/server_backup.sh`) and confirm the backup restores.
2. `supabase db push --dry-run`: the pending list must be only the files above not yet on that project.
3. `supabase db push`.
4. `supabase functions deploy name-sign-in --no-verify-jwt` (after 0199 and 0202, never before: without 0202 it refuses every name sign-in).
5. Sign in by email and by User Name; save one entry; download on a second PC; try a wrong password six times.
6. Only then install the new app build. A new build against an old server has entries refused.

## Local database

Local migration 0059 raises the schema to 59. An older build then refuses to open that database. Back it up first.

## App and server together

With 0201, a build older than this work that is running while a password is reset gets its queued entries refused
(they can be resent from Sync conflicts). Install the new app before, or with, 0201. Test 0201 on a test project first.
