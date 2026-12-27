# StockFlow developer verification checklist

State on 27-12-2026. Every box is open. Tick only with evidence (command output, screenshot or record id).

## 1. Tests

Last run 27-12-2026: full suite 5 failed, 1895 passed, 102 skipped, 1 deselected (hangs): 6 failing in all. Logs in `logs/`.

- [ ] Decide whether the uncommitted weaving checks or the tests change: 3 tests in `test_doffing_v3.py`, 1 in `test_ops_rules.py`.
- [ ] `test_lists_page.py::test_a_deactivated_value_is_refused_on_new_entries_and_kept_on_saved_ones`: hangs on the new `Save anyway?` box (`ui/pages/document_page.py:459`). Same decision.
- [ ] `test_list_view.py::test_pdf_reopens_with_the_same_totals_and_print_uses_the_same_pages`: fails on `8810ced` too. Cause found: the `offscreen` Qt platform on Windows has no fonts, so the PDF has no readable text; it passes with `QT_QPA_PLATFORM=windows`. Decide: give the tests a font, or run this one on a real display. CI sets `offscreen`; check the Windows CI job.
- [ ] Full suite with no test deselected, after the above.
- [x] `ruff check`, `ruff format --check` (src, tests), `mypy`: passed 27-12-2026 (`logs/static_checks.log`).
- [x] `validate_pack`: 676/676 on 27-12-2026, after it was told to skip `docs/manual/`.
- [ ] `tools/test_server_sql.sh` and `deno test supabase/functions/` (not run: no PostgreSQL, Docker or deno found on PATH).

## 2. Server behaviour (nothing was run against a server)

- [ ] Staging project set up (roadmap P13-05, P14-02). Applying migrations needs the owner's agreement.
- [ ] Save, edit and cancel of each entry type of Operations, Processing and Inventory; compare stock, ledger and cash rows with the local ones.
- [ ] Upload of entries and photos, approvals, password change, User Name sign-in, adding and deactivating users.
- [ ] F1 / PD-99: edit of an old Stock Adjustment on the server.
- [ ] BUG-13: apply migration 20270194 to staging (owner's agreement); edit and cancel an At processor adjustment after a receipt; the refusal must show in Sync Conflicts for a second PC.
- [ ] BUG-13: check the refusal message on the Stock Adjustment screen by eye.
- [ ] Closed issue: apply migration 20270195 to staging (owner's agreement); check by eye that a new At processor adjustment on a closed issue shows the refusal.
- [ ] PD-98: second entry with the same supplier invoice number on the server.
- [ ] The 13 line fields of `Technical_Mapping.md` 2a: values stored by the server function.
- [ ] Two PCs: offline numbering clash, edit clash, Sync Conflicts.

## 3. Mappings not proved

- [ ] All rows of `Technical_Mapping.md` outside 2a are source-only, locally and on the server.
- [ ] Calculated summary rows are not mapped.
- [ ] Master, report and admin screens have no field mapping.
- [ ] Buttons not connected by `clicked.connect` (menu actions, shortcuts) are not listed.
- [ ] Server table lists include tables reached only inside a condition.

## 4. Permissions and hidden fields

- [ ] Manager, Accountant and Viewer: Detail Views, popups and refusals (only each screen's first view was captured).
- [ ] Custom roles and per-user Field Visibility on screen, in lists, exports, prints and on the server (PERM-02).
- [ ] PD-91: with a hidden money field, the role's payables and balances are incomplete; confirm the intended behaviour (affects Bora, Sizing, processor bills).
- [ ] PD-87: claim and claim-note permission.
- [ ] Manager approval notice and supplier-limit warning on real entries.
- [ ] Export content with hidden cost fields (Bora Entry).

## 5. Printing and exports

- [ ] Challans on paper: Sizing, Yarn Return, Process Issue, processor statement.
- [ ] Than label on a real label printer.
- [ ] List Print, PDF and Excel for each list and stock view, including a very long filtered Movement History.
- [ ] Print / PDF of Detail Views affected by P1 and P2.

## 6. Raw-ID defects (no code was changed)

- [ ] P1: confirm the fix approach; adding `processed_lot` to the name list in memory cleared Unpack, In-house Packing and Stock Adjustment. Test it with hidden-field rules.
- [ ] P1: Sales Invoice `grey|<id>` and Dispatch Gatepass `<id>|packed_lot_id|<id>`: cause not investigated.
- [ ] P2: test the entry types not tried; 19 entry types were never made by `tools/docs_sweep_raw_ids.py`.

- [ ] P1 and P2 in Print / PDF, with hidden-field rules and on a server-synced PC.

## 6a. Other open defects (`Known_Defects_Summary.md`)

- [ ] F2: include the Sell action in *Sold lbs* and *Received lbs* (no decision needed).
- [ ] F7: renumber the second tab 3 of Opening Stock (no decision needed).
- [ ] F3, F4, F5, F6, PD-98, PD-99: fix after the client answers; review opening waste (F6) and duplicate Bora entries (PD-98) already saved.

## 7. Behaviour to confirm once the client answers

- [ ] PD-40: Stock Value counts yarn only; the PRD answer asks for every stock place (decided, not built).
- [ ] PD-04: than cost stays provisional, no update at month lock (decided, partly built).
- [ ] PD-82, PD-83: two-beam looms and a than crossing a beam change.
- [ ] PD-87 and OQ-01, 02, 03, 10, 11, 15, 16, 17: apply any answer that differs from the current default.
- [ ] Large data: stock views and processor statement read in one query.

## 8. Unchecked items per screen (from section 16 of each chapter)

- [ ] `inventory.beam_stock`: An "On loom" row on screen; client beams; Beam Cost after a Cost Sheet; large lists.
- [ ] `inventory.grey_cloth_stock`: By Item tabs for processed lots and Where-Is for client cloth on screen; statuses Sold and Delivered; large lists.
- [ ] `inventory.movement_history`: Export of a very long filtered history; speed with large data; user names after server sync (a test user shows as its identifier).
- [ ] `inventory.opening_stock`: Cancel after use; opening beams and lots for clients; server upload; the closing setting on screen.
- [ ] `inventory.stock_adjustment`: At processor, printed, packed, fents and waste adjustments on screen; server behaviour on the same edit; server upload.
- [ ] `inventory.stock_summary`: The screen for Manager, Accountant and Viewer; the processing-off layout; speed with large data.
- [ ] `inventory.than_tools`: Earning amounts on regrade with contract pay, on screen; printing labels for pieces; server upload.
- [ ] `inventory.waste`: Client waste return at runtime; server upload of a Sell entry; credit-limit message; printing.
- [ ] `inventory.yarn_stock`: Columns after a yarn sale; client lots on screen; the screen for other roles; large lists.
- [ ] `inventory.yarn_use_change`: Cancel after the moved yarn was used; client lot; server upload.
- [ ] `operations.beam_loading`: Reuse option and Bana Issue on screen with Daily Production off; fitter earning; server upload.
- [ ] `operations.bora_entry`: Upload to the real server; photo upload; list Print output; screen behaviour for Manager, Accountant and Viewer; export content with hidden cost fields.
- [ ] `operations.daily_production`: Grid Save shift with rows at runtime (only the single-entry service was run); contract earnings values; server upload.
- [ ] `operations.direct_beam_receipt`: Client-owned receipt at runtime; server upload.
- [ ] `operations.doffing`: Label print on a label printer; crossed-beam and manual split at runtime; earning amounts; server upload. Three `test_doffing_v3.py` tests failed on 27-12-2026 because of the new weaving warnings.
- [ ] `operations.job_work_orders`: Delivery billing per basis (Sales module); statuses after delivery at runtime; server upload.
- [ ] `operations.loom_status`: Board tile layout with many looms and two beams; history paging (not present per project status); server upload.
- [ ] `operations.purchase_return`: Printed challan layout; over-bill warning at runtime; server upload.
- [ ] `operations.sizing_input`: Challan print; party default rate fill on screen; server upload.
- [ ] `operations.sizing_output`: Claim flow at runtime; alert list appearance; server upload.
- [ ] `processing.inhouse_packing`: Multi-unit packing; earning amounts; server upload.
- [ ] `processing.process_issue`: Client-cloth rules at runtime; printing on a real printer; server upload; other roles on screen.
- [ ] `processing.process_receipt`: Approving or rejecting the pending entry on screen; piece and multi-unit output; photo; client cloth; server upload.
- [ ] `processing.processor_stock`: Statement layout on paper (the PDF file is produced [R]); speed with large data.
- [ ] `processing.unpack`: Client-owned lots; server upload.

## 9. Documentation

- [ ] A native Hinglish reader reviews the manuals and client documents.
- [ ] Decide whether `docs/manual/`, `tools/docs_*` and `public/` go into git; the repository alone cannot rebuild the manuals today.
- [ ] Screenshots of custom roles, field-hidden views and further messages per screen.
