# Known limits

A security audit was made on 29 December 2026. This page shows its results, compared with the present code, in plain words. No limit here lets a person use StockFlow without a sign-in.

## Fixed

| Audit number | Subject | Fix |
| --- | --- | --- |
| SEC-01 | Only the PC forced the change of a temporary password | The server now gives no role until it is changed (20270201) |
| SEC-02 | The limit for user name sign-in could be passed | Each try is now counted first, under a lock (20270202) |
| SEC-05 | Offline sign-in had no limit | 5 wrong tries lock it for 15 minutes on that PC |
| SEC-07 | Inactive users could read the lists of roles | Only active users can (20270201) |
| SEC-09 | A picture library with a known weakness | StockFlow no longer uses it |
| SEC-11 | A person with a temporary password could still change their own unsigned payment invoice | The server now refuses (20270206) |
| Found later | A signed-in person without the right could prepare a payment invoice by calling the server directly | The server now asks for the right (20270208) |

!!! warning "A fix on the server works only when it is installed there"

    These fixes are in numbered server migrations. Ask the person who runs your server to confirm that all migrations up to 20270208 are applied. See [Deployment](../deployment/index.md).

## Still open

| Audit number | Limit | What you can do |
| --- | --- | --- |
| SEC-03 | The database on the PC is not encrypted | Disk encryption and a Windows user per person |
| SEC-04 | Wrong tries lock a user name for 15 minutes, also for its real owner | Sign in with the email |
| SEC-06 | StockFlow does not check how strong a password is | Set the minimum in the Supabase project |
| SEC-08 | Deactivating a user does not end their Supabase session. They get no business data. | Nothing is needed. For full certainty, block the sign-in in the Supabase dashboard. |
| SEC-10 | The installer has no digital signature, so Windows may show a warning | Get the installer only from your supplier, and compare its checksum |

## Limits of working offline

- An offline PC does not know that a user was deactivated or lost a right until it syncs, or until the offline days end.
- Offline sign-ins are not in the server's Audit Log.
- Some checks exist only on the PC. See [Where rules are enforced](../roles-permissions/enforcement.md).

## Limits of hiding

- A person who may see a list can export it.
- A hidden field protects the value in StockFlow. It does not stop a person from asking a colleague, or from reading a paper invoice.
- If money is hidden from a Viewer or a custom role, the totals on their money screens are not complete. The screen says so.

## Not tested

- No outside company has tested StockFlow's security.
- The audit used a local test database, not a real factory server.

## Source and verification

- **Verified** by comparing `docs/qa/Security_Audit_2026-12-29.md` with the code and the migrations named above.
- **Conflict found:** the audit document still lists SEC-09 and SEC-11 as open. Both are closed in the code.
- If you find a security problem, tell the Owner and your supplier privately. Do not post it in a group.
