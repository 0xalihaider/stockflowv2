# StockFlow bug register

Date: 27-12-2026. Working tree on `phase-3-6` (base `8810ced`, with uncommitted changes). No application code, test or
data was changed. All runtime checks used throwaway databases. Nothing was run against the real Supabase project.

Evidence: **R** reproduced at runtime in this audit. **S** read in source only. **C** carried from project notes, not
reverified. Severity: P0 critical, P1 high, P2 medium, P3 low. Status of every bug: **Open**, except BUG-13 (fixed
and committed 28-12-2026, not deployed, see its entry).

## Index

| ID | Title | Severity | Evidence | Needs business approval |
|---|---|---|---|---|
| BUG-13 | Editing or cancelling a processor stock adjustment creates phantom stock (**fixed, committed, not deployed**) | P1 | R | No for blocking, yes for another behaviour |
| BUG-02 | Editing an old Stock Adjustment changes stock (PD-99) | P1 | R | Yes |
| BUG-01 | Same supplier invoice saved twice (PD-98) | P1 | R | Yes |
| BUG-03 | Client's opening waste stored as our own (F6) | P1 | R | Yes |
| BUG-12 | Anyone with the public key can lock a user name or disable the sign-in limiter | P2 | R | No |
| BUG-06 | Very large numbers crash the save or are accepted | P2 | R | Limits: yes |
| BUG-07 | Unexpected errors are not shown to the user | P2 | S | No |
| BUG-14 | A Final Settlement can be cancelled after the worker was deactivated | P2 | R | No |
| BUG-15 | New weaving warning fires on every doffing when Daily Production is not typed | P2 | R | Yes |
| BUG-17 | Shell scripts lost their executable bit; CI would fail if committed | P2 | R (git) | No |
| BUG-22 | `public/` is not in git but the build needs it | P2 | S | Whether client branding goes in git |
| BUG-04 | Internal ID shown instead of a lot or item number (P1) | P2 | R | No |
| BUG-05 | Cancelled entry's Effects tab shows internal IDs (P2) | P2 | R | No |
| BUG-08 | Sold waste missing from Sold lbs (F2) | P2 | R | No |
| BUG-10 | Processed, split and fent thans show "Adjusted out" (F4) | P2 | R | Status words |
| BUG-19 | Stock views and Payables load on the UI thread | P2 | C | No |
| BUG-09 | Opening yarn in no movement column (F3) | P3 | R | Yes |
| BUG-11 | Sold waste in the cloth Where-Is view (F5) | P3 | R | Yes |
| BUG-16 | Free-loom list uses today's state, not the entry date | P3 | S | No |
| BUG-18 | PDF export test fails under the offscreen platform on Windows | P3 | R | No (test defect) |
| BUG-20 | Two Opening Stock tabs numbered 3 (F7) | P3 | S | No |
| BUG-21 | Importing an old help spreadsheet overwrites newer edits | P3 | C | No |

Application defects: 21 (BUG-18 is a test defect). Reproduced at runtime: 15 application defects.

## Details

### BUG-13 Processor stock adjustment edit or cancel creates phantom stock (P1, new)

- **Module / screen:** Inventory, Stock Adjustment, place "at processor".
- **Steps:** 1. Send a 100 m than for processing. 2. Adjust stock at processor to 97 m. 3. Receive 97 m and close the
  issue. 4a. Edit the adjustment, change only the reason, save. 4b. Or cancel the adjustment.
- **Expected:** a closed issue holds no cloth (rule INV-R10 in the app's own Integrity Check).
- **Actual:** after 4a the processor holds **97 m** again. After 4b it holds **3 m**. Integrity Check reports
  "PI-0001 is closed but still holds cloth".
- **Cause:** the adjustment has no dependency on the later receipt, and the edit re-bases on today's quantity
  (`services/ops/inventory.py`, `StockAdjustment.build`). The server function
  (`supabase/migrations/20270168000000_adjust_places.sql`) has no closed-issue check either [S].
- **Impact:** the same cloth is counted twice, once as printed and once at the processor.
- **Workaround:** do not edit or cancel a processor adjustment after a receipt.
- **Fix:** refuse edit and cancel once a later receipt uses the issue, in the app and the server.
- **Tests:** `test_iv15_new_places_adjust_with_a_reason_by_the_owner_only` creates the state and never edits it.

**Fix, 28-12-2026 (commit `fcd6675`):**

- **Rule:** PRD Part 4 §4.6 and BR-06: an edit or cancel that would break a later entry is blocked and names it.
- **Behaviour:** once a receipt is saved on the issue after an At processor adjustment, its edit and cancel are refused:
  `cannot change: already used by PR-...; cancel that receipt first`. Cancelling the receipt frees the adjustment.
- **Files:** `services/ops/receipt.py` (`later_receipts`), `services/ops/service.py` (`_may_change`),
  `supabase/migrations/20270194000000_adjustment_after_receipt.sql` (trigger), `tests/test_bug13_processor_adjustment.py`,
  `supabase/tests/zz_processor_adjustment_test.sql`.
- **Verified:** 7 app tests; server test (direct `sf_save_document` calls); two-session race on PostgreSQL, both orders.
  Without the guard both the app and the server test reproduce the defect.
- **Not done:** migration 20270194 is applied to no server; nothing pushed; screens not checked by eye.
- **Remaining:** (b) The block is per issue, not per cloth line: a receipt of another quality on the same issue also blocks.
  (c) Phantom stock already saved is not repaired; Integrity Check lists it.
  (d) If a later entry blocks cancelling the receipt (for example the lot is sold), undo that entry first.

**Related hole, fixed 28-12-2026 (commit `2f11e15`):** a *new* At processor adjustment on a closed issue was accepted
and left cloth there (reproduced: 5 m).

- **Behaviour:** refused: `PI-... is closed; cancel the receipt that closed it first`. Closed is what the app shows: a
  receipt closed the issue, or all that was sent has come back. Cancelling that receipt reopens it.
- **Still allowed:** cancelling an adjustment that was saved on a closed issue before this check.
- **Files:** `services/ops/inventory.py`, `supabase/migrations/20270195000000_adjustment_closed_issue.sql`,
  `tests/test_closed_issue_adjustment.py`, `supabase/tests/zz_closed_issue_adjustment_test.sql`.
- **Verified:** 4 app tests; server test with direct calls, which fails without the trigger.
- **Not done:** migration 20270195 is applied to no server; screen not checked by eye.

### BUG-02 Editing an old Stock Adjustment changes stock (P1, PD-99)

- **Steps:** save an adjustment of -2 lbs; receive 5 lbs on the same lot; edit only the reason.
- **Expected:** not decided. **Actual:** difference became -7 lbs; the 5 lbs receipt is removed from the balance.
- **Cause:** `StockAdjustment.build` computes from the current balance on every save. Server: same design [S].
- **Impact:** wording corrections silently change stock. **Workaround:** enter a new adjustment instead.
- **Fix:** keep the original difference, warn, or block. **Choice needed.**

### BUG-01 Same supplier invoice saved twice (P1, PD-98)

- **Screen:** Operations, Bora Entry. **Steps:** save two entries with the same supplier and Invoice No.
- **Actual:** both saved with no warning; two bills and double stock. SYNC-25 asks for a warning.
- **Cause:** `services/duplicates.py` registers rules for `payment` and `purchase_bill` only.
- **Impact:** supplier paid twice, stock overstated. **Workaround:** search the list before saving (untested).
- **Fix:** warn or block, app and server. **Choice needed.** Then check existing data for duplicates.

### BUG-03 Client's opening waste stored as Own (P1, F6)

- **Screen:** Inventory, Opening Stock, Waste tab. **Actual:** Owner = Client is accepted; the movement is stored as own.
- **Cause:** `OpeningWaste` posts without the owner (`services/ops/opening.py`).
- **Impact:** client property shown as ours and can be sold. **Workaround:** none verified.
- **Fix:** store the client, or remove the choice. **Choice needed.** Review saved opening waste.

### BUG-12 Sign-in limiter can be abused without signing in (P2, new)

**Fixed 2026-12-28 (not committed; see Final_QA_Report_2026-12-28.md).**

- **Where:** `public.sf_record_failed_login` (`20261222000000_audit.sql`), granted to `anon`.
- **Proved on a local database as role `anon`:** (a) 5 calls record 5 failures for any name, which is the threshold
  `name-sign-in` uses to refuse that name for 15 minutes; (b) after 200 junk calls the 100-per-hour cap is full, and 20
  later failures for a target name recorded **0**, so the per-name limit no longer applies.
- **Impact:** a person who has the publishable key (it ships in the installer) can keep the Owner from User Name
  sign-in, or remove the limit while guessing passwords. Supabase's own rate limits still apply; not tested.
- **Workaround:** sign in by email, which does not use this counter.
- **Fix:** only the Edge Function (service role) records failures; revoke `anon`. Check the desktop call in
  `supabase_gateway.py`, which also uses this function.

### BUG-06 Very large numbers (P2, new)

- **Actual:** Bora bags `1e30` or rate `99999999999999999999999` raise `decimal.InvalidOperation` instead of a
  validation message. A quality with EPI `1e40` is saved; a Sizing Input using it then raises the same error.
  Wastage 500% and loom efficiency 900% are accepted.
- **Cause:** `q6` quantizes without a range check (`services/ops/base.py`); master number fields have no maximum.
- **Impact:** one typing slip can poison a master record. **Workaround:** correct the master.
- **Fix:** a maximum in `number()` and master fields; percent fields capped. Limits need agreement.

### BUG-07 Unexpected errors are not shown (P2, new, source only)

- `ui/pages/document_page.py:513` catches `DomainError` only. There is no `sys.excepthook`, and the packaged app has
  no console (`console=False`). Any other exception is likely to leave Save doing nothing, with nothing in the log.
  Not reproduced in a packaged build.
- **Fix:** an exception hook that logs and shows a message.

### BUG-14 Final Settlement cancel after deactivation (P2, new)

- **Steps:** advance 1,000; Final Settlement with write-off; deactivate the worker; cancel the settlement.
- **Expected:** refused, or the worker reactivated: a worker with a balance cannot be inactive (PRD Part 11).
- **Actual:** accepted. Balance -1,000 on an inactive worker; Integrity Check reports it. Server: not checked.

### BUG-15 Weaving warnings (P2, uncommitted work)

- With the switches at their defaults and no Daily Production typed, every doffing asks "... but Daily Production has
  only 0.00 m" (`services/ops/weaving.py`, `weaving_checks.doffed_over_logged`).
- **Impact:** users learn to confirm every warning. Also causes 3 test failures and 1 hanging test.
- **Choice needed:** warn only when the load has production entries, or keep.

### BUG-17 Executable bits (P2, new)

**Verified fixed 2026-12-28.**

`git diff --summary` shows `100755 => 100644` for `packaging/linux/build.sh`, `tools/test_server_sql.sh`,
`tools/server_backup.sh` and the three `supabase/tests/*_check.sh`. CI runs the last three directly. Fix:
`git update-index --chmod=+x` on those files when committing.

### BUG-22 `public/` untracked (P2, new)

**Verified fixed 2026-12-28.**

`packaging/pyinstaller/stockflow.spec` now bundles `public/`, which has no file in git. A CI or clean-clone build is
expected to fail or ship without branding. Not built in this audit. `public/branding.json` also sets
`help_urdu: false`, which hides Urdu help from English-label users (see the fix plan, DEC-12).

### BUG-04 Internal IDs (P2)

**Fixed 2026-12-28 (not committed; see Final_QA_Report_2026-12-28.md).**

Reproduced in Unpack (Summary, Lines), In-house Packing (Lines), Stock Adjustment (Summary), Sales Invoice (Lines:
`grey|<id>`) and Dispatch Gatepass (Lines: `<id>|packed_lot_id|<id>`). Adding `processed_lot` to `_NAMED` in
`services/detail_service.py` fixes three of them; the Sales and Gatepass cases remain.

### BUG-05 Effects tab after cancel (P2)

**Fixed 2026-12-28 (not committed; see Final_QA_Report_2026-12-28.md).**

Reproduced for Bora Entry, Sizing Output, Direct Beam, Opening Beams, Opening Yarn. Sizing Input is clean. The number
is looked up in views that no longer return cancelled lots and beams.

### BUG-08 Sold waste (P2, F2)

Sell 1 lb of 13.19: Waste Stock shows Received 12.19, Sold 0, Balance 12.19. `waste_by_source` counts source
`waste_sale` only; Sell posts `sale`.

### BUG-09 Opening yarn (P3, F3)

A 200 lb opening lot shows balance 200 and zero in every movement column.

### BUG-10 Than status (P2, F4)

Thans sent for processing, split or marked fent show "Adjusted out" with no adjustment (`services/inventory/cloth.py`).

### BUG-11 Where-Is (P3, F5)

Sold waste not yet dispatched appears as a row with no quality, counted beside cloth.

### BUG-16 Free looms (P3)

`services/ops/queries.py`, key `free_looms`, filters by today's Repair state, so a back-dated loading cannot pick a
loom that was free on that date.

### BUG-18 PDF test (P3, test defect)

`test_list_view.py::test_pdf_reopens_with_the_same_totals_and_print_uses_the_same_pages` fails with the offscreen
platform (no fonts on Windows) and passes with `QT_QPA_PLATFORM=windows`. It also fails on `8810ced`.

### BUG-19, BUG-20, BUG-21

BUG-19: 50,000 movements took 30 s earlier (STATUS); not rerun. BUG-20: labels in `ui/pages/operations.py:1199-1200`.
BUG-21: STATUS "Screens, help and lists".

## Reported in project notes, not reverified (C)

These could affect money or stock and need their own tests before they are counted or dismissed.

| Item | Possible severity |
|---|---|
| Two offline PCs can each use the same supplier advance; the server does not refuse the second | P1 |
| PD-91: hiding a money field leaves that role's payables and balances incomplete | P1 when such a rule is used |
| Without a PC code, two offline PCs can issue the same number; the second lands in Sync Conflicts | P2 |
| A PC with old switches can still make a legacy gatepass that never uploads | P2 |
| Pay rates remain in the unencrypted local database of a PC the Owner used (EQ-07) | P2 |
| Wrong offline passwords are not rate limited beyond the slow hash | P2 |
| A Manager's offline credit check has no balances | P2 |

## Found 29-12-2026 (both fixed locally, not committed)

### BUG-23 Opening a receivable bill freezes the program (P0)
- **Cause:** the receivables page gave the Detail View a row source that never ended, so Previous/Next searched for ever.
- **Fix:** `ui/pages/finance.py`. **Test:** `tests/test_every_page_every_role.py` (hung before the fix).

### BUG-24 A damaged database cannot be restored (P1)
- **Cause:** `restore` counted unsent entries in the current database before honouring `--force`.
- **Fix:** `services/backup.py`: refuses without `--force`; with it keeps the damaged files and restores.
- **Test:** `test_a_damaged_database_can_be_restored_and_is_kept`.

## Closed on 2026-12-29 (version 0.2.0)

BUG-09, BUG-10, BUG-11 and BUG-19 fixed, with tests in `tests/test_stock_status_bugs.py`. Details:
`docs/qa/Final_Verification_2026-12-29.md`.
