# Changelog

The version is `__version__` in `src/stockflow/__init__.py` and in `pyproject.toml`. A release tag is `v<version>`.

## 0.2.0 (unreleased)
- Yarn Stock shows Opening Stock in its own column.
- A than that was processed, split or marked fent says so instead of "Adjusted out".
- Sold waste and yarn waiting for dispatch no longer appear in the cloth Where-Is view.
- Stock and Payables pages open much faster on large data.
- A user on a temporary password can no longer change their own payment invoice draft on the server.
- A role without Add, such as Viewer, can no longer create a payment invoice by calling the server directly
  (server migration 20270208).
- Restore also accepts the database copy an upgrade writes, not only zip backups.
- The installer replaces the whole program folder, so nothing of an earlier version is left behind.
- Receipts open on any authorized PC; User Name sign-in is fixed; Manager and Accountant see entry amounts.

## 0.1.0 (unreleased)
- First build of PRD v3: Dashboard, Operations, Processing, Inventory, Sales, Finance, Payroll, Masters, Reports and
  Admin, working offline with sync to Supabase.
- Daily local backup, restore from the command line.
- Payment authorization (off by default): printable payment invoice, approval by signed copy or direct approval,
  and no matching payment without it (`docs/PAYMENT_AUTHORIZATION.md`).
- Weight is shown as "Pounds" everywhere; stored values are unchanged.
- User Name sign-in says when the server function is not set up, instead of "Wrong user name or password".
- The factory logo is stored as WebP.
- Not yet tested on a clean Windows or Linux machine; see `RELEASE_CHECKLIST.md`.
