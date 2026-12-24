-- PY-21, PY-22, PY-24 (PRD v3 Part 11 §7.0, §7.8; FIN-67, F-41 to F-43, PD-72, CC-51 to CC-53, CC-61, CC-62,
-- PERM-09, PERM-17): Pay Worker as a document. It travels by sf_save_document and sf_pull_documents; it is cancelled,
-- never edited. Keep in step with services/ops/pay_worker.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('pay_worker.doc_no', false, false, null, true),
    ('pay_worker.date', false, false, null, true),
    ('pay_worker.status', false, false, null, true),
    ('pay_worker.created_by', false, false, null, true),
    ('pay_worker.employee_id', true, false, null, false),
    ('pay_worker.paid_from', true, false, null, false),
    ('pay_worker.notes', false, false, null, false),
    ('pay_worker.deduction_reason', false, false, null, false),
    ('pay_worker.sheet_id', false, false, null, false),
    ('pay_worker.amount', false, false, 'view_salaries', false),
    ('pay_worker.other_deduction', false, false, 'view_salaries', false),
    ('pay_worker.unpaid', false, false, 'view_salaries', false),
    ('pay_worker.advance_outstanding', false, false, 'view_salaries', false),
    ('pay_worker.net_payable', false, false, 'view_salaries', false),
    ('pay_worker.advance_recovered', false, false, 'view_salaries', false),
    ('pay_worker.new_advance', false, false, 'view_salaries', false),
    ('pay_worker.balance_after', false, false, 'view_salaries', false),
    ('worker_earning.paid_on', false, false, null, false);

create view private.pay_worker as
select id, doc_no, doc_date, (data ->> 'employee_id')::uuid as employee_id, (data ->> 'paid_from')::uuid as paid_from,
       (data ->> 'amount')::numeric as amount, (data ->> 'other_deduction')::numeric as other_deduction,
       (data ->> 'net_payable')::numeric as net_payable,
       (data ->> 'advance_recovered')::numeric as advance_recovered, (data ->> 'new_advance')::numeric as new_advance
  from public.document where doc_type = 'pay_worker' and status = 'active';

-- what each posted sheet still has to pay each worker
create view private.sheet_due as
select d.doc_type, d.id as sheet_id, d.doc_no, d.doc_date, (l.value ->> 'employee_id')::uuid as employee_id,
       coalesce((l.value ->> case d.doc_type when 'salary_sheet' then 'net' else 'pay_now' end)::numeric, 0)
     - coalesce((select sum((p.value ->> 'amount')::numeric) from public.document x,
                        jsonb_array_elements(coalesce(x.data -> 'sheet_payments', '[]')) p
                  where x.status = 'active' and p.value ->> 'sheet_id' = d.id::text
                    and p.value ->> 'employee_id' = l.value ->> 'employee_id'), 0) as due
  from public.document d, jsonb_array_elements(d.data -> 'lines') l
 where d.doc_type in ('salary_sheet', 'contract_sheet') and d.status = 'active';

create function private.doc_pay_worker(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_self       uuid := (ctx ->> 'source_id')::uuid;
    v_emp        text := d ->> 'employee_id';
    v_account    public.account;
    v_other      numeric;
    v_reason     text := btrim(coalesce(d ->> 'deduction_reason', ''));
    v_balance    numeric;
    v_owed       numeric;
    v_unpaid     numeric;
    v_net        numeric;
    v_amount     numeric;
    v_excess     numeric;
    v_left       numeric;
    v_part       numeric;
    v_still_due  numeric := 0;
    v_recovered  numeric;
    v_payments   jsonb := '[]';
    v_recoveries jsonb := '[]';
    v_uses       text[] := '{}';
    v_creates    text[];
    v_row        record;
    v_out        jsonb;
    v_advance    uuid := md5(v_self::text || '|advance')::uuid;
begin
    if not private.has_flag('view_salaries') then
        perform private.block('PERM', 'your role does not see salaries');
    end if;
    -- only a request still waiting is built again (its approval)
    if exists (select 1 from public.document where id = v_self and status <> 'pending') then
        perform private.block('entry', 'is never edited: cancel it with a reason and enter it again');
    end if;
    if coalesce(v_emp, '') = '' then
        perform private.block('employee_id', 'required');
    end if;
    perform private.need_employee(v_emp, 'employee_id');
    select * into v_account from public.account where id = nullif(d ->> 'paid_from', '')::uuid;
    if not found or not v_account.active then
        perform private.block('paid_from', 'choose an active account');
    end if;
    v_other := private.num(d, 'other_deduction', 0, false);
    if v_other > 0 and v_reason = '' then
        perform private.block('deduction_reason', 'say why it is deducted');
    end if;
    select coalesce(sum(amount), 0) into v_balance from public.worker_line where employee_id = v_emp::uuid;
    select coalesce(sum(o.left_over), 0) into v_owed
      from (select private.advance_outstanding(a.id) as left_over from public.document a
             where a.doc_type = 'advance' and a.status = 'active' and a.data ->> 'employee_id' = v_emp) o
     where o.left_over > 0;
    if v_other > greatest(0, v_balance + v_owed) then
        perform private.block('other_deduction', 'not above what is unpaid');
    end if;
    v_unpaid := greatest(0, v_balance - v_other + v_owed);
    v_net := greatest(0, v_balance - v_other);
    if coalesce(d ->> 'amount', '') = '' and v_net = 0 then
        perform private.block('amount', 'nothing is payable');
    end if;
    v_amount := private.num(d, 'amount', v_net, true);
    v_excess := round(greatest(0, v_amount - v_unpaid), 6);
    -- the money was handed over once: an advance the PC did not see coming means it may already have been paid
    if v_excess > coalesce((d ->> 'new_advance')::numeric, 0) then
        perform private.block('amount', 'more than is unpaid on the server: the worker may already have been paid');
    end if;

    v_left := v_amount - v_excess;
    for v_row in select * from private.sheet_due where employee_id = v_emp::uuid and due > 0
                  order by sheet_id::text <> coalesce(d ->> 'sheet_id', ''), doc_date, doc_no collate "C" loop
        v_part := least(v_left, v_row.due);
        v_left := v_left - v_part;
        v_still_due := v_still_due + v_row.due - v_part;
        if v_part > 0 then
            v_payments := v_payments || jsonb_build_object('sheet_id', v_row.sheet_id, 'employee_id', v_emp,
                                                           'amount', private.txt(v_part));
            v_uses := v_uses || (v_row.doc_type || ':' || v_row.sheet_id::text);
        end if;
    end loop;

    v_recovered := round(least(v_owed, greatest(0, v_unpaid - v_amount - v_still_due)), 6);
    v_left := v_recovered;
    for v_row in select a.id, private.advance_outstanding(a.id) as left_over from public.document a
                  where a.doc_type = 'advance' and a.status = 'active' and a.data ->> 'employee_id' = v_emp
                  order by a.doc_date, a.created_at, a.doc_no loop
        continue when v_row.left_over <= 0;
        v_part := least(v_left, v_row.left_over);
        exit when v_part <= 0;
        v_recoveries := v_recoveries || jsonb_build_object('advance_id', v_row.id, 'amount', private.txt(v_part));
        v_uses := v_uses || ('advance:' || v_row.id::text);
        v_left := v_left - v_part;
    end loop;

    if v_other > 0 then
        perform private.post_worker(ctx, 1, jsonb_build_object('employee_id', v_emp,
            'source_type', 'pay_worker', 'kind', 'deduction', 'amount', -v_other));
    end if;
    if v_amount > v_excess then  -- the rest is posted by the Advance made with this entry
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'wages', 'account_id', v_account.id,
            'money_in', 0, 'money_out', v_amount - v_excess));
        -- the line numbers go 1, 2 as the app counts them
        perform private.post_worker(ctx, case when v_other > 0 then 2 else 1 end, jsonb_build_object(
            'employee_id', v_emp, 'source_type', 'pay_worker', 'kind', 'paid', 'amount', -(v_amount - v_excess)));
    end if;

    v_creates := array['pay_worker:' || v_self::text];
    v_out := jsonb_build_object('date', ctx ->> 'date', 'employee_id', v_emp, 'paid_from', v_account.id,
        'amount', private.txt(v_amount), 'other_deduction', private.txt(v_other), 'deduction_reason', v_reason,
        'notes', btrim(coalesce(d ->> 'notes', '')), 'sheet_id', nullif(d ->> 'sheet_id', ''),
        'unpaid', private.txt(v_unpaid), 'advance_outstanding', private.txt(v_owed),
        'net_payable', private.txt(v_net), 'advance_recovered', private.txt(v_recovered),
        'new_advance', private.txt(v_excess), 'balance_after', private.txt(v_balance - v_other - v_amount),
        'sheet_payments', v_payments, 'recoveries', v_recoveries);
    if v_excess > 0 then
        v_out := v_out || jsonb_build_object('advance_id', v_advance)
              || case when d ? 'advance_no' then jsonb_build_object('advance_no', d ->> 'advance_no') else '{}' end;
        v_creates := v_creates || ('advance:' || v_advance::text);
    end if;
    return private.result(v_out, null, array(select distinct u from unnest(v_uses) u), v_creates);
end $$;

create or replace function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select case p_type
        when 'advance' then private.large_advance((d ->> 'amount')::numeric)
        when 'pay_worker' then private.large_advance((d ->> 'new_advance')::numeric)
    end
$$;

-- no payment reaches a role without view_salaries, whatever the page grant says (PERM-09)
create policy document_pay_worker on public.document as restrictive for select to authenticated
    using (doc_type <> 'pay_worker' or (select private.has_flag('view_salaries')));

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'pay_worker' then 'payroll.pay_worker'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'pay_worker' then return private.doc_pay_worker(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        -- what was paid over is a real Advance made with the entry, numbered by the app
        ('private.post_document(text,jsonb,jsonb,jsonb,uuid,text,boolean)',
         $a$if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$a$,
         $b$if p_type = 'pay_worker' and (v_built -> 'data' ->> 'new_advance')::numeric > 0 then
        v_pay_id := (v_built -> 'data' ->> 'advance_id')::uuid;
        v_child_ctx := ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
            'source_id', v_pay_id, 'source_no', v_built -> 'data' ->> 'advance_no');
        v_pay := private.doc_advance(v_child_ctx, jsonb_build_object('date', ctx ->> 'date',
            'employee_id', v_built -> 'data' ->> 'employee_id', 'advance_type', 'Advance',
            'amount', v_built -> 'data' ->> 'new_advance', 'paid_from', v_built -> 'data' ->> 'paid_from',
            'recovery_plan', 'full', 'notes', 'Paid over with ' || (ctx ->> 'source_no')));
        perform private.store_document(v_pay_id, 'advance', v_child_ctx, v_pay, v_version, p_creator, v_id);
    end if;
    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$b$),
        ('public.sf_decide_approval(jsonb)', $a$'debit_note_id', 'debit_note_no')$a$,
         $b$'debit_note_id', 'debit_note_no', 'advance_id', 'advance_no')$b$),
        ('public.sf_pull_documents(bigint,integer)',
         $a$private.has_perm(private.doc_menu(t.doc_type), 'view')$a$,
         $b$private.has_perm(private.doc_menu(t.doc_type), 'view')
                   and (t.doc_type <> 'pay_worker' or private.has_flag('view_salaries'))$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

revoke all on function private.doc_pay_worker(jsonb, jsonb) from public, anon, authenticated;
