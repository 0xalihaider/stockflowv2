# ADR-0003: One pipeline for every operations and finance document

Status: accepted, 18 Dec 2026 (Phase 5).

## Decision

1. **One table, `document`** (local and server): type, number, date, party, `data` (the normalised inputs, JSON),
   `uses`/`creates` (tokens such as `lot:<id>`), status, version. No per-document tables.
2. **Derived records are views over documents**: yarn lots, sizing orders, beams, beam loads, production rows,
   thans, job-work orders. Loom status, beam status, sizing status and advances are calculated, never stored.
3. **One server function, `sf_save_document`** (create, edit, cancel): claim the key, take one posting lock,
   check permission, version and dependants, reverse, run the type's `private.doc_<type>` function, audit.
   **One local service, `DocumentService`**, does the same in one SQLite transaction. A type supplies `build()`
   (checks, warnings, what to post). The server repeats every check; it never trusts posted lines from a PC.
4. **Line ids**: a new line is `md5(post_id|book|n)`; a reversal is
   `md5(original_id|rev|post_id)`; a bill void is `md5(bill_id|void|post_id)`; a gatepass void is
   `md5(pass_id|voided|post_id)`. A line downloaded from the server is marked
   in `confirmed_line` and always counts. So a resend, a cancel or an edit of a refused entry cannot double or
   lose a line. `post_id` stays in the payload when an entry is sent again.
5. **Edit and cancel are blocked while another document uses what this one created** (`creates` met by another
   document's `uses`). This is stricter than "block only if consumed quantities change".
6. **Computed quantities are rounded to 6 decimals** on both sides, so both get the same digits (EQ-01).
7. **Parity is tested**: `tools/gen_parity_test.py` writes `supabase/tests/zz_parity_test.sql` from what the app
   itself saves; a pytest fails if the file is stale.

## Adding a document type

Python: a `DocType` in `services/ops/`, registered in `services/ops/__init__.py`; a form spec in
`ui/pages/operations.py`. SQL: a new migration with `private.doc_<type>(ctx, data)`, a branch in
`private.apply_document`, the type in `private.doc_menu`, and a case in the parity scenario.
