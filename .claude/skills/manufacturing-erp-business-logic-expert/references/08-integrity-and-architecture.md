# 08. Data integrity and architecture-aware business logic

## I. Data integrity

### I.1 Database transactions and atomicity
One business operation (post GRN, post payment with allocations, close work order) runs in **one database transaction**: document state change + all ledger rows + balance cache + audit + idempotency record. On any error, roll back everything. [PAT] PostgreSQL provides isolation levels (Read Committed default, Repeatable Read, Serializable) and explicit row locks (`SELECT ... FOR UPDATE`) [STD] M25. SQLite gives atomic transactions per connection; use `BEGIN IMMEDIATE` for write transactions so the write lock is taken up front [REC].

### I.2 Constraints the database must enforce [REC]
- **Foreign keys**: every line → header; every ledger row → source document; every document → party/item/warehouse. In SQLite, foreign keys are OFF by default and must be enabled per connection (`PRAGMA foreign_keys = ON`) [STD] M26.
- **Unique**: (doc_type, doc_no); (supplier_id, supplier_bill_no); (idempotency_key); (item_id, serial_no); (bank_account, cheque_no).
- **Check**: qty > 0 on lines; debit ≥ 0, credit ≥ 0, not both > 0; status in allowed set.
- **Not null** on posting date, company, amounts.
- Balanced journal: enforce in the posting service, and verify with a deferred check or nightly query (Σ debit = Σ credit per voucher).

### I.3 Duplicate prevention
- Technical duplicates (double-click, retry, sync replay): idempotency key per request, unique constraint, return the stored result for a repeated key.
- Business duplicates (same supplier bill entered twice): unique natural key or warning with override.

### I.4 Immutability, soft delete, audit
- Posted rows are never updated or deleted; correction = reversal + new document. Drafts may be hard-deleted by policy; masters are deactivated (soft delete) when referenced. [PAT] ERPNext: cancel (docstatus 2) then amend [PROD] M12, M13.
- Audit log: append-only (who, when, entity, action, before/after JSON, reason, device/session). Protect it from update/delete by permissions or triggers.

### I.5 Concurrency and race conditions
Classic race: two users issue the last 100 kg at the same time; both "check" 100 available, both post → −100.
Safe patterns [REC]:
1. Atomic conditional update on the balance row: `UPDATE stock_balance SET qty = qty - :q WHERE key = :k AND qty - reserved >= :q` and check rowcount = 1, inside the posting transaction.
2. Or lock the balance row (`SELECT ... FOR UPDATE` in PostgreSQL) then check and write.
3. Or Serializable isolation with retry on serialization failure [STD] M25.
4. Document numbering: sequence/counter row updated inside the same transaction (or server-assigned at sync for offline clients).
5. Optimistic concurrency for document edits: `version` column; `UPDATE ... WHERE id = :id AND version = :v`; zero rows → someone else changed it.

### I.6 Idempotency
Client generates a UUID per business operation (not per HTTP attempt). Server/table stores (key, result, created_at). A replay returns the original result. Essential for offline sync and flaky networks.

### I.7 Validation layers
| Layer | Validates | Example |
| --- | --- | --- |
| UI | Format and convenience | numeric fields, required fields, immediate warnings |
| Domain service | Business rules | open qty, credit limit, stock availability, period lock |
| Database | Invariants that must never break | FK, unique, check, not null |
| Reports | Detect drift | ledger vs balance, sub-ledger vs control account |

### I.8 Referential integrity on cancel
Cancel only if no posted dependants; otherwise cancel children first (ERPNext requirement) [PROD] M13 or block.

## 6. Where business rules live

```
UI (forms, tables)  ──calls──►  Application services (use cases: PostGoodsReceipt, CancelInvoice)
                                    │  uses
                                    ▼
                               Domain model + rules (pure, no I/O)
                                    │  persisted by
                                    ▼
                    Repositories / Unit of Work  ──►  Database (constraints, transactions)
Background jobs / API / Sync ───────┘ call the SAME application services
Reports ──► read-only queries / views on posted data
```

- **UI**: never computes stock, prices or postings that are saved; displays results from services. [REC]
- **Domain/application services**: the only place that decides effects; deterministic; unit-testable without UI or DB.
- **Database**: last line of defence (constraints); triggers only for audit or invariants, not for business workflows that other layers cannot see [REC].
- **API**: thin; authenticates, deserialises, calls the same service, maps errors.
- **Background tasks**: call services with the same idempotency rules; never post partial work.
- **Reporting**: read-only, posted data only; heavy reports on materialised summaries refreshed from ledgers.
- **Synchronisation**: transports already-validated operations (outbox); server re-validates with the same rules; conflicts become explicit records, not silent overwrites.

### Safe posting algorithm (pseudocode, language-neutral)

```
post_document(cmd):
  if idempotency.exists(cmd.key): return idempotency.result(cmd.key)
  begin transaction (write lock / IMMEDIATE)
    doc = load_for_update(cmd.doc_id)            # version check
    assert doc.status == DRAFT and period_open(doc.posting_date)
    rules.validate(doc)                          # pure checks: open qty, credit, tolerances
    for line in doc.lines:
        reserve_or_decrement_atomically(line)    # conditional UPDATE, rowcount==1 else raise Insufficient
        stock_ledger.append(line, value=valuation.cost(line))
    gl.append(journal_for(doc)); assert gl.balanced(doc)
    doc.status = POSTED; doc.version += 1
    audit.append(...); idempotency.save(cmd.key, doc.id)
  commit
  publish event (after commit only) -> outbox for sync/notifications
```
