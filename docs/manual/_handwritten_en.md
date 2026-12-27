
## F. Business workflow (Inferred from code and test fixtures)

```mermaid
flowchart LR
  A[Masters] --> B[Bora Entry / Yarn Purchase] --> C[Sizing] --> D[Beam Receipt] --> E[Beam Loading]
  E --> F[Daily Production] --> G[Doffing] --> H[Grey cloth stock]
  H --> I[Processing: print / pack] --> J[Sales Invoice] --> K[Dispatch Gatepass] --> L[Receive Payment]
  G --> M[Contract earnings] --> N[Pay Sheet] --> O[Pay Worker]
```

## G. Developer architecture and change impact

UI (`src/stockflow/ui`) → services (`services/`) → one SQLite transaction (rows, outbox, audit) → sync (`sync/`) →
Supabase RPC (`supabase/migrations`). Before changing a field, check: its page spec (`ui/pages/operations.py` or
`services/masters.py`), its service in `services/ops/`, `domain/fields.py`, `domain/field_help.py`, the local
migration, the server function, its reports, and its tests.

Technical mapping (entry types, stored keys, button handlers, server functions): [Technical_Mapping.md](Technical_Mapping.md).

## H. Error handling

A failed save shows its reason on the screen and saves nothing. An upload the server refuses appears in Sync conflicts.
A warning asks "Save anyway?" (switch `weaving_checks`).

## I. Testing

`uv run pytest -q`. Last full run (27-12-2026): 1895 passed, 102 skipped, 6 failed (5 weaving checks, 1 PDF export).

## J. Glossary and abbreviations

Tana = warp yarn. Bana = weft yarn. EPI = ends per inch. PPI = picks per inch. GSM = grams per square metre.
Than = one doffed cloth roll. Doffing = removing woven cloth from the loom. RPC = server function call.

## K. FAQ

**Does it work without internet?** Yes; entries upload later. The first sign-in on a PC needs internet.

**Can I delete an entry?** No. Cancel it; it is reversed and kept.

## L. Pending verification items

- Behaviour of buttons marked Needs Verification.
- Modules other than Operations, Processing and Inventory: business objective, dependencies, workflows, validation rules, exception cases,
  change impact, server mapping, and screenshots with data.
- Operations, Processing and Inventory: the items in section 16 (Verification Status) of each chapter, and the unresolved rows of `Technical_Mapping.md`.
- Hinglish translation of the field purpose, formula, feature switch and button names where still English.

## M. Revision history

| Version | Date | Change |
|---|---|---|
| 0.1 draft | 27-12-2026 | First generated draft |
| 0.2 draft | 27-12-2026 | Operations chapters added (10 submodules), with screenshots of screens holding test data |
| 0.3 draft | 27-12-2026 | Processing chapters added (5 submodules); screenshots retaken with readable text |
| 0.4 draft | 27-12-2026 | Inventory chapters added (10 submodules) with step-by-step workflows |
| 0.5 draft | 27-12-2026 | Operations, Processing and Inventory chapters brought to the same 16 sections; Inventory defect register F1 to F7 added |
