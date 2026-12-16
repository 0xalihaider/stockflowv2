# StockFlow Production QA Checklist

Use before every release candidate and before handing a build to the client. Every line needs evidence (test id, report, screenshot or log). Details and test designs: `.claude/skills/stockflow-qa-engineer/`.

## 1. Formulas

- [ ] `formula_oracle.py` passes (`ALL FORMULA CHECKS PASSED`).
- [ ] Application formula functions are tested against the oracle for F-01 to F-35 with the PRD Q-01 examples, zero values, and boundary values.
- [ ] Settings-driven values (crimps, wastage, bag weight, pick rate unit, working days, shift hours) are read from Settings in tests, not literals.
- [ ] Both pick-rate units (per meter, per yard) and both sizing rate bases (per beam, per lb) are tested (OQ-01, OQ-02 stay open).

## 2. Golden workflow (PRD Part 13)

- [ ] The ten-step scenario runs end to end on a clean database and every expected value in `golden-scenario-part13.md` matches.
- [ ] Lot T-031: 500 = 448.8 + 38 + 13.2. Lot B-032: 500 = 195.2 + 9.8 + 295.
- [ ] Example Cotton Mills balance −100,000; Example Textiles 80,000; Meezan Bank −200,000 change; cheque Pending → Cleared moves Pending Cheques and bank.
- [ ] Backward trace from TH-0505 reaches BE-0045 and the supplier; forward trace reaches RCV-0051.

## 3. Inventory and accounting reconciliation

- [ ] Every INV-R identity (INVENTORY_RULES §5) holds on the test database after the full suite.
- [ ] Σ ledger lines per party = displayed party balance; Σ allocations per bill = Paid; account balances = opening + in − out.
- [ ] Cancelled documents net to zero in movements, ledger and cash.
- [ ] Edited documents keep both versions in the Audit Log and net to the new version.
- [ ] No negative balance in any lot, beam, than or waste place.

## 4. Permissions

- [ ] Every role × permission-table row × action tested at service level and at RLS level with real Supabase test users.
- [ ] Manager cannot edit or cancel a saved entry (with "same day" setting Off), including through a direct API call.
- [ ] Manager and Viewer never receive cost, profit or salary columns from the API.
- [ ] Only Owner can override a credit limit, adjust stock, manage users, lock a month. At least one active Owner always remains.
- [ ] Audit Log cannot be updated or deleted by any role, including Owner.

## 5. Offline and sync

- [ ] Offline entries survive restart (kill -9 / Task Manager end task) with outbox intact.
- [ ] Failed sync never loses local data; rejected documents appear in Sync Conflicts.
- [ ] Re-sending the same document creates no duplicate (idempotency key).
- [ ] Network drop mid-upload, server 500, 429, token expiry, and Supabase outage all recover.
- [ ] Images taken offline upload later and attach to the right document.

## 6. Platforms

- [ ] Full suite green on Windows 10/11 and the agreed Linux distribution(s) (EQ-09).
- [ ] Paths with spaces and non-ASCII characters (Urdu user names) work.
- [ ] Display scaling 100%, 125%, 150% render all entry screens without clipped fields.

## 7. Regression

- [ ] Every fixed defect has a test that failed before the fix.
- [ ] Open questions (OQ/PD/EQ) are not resolved by any test assumption; tests for open items are parametrized over the options.

## 8. Performance smoke

- [ ] Cold start, Daily Production save for 40 looms, Stock Summary and Party Ledger load times within the budgets in the performance skill, on the client's reference hardware.

## Sign-off

| Area | Tester | Date | Build | Result |
| --- | --- | --- | --- | --- |
| | | | | |
