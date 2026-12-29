# Supabase project setup

Do this once per client. Names of buttons in the Supabase dashboard can change; the settings themselves matter.

## 1. Create the project

1. Sign in to the Supabase dashboard with the client's organisation.
2. Create a new project. Give it a name that says what it is, for example `clientname-production`.
3. Choose the region closest to the factory.
4. Create a long random **database password**. Store it in a password manager. It is needed for backups and migrations.
5. Write down the project reference (the short code in the project's address). It is not secret, but it decides which
   server you change, so check it before every command.

## 2. Create the database

Follow [Database deployment](database-deployment.md). It applies every file of `supabase/migrations/` in order. The
migrations also create:

| Created by migrations | Detail |
| --- | --- |
| All tables, rules and functions | Every table with Row Level Security |
| The private file bucket `attachments` | 5 MB per file; WebP pictures and PDF only |
| Two access rules on the files | View needs the *view* right of the matching screen; adding needs *add* or *edit* |
| The nightly Integrity Check | Only if the `pg_cron` extension is available. It runs at 21:00 UTC, which is 02:00 in Pakistan |

You do not create the bucket by hand. There is deliberately no rule that lets a user change or delete a stored file.

If the nightly job was not created, the check still works when someone presses the button. See
[Integrity Check](../../admin/12-7-integrity-check.md).

## 3. Sign-in settings

In **Authentication** settings:

| Setting | Value | Why |
| --- | --- | --- |
| Email sign-in | On | StockFlow signs in with email and password |
| Public sign-up ("allow new users to sign up") | **Off** | The Owner adds users inside StockFlow. A stranger who signs up gets no rights, but should not have an account |
| Anonymous sign-in | Off | Not used |
| Minimum password length | 10 or more | The server decides this; the program shows its message |
| Other providers (Google and so on) | Off | Not used |

Turning public sign-up off does not stop the Owner from adding users: that uses an Edge Function with its own right
(**Inferred** from the code; test it in your project).

## 4. Edge Functions

| Function | Does | Who may call it |
| --- | --- | --- |
| `admin-users` | Creates a user; sets a temporary password | Only an active Owner. The function checks this itself |
| `name-sign-in` | Lets people sign in with a User Name instead of an email | Anyone, before sign-in; five wrong tries for a name, then it refuses for a while |

Deploy them **after** the migrations, because they call database functions:

```bash
supabase functions deploy admin-users --no-verify-jwt
supabase functions deploy name-sign-in --no-verify-jwt
```

`--no-verify-jwt` tells Supabase not to check the key in front of the function. It is needed because a publishable key is
not a JWT (a signed token). Both functions make their own check. Without the option, User Name sign-in answers
"User name sign-in is not set up on the server. Sign in with your email."

### Function secrets

| Name | Set by | Used by |
| --- | --- | --- |
| `SUPABASE_URL` | Supabase, automatically | Both |
| `SUPABASE_ANON_KEY` | Supabase, automatically | Both |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase, automatically | Both |

You add no secret of your own. **Never** copy the service role key into the program, a settings file, the installer, the
repository, a chat or an email.

!!! warning "Legacy keys"
    The functions read the older names `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY`. Do not disable the
    project's legacy API keys before you have tested both functions without them (**Not verified**).

## 5. Get the address and the publishable key

From the project's API settings copy:

- the project URL, like `https://YOUR-PROJECT.supabase.co`
- the **publishable** key, like `sb_publishable_REPLACE_ME`

Put them in `.env.production` as described in [Settings and environment variables](configuration.md).

## 6. Create the first Owner

A sign-in has no rights until it has a row in the table `app_user`. The first one is added by hand.

1. **Authentication > Users > Add user > Create new user.** Enter the client's email and a strong password. Mark the
   email as confirmed (Auto Confirm User). Let the client type the password.
2. Open the **SQL Editor** and run this with the real email and name:

    ```sql
    insert into public.app_user (user_id, full_name, user_name, role)
    select id, 'Full Name', 'admin', 'owner' from auth.users where lower(email) = lower('admin@example.com')
    returning user_id, full_name, user_name, role;
    ```

3. It must return **one row**.

| Result | Meaning | Do |
| --- | --- | --- |
| No row | The email does not match a sign-in | Check the spelling in Authentication > Users |
| `duplicate key` | This person already has a row | Use the recovery statement below |

`user_name` is 2 to 40 characters without spaces or `@`.

Add everyone else inside StockFlow: [Users](../../admin/12-1-users.md).

!!! warning "If nobody can sign in as Owner"
    Run the statement below in the SQL Editor. It gives full rights and is **not** written to the audit log, so
    record who did it, when and why.

    ```sql
    update public.app_user set role = 'owner', active = true
    where user_id = (select id from auth.users where lower(email) = lower('admin@example.com'))
    returning user_id, full_name, role;
    ```

## 7. Check the server

| Check | How | Expected |
| --- | --- | --- |
| Migrations | See [Verify the schema](database-deployment.md#5-verify-the-schema) | Same last number as the newest file |
| Bucket | Storage page | `attachments`, private |
| Functions | Edge Functions page | Two functions, JWT check off |
| Email sign-in | Sign in from a rehearsal copy of the program | Main window opens |
| User Name sign-in | Same, with the User Name | Main window opens |
| Wrong password | Try six times with one User Name | "Too many attempts. Wait a few minutes and try again." |
| Public sign-up | Authentication settings | Off |
| Backups | [Server backup](../backup-restore/server-backup.md) | One dump made and restored in a drill |

## Source and verification

- `supabase/README.md` (deploy commands and first Owner)
- `supabase/functions/admin-users/`, `supabase/functions/name-sign-in/` (`index.ts`, `handler.ts`)
- `supabase/migrations/20270101000000_attachments.sql` (bucket, rules), `20270143000000_integrity_check.sql` (`pg_cron`)
- `src/stockflow/infrastructure/supabase_gateway.py`: `_name_sign_in`
- The sign-in settings are recommendations of `docs/qa/Production_Readiness_2026-12-29.md`. No server was contacted for
  this page.
