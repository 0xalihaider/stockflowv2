# StockFlow documentation QA report

Date: 27-12-2026 (finalization pass). Base commit: `8810ced`, branch `phase-3-6`, with uncommitted work present before
the documentation work. Scope: Operations, Processing, Inventory. No other module was documented.

**Overall: the documents and the build are complete for what can be proved here. The software behaviour is NOT fully
verified:** the test suite does not pass, nothing was run against a server, 10 defects are open, 17 client answers are
missing and no native Hinglish reader has reviewed the text.

Status words: **Completed**, **Verified**, **Source Verified** (read in code), **Runtime Verified** (run on a throwaway
local database), **Pending Client Approval**, **Needs Verification**, **Known Defect**, **Blocked**.

## 1. Documentation completeness

| Item | Status |
|---|---|
| 28 chapter pairs (25 submodules, 3 module introductions), sections 1 to 16 in all 50 submodule chapters | Completed; structure Verified by script |
| Both manuals, 2027 headings each, 185 of 185 internal links | Verified by script |
| 3740 tables, 526 image references | Verified: 0 problems |
| Every statement about behaviour true | Needs Verification. The scripts test structure, not truth. Chapter text was not re-read line by line in this pass |

## 2. English / Hinglish consistency

| Item | Status |
|---|---|
| Read side by side in the previous pass (28 of 28); chapter text has not changed since | Completed |
| Headings, tables, images, messages per chapter | Verified: 0 parity differences |
| English sentences left in the Hinglish manual, Operations, Processing, Inventory sections | None found by scan |
| English sentences left elsewhere | 37 lines in the appendix and other-module reference tables (application help texts and switch descriptions); left as they are |
| Client decisions, defect register, business register in both languages | Verified: same sections and tables |
| Review by a native Hinglish reader | **Not done.** One reader only, the model |

## 3. Client review package

`Client_Business_Decisions.md` and `..._Hinglish.md`: **Completed, Pending Client Approval.** 17 questions: PD-98,
PD-99, F3, F4, F5, F6, PD-82, PD-83, PD-87, OQ-01, 02, 03, 10, 11, 15, 16, 17. Each has explanation, why it matters,
choices, question, decision field, approval date, and approver name and role (the responsible person). Fields are
blank; nothing is approved. F2 and F7 need only a fix and are not asked.

## 4. Known defects and risks

`Known_Defects_Summary.md` and `..._Hinglish.md` were rewritten in this pass: each of P1, P2, PD-98, PD-99, F2 to F7
now has screens, description, reproduction steps, evidence, impact, workaround, status and next action.

| ID | Status |
|---|---|
| P1, P2, F2, F7 | Known Defect (developer) |
| PD-98, PD-99, F3, F4, F5, F6 | Known Defect, Pending Client Approval |
| PD-82 | Pending Client Approval; Source Verified only |

Other risks: the uncommitted weaving checks make 5 tests fail or hang, so CI would fail if committed as it is.

## 5. Technical mapping

| Level | Coverage |
|---|---|
| UI-observed | Screens in the screenshots; not recorded row by row |
| Runtime Verified (real widgets set by script, real Save button, local database read back) | 13 line fields (section 2a) |
| Source Verified | 30 entry types, 95 buttons, the other fields; 0 rows marked Needs Verification by the generator |
| Server behaviour | Needs Verification: **no row is server-runtime-confirmed** |

Calculated rows, master, report and admin screens are not mapped. This pass added the missing level names to the legend.

## 6. Test results

| Run | Result | Log in `logs/` |
|---|---|---|
| Full suite, working tree, hanging test deselected | **exit 1: 5 failed, 1895 passed, 102 skipped, 1 deselected; 451 s** | `pytest_full_worktree.log` |
| Hanging test alone | Hangs, killed at 200 s (exit 124) | `pytest_hang_worktree.log` |
| The six tests on a clean export of `8810ced` | 5 passed, 1 failed (PDF) | `pytest_six_baseline_8810ced.log` |
| PDF test, `offscreen` and `windows` Qt platforms | fails offscreen, passes windows | `pytest_pdf_platform.log` |
| ruff, ruff format (src, tests), mypy (171 files) | passed | `static_checks.log` |
| validate_pack | 676/676 after the fix below | `static_checks.log` |
| Server SQL tests, Edge Function tests | **Blocked here:** no PostgreSQL, Docker or deno on PATH | none |

| Test | Error | Cause |
|---|---|---|
| `test_doffing_v3.py::test_cc16_104_meters_against_100_left_warns_and_the_owner_confirms` | unexpected warning `... doffed from beam BM-0101, but Daily Production has only 0.00 m` | Uncommitted weaving warning |
| `test_doffing_v3.py::test_cc16_the_percentage_is_a_setting` | `NeedsConfirmation`, same text | Same |
| `test_doffing_v3.py::test_weight_and_gsm_are_dropped_while_their_switch_is_off` | `NeedsConfirmation`, same text | Same |
| `test_ops_rules.py::test_a_manager_finishes_beams_and_sets_looms_and_a_viewer_cannot` | `ValidationError: loom_id: L-07 is in Repair: mark it Running on Loom Status first` | Uncommitted repair check |
| `test_lists_page.py::test_a_deactivated_value_is_refused_on_new_entries_and_kept_on_saved_ones` | hangs: modal box at `ui/pages/document_page.py:459`, called from `tests/test_lists_page.py:143` | Uncommitted weaving warning |
| `test_list_view.py::test_pdf_reopens_with_the_same_totals_and_print_uses_the_same_pages` | `AssertionError: assert ('Testlist' in '')` | Present on `8810ced`. The `offscreen` platform on Windows has no fonts |

No test and no application code was changed. Whether the tests or the new weaving rules change is a decision for the
developer. **The suite does not pass.**

## 7. Screenshot coverage

308 files. Every checklist cell is captured, not applicable, or "not produced" with a reason (`Screenshot_Coverage.md`):
one picture per state per screen, not every dropdown or message. The 25 *With data* pictures were looked at in this pass
and show rows or values. Some *Reason* prompt and dropdown pictures are identical between screens. The manuals embed
empty-state screens, the defect pictures and the Unpack reason prompt; the other data and state pictures are files only.
Missing: custom roles, field-hidden views, further messages per screen (Needs Verification).

## 8. Build reproducibility

`uv run python tools/docs_support/build.py`: **exit 0, BUILD OK** on the real folder.

| Check | Result |
|---|---|
| Clean copy, manuals and submodule chapters deleted first | Rebuilt; text byte-identical |
| Second build on the real folder | Text byte-identical |
| Screenshots | 26 differ: date and time in fields, menu highlight under the mouse |

Fixed in this pass:

- Without `public/branding.json` the build succeeded with an empty factory name. It now stops.
- `Last Verified Date` was the day of the build. It is now the constant `LAST_VERIFIED`.
- `validate_pack` read invoice numbers quoted in the manuals as rule IDs. It now skips `docs/manual/`.

Limit: `docs/manual/`, `tools/docs_*` and `public/` are not in git, so the repository alone cannot rebuild the manuals.

## 9. Remaining client decisions

The 17 questions of section 3.

## 10. Remaining developer tasks

`Developer_Verification_Checklist.md`: the six tests, server run, permissions and hidden fields, printing and export,
defect fixes, unproved mappings, native Hinglish review, what goes into git.

## 11. Files created or modified in this pass

- Rewritten: `Known_Defects_Summary.md`, `Known_Defects_Summary_Hinglish.md`, this report.
- Edited: `Developer_Verification_Checklist.md`, `Screenshot_Coverage.md`.
- Regenerated by the build: both manuals, submodule chapters, `Technical_Mapping.md`, screenshots.
- New: `docs/manual/logs/`.
- Project log: `docs/plan/SESSION_LOG.md`, `docs/plan/STATUS.md` (a short entry each).
- Tooling: `tools/gen_docs.py`, `tools/docs_mapping.py`, `tools/validate_pack.py`, `tools/docs_support/build.py`,
  `tools/docs_support/README.md`.

## 12. Git working tree

Branch `phase-3-6` at `8810ced`. Nothing committed, pushed, reset or cleaned. All earlier uncommitted changes are kept.
The only new entries in `git status` are `tools/validate_pack.py` and `docs/plan/STATUS.md`. Checksums of `src`, `tests`, `supabase` and `tools`
before and after differ only in the five tooling files above.

## 13. Background tasks

The one background test run finished. No build or test started by this pass is running.
