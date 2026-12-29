# Sign-in problems

## Wrong user name or password

- **Symptom:** "Wrong user name or password".
- **Causes:** a typing mistake; Caps Lock or another keyboard language; the password was reset; the email does not exist.
  The program deliberately does not say which. When you sign in with an **email**, a wrong key in the program or an email
  that is not confirmed on the server also gives this message (**Verified** in the code).
- **Diagnose:** type the password in Notepad to see it, then delete it. Try the email instead of the User Name. Does
  another person sign in on this PC? If nobody can, suspect the installation, not the password.
- **Safe repair:** the Owner sets a temporary password in [Users](../../admin/12-1-users.md). You must choose a new one at
  the next sign-in, online.
- **Do not:** try more than four or five times. Do not use another person's sign-in: entries carry that name for ever.
- **Who:** the Owner. If the only Owner is locked out: the person with Supabase dashboard access.

## Too many attempts

- **Symptom:** "Too many attempts. Wait a few minutes and try again."
- **Cause:** five wrong tries with one User Name. Offline, the PC itself also locks after five wrong tries, for 15 minutes.
  The server can also limit tries in general.
- **Safe repair:** wait 15 minutes without trying. Then sign in once, carefully.
- **Do not:** reinstall. It changes nothing on the server.
- **Who:** nobody. If it happens and nobody typed wrongly, tell the Owner: someone may be guessing passwords.

## First sign-in needs internet

- **Symptom:** "No internet. The first sign-in on this PC needs internet."
- **Causes:**
    1. There is no internet, and this person has not signed in on this PC before with **this** name. The User Name and the
       email count separately offline: use the one you used online.
    2. The person's password was just reset, so the offline sign-in was removed.
    3. The PC has internet, but the server does not answer correctly. The program then behaves as if offline.
- **Diagnose:** open a website. If it opens, look in the log. Ask whether other PCs are online.
- **Safe repair:** connect to the internet and sign in once.
- **On a new server only:** if internet is fine and nobody can sign in, the migrations may be missing. The program treats a
  missing server function as "try later" and shows this same message (**Inferred** from the code). See
  [Server problems](server.md).
- **Who:** the user; support if internet is fine.

## Offline sign-in ran out

- **Symptom:** "Offline sign-in ran out after 3 days. Connect to the internet to sign in."
- **Cause:** a safety limit. The Owner can change the days in Settings ("Offline sign-in allowed for (days)").
- **Safe repair:** connect once and sign in, for example with a phone hotspot. Entries on the PC are safe meanwhile.
- **Do not:** change the PC's date to get round it.
- **Who:** the user.

## The PC's date is wrong

- **Symptom:** "No internet, and this PC's date is earlier than the last sign-in. Correct the date."
- **Safe repair:** set the correct date, time and time zone in Windows. If it goes wrong after every shutdown, the
  PC's small battery on the main board is probably empty.
- **Do not:** go on working with a wrong date: entries get wrong dates.

## Password store cannot be read

- **Symptom:** "No internet, and the OS keyring cannot be read (…)."
- **Cause:** Windows Credential Manager, or the password store on Linux, does not answer. Saved sign-ins are kept there.
- **Safe repair:** sign out of Windows and in again. Sign in to StockFlow online. On Linux start and unlock the password
  store.
- **Who:** support, if it stays.

## User Name does not work, email does

- **Symptom:** "User name sign-in is not set up on the server. Sign in with your email."
- **Cause:** the server function `name-sign-in` is missing, was deployed with the JWT check on, or the program has a wrong key.
- **Safe repair for the user:** sign in with the email.
- **Repair on the server:** deploy again with `--no-verify-jwt`. See
  [Supabase project setup](../deployment/supabase-setup.md#4-edge-functions).
- **Who:** the technical person.

## No right to use StockFlow

| Message | Cause | Repair | Who |
| --- | --- | --- | --- |
| "This user is inactive. Ask the Owner." | The Owner deactivated this person | The Owner activates them again, if right | Owner |
| "This user is no longer active. Ask the Owner." | Deactivated while working; the program signed them out | Same. Entries still waiting on the PC need the Owner's approval: [Sync problems](sync.md#entries-of-a-person-who-has-left) | Owner |
| "This sign-in has no StockFlow user. Ask the Owner to add you." | The account exists in Supabase, but no StockFlow user | The Owner adds the user | Owner |
| "Could not load your permissions: …" | The server refused; the reason follows | Send the full text to support | Support |

## No server is configured

- **Symptom:** "No server is configured on this PC. Add supabase_url and the publishable key." The **Sign in** button is grey.
- **Cause:** an installer that was built without a server address, for example the one from GitHub Actions.
- **Safe repair:** install the right installer over it, or create `config.toml`:
  [Settings and environment variables](../deployment/configuration.md).
- **Do not:** search the internet for a key, and never use the secret key.
- **Who:** the technical person.

## Changing the password

| Message | Meaning |
| --- | --- |
| "Type the same new password twice" | The two boxes differ or are empty |
| A sentence in the server's own words | The new password is too short, too weak or the same as the old one |
| "Password changed, but the server did not confirm: …" | The new password is probably valid already. Sign in with the **new** one; if refused, ask the Owner for a reset |
| "Change your password: sign out and sign in" (status bar) | The Owner has reset your password. Nothing uploads until you choose a new one |

## Everything is empty after sign-in

- **Causes:** the first download is still running; another Windows account is in use; the program now uses another server;
  your role may not see the lists.
- **Diagnose:** watch the status bar for a minute. Is the Windows account the usual one? Look in the log for
  `server=… database=…`. If the path contains `projects`, this PC has data of more than one server.
- **Safe repair:** go back to the right Windows account, or install the right installer. The old data is still in its place.
- **Do not:** start entering opening balances again.
- **Who:** support.

## Source and verification

- `src/stockflow/services/auth_service.py`, `services/offline_login.py` (`TRIES`, `LOCKED_FOR`), `ui/sign_in.py`,
  `ui/controller.py`
- `src/stockflow/infrastructure/supabase_gateway.py`: `_password_sign_in`, `_name_sign_in`, `_TRANSIENT_PG_CODES`
- `supabase/functions/name-sign-in/handler.ts`, `supabase/migrations/20270202000000_name_sign_in_atomic_limit.sql`
