# Documentation upkeep

Documentation that no longer matches the program is worse than none, because people trust it. This section says what to
update, when, and how to check it.

## The rule

**A change to the program is finished only when its documentation is changed too.** The program decides what is true. If a
document and the code differ, correct the document, or report a defect if the code is wrong.

## What to update when code changes

Guide folders are under `docs/manual/guides/`. *Screen chapter* means the screen's section in the English **and** the
Hinglish manual in `docs/manual/`. *Regenerate* means running `tools/docs_reference.py`.

| Code that changed (`src/stockflow/` unless shown) | Update |
| --- | --- |
| `domain/menu.py` | Screen chapter for a new entry, `01-getting-started`; regenerate (coverage) |
| `domain/fields.py`, `domain/field_help.py` | Regenerate (`05-field-reference`); screen chapter |
| `domain/permissions.py` | Regenerate (permission matrix); `06-roles-permissions`; `PERMISSIONS_REFERENCE.md` |
| `domain/features.py`, `domain/settings.py` | Regenerate (switches and settings); `12-administration` |
| `domain/formulas.py`, `domain/pay.py` | `FORMULAS_REFERENCE.md`; `09-accounting` or `10-inventory`; examples in `07-training` |
| `ui/pages/operations.py`, `ui/pages/finance.py`, other files in `ui/pages/` | Screen chapter and its screenshots |
| `services/ops/` | Screen chapter: checks, effects and messages; `03-business-process`; `07-training` if a figure changes |
| `services/posting.py`, `services/books.py` | `09-accounting`, `10-inventory`, `02-erp-fundamentals` |
| `services/inventory/` | `10-inventory`; Inventory chapters |
| `services/reports/`, `services/dashboard.py` | `08-reports-dashboards`; Reports and Dashboard chapters |
| `sync/`, `services/conflict_service.py`, `services/book_sync.py`, `services/receipts.py`, `infrastructure/images.py` | `11-offline-sync`; `OFFLINE_SYNC_RULES.md` |
| `services/number_series.py`, `services/pc_duties.py` | `11-offline-sync`, `12-administration` |
| `services/auth_service.py`, `services/offline_login.py`, `services/user_admin_service.py` | `14-security`, `11-offline-sync`, `06-roles-permissions` |
| `infrastructure/supabase_gateway.py`, `config.py`, `app.py` | `13-architecture`, `15-troubleshooting`, `18-deployment` |
| `infrastructure/db/migrations/` | `13-architecture` (tables and version number) |
| `services/backup.py`, `tools/server_backup.sh` | `16-backup-restore`; `docs/DEPLOYMENT.md`, `docs/ROLLBACK.md` |
| `services/reconciliation.py` | `12-administration`, `15-troubleshooting`; Integrity Check chapter |
| `supabase/migrations/` | `13-architecture`, `18-deployment`; the guide of the subject it changes |
| `supabase/functions/` | `13-architecture`, `14-security`, `18-deployment` |
| `packaging/`, `tools/release_config.py`, `.github/workflows/` | `18-deployment`, `13-architecture`; `README.md` |
| `services/uninstall.py` | `18-deployment`, `16-backup-restore` |
| `pyproject.toml`, new commands or tools | `17-development`; `CLAUDE.md` commands |
| `docs-site/`, `tools/docs_*.py` | `17-development`, `19-maintenance`; `docs-site/README.md` |
| Any message that users see | Search the guides for the old text; `15-troubleshooting` |
| Any new word | `20-glossary` |
| A defect found or repaired | `docs/manual/Known_Defects_Summary.md` and the Hinglish file |

After every update, also correct the `21-verification` pages if a statement was newly checked or can no longer be confirmed.

### Finding the pages that mention something

Search for the old word, message or function name:

```bash
git grep -n "waiting to upload" -- docs/manual
```

## Regenerate and check

Run from the project folder, in this order:

```bash
uv run python tools/docs_reference.py
uv run python -I tools/docs_check_refs.py
docs-site/docs.sh build
```

On Windows the last line is `docs-site\docs.cmd build`.

| Step | What it does | If it fails |
| --- | --- | --- |
| `docs_reference.py` | Writes the field reference, the permission matrix, the switches and settings page and the coverage page from the code. Lists menu entries without a chapter | Write the missing chapter |
| `docs_check_refs.py` | Looks up each file and function named in *Source and verification* | The thing was renamed or removed. **Read the page again** against the new code, then correct both the text and the reference |
| `docs.sh build` runs `sync.py` | Puts the pages together | It names the file and the problem, usually a missing title |
| ... then Zensical | Makes the website | Read the message |
| ... then `check.py` | Looks for broken links, missing pictures and lost text | It lists each page and link |

To check without writing anything: `uv run python tools/docs_reference.py --check`. To check some guide folders only, name them:
`uv run python -I tools/docs_check_refs.py 11-offline-sync 13-architecture`.

!!! note "What the reference check cannot see"

    It checks only names in backticks in the *Source and verification* section. A function can keep its name and change
    what it does. Use the table above; do not rely on the tool alone.

For each release, use the [release documentation checklist](release-checklist.md).

## Source and verification

- `tools/docs_reference.py`: `main()`, `coverage()`
- `tools/docs_check_refs.py`: `check()`, `resolve()`, `main()`
- `docs-site/sync.py`, `docs-site/check.py`, `docs-site/docs.sh`, `docs-site/docs.cmd`
- **Verified by running**: `docs_reference.py --check`, `docs_check_refs.py`, `sync.py`. The table is a working
  agreement based on the folder contents; no tool enforces it.
