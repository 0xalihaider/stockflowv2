# StockFlow pending test cases

Date: 27-12-2026. A plan only; no test file was added. Expected results come from the PRD or the app's own rules. Where
the rule is undecided the case is marked with its decision ID and must not be written until answered.

## 1. Fix the existing suite first

| Test | Result now | Resolution |
|---|---|---|
| `test_doffing_v3.py::test_cc16_104_meters_against_100_left_warns_and_the_owner_confirms` | Fails: extra warning "only 0.00 m" | After BUG-15 decision: change the rule or give the test Daily Production rows |
| `test_doffing_v3.py::test_cc16_the_percentage_is_a_setting` | Fails: `NeedsConfirmation` | Same |
| `test_doffing_v3.py::test_weight_and_gsm_are_dropped_while_their_switch_is_off` | Fails: `NeedsConfirmation` | Same |
| `test_ops_rules.py::test_a_manager_finishes_beams_and_sets_looms_and_a_viewer_cannot` | Fails: "L-07 is in Repair" | PRD Part 6 §2.6 forbids loading a loom in Repair: the test is outdated; mark the loom Running first |
| `test_lists_page.py::test_a_deactivated_value_is_refused_on_new_entries_and_kept_on_saved_ones` | Hangs: modal box, `document_page.py:459` | Accept the warning in the test; add `pytest-timeout` to the project |
| `test_list_view.py::test_pdf_reopens_...` | Fails offscreen on Windows | Run UI PDF tests with the `windows` platform on Windows, or load a font |

## 2. Missing tests by file

| File (new unless stated) | Scenarios | Fixtures |
|---|---|---|
| `tests/test_edit_cancel_invariants.py` | For each of the 53 entry types: save, edit with no change, cancel; net books unchanged or fully reversed; Integrity Check clean. Include a later dependent entry for each | `World`, `Golden`, payroll support |
| `tests/test_adjust_after_use.py` | Edit and cancel after sale and packing, for every adjustment place (BUG-13 at-processor is covered by `test_bug13_processor_adjustment.py`). BUG-02 after DEC-01 | `test_accept_iv` world |
| `tests/test_payroll_reversal.py` | Cancel and re-enter Pay Worker, Salary Sheet, Contract Sheet, Final Settlement; deactivated worker (BUG-14); cancel after month lock | payroll support |
| `tests/test_hostile_input.py` | 1e30, very long text, emoji and Urdu text, percent above 100, dates (DEC-07, 08) | `World` |
| `tests/test_error_surface.py` | Unexpected exception in Save shows a message and logs (BUG-07) | page fixture |
| `supabase/tests/zz_login_limiter_test.sql` | `anon` cannot record failures (BUG-12) | stub auth |
| `tests/test_two_pcs.py` (extend) | Same supplier advance used on two offline PCs; same number; stock oversold by two PCs | two local databases and server stub |
| `tools/gen_parity_test.py` (extend) | Weaving checks, provisional cost, Repair block give the same result in app and server | existing |
| `tests/test_final_settlement_page.py` | The screen is 25% covered: open, preview, warnings, save | page fixture |
| `tests/test_detail_view_all.py` (extend) | No tab shows a UUID, for active and cancelled entries (BUG-04, 05) | scenario worlds |
| `tests/test_inventory.py` (extend) | Waste sold column, opening column, than status, Where-Is (BUG-08 to 11) | `World` |

## 3. Manual and environment tests not possible here

| Case | Needs |
|---|---|
| Every screen used by hand: tab order, Add Line, dropdown search, resizing on 1366×768, reload after a rule change | A person, a Windows PC |
| Urdu help and labels read by an Urdu reader | Reader |
| Challan, statement, pay slip, than label on real printers; compare with signed samples | Client hardware |
| Real server: all entry types, photos, approvals, offline for a day then sync, two PCs at once | Staging project |
| Clean Windows and Linux install, upgrade from previous build, rollback, uninstall keeps data | Machines |
| Backup and restore of the server with `tools/server_backup.sh` | Staging project |
| 50,000 movements and reports with locked months | Reference PC |
