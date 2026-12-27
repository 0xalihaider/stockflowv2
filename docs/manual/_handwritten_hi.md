
## F. Business workflow (Inferred: code aur test data se andaza)

```mermaid
flowchart LR
  A[Masters] --> B[Bora Entry / Yarn Purchase] --> C[Sizing] --> D[Beam Receipt] --> E[Beam Loading]
  E --> F[Daily Production] --> G[Doffing] --> H[Grey cloth stock]
  H --> I[Processing: print / pack] --> J[Sales Invoice] --> K[Dispatch Gatepass] --> L[Receive Payment]
  G --> M[Contract earnings] --> N[Pay Sheet] --> O[Pay Worker]
```

## G. Developer architecture aur change ka asar

UI (`src/stockflow/ui`) → services (`services/`) → ek SQLite transaction (rows, outbox, audit) → sync (`sync/`) →
Supabase RPC (`supabase/migrations`). Koi field badalne se pehle yeh check karen: page spec
(`ui/pages/operations.py` ya `services/masters.py`), `services/ops/` ki service, `domain/fields.py`,
`domain/field_help.py`, local migration, server function, reports aur tests.

Technical mapping (entry types, stored keys, button handlers, server functions): [Technical_Mapping.md](Technical_Mapping.md).

## H. Error handling

Save fail ho to screen par wajah aati hai aur kuch save nahi hota. Server jo upload refuse kare woh Sync conflicts
mein aata hai. Kabhi "Save anyway?" warning aati hai (switch `weaving_checks`).

## I. Testing

`uv run pytest -q`. Aakhri poora run (27-12-2026): 1895 pass, 102 skip, 6 fail (5 weaving checks, 1 PDF export).

## J. Istilahat (Glossary aur abbreviations)

Tana = lambai wala dhaga (warp). Bana = chaurai wala dhaga (weft). EPI = ek inch mein ends. PPI = ek inch mein picks.
GSM = ek square metre ka wazan grams mein. Than = loom se utra kapre ka roll. Doffing = loom se kapra utarna.
RPC = server ke function ko call karna.

## K. Aam sawalat (FAQ)

**Kya internet ke baghair chalta hai?** Haan; entries baad mein upload hoti hain. PC par pehli sign-in ke liye
internet chahiye.

**Kya entry delete ho sakti hai?** Nahi. Cancel karen; uska asar ulta hota hai aur record rehta hai.

## L. Verification baqi hai

- Jin buttons par Needs Verification likha hai unka kaam.
- Operations, Processing aur Inventory ke ilawa modules: business maqsad, dependencies, workflows, validation rules, exception cases,
  change ka asar, server mapping, aur data wale screenshots.
- Operations, Processing aur Inventory: har chapter ke section 16 (Verification Status) ki cheezen, aur `Technical_Mapping.md` ki na-hal rows.
- Field ka maqsad, formula, feature switch aur jahan abhi English hai uska Hinglish tarjuma.

## M. Revision history

| Version | Date | Tabdeeli |
|---|---|---|
| 0.1 draft | 27-12-2026 | Pehla generated draft |
| 0.2 draft | 27-12-2026 | Operations ke chapters (10 submodules), test data wali screens ke screenshots ke sath |
| 0.3 draft | 27-12-2026 | Processing ke chapters (5 submodules); screenshots saaf text ke sath dobara liye |
| 0.4 draft | 27-12-2026 | Inventory ke chapters (10 submodules), step-by-step workflows ke sath |
| 0.5 draft | 27-12-2026 | Operations, Processing aur Inventory ke chapters ek jaise 16 sections par; Inventory defect register F1 se F7 add |
