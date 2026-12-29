# Data protection

This page says where your data is and how it is protected there.

## What is encrypted

| Place | Holds | Encrypted by StockFlow? | How to protect it |
| --- | --- | --- | --- |
| Internet connection | Everything sent and received | Yes, with an `https` server address | Use only the address from your installer |
| Database file on the PC | Parties, books, employees, entries, waiting uploads | **No** | Disk encryption, own Windows user |
| Attachments on the PC | Photos and PDFs | **No** | The same |
| Backups | A full copy of the database and attachments | **No** | Private folder, encrypted disk |
| Log files | Technical messages. No passwords or tokens are meant to be there. | **No** | Read before you send one to anybody |
| `config.toml` | Server address and publishable key | **No** | These are not secret |
| Sign-in token and offline verifier | — | Kept in the password store of the operating system | The Windows or Linux password |
| Server | Everything | Handled by Supabase, not by StockFlow | See the documents of your Supabase plan |

!!! danger "Pay rates are in the file"

    When an Owner or Accountant uses a PC, pay data is downloaded to it. If another person signs in to StockFlow on the same Windows user, the **screens** hide the pay, but the **file** still holds it. Do not let staff who may not see pay share a Windows user with someone who may.

## Who can open the files

The data folder belongs to one Windows or Linux user. On Linux, StockFlow closes the folders to other users. On Windows, the user's own folder normally does this already. A computer administrator can still open them.

## Three steps that help most

1. **Switch on disk encryption** on every PC, such as BitLocker. A stolen PC is then of little use to a thief.
2. **Give each person their own Windows user**, with a password.
3. **Put backups on an encrypted disk** and store it away from the PC.

Encrypting the database inside StockFlow was studied. It is **not built**. The main risk is that a lost key would also lose entries that were not uploaded.

## What StockFlow removes by itself

| Event | What is removed from the PC |
| --- | --- |
| A field becomes hidden from the signed-in user | Its values in uploaded entries and masters, at the next online sync. Lines of bills, ledger and cash book stay in the file. |
| Signing out | The sign-in token. The data stays. |
| Uninstalling | The program only. Data is deleted only if you answer Yes twice. |

## Before you give a PC away

1. Sync until nothing waits.
2. Make a backup, if you need one.
3. Sign out.
4. Uninstall and choose to delete the data.
5. Erase the disk with the tools of the operating system. Deleting files alone is not enough.

## Sending files for support

A backup holds your whole business. Send one only to a person you trust, by a private way. A log file is usually enough. It can contain names of entries, folders and the server address.

## Source and verification

- **Verified** by reading: `config.py` (`AppPaths.ensure`), `services/backup.py`, `services/field_scrub.py`, `services/offline_login.py`, `services/uninstall.py`, `logging_setup.py`, `docs/qa/Local_Encryption_Assessment_2026-12-29.md`.
- **Not verified**: Windows folder rights on your PC, and encryption at your Supabase plan.
