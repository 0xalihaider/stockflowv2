# Changelog

The version is `__version__` in `src/stockflow/__init__.py` and in `pyproject.toml`. A release tag is `v<version>`.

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
