# StockFlow Claude Code skills

Twelve project skills plus rule documents that turn the StockFlow PRD v2 into working guidance for Claude Code: nine StockFlow skills (the original eight plus `stockflow-feature-builder`) and three generic expert skills. The original pack was built 16 December 2026; the starter (17 December 2026) adds the application skeleton, ADR-0001 and the new skills.

Claude Code discovers skills in `.claude/skills/` automatically and loads a skill when the task matches its description. You can also ask for one by name ("use stockflow-qa-engineer").

Check the pack after any edit: `uv run python -I tools/validate_pack.py` (must end with all checks passed).

## How the pack is organised

| Layer | Files | Holds |
| --- | --- | --- |
| Requirements | `docs/prd/` | The client's business requirements. Wins every conflict. |
| Rules | `BUSINESS_RULES.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `OFFLINE_SYNC_RULES.md`, `FORMULAS_REFERENCE.md`, `PERMISSIONS_REFERENCE.md` | Rules restated from the PRD with stable IDs, plus engineering rules marked [ENG] |
| Open items | `OPEN_QUESTIONS.md` | OQ (PRD Part 16), PD (PRD ambiguities and example mismatches), EQ (engineering decisions needing client sign-off), and an answer log |
| Procedures | `.claude/skills/*/SKILL.md` | When to act, mandatory rules (citing IDs), step-by-step procedures, checklists, failure prevention, Definition of Done |
| Depth | `.claude/skills/*/references/*.md`, `scripts/` | Patterns, matrices, queries, templates, the formula oracle |
| Checklists | `PRODUCTION_QA_CHECKLIST.md`, `RELEASE_CHECKLIST.md` | Release gates with sign-off tables |
| Evaluation | `.claude/skills/*/evals/evals.json`, `tools/validate_pack.py`, `EVAL_RESULTS.md` | Scenarios and automated validation |

Rule ID prefixes: `BR` business, `INV` inventory (`INV-R` reconciliation identities, `INV-E` engineering), `FIN` finance (`FIN-E` engineering), `PERM` permissions (`PERM-E` engineering), `SYNC` offline/sync, `F-01..F-35` PRD formulas, `OQ/PD/EQ` open items.

Skills cite rules by ID instead of restating them, so each rule lives in one place and the skills cannot drift apart.

## The StockFlow skills

| Skill | What it does | Loads when the task involves |
| --- | --- | --- |
| `stockflow-domain-expert` | Weaving knowledge and every PRD formula with units, input sources, verified examples, edge cases and an executable Decimal oracle (`scripts/formula_oracle.py`) | yarn count, tana/bana, EPI/PPI, GSM, sizing, beams, production, doffing, wastage, job work, wages, cost per meter |
| `stockflow-transaction-integrity` | One-transaction posting across stock, ledger, cash, gatepass, status and audit; idempotency keys; checks under lock; append-only books; edit/cancel by reversal; document effects matrix | any save, edit, cancel, payment, allocation, cheque status, stock check |
| `stockflow-offline-sync` | Local-first SQLite with the outbox in the same transaction, idempotent RPC uploads, retry with backoff, conflict inbox, master versioning, offline image queue | local storage, sync worker, conflicts, offline photos |
| `stockflow-security-engineer` | Supabase Auth flows, RLS and SECURITY DEFINER patterns, the PRD permission table enforced in the database, hidden cost/salary columns, secrets, append-only audit log | login, users, roles, policies, keys, audit |
| `stockflow-desktop-architect` | Stack fixed by ADR-0001 (PySide6 + SQLite + Supabase); porting logic from the older Tkinter app; UI → services → repositories, worker patterns, PRD field types to widgets, Windows/Linux | structure, screens, workers, UI toolkit |
| `stockflow-qa-engineer` | Test pyramid, oracle-based formula tests, the Part 13 golden scenario with expected values, reconciliation queries, generated permission matrix, offline fault tests, CI on Windows and Linux | writing or reviewing tests, release sign-off |
| `stockflow-release-engineer` | Clean CI builds, installers for Windows and Linux, clean-VM verification, config layers, numbered migrations, local migration after backup, backup/restore drills, upgrade with pending outbox, rollback | builds, installers, migrations, backups, upgrades |
| `stockflow-performance-engineer` | Measure-first profiling (startup, UI stalls, queries, network, memory, images), index and projection patterns that keep movements as the truth, proposed budgets and benchmark procedure | slowness, freezes, memory, benchmarks |

| `stockflow-feature-builder` | The end-to-end recipe for adding a screen or document to this codebase: local migration, server migration with RLS and RPC, service with one-transaction save + outbox + audit, applier, screen, tests, docs | adding or changing any screen, master or document |

## Generic expert skills (product-neutral, with sources)

| Skill | What it does | Loads when the task involves |
| --- | --- | --- |
| `loom-management-expert` | Weaving domain knowledge: yarn counts, warp/weft, sizing, looms, efficiency, wastage, wages, costing, formulas LF-01..LF-40 with a checker script | general weaving questions the PRD does not answer |
| `manufacturing-erp-business-logic-expert` | ERP document lifecycles, inventory valuation, procurement, sales, manufacturing, subcontracting, accounting postings, 14 scenarios, formulas EF-01..EF-20 | ERP design questions, postings, reversals, valuation |
| `desktop-erp-architecture-expert` | PySide6, SQLite, offline-first sync, Supabase security, WebP images, performance, packaging, testing and release checklists, with an outbox demo | architecture, performance, packaging and sync design |

The PRD and the StockFlow rule files win over the generic skills. Use the generic skills for background and options, then apply the StockFlow rules.

Typical combinations: new screen = feature-builder + domain-expert + transaction-integrity + desktop-architect + qa-engineer; new policy = security-engineer + qa-engineer; release = release-engineer + qa-engineer + performance-engineer.

## Precedence and conflicts

PRD > rule files > skills. If you find a conflict, follow the higher source and add a PD item to `OPEN_QUESTIONS.md`. `tools/validate_pack.py` runs contradiction probes (settings values, forbidden statements) on every run.

## Keeping it current

1. When the client answers an OQ/PD/EQ item: fill the answer log in `OPEN_QUESTIONS.md`, update the PRD, update the rule file, then the skills, then run the validator.
2. When the PRD changes: replace the copy in `docs/prd/` and re-run the validator (it checks that the permission table and Part 16 are copied verbatim and that F-01..F-35 are all covered).
3. Add an eval scenario for every new rule or recurring mistake.

## Running behavioural evaluations

Each `evals/evals.json` (prompt, expected output, rule IDs, expectations, oracle checks) follows the skill-creator format. To test how Claude behaves with a skill, run each prompt in a Claude Code session in the repo, with and without the skill, and grade the answer against `expectations`. `EVAL_RESULTS.md` records the validation done when the pack was built.
