# Permission and Sync Tests

## 1. Generated permission matrix

Parse the table in `PERMISSIONS_REFERENCE.md` §2 into rows `(module_row, role, actions)`. For each row × role × action in {view, add, edit, cancel} produce one test:

```python
@pytest.mark.parametrize("row,role,action,allowed", load_matrix("PERMISSIONS_REFERENCE.md"))
def test_permission_matrix_rls(row, role, action, allowed, api_as):
    client = api_as(role)                       # real JWT for the test user
    result = perform(client, row, action)       # RPC or select for that sub-menu
    assert result.allowed is allowed, f"{role} {action} {row}"
```

Rules for the generator:
- "A V E C" letters map to actions; "—" = all denied; "V (setting)" and "A V (setting)" → run twice, setting on and off (OQ-04, OQ-05; neither is the assumed default).
- "Own day" → Manager edit allowed only when the setting is On, own entry, same day.
- Special flags: Sales override credit limit, Credit limits (edit), Lock Month.
- Column checks: for Manager and Viewer, assert responses never contain cost/profit/salary/pay-rate keys.

## 2. Must-have permission scenarios

| ID | Scenario | Expected |
| --- | --- | --- |
| P-01 | manager1 adds Bora Entry | allowed |
| P-02 | manager1 edits saved Bora Entry (setting Off) via UI and via direct RPC | denied both; audit "Denied" if enabled |
| P-03 | manager1 edits own entry same day with setting On | allowed; next day denied |
| P-04 | manager1 cancels Sales Invoice | denied |
| P-05 | accountant1 edits a payment | allowed; edits stock entry → denied |
| P-06 | viewer1 any write | denied |
| P-07 | manager1 reads Sales Invoice | gross_profit absent |
| P-08 | manager1 opens Cash and Bank Book via REST | no rows |
| P-09 | accountant1 overrides credit limit | denied; owner allowed with reason |
| P-10 | owner deactivates the only Owner | refused |
| P-11 | any role updates/deletes audit_log | denied |
| P-12 | anon key without login reads any table or receipt | denied |

## 3. Offline / sync fault tests

| ID | Fault | Method | Expected |
| --- | --- | --- | --- |
| S-01 | kill during local save | subprocess, kill between statements (fault hook) | document+outbox both or neither |
| S-02 | kill after server commit before local done | fault hook after RPC returns | restart resends; server returns existing; one document |
| S-03 | network down 24 h | block host | all saves local; pending count grows; then all sync in order |
| S-04 | server 500 / 429 | proxy (toxiproxy) | retry with backoff; no conflict |
| S-05 | business rejection | make than already sold on server | conflict inbox; local doc kept; dependants wait |
| S-06 | token expiry mid-queue | expire token | sync paused; resumes after login; nothing lost |
| S-07 | duplicate click | double submit | one document |
| S-08 | master stale version | edit same party on two clients | second rejected; manual merge |
| S-09 | offline photo | attach photo offline | uploads after document; linked; local file removed after link |
| S-10 | disk full | small tmpfs / quota | clear error; no partial write |
| S-11 | upgrade with pending outbox | install next version | backup taken; outbox intact; syncs |
| S-12 | restart survival | add 20 entries offline, reboot VM | all 20 present and later synced |
