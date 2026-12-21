# Template: a transactional document (header + lines + effects)

Use for Bora Entry, Sizing Input/Output, Doffing, Send / Receive Processing, Sales Invoice, Dispatch Gatepass, Payments, Expenses, Advances, Pay Worker. Replace `<doc>` and fields with the PRD v3 section. Effects (stock movements, party ledger lines, cash lines and, since v3, worker ledger lines) are rows in their own tables, written in the same transaction (stockflow-transaction-integrity). The worker ledger table does not exist yet (`docs/prd/V3_DELTA.md` row 2); add it once, in its own migration, like the other shared books. Platform wiring (Detail View, Field Visibility, switch, Field Help) is in `platform-rules-v3.md`.

## 1. Local migration `NNNN_<doc>.sql`

```sql
CREATE TABLE <doc> (
    id            TEXT PRIMARY KEY,          -- = client_doc_id of the create
    doc_no        TEXT UNIQUE,               -- printed number; issuing rule is EQ-02 (open)
    doc_date      TEXT NOT NULL,             -- business date chosen by the user (SYNC-18)
    party_id      TEXT REFERENCES party(id),
    status        TEXT NOT NULL DEFAULT 'posted' CHECK (status IN ('posted', 'cancelled')),
    sync_state    TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending','synced','conflict','rejected')),
    created_at    TEXT NOT NULL
);
CREATE TABLE <doc>_line (
    id            TEXT PRIMARY KEY,
    <doc>_id      TEXT NOT NULL REFERENCES <doc>(id),
    line_no       INTEGER NOT NULL,
    qty           DECIMAL NOT NULL CHECK (CAST(qty AS NUMERIC) > 0),
    rate          DECIMAL NOT NULL,
    UNIQUE (<doc>_id, line_no)
);
-- effects go to the shared books: stock_movement, ledger_line, cash_line (one migration creates them once)
```

## 2. Service

```python
def post(self, form: DocInput) -> str:
    require(self.role, "<sub_menu>", "add")                 # PRD permission row
    data = validate(form)                                   # PRD checks; warnings need confirmation flag
    doc_id = form.client_doc_id                             # created when the form opened
    with transaction(self.conn):
        insert_header_and_lines(self.conn, doc_id, data)
        insert_effects(self.conn, doc_id, data)             # movements / ledger / cash, signed, Decimal
        enqueue(self.conn, rpc="sf_post_<doc>", entity="<doc>", entity_id=doc_id,
                payload=to_payload(data), client_doc_id=doc_id)
        audit(self.conn, user_id=self.user_id, action="post", entity="<doc>", entity_id=doc_id, detail=data)
    return doc_id
```

Cancel = new reversal document with its own `client_doc_id`, never an UPDATE of amounts (BR-06, BR-07).

## 3. Server RPC skeleton

```sql
create function public.sf_post_<doc>(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_doc uuid := (payload ->> 'client_doc_id')::uuid; v_claimed uuid; v_result jsonb;
begin
    if (select auth.uid()) is null then raise exception 'not signed in' using errcode = '28000'; end if;
    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_post_<doc>', (select auth.uid()))
    on conflict (client_doc_id) do nothing returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || '{"status":"duplicate"}' into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;
    if not private.has_perm('<sub_menu>', 'add') then
        v_result := '{"status":"rejected","reason":"PERM"}';
    else
        -- lock what the checks depend on (lot, than, bill, party) with SELECT ... FOR UPDATE
        -- re-check negative stock, uniqueness, credit limit, month lock (SYNC-12)
        -- insert header, lines, movements, ledger lines, cash lines; issue doc_no
        v_result := jsonb_build_object('status', 'applied', 'doc_no', '<issued>');
    end if;
    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    return v_result;
end $$;
```

## 4. Tests to copy

- Service: posts all effects; rollback leaves nothing; permission per role; Decimal totals vs oracle.
- Sync: applied, duplicate after lost response, rejected kept with reason, retry with backoff.
- Server SQL: each role allowed/denied; duplicate key; negative stock refused; RLS blocks direct insert.
- UI: page opens, Save disabled during save, error text on invalid field; row opens the Detail View.
- Platform: switch off hides the screen and refuses new saves (service and RPC); off-check lists open records; a hidden field is absent from the form, Detail View, export and RPC output; every field key has English and Urdu help.
- Corner cases: one test per CC-xx the PRD lists for this document, named with the ID.
