# Server

The server is one Supabase project per factory. Everything in it is created by the files in `supabase/`.

## Parts

| Part | Used for |
| --- | --- |
| **Auth** | E-mail and password sign-in. Gives a short access token and a refresh token |
| **PostgreSQL** | All shared data, rules and permissions |
| **RPC functions** (`sf_...`) | The only way to write. RPC means calling a function on the server |
| **Row Level Security (RLS)** | PostgreSQL's own check of which rows a signed-in person may read |
| **Storage** | A private file area, the bucket `attachments`, for WebP and PDF files up to 5 MB |
| **Edge Functions** | Two small programs that need the secret key: `admin-users` and `name-sign-in` |
| **pg_cron** (if available) | Runs the Integrity Check every night at 02:00 Pakistan time |

!!! warning "Keys"

    The program contains only the *publishable* key. It refuses to start with a secret or `service_role` key in its settings.
    That key ignores all row security and must stay in Supabase.

## Functions called by the program

| Function | Purpose |
| --- | --- |
| `sf_save_document` | Save, edit or cancel any entry |
| `sf_decide_approval`, `sf_approve_entry`, `sf_record_resolution` | Approvals and Sync conflicts |
| `sf_upsert_party`, `sf_upsert_quality` and the others named `sf_upsert_...` | Masters and settings |
| `sf_set_feature_switch`, `sf_set_field_rule`, `sf_set_field_help` | Owner's control screens |
| `sf_payment_invoice` | Payment authorization |
| `sf_pull_...` (one per list) | Downloads after a change number |
| `sf_attach` | Link an uploaded file to its entry |
| `sf_my_profile`, `sf_hidden_fields`, `sf_inactive_users`, `sf_lines_held` | What this person may do and see; checks during sync |
| `sf_admin_...` | Users and roles |
| `sf_audit_log`, `sf_record_view`, `sf_run_integrity_check` | Audit log and checks |

### What a write function does

1. Claims `client_doc_id` in `applied_doc`. If it is already there, returns the old answer as `duplicate`.
2. Checks the permission of the signed-in person.
3. Takes one lock for all postings, so two PCs cannot use the last stock at the same time.
4. Compares `base_version` with the stored version. A difference gives `conflict`.
5. Runs the function of that document type, for example `private.doc_bora_entry`, which works out the lines again.
6. Checks stock, months and bills, writes everything with the audit entry, and returns `applied` with the new version.

A broken rule gives `rejected` with the reason, and nothing of the entry is written.

## Sign-in

```mermaid
sequenceDiagram
    participant U as Person
    participant A as Program
    participant E as name-sign-in
    participant S as Supabase Auth
    participant P as sf_my_profile
    U->>A: name or e-mail, password
    alt contains @
        A->>S: e-mail and password
    else user name
        A->>E: user name and password
        E->>S: finds the e-mail, signs in
        E-->>A: tokens (the e-mail is not shown)
    end
    S-->>A: tokens
    A->>P: who am I, what may I do?
    P-->>A: role, permissions, flags
    A->>A: keep profile, token and offline check on this PC
```

If the server does not answer, the program uses the [offline sign-in](../offline-sync/daily-use.md).
`name-sign-in` answers an unknown name in the same way as a wrong password, so nobody can test which names exist.

## Permissions

A permission is checked in four places. Hiding a button is never the only protection.

| Place | Where | Protects against |
| --- | --- | --- |
| Menu and buttons | `ui/main_window.py` | Confusion |
| Service on the PC | `Permissions.require` and `domain/permissions.py` | Wrong use of the program |
| Server function | `private.has_perm`, `private.has_flag` | A changed or old program |
| Row security | Read policies on the tables | Direct calls to the API |

Hidden fields are also removed on the server before a download (`private.strip_keys` and the `sf_pull_` functions). Read
[Roles and permissions](../roles-permissions/index.md) for the meaning of each permission.

## Files

The path is `<kind>/<record id>/<fingerprint>.<webp or pdf>`. The policy turns the kind into a screen, and asks if the person may
view (read) or add or edit (write) on that screen. There is no policy for changing or deleting a file.

## Server-only tables

`app_user`, `app_role`, `role_permission`, `role_flag`, `permission_item` (who may do what), `applied_doc` (handled numbers),
`document_attachment` (files), `field_def` (field list), `setup_state`, `role_permission_retired`, and
`private.login_attempt` (failed sign-ins).

## Difference from an existing document

`supabase/README.md` and `tools/test_server_sql.sh` mention a CI job named `server-sql`. The only workflow today builds the
Windows installer. Run the server tests yourself; see [Tests and checks](../development/testing.md).

## Source and verification

- `src/stockflow/infrastructure/supabase_gateway.py`: `SupabaseGateway`
- `supabase/migrations/20261217000000_foundation.sql`: `has_perm()`; `supabase/migrations/20270142000000_edit_safety.sql`:
  `sf_save_document()`
- `supabase/migrations/20270107000000_posting.sql`: `claim_doc()`
- `supabase/migrations/20270101000000_attachments.sql`: `may_attach()`, `sf_attach()`
- `supabase/migrations/20270143000000_integrity_check.sql`: `sf_run_integrity_check()`
- `supabase/functions/admin-users/handler.ts`, `supabase/functions/name-sign-in/handler.ts`
- **Not verified**: nothing on this page was run against a server. Function and table names were listed from the 123
  migration files.
