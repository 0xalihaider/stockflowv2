# Auth, Secrets and Storage

## Supabase Auth flows (PRD v3 Part 14 §10.1: User Name, Email / Phone, Linked Employee, Language)

| Flow | Rule |
| --- | --- |
| User creation | Owner only, through an admin function (server-side, e.g. Edge Function using the service key **on the server**), which creates the auth user and the `app_users` row in one step and audits it |
| First login | `must_change_password = true` forces a password change before any screen opens |
| Password reset | Owner resets; email/phone on the user record is for reset |
| Inactive user | `is_active = false` → login refused by the app and every RLS helper returns no role; sessions revoked |
| Last Owner | deactivating or demoting the last active Owner is refused |
| Login / failed login | audited (PERM-11); rate-limit failed attempts (Supabase Auth limits + app back-off) |
| Session | access token short-lived; refresh token stored in the OS keyring (`keyring` package: Windows Credential Manager, Linux Secret Service); never in SQLite or plain files |
| Offline login | EQ-06; until decided, require online login and do not cache password verifiers |

User names like `manager1` map to an auth identity; if Supabase Auth requires email, use a synthetic internal email domain decided with the client and documented, never a guess at real addresses.

## Keys and config

| Item | Where | Never |
| --- | --- | --- |
| Supabase URL, anon/publishable key | app config in the per-user config folder or bundled config | — |
| service_role / secret key | only in server-side functions or the admin's secure machine | in the desktop app, repo, installer, logs |
| `.env` | developer machines only, in `.gitignore` | committed, bundled into the installer |
| DB password | Supabase dashboard / CI secret store | in code |

Pre-release scan: `grep -R "service_role\|eyJhbGci" dist/ build/` must find no secret keys (anon JWTs are expected only in the config file).

## Storage (receipt photos)

- Bucket `receipts` is private (brief §2.1).
- Replace development policies (anon insert/update/select) with: `to authenticated` and a check that the user may view/add the owning document type, e.g. `using (bucket_id = 'receipts' and has_permission(split_part(name,'/',1), split_part(name,'/',2), 'view'))` depending on the chosen path scheme.
- Download via signed URLs or authenticated download; never public URLs.
- Path uses server document ids, not user input.

## Local data on the PC (EQ-07)

The SQLite replica contains ledgers, costs and possibly salaries. Options to present to the client: (a) per-operator Windows/Linux accounts with OS file permissions; (b) SQLCipher encryption with a key in the OS keyring; (c) do not replicate salary/cost tables to devices of roles that cannot view them. Option (c) is consistent with PERM-E3 regardless of the decision: **never replicate data a role may not view.**
