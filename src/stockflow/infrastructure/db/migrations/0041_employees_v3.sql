-- 0041 (PY-01, PRD v3 Part 11 §7.1, BR-85): Employees v3. Pay Type is Salary or Contract; v2 values stay as they
-- are and stay readable. Both tables are rebuilt to widen their checks; every row is kept. pay_type may be NULL:
-- the server does not send it to a role that may not see pay.
CREATE TABLE employee_v3 (
    id             TEXT PRIMARY KEY,
    employee_code  TEXT UNIQUE,
    name           TEXT NOT NULL CHECK (length(trim(name)) > 0),
    father_name    TEXT,
    cnic           TEXT,
    phone          TEXT,
    address        TEXT,
    job            TEXT NOT NULL,
    pay_type       TEXT CHECK (pay_type IN ('Salary', 'Contract', 'Monthly salary', 'Per pick', 'Per meter', 'Daily')),
    joining_date   TEXT,
    leaving_date   TEXT,
    linked_user_id TEXT,
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version        INTEGER NOT NULL DEFAULT 0,
    sync_state     TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at     TEXT,
    updated_at     TEXT
);
INSERT INTO employee_v3 SELECT id, employee_code, name, father_name, cnic, phone, address, job, pay_type,
    joining_date, leaving_date, linked_user_id, active, version, sync_state, created_at, updated_at FROM employee;
DROP TABLE employee;
ALTER TABLE employee_v3 RENAME TO employee;

-- everything about pay is apart (PERM-09, PERM-E3): only roles that may view salaries are sent it. pay_history is
-- JSON [{"from": date, "pay_type": ..., "rate": ...}], oldest first.
CREATE TABLE employee_pay_v3 (
    id              TEXT PRIMARY KEY,
    rate            DECTEXT CHECK (CAST(rate AS REAL) >= 0),
    working_days    INTEGER CHECK (working_days BETWEEN 1 AND 31),
    ot_factor       DECTEXT CHECK (CAST(ot_factor AS REAL) > 0),
    contract_basis  TEXT CHECK (contract_basis IN ('meter', 'piece', 'beam', 'day')),
    rate_override   DECTEXT CHECK (CAST(rate_override AS REAL) >= 0),
    pay_cycle       TEXT,
    opening_balance DECTEXT,
    opening_date    TEXT,
    pay_history     TEXT NOT NULL DEFAULT '[]'
);
INSERT INTO employee_pay_v3 (id, rate) SELECT id, rate FROM employee_pay;
DROP TABLE employee_pay;
ALTER TABLE employee_pay_v3 RENAME TO employee_pay;

-- the v3 jobs the list did not have (same ids as the server); a job of that name made here already is kept
INSERT INTO list_item (id, kind, code, name, sort_no, active, version, sync_state)
SELECT column1, 'job', column2, column2, column3, 1, 1, 'synced'
FROM (VALUES ('5f000007-0000-4000-8000-000000000010', 'Packer', 10),
             ('5f000007-0000-4000-8000-000000000011', 'Driver', 11))
WHERE NOT EXISTS (SELECT 1 FROM list_item i WHERE i.kind = 'job'
                  AND (lower(i.name) = lower(column2) OR lower(i.code) = lower(column2)));
