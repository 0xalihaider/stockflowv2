# Signing in

**Authentication** means proving who you are. StockFlow uses Supabase Auth, a sign-in service on the server.

## Online sign-in

You can type your **email** or your **user name**, and your password.

- With an email, the PC asks Supabase Auth directly.
- With a user name, the PC asks a small server function called `name-sign-in`. The PC never learns the email that belongs to the name.
- An unknown name gives the same answer as a wrong password. So nobody can find out which names exist.
- After 5 wrong tries for one user name, sign-in with that name is locked for 15 minutes. Signing in with the email still works.
- Failed tries are written to the Audit Log.

After signing in, the server tells the PC your role. A person who has a sign-in but no active StockFlow user is refused.

## Passwords

- StockFlow never stores your password.
- A new user, or a person whose password was reset, gets a **temporary password**. Only the "change password" screen opens until it is changed. The server enforces this too: until the change, it treats the person as having no role.
- StockFlow itself accepts any password that is typed twice the same. The **minimum length** is set in the Supabase project. Ask the person who runs the server to set it.
- StockFlow has no "forgot password" link. Ask the Owner for a reset.

## Offline sign-in

You can sign in without internet when all of these are true:

1. You signed in online on **this PC**, as this Windows or Linux user, before.
2. You type the same email or user name as then.
3. Your last online sign-in is not older than the setting allows. The default is 3 days, and 0 means never.
4. You do not have a temporary password.
5. The clock of the PC was not turned back.

After 5 wrong passwords, offline sign-in on that PC is locked for 15 minutes.

How it works: after an online sign-in the PC keeps a **verifier**. This is a value that can check your password but does not contain it. It is made with a slow method called scrypt, and it is kept in the password store of Windows or Linux, not in the database.

!!! note "When the internet comes back"

    StockFlow continues by itself if this PC still holds your saved sign-in. If you signed out before going offline, that saved sign-in is gone. The status bar then says "Sign in to sync". Sign out and sign in again online. The Users and Roles screens and the full Audit Log need an online sign-in in any case.

## Staying signed in and signing out

- While you work, StockFlow renews your sign-in by itself. The token it uses is kept in the password store of Windows or Linux. A **token** is a temporary digital pass.
- Signing out removes this token from the PC. Your sessions on other PCs stay open.
- If you are deactivated, StockFlow signs you out at the next sync.

## A shared PC

Several people can use one PC, one after the other. Each signs in with their own user.

- Waiting entries are uploaded only when **their own author** is signed in. This keeps the name on each entry true.
- Before you leave, wait until your entries are uploaded, then sign out.

## Source and verification

- **Verified** by reading: `services/auth_service.py`, `services/offline_login.py`, `infrastructure/supabase_gateway.py`, `sync/engine.py`, `supabase/functions/name-sign-in/`; migrations 20270201, 20270202, 20270204.
- **Verified** by running: the sign-in and offline sign-in tests of the project passed on 29 December 2026, without a server.
- **Not verified**: sign-in on your own server.
- **Conflict found:** `docs/plan/STATUS.md` says that wrong offline passwords are not limited. The limit now exists.
