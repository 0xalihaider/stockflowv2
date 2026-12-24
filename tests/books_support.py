"""Insert rows straight into the book tables, for tests."""

NOW = "2026-12-18T09:00:00+00:00"
DEFAULTS = {
    "ledger_line": {"entry_date": "2026-12-18", "party_id": "p1", "debit": "0", "credit": "0",
                    "source_type": "manual", "source_id": "d1", "source_no": "X-1", "created_at": NOW},
    "account": {"name": "Cash", "type": "Cash", "opening_balance": "0", "opening_date": "2026-12-01"},
    "cash_line": {"entry_date": "2026-12-18", "account_id": "a1", "money_in": "0", "money_out": "0",
                  "source_type": "expense", "source_id": "d1", "source_no": "EX-0001", "created_at": NOW},
    "bill": {"direction": "payable", "party_id": "p1", "bill_no": "PB-0001", "bill_date": "2026-12-01",
             "due_date": "2026-12-31", "total": "5000", "source_type": "purchase", "source_id": "d1",
             "source_no": "PB-0001", "created_at": NOW},
    "bill_allocation": {"bill_id": "b1", "amount": "0", "entry_date": "2026-12-18", "source_type": "payment",
                        "source_id": "d2", "source_no": "PAY-0001", "created_at": NOW},
    "worker_line": {"entry_date": "2026-12-18", "employee_id": "w1", "kind": "earned", "amount": "1",
                    "source_type": "manual", "source_id": "d1", "source_no": "W-1", "created_at": NOW},
}  # fmt: skip


def insert(conn, table, row_id, **values):
    row = DEFAULTS[table] | {"id": row_id} | values
    conn.execute(
        f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
        list(row.values()),
    )
