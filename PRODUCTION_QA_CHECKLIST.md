# StockFlow Production QA Checklist

Use this checklist before every release candidate and before handing a build to the client. Every line needs evidence: a test id, report, screenshot or log. Requirements come from PRD v3 (`docs/prd/StockFlow-PRD-v3.md`). Test designs are in `.claude/skills/stockflow-qa-engineer/`.

## 1. Formulas

- [ ] `formula_oracle.py` passes (`ALL FORMULA CHECKS PASSED`).
- [ ] The app's formula functions are tested against the oracle for F-01 to F-50 (PRD Part 16). The tests use the PRD Q-01 examples, zero values and boundary values.
- [ ] The v3 changes are covered:
  - F-01 with Selvedge Ends.
  - F-11, F-12 (Bill lbs) and F-36 (Weighed lbs, short/excess).
  - F-18 per beam at Beam Finished on doffed meters.
  - F-22 with Other Charges: 254,100.
  - F-32 grey cost per meter: 789,980 ÷ 3,000 = 263.33.
  - F-33 with cost of goods sold.
- [ ] Settings-driven values are read from Settings in tests, not literals. These are crimps, wastage, bag weight, weighed-vs-bill tolerance, pick rate unit, working days, OT factor, shift hours, contract split method, processing allowances and alert days.
- [ ] Both pick-rate units (per meter, per yard) and both sizing rate bases (per beam, per lb) are tested. PRD Part 20 Q2 and Q3 are still open.

## 2. Golden workflow (PRD v3 Part 15)

- [ ] The 15-step chain runs end to end on a clean database, and every expected value in the QA skill's golden-scenario reference matches. The chain is BE-0045 → SI-012 → SO-012 → BL-0033 → PR-2201…2234 → TH-0501…0510 → Beam Finished BM-0101 → PI-0007 → PR-P-0010/0011 → IP-0004 → SA-0033 → GP-0205 → RCV-0051 → PAY-0090 → ADV-021/PW-0102.
- [ ] BE-0045 makes **no gatepass**. SI-012 prints a Sizing Challan.
- [ ] Lot T-031: 500 = 448.8 in beams + 38 returned + 13.2 wasted. Lot B-032: 500 = 195.2 in cloth + 9.8 wasted + 295 in store. Bana goes from the store to On loom at production, into cloth at doffing, and to waste at Beam Finished.
- [ ] TH-0501…0510: contract earnings 1,000 m × 20 = 20,000 are split between Akram and Nadeem by share. The earnings appear in the Worker Ledger on the doffing date.
- [ ] PI-0007: 500 = 474 A + 6 B + 0 returned + 20 loss. The printing bill is 14,400.
- [ ] IP-0004: 200 = 195 + 4 + 1. It gives 78 pcs packed and 4 m of fents, and Bilal earns 78 × 15 = 1,170.
- [ ] SA-0033 = 900 m grey + 78 pcs packed = **254,100**. The goods stay Sold, awaiting dispatch until GP-0205 records Left Gate.
- [ ] RCV-0051: the 100,000 cheque moves bank money only when Cleared. Example Textiles balance = 254,100 − 100,000 = 154,100.
- [ ] PAY-0090: supplier Debit 200,000 and bank −200,000. The bill is Partly Paid.
- [ ] Akram (week of 14-12): −2,000 + 10,000 − 8,000 = 0. See V3_DELTA D-7 for what this check does not cover.
- [ ] The backward trace from PK-0001 reaches IP-0004 → PL-0001 → PI-0007 → TH-0501…0503 → L-07 → BM-0101 → SO-012 → SI-012 → T-031 → BE-0045 → Example Cotton Mills. The forward trace reaches SA-0033 and GP-0205.

## 3. Integrity Check and reconciliation (PRD Part 18, Part 14 §10.7)

- [ ] Integrity Check passes every Part 18 check on the test database after the full suite. The checks are:
  - yarn per lot
  - sizing per closed order
  - bana per finished beam
  - beam
  - cloth per quality
  - processing per issue
  - packed lots
  - sold vs dispatched
  - waste per type
  - party
  - cash and bank
  - worker
  - earnings vs doffing
  - stock never negative
- [ ] For every check, a deliberately broken test record makes it fail, and the failure names that record. The Integrity Check never changes data.
- [ ] A failed check appears on the Owner's dashboard (Integrity Alerts) and is not shown to other roles.
- [ ] Σ ledger lines per party = the displayed party balance = Σ open bill/invoice balances − Σ advances. Σ allocations per bill = Paid. Account balances = opening + in − out.
- [ ] Worker balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions. Every advance is recovered, outstanding or written off.
- [ ] Cancelled documents net to zero in movements, ledger, cash and Worker Ledger. Edited documents keep both versions in the Audit Log and net to the new version.
- [ ] An edit, cancel or regrade of a than whose earning was already paid writes an earning adjustment and leaves the payment unchanged (CC-17, CC-20).

## 4. Corner cases (PRD Part 17)

- [ ] Every corner case CC-01 to CC-74 has at least one test tagged with its CC-ID, or is listed with the reason it is not testable yet.
- [ ] Each CC test asserts the rule stated in Part 17, not the app's current output.

## 5. Permissions, Field Visibility and Feature Control

- [ ] Every role × permission-table row (PRD Part 14 §10.2) × action is tested at service level and at RLS level with real Supabase test users.
- [ ] Field Visibility (Part 4 §4.2, §10.3):
  - A field Hidden for a role or user is absent from the form, Detail View, lists, reports, prints, exports, dashboard cards and **the API response**.
  - A View-only field cannot be changed through a direct API call.
  - Totals that reveal a hidden value are hidden too.
  - A per-user exception works for that user only.
  - Every change is audited.
- [ ] Hidden required fields save with their default. Hidden fields are still calculated.
- [ ] Feature Control (Part 4 §4.3, §10.4), for each of the 16 switches:
  - Off hides the feature's screens, menus, fields and cards.
  - The defined off behaviour runs (for example Waste tracking off → automatic write-off; Dispatch Gatepass off → dispatched at invoice save).
  - No data is deleted, and turning the switch back on shows the old data unchanged.
  - The switch-off check lists the open records that stop it.
  - Parent and child switches follow each other.
  - Only the Owner can change a switch, and every change is audited.
- [ ] Retired v2 features (ADR-0004) create no new records while switched off. Their saved records still open in Detail View and can be cancelled.
- [ ] Manager cannot edit or cancel a saved entry while the "same day" setting is Off, including through a direct API call.
- [ ] Manager and Viewer never receive cost, profit, salary or pay-rate fields from the API unless Field Visibility allows them.
- [ ] Only the Owner can override a credit limit, adjust stock, run Opening Stock, manage users, Field Visibility, Feature Control and Field Help, and lock a month. At least one active Owner always remains.
- [ ] Approval requests (large expense, large advance, processor over-receipt, credit override) wait for the Owner. Approve and Reject both need a reason and are audited.
- [ ] No role can update or delete the Audit Log, including the Owner. Opening a sensitive screen logs "Viewed sensitive" when that setting is on.

## 6. Field Help and Detail View

- [ ] The Field Help "Missing" list is empty: every field, column header, filter, card and setting has English **and** Urdu help (Part 4 §4.4, CC-73).
- [ ] The F1 pop-up shows Urdu right-to-left in a Nastaliq font. It works offline, and "Reset to default" restores the shipped text.
- [ ] Every list row opens its Detail View with the tabs Summary, Lines, Effects, Linked entries, Attachments and History.
  - Prev/Next keeps the list's filters.
  - A cancelled entry shows the red CANCELLED band.
  - The view works offline and shows "last synced".

## 7. Offline and sync

- [ ] Offline entries survive a restart (kill -9 or Task Manager end task) with the outbox intact.
- [ ] A failed sync never loses local data. Rejected documents appear in Sync Conflicts.
- [ ] Sending the same document again creates no duplicate (idempotency key). A second edit of the same entry is refused with "changed by X at time" (CC-69).
- [ ] With several PCs offline, numbers are reserved per device and stock never goes negative on sync without an alert (CC-70).
- [ ] The upload recovers from each of these: network drop mid-upload, server 500, 429, token expiry, Supabase outage.
- [ ] Images taken offline upload later and attach to the right document.

## 8. Platforms

- [ ] The full suite is green on Windows 10/11 and on the agreed Linux distribution(s) (EQ-09).
- [ ] Paths with spaces and non-ASCII characters (Urdu user names) work.
- [ ] At display scaling 100%, 125% and 150%, all entry screens render without clipped fields, and Urdu labels and help render correctly.

## 9. Regression

- [ ] Every fixed defect has a test that failed before the fix.
- [ ] No test settles an open question (OQ/PD/EQ) by assumption. Tests for open items are parametrized over the options.

## 10. Performance smoke

- [ ] On the client's reference hardware, these stay within the performance skill's budgets: cold start, Doffing and Daily Production saves for 40 looms, Stock Summary, Cloth Where-Is, Party Ledger, Worker Ledger and a nightly Integrity Check run.

## Sign-off

| Area | Tester | Date | Build | Result |
| --- | --- | --- | --- | --- |
| | | | | |
