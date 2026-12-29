# Local database encryption: assessment, 29 December 2026

Nothing was changed. This is a recommendation for the owner.

## What lies unencrypted on a PC

- The database: parties (phone, CNIC, NTN), employees and pay rates, the four books, documents, the audit log,
  queued uploads and server copies.
- `attachments/`: photos of bills and signed invoices.
- `backups/` and any backup folder chosen in Settings: full copies, the most likely thing to leave the PC.

Sign-in tokens and the offline password verifier are in Windows Credential Manager, not in the database.

## Feasibility

Python's `sqlite3` cannot encrypt. Wheels for Python 3.14 on Windows and Linux exist on PyPI (checked today):
`sqlcipher3` 0.7.0, and `apsw-sqlite3mc` 3.54.1.1 (a different API, so more rework). None was installed or tried, and
their maintenance, licences and behaviour under PyInstaller are not assessed.

The app opens the database through `infrastructure/db/connection.py`, but `migrations.py`, `services/backup.py`,
`server_scope.py` and `uninstall.py` also call `sqlite3.connect`. All of them would change. `detect_types`, the custom
`dsum` aggregate, WAL and the backup API must be re-tested.

## Keys

A random key per database, held in Credential Manager (protected by Windows for that user). It stops a copied file
being read on another PC or account. It does not stop the signed-in Windows user or malware running as them.

Risk: a reinstalled Windows, a lost profile or a new PC loses the key. Unsent entries would then be unrecoverable.
A recovery key, printed once and kept by the Owner, is needed before any database is encrypted.

## Backups, installer, upgrades

- Backups need their own passphrase, or they either stay readable or cannot be restored on another PC.
- Upgrade: copy, encrypt into a new file, run the Integrity Check, keep the plain copy until the owner removes it.
  An older app cannot open the result, so there is no downgrade.
- The uninstaller must remove the key only when it removes the data, and the unsent count must be able to open it.

## Recommendation

1. **Now:** require BitLocker (or Windows device encryption, where the hardware offers it) on factory PCs, and a
   Windows password per person. No code change.
2. **Next:** password-protected backups, which covers the copy that leaves the PC.
3. **Only if the Owner needs protection the disk encryption does not give:** SQLCipher, in this order: recovery key
   design, a spike with `sqlcipher3` in a packaged build, backup and restore tests, then migration on copied data.
