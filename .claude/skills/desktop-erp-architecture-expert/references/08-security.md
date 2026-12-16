# 08. Security

| Area | Rule |
| --- | --- |
| Authentication | Supabase Auth online; offline unlock only for users who logged in on this device, with a locally stored slow hash of a PIN/password and a maximum offline period [REC] |
| Authorisation | Enforced on the server by RLS and RPC checks [DOC D11]; mirrored locally only to hide/disable UI and to block local posting by roles (devices are untrusted, so the server re-checks) |
| RBAC | Roles per company (Owner, Accountant, Manager, Viewer); permissions as data (role → permission codes); column-level visibility (costs, salaries) via server views/RPCs [REC] |
| Passwords | Never store user passwords; Supabase handles them; local PIN hashed with scrypt/argon2 + salt [REC] |
| Secrets | Only publishable key and project URL in the app [DOC D10]; refresh token in OS keyring; no secret key, DB password or SMTP password in builds; scan builds for secrets before release |
| Local data at rest | SQLite files are readable by anyone with disk access. Options: rely on OS disk encryption (BitLocker) [REC baseline]; or an encrypted SQLite build (e.g. SQLCipher) [OPT, adds packaging complexity]; protect backup exports with encryption |
| Input validation | Validate types/ranges in UI and services; parameterised SQL only (`?` placeholders), never string-formatted SQL (SQL injection) |
| API security | HTTPS only with certificate verification; timeouts; tokens in Authorization header; least-privilege RPCs |
| Audit logging | Append-only audit table locally and on server: user, device, action, entity, before/after, reason, time (UTC) |
| Backups | Encrypted, verified, access-restricted; never in a synced public folder |
| Updates | Signed installers (code signing certificate); updater downloads over HTTPS and verifies signature/hash; migrations backed up before running |
| Logs | No tokens, passwords or full personal data in logs |
