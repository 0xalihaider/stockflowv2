# Posting Patterns

Patterns, not application code. Adapt names to the real schema after inspecting it.

## 1. PostgreSQL posting function skeleton (Supabase RPC)

```sql
create or replace function post_payment(p jsonb)
returns jsonb
language plpgsql
security definer
set search_path = public
as $$
declare
  v_doc_id bigint;
  v_party bigint := (p->>'party_id')::bigint;
  v_amount numeric := (p->>'amount')::numeric;
  v_alloc_total numeric := 0;
  r record;
begin
  -- 1. idempotency
  insert into payments(client_doc_id, party_id, pay_date, amount, account_id, mode, created_by)
  values ((p->>'client_doc_id')::uuid, v_party, (p->>'date')::date, v_amount,
          (p->>'account_id')::bigint, p->>'mode', auth.uid())
  on conflict (client_doc_id) do nothing
  returning id into v_doc_id;
  if v_doc_id is null then
    return (select to_jsonb(x) from payment_result x
            where client_doc_id = (p->>'client_doc_id')::uuid);
  end if;

  -- 2. permission + month lock
  perform assert_permission('finance', 'make_payment', 'add');
  perform assert_month_open((p->>'date')::date);

  -- 3. blocks
  if v_amount <= 0 then raise exception 'BLOCK: Amount must be more than 0'; end if;

  -- 4. lock bills in id order, then check allocations
  for r in
    select b.id, b.total - coalesce(sum(a.amount),0) as balance, x.amt
    from jsonb_to_recordset(p->'allocations') as x(bill_id bigint, amt numeric)
    join bills b on b.id = x.bill_id and b.party_id = v_party
    left join allocations a on a.bill_id = b.id and not a.reversed
    group by b.id, b.total, x.amt
    order by b.id
    for update of b
  loop
    if r.amt > r.balance then raise exception 'BLOCK: allocation exceeds bill % balance', r.id; end if;
    insert into allocations(payment_id, bill_id, amount) values (v_doc_id, r.id, r.amt);
    v_alloc_total := v_alloc_total + r.amt;
  end loop;
  if v_alloc_total > v_amount then raise exception 'BLOCK: Allocated > Amount'; end if;

  -- 5. books
  insert into ledger_lines(party_id, doc_type, doc_id, debit, credit, entry_date)
  values (v_party, 'payment', v_doc_id, v_amount, 0, (p->>'date')::date);
  if p->>'mode' <> 'cheque' then
    insert into cash_lines(account_id, doc_type, doc_id, money_in, money_out, entry_date)
    values ((p->>'account_id')::bigint, 'payment', v_doc_id, 0, v_amount, (p->>'date')::date);
  else
    insert into cheques(direction, payment_id, cheque_no, cheque_date, amount, status)
    values ('issued', v_doc_id, p->>'cheque_no', (p->>'cheque_date')::date, v_amount, 'Pending');
  end if;
  -- advance = amount - allocated is derived, not stored separately (or stored as a projection)

  -- 6. number, audit
  update payments set doc_no = next_doc_no('PAY-') where id = v_doc_id;
  insert into audit_log(user_id, action, module, doc_type, doc_id) values (auth.uid(), 'Created', 'Finance', 'payment', v_doc_id);

  return (select to_jsonb(x) from payment_result x where id = v_doc_id);
end $$;
```

Notes:
- `raise exception` aborts the whole function: PostgreSQL rolls back every insert above it.
- `security definer` functions must `set search_path` and must check permissions themselves (security skill).
- Error messages start with `BLOCK:` (business rejection, not retried by sync) so the client can tell them from network errors.

## 2. Stock check under lock

```sql
-- lock the lot row, then compute the balance from movements
select id into v_lot from yarn_lots where id = v_lot_id and owner_id = v_owner for update;
select coalesce(sum(qty), 0) into v_balance
from stock_movements where lot_id = v_lot_id and place = 'bana_store';
if v_issue > v_balance then raise exception 'BLOCK: Bana Issued % > lot balance %', v_issue, v_balance; end if;
```

## 3. Numbering

- A `doc_series(prefix, next_no)` row per prefix; `update … set next_no = next_no + 1 returning next_no` inside the posting transaction (row lock serializes).
- PostgreSQL sequences leave gaps on rollback; acceptable only if the client agrees (gaps in invoice numbers can worry auditors). Prefer the locked counter row.
- Offline numbering: EQ-02. Do not invent a scheme without sign-off.

## 4. SQLite (local) pattern

```python
def post_locally(conn, doc):
    with conn:  # commits or rolls back
        conn.execute("BEGIN IMMEDIATE")          # take the write lock first
        if conn.execute("SELECT 1 FROM documents WHERE client_doc_id=?", (doc.key,)).fetchone():
            return existing_result(conn, doc.key)
        check_blocks(conn, doc)                  # balances computed from local movements
        write_rows(conn, doc)                    # header, lines, movements, ledger, cash
        conn.execute("INSERT INTO outbox(client_doc_id, kind, payload, created_at) VALUES (?,?,?,?)",
                     (doc.key, doc.kind, doc.to_json(), now_utc()))
```

(With `isolation_level=None` manage BEGIN/COMMIT explicitly; with the default, `with conn:` handles commit but `BEGIN IMMEDIATE` must be issued before the first write.)

## 5. Deadlock avoidance

Lock order: party → account → lots → beams → thans → bills, each sorted by id. Never lock while waiting on the network or the UI.
