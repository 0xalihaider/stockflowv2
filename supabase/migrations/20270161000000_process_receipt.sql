-- PC-05 to PC-09 (PRD v3 Part 7 §3.1, §3.2; BR-06, BR-63, FIN-19, FIN-21, INV-14, F-44 to F-46, CC-23 to CC-29):
-- Receive from Processing (PR-P-), a document of sf_save_document; edit and cancel are the shared reversal.
-- Keep in step with services/ops/receipt.py and local migration 0053.

alter table public.bill drop constraint bill_source_type_check,
    add constraint bill_source_type_check check (source_type in ('bora', 'sizing_out', 'purchase', 'expense',
        'sales_invoice', 'job_work_delivery', 'waste_sale', 'process_receipt'));
alter table public.ledger_line drop constraint ledger_line_source_type_check,
    add constraint ledger_line_source_type_check check (source_type in ('bora', 'sizing_bill', 'purchase_bill',
        'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return',
        'cheque_bounce', 'manual', 'opening', 'debit_note', 'purchase_return', 'process_bill'));

insert into private.attachment_kind values ('process_receipt', 'processing.process_receipt');  -- the bill photo

-- a closed issue has one cost for all its lots (F-46), known only to the receipt that closed it
create or replace view private.processed_lot as
select (l.value ->> 'id')::uuid as id, l.value ->> 'lot_no' as lot_no, l.value ->> 'kind' as kind,
       (l.value ->> 'quality_id')::uuid as quality_id, (l.value ->> 'design_id')::uuid as design_id,
       l.value ->> 'colour_way' as colour_way, l.value ->> 'grade' as grade, l.value ->> 'owner' as owner,
       (l.value ->> 'owner_party_id')::uuid as owner_party_id, (l.value ->> 'order_id')::uuid as order_id,
       (l.value ->> 'quantity')::numeric as quantity, l.value ->> 'unit' as unit,
       coalesce((select (c.data ->> case l.value ->> 'kind' when 'fent' then 'issue_cost_per_meter'
                                                            else 'issue_cost_per_unit' end)
                   from public.document c
                  where c.doc_type = 'process_receipt' and c.status = 'active'
                    and c.data ->> 'issue_id' = d.data ->> 'issue_id' and c.data ->> 'close' = 'true'),
                l.value ->> 'cost_per_unit')::numeric as cost_per_unit,
       l.value -> 'sources' as sources, d.id as doc_id, d.doc_no, d.doc_date
  from public.document d, jsonb_array_elements(d.data -> 'lots') l
 where d.doc_type in ('process_receipt', 'inhouse_packing', 'unpack') and d.status = 'active';

insert into public.field_def (key, required, has_default, flag, system) values
    ('process_receipt.doc_no', false, false, null, true),
    ('process_receipt.date', false, false, null, true),
    ('process_receipt.status', false, false, null, true),
    ('process_receipt.created_by', false, false, null, true),
    ('process_receipt.issue_id', true, false, null, false),
    ('process_receipt.quality_id', true, true, null, false),
    ('process_receipt.packing_spec_id', false, false, null, false),
    ('process_receipt.good', false, false, null, false),
    ('process_receipt.rejected', false, false, null, false),
    ('process_receipt.returned', true, true, null, false),
    ('process_receipt.fents', true, true, null, false),
    ('process_receipt.close', false, false, null, false),
    ('process_receipt.claim_loss', false, false, null, false),
    ('process_receipt.claim_amount', false, false, null, false),
    ('process_receipt.bill', false, false, null, false),
    ('process_receipt.bill_no', false, false, null, false),
    ('process_receipt.due_date', false, false, null, false),
    ('process_receipt.notes', false, false, null, false),
    ('process_receipt.party_id', false, false, null, false),
    ('process_receipt.process_type_id', false, false, null, false),
    ('process_receipt.design_id', false, false, null, false),
    ('process_receipt.colour_way', false, false, null, false),
    ('process_receipt.owner', false, false, null, false),
    ('process_receipt.output_unit', false, false, null, false),
    ('process_receipt.meters_sent', false, false, null, false),
    ('process_receipt.received_before', false, false, null, false),
    ('process_receipt.still_before', false, false, null, false),
    ('process_receipt.good_m', false, false, null, false),
    ('process_receipt.rejected_m', false, false, null, false),
    ('process_receipt.meters_used', false, false, null, false),
    ('process_receipt.received_total', false, false, null, false),
    ('process_receipt.loss', false, false, null, false),
    ('process_receipt.loss_pct', false, false, null, false),
    ('process_receipt.debit_note_no', false, false, null, false),
    ('process_receipt.expected_bill', false, false, null, false),
    ('process_receipt.charge', false, false, null, false),
    ('process_receipt.cloth_cost', false, false, null, false),
    ('process_receipt.cost_per_unit', false, false, null, false),
    ('process_receipt.cost_per_meter', false, false, null, false),
    ('process_receipt.issue_cost_per_unit', false, false, null, false),
    ('process_receipt.issue_cost_per_meter', false, false, null, false);
update public.field_def set reveals = '{debit_note.amount}' where key = 'process_receipt.claim_amount';
update public.field_def set reveals = '{process_receipt.expected_bill,process_receipt.charge}' where key = 'process_receipt.bill';
update public.field_def set reveals = '{process_receipt.bill}' where key = 'process_receipt.expected_bill';
update public.field_def set reveals = '{process_receipt.bill}' where key = 'process_receipt.charge';
update public.field_def set reveals = '{process_receipt.cost_per_unit,process_receipt.cost_per_meter}' where key = 'process_receipt.cloth_cost';
update public.field_def set reveals = '{process_receipt.cloth_cost,process_receipt.cost_per_meter}' where key = 'process_receipt.cost_per_unit';
update public.field_def set reveals = '{process_receipt.cloth_cost,process_receipt.cost_per_unit}' where key = 'process_receipt.cost_per_meter';
update public.field_def set reveals = '{process_receipt.issue_cost_per_meter}' where key = 'process_receipt.issue_cost_per_unit';
update public.field_def set reveals = '{process_receipt.issue_cost_per_unit}' where key = 'process_receipt.issue_cost_per_meter';

create function private.doc_process_receipt(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    v_id       uuid := (ctx ->> 'source_id')::uuid;
    v_issue    public.document;
    v_kind     public.process_type;
    v_spec     public.packing_spec;
    v_party    public.party;
    v_unit     text;
    v_per      numeric := 1;
    v_qty      jsonb := '{}';
    v_m        jsonb := '{}';
    v_returned numeric := private.num(d, 'returned', 0, false);
    v_consumed numeric;
    v_close    boolean := coalesce((d ->> 'close')::boolean, false);
    v_owner    text;
    v_who      jsonb;
    v_lines    jsonb;
    v_left     numeric[];
    v_mine     int[] := '{}';
    v_open     uuid[] := '{}';
    v_quality  uuid;
    v_line     jsonb;
    v_still    numeric := 0;
    v_takes    jsonb := '[]';   -- [bucket, line number, meters], in posting order
    v_take     jsonb;
    v_need     numeric;
    v_part     numeric;
    v_name     text;
    v_order    int[];
    i          int;
    b          record;           -- totals of the earlier receipts
    v_sent     numeric;
    v_loss     numeric := 0;
    v_loss_pct numeric;
    v_allowed  numeric;
    v_cpm      numeric;
    v_claim    boolean := coalesce((d ->> 'claim_loss')::boolean, false);
    v_claim_amount numeric := 0;
    v_value    numeric;
    v_per_issue boolean := private.setting('processing_bill_per') = 'issue';
    v_rate     numeric;
    v_basis    text;
    v_basis_qty numeric;
    v_expected numeric;
    v_bill     numeric;
    v_est      numeric;
    v_cloth    numeric;
    v_charge   numeric;
    v_out_m    numeric;
    v_per_m    numeric;
    v_issue_pm numeric;
    v_given    jsonb := coalesce(d -> 'lots', '[]');
    v_lots     jsonb := '[]';
    v_lot      jsonb;
    v_kept     jsonb;
    v_grade    text;
    v_lot_kind text;
    v_sources  jsonb;
    v_first    int;
    v_source   jsonb;
    v_design   uuid;
    v_colour   text;
    v_order_id text;
    v_item     uuid;
    v_key      text;
    v_uses     text[];
    v_creates  text[];
    v_due      date;
    v_bill_id  uuid;
    n          int := 0;
begin
    select * into v_issue from public.document
     where id = nullif(d ->> 'issue_id', '')::uuid and doc_type = 'process_issue' and status = 'active';
    if not found then
        perform private.block('issue_id', 'choose an open issue');
    end if;
    if v_on < v_issue.doc_date then
        perform private.block('date', format('is before %s was sent', v_issue.doc_no));
    end if;
    select * into v_kind from public.process_type where id = (v_issue.data ->> 'process_type_id')::uuid;
    select count(*) filter (where o.data ->> 'close' = 'true') as closed,
           coalesce(sum((o.data ->> 'received_total')::numeric), 0) as received,
           coalesce(sum((o.data ->> 'good_m')::numeric), 0) as good_m,
           coalesce(sum((o.data ->> 'rejected_m')::numeric), 0) as rejected_m,
           coalesce(sum((o.data ->> 'returned')::numeric), 0) as returned,
           coalesce(sum((o.data ->> 'fents')::numeric), 0) as fents,
           coalesce(sum((o.data ->> 'good')::numeric), 0) as good,
           coalesce(sum((o.data ->> 'rejected')::numeric), 0) as rejected,
           case when count(*) = count(o.data ->> 'bill') then coalesce(sum((o.data ->> 'bill')::numeric), 0) end as bill,
           case when count(*) = count(o.data ->> 'charge')
                then coalesce(sum((o.data ->> 'charge')::numeric), 0) end as charge,
           case when count(*) = count(o.data ->> 'cloth_cost')
                then coalesce(sum((o.data ->> 'cloth_cost')::numeric), 0) end as cloth,
           coalesce(array_agg('pr:' || o.id order by o.doc_date, o.doc_no collate "C", o.id), '{}') as tokens
      into b
      from public.document o
     where o.doc_type = 'process_receipt' and o.status = 'active' and o.data ->> 'issue_id' = v_issue.id::text
       and o.id <> v_id;
    if b.closed > 0 then
        perform private.block('issue_id', v_issue.doc_no || ' is closed');
    end if;

    v_unit := v_kind.output_unit;
    if coalesce(nullif(d ->> 'packing_spec_id', ''), v_issue.data ->> 'packing_spec_id') is not null then
        select * into v_spec from public.packing_spec where active
           and id = coalesce(nullif(d ->> 'packing_spec_id', ''), v_issue.data ->> 'packing_spec_id')::uuid;
        if not found then
            perform private.block('packing_spec_id', 'choose an active packing spec');
        end if;
    end if;
    if v_unit <> 'm' then
        if v_spec.id is null then
            perform private.block('packing_spec_id', 'choose the packing spec: it says how long a piece is');
        end if;
        v_per := v_spec.piece_length_m
            * case when v_unit <> 'pcs' then v_spec.pieces_per_pack else 1 end
            * case when v_unit in ('carton', 'bale') then coalesce(v_spec.packs_per_carton, 1) else 1 end;
    end if;
    foreach v_name in array array['good', 'rejected', 'fents'] loop
        v_need := private.num(d, v_name, 0, false);
        if v_unit <> 'm' and v_name <> 'fents' and v_need <> trunc(v_need) then
            perform private.block(v_name, 'whole numbers only');
        end if;
        v_qty := v_qty || jsonb_build_object(v_name, v_need);
        v_m := v_m || jsonb_build_object(v_name, case when v_name = 'fents' then v_need
                                                      else round(v_need * v_per, 6) end);
    end loop;
    v_consumed := v_returned + (v_m ->> 'good')::numeric + (v_m ->> 'rejected')::numeric + (v_m ->> 'fents')::numeric;
    if v_consumed = 0 and not v_close then
        perform private.block('good', 'enter what came back, or close the issue');
    end if;

    v_lines := v_issue.data -> 'lines';
    v_owner := v_issue.data ->> 'owner';
    v_who := private.owner_of(v_owner, (v_issue.data ->> 'owner_party_id')::uuid);
    for i in 1 .. jsonb_array_length(v_lines) loop
        v_line := v_lines -> (i - 1);
        v_item := (v_line ->> 'item_id')::uuid;
        select coalesce(sum(quantity), 0) into v_need from public.stock_movement
         where place = 'at_processor' and issue_id = v_issue.id and owner = v_owner
           and coalesce(than_id, printed_lot_id) = v_item;
        v_left[i] := v_need;
        if v_need > 0 and not (v_line ->> 'quality_id')::uuid = any (v_open) then
            v_open := v_open || (v_line ->> 'quality_id')::uuid;
        end if;
    end loop;
    v_quality := nullif(d ->> 'quality_id', '')::uuid;
    if v_quality is null then
        if cardinality(v_open) > 1 and v_consumed <> 0 then
            perform private.block('quality_id', 'choose which quality came back');
        end if;
        v_quality := coalesce(v_open[1], (v_lines -> 0 ->> 'quality_id')::uuid);
    end if;
    for i in 1 .. jsonb_array_length(v_lines) loop
        if (v_lines -> (i - 1) ->> 'quality_id')::uuid = v_quality then
            v_mine := v_mine || i;
            v_still := v_still + greatest(v_left[i], 0);
        end if;
    end loop;
    if cardinality(v_mine) = 0 then
        perform private.block('quality_id', 'was not sent on this issue');
    end if;
    if v_returned > v_still then
        perform private.block('returned', format('only %s m can come back unprocessed', private.txt(v_still)));
    end if;

    v_sent := (v_issue.data ->> 'meters')::numeric;
    foreach v_name in array array['returned', 'good', 'rejected', 'fents', 'loss'] loop
        if v_name = 'returned' then
            v_need := v_returned;
            v_order := array(select u.x from unnest(v_mine) with ordinality u(x, n) order by u.n desc);
        elsif v_name = 'loss' then
            if v_close then
                v_loss := v_sent - b.received - v_consumed;
                if v_loss < 0 then
                    perform private.block('close', 'more came back than was sent: the loss cannot be negative');
                end if;
            end if;
            v_need := case when v_close then (select coalesce(sum(greatest(x, 0)), 0) from unnest(v_left) x) else 0 end;
            v_order := array(select generate_series(1, jsonb_array_length(v_lines)));
        else
            v_need := (v_m ->> v_name)::numeric;
            v_order := v_mine;
        end if;
        foreach i in array v_order loop
            v_part := least(v_need, greatest(v_left[i], 0));
            if v_part > 0 then
                v_takes := v_takes || jsonb_build_array(jsonb_build_array(v_name, i, v_part));
                v_left[i] := v_left[i] - v_part;
                v_need := v_need - v_part;
            end if;
        end loop;
    end loop;

    v_loss_pct := round(v_loss / v_sent * 100, 6);
    v_allowed := v_kind.allowed_loss_pct;
    v_cpm := (v_issue.data ->> 'cost_sent')::numeric / v_sent;
    if v_claim then
        if not (v_close and v_allowed is not null and v_loss_pct > v_allowed) then
            perform private.block('claim_loss', 'there is no loss above the allowance to claim');
        end if;
        v_value := round((v_loss - v_sent * v_allowed / 100) * v_cpm, 6);
        if coalesce(nullif(d ->> 'claim_amount', '')::numeric, 0) = 0 and coalesce(v_value, 0) = 0 then
            perform private.block('claim_amount', 'type the amount to claim');
        end if;
        v_claim_amount := private.num(d, 'claim_amount', v_value, true);
    end if;

    -- FIN-21: rate x basis quantity; per issue it is asked for at close, less what was billed already
    v_rate := (v_issue.data ->> 'rate')::numeric;
    v_basis := v_issue.data ->> 'rate_basis';
    if v_rate is not null and not (v_per_issue and (not v_close or b.bill is null)) then
        v_basis_qty := case v_basis
            when 'Per meter received' then (v_m ->> 'good')::numeric + (v_m ->> 'rejected')::numeric
                + case when v_per_issue then b.good_m + b.rejected_m else 0 end
            when 'Per meter sent' then case when v_per_issue then v_sent - b.returned - v_returned
                                            else v_consumed - v_returned + v_loss end
            when 'Per piece' then case when v_unit <> 'm' then (v_qty ->> 'good')::numeric
                + (v_qty ->> 'rejected')::numeric + case when v_per_issue then b.good + b.rejected else 0 end end
        end;
        v_expected := case when v_basis = 'Lump sum' then case when v_close then v_rate else 0 end
                           else v_rate * v_basis_qty end;
        if v_expected is not null and v_per_issue then
            v_expected := greatest(v_expected - b.bill, 0);
        end if;
        v_expected := round(v_expected, 6);
    end if;
    if nullif(d ->> 'bill', '') is not null then
        v_bill := private.num(d, 'bill', 0, false);
    elsif v_per_issue and not v_close then
        v_bill := 0;
    else
        v_bill := coalesce(v_expected, 0);
    end if;

    select coalesce(sum((t.value ->> 2)::numeric), 0) into v_cloth
      from jsonb_array_elements(v_takes) t where t.value ->> 0 <> 'returned';
    v_cloth := round(v_cpm * v_cloth, 6);
    v_out_m := (v_m ->> 'good')::numeric + (v_m ->> 'rejected')::numeric + (v_m ->> 'fents')::numeric;
    if v_per_issue and not v_close then  -- not billed yet: what the rate says for this part
        v_est := case v_basis
            when 'Per meter received' then v_rate * ((v_m ->> 'good')::numeric + (v_m ->> 'rejected')::numeric)
            when 'Per meter sent' then v_rate * (v_consumed - v_returned)
            when 'Per piece' then case when v_unit <> 'm'
                then v_rate * ((v_qty ->> 'good')::numeric + (v_qty ->> 'rejected')::numeric) end
            when 'Lump sum' then 0 end;
        v_charge := case when v_bill <> 0 then v_bill else round(v_est, 6) end;
        if v_basis = 'Lump sum' then
            v_charge := 0;
        end if;
    elsif v_per_issue then
        v_charge := b.bill + v_bill - b.charge;
    else
        v_charge := v_bill;
    end if;
    if v_out_m <> 0 then
        v_per_m := round((v_cloth + v_charge - v_claim_amount) / v_out_m, 6);
    end if;
    if v_close and v_out_m + b.good_m + b.rejected_m + b.fents <> 0 then
        v_issue_pm := round((v_cloth + b.cloth + v_bill + b.bill - v_claim_amount)
                            / (v_out_m + b.good_m + b.rejected_m + b.fents), 6);
    end if;

    -- the lots: PL- or PK- for the good output, "-B" for the rejected, "-F" for the fents
    v_creates := array['pr:' || v_id];
    foreach v_name in array array['good', 'rejected', 'fents'] loop
        continue when (v_qty ->> v_name)::numeric = 0;
        v_grade := case v_name when 'good' then 'A' when 'rejected' then 'B' else 'Fent' end;
        v_lot_kind := case when v_name = 'fents' then 'fent' when v_unit = 'm' then 'printed' else 'packed' end;
        select value into v_kept from jsonb_array_elements(v_given) where value ->> 'grade' = v_grade;
        if v_kept ->> 'id' is null or coalesce(v_kept ->> 'lot_no', '') = '' then
            perform private.block(v_name, 'the lot has no number; save the entry again');
        end if;
        if exists (select 1 from private.processed_lot p
                    where lower(p.lot_no) = lower(v_kept ->> 'lot_no') or p.id = (v_kept ->> 'id')::uuid) then
            perform private.block('good', format('lot %s is already used', v_kept ->> 'lot_no'));
        end if;
        select jsonb_agg(jsonb_build_object(
                   case v_lines -> ((t.value ->> 1)::int - 1) ->> 'stage' when 'Grey' then 'than_id'
                        else 'printed_lot_id' end,
                   v_lines -> ((t.value ->> 1)::int - 1) ->> 'item_id',
                   'meters', private.txt((t.value ->> 2)::numeric)) order by t.n),
               (array_agg((t.value ->> 1)::int order by t.n))[1]
          into v_sources, v_first
          from jsonb_array_elements(v_takes) with ordinality t(value, n) where t.value ->> 0 = v_name;
        if v_sources is null then  -- all of it over-receipt
            v_first := v_mine[1];
            v_line := v_lines -> (v_first - 1);
            v_sources := jsonb_build_array(jsonb_build_object(
                case v_line ->> 'stage' when 'Grey' then 'than_id' else 'printed_lot_id' end,
                v_line ->> 'item_id', 'meters', '0'));
        end if;
        v_line := v_lines -> (v_first - 1);
        v_design := (v_issue.data ->> 'design_id')::uuid;
        v_colour := coalesce(v_issue.data ->> 'colour_way', '');
        v_order_id := null;
        if v_line ->> 'stage' = 'Printed' then
            select coalesce(v_design, p.design_id), coalesce(nullif(v_colour, ''), p.colour_way, ''), p.order_id::text
              into v_design, v_colour, v_order_id
              from private.processed_lot p where p.id = (v_line ->> 'item_id')::uuid;
        end if;
        if v_line ->> 'stage' = 'Grey' and v_owner = 'client' then
            select x.data ->> 'order_id' into v_order_id
              from public.document than, public.document x, jsonb_array_elements(x.data -> 'beams_in') bm
             where than.id = (v_line ->> 'item_id')::uuid
               and x.doc_type in ('sizing_output', 'client_beams', 'direct_beam') and x.status = 'active'
               and bm.value ->> 'id' = than.data ->> 'beam_id';
        end if;
        v_value := case when v_lot_kind = 'fent' then v_per_m else round(v_per_m * v_per, 6) end;
        v_lots := v_lots || jsonb_build_object('id', v_kept ->> 'id', 'lot_no', v_kept ->> 'lot_no',
            'kind', v_lot_kind, 'quality_id', v_quality, 'design_id', v_design, 'colour_way', v_colour,
            'grade', v_grade, 'owner', v_owner, 'owner_party_id', v_issue.data -> 'owner_party_id',
            'order_id', case when v_owner = 'client' then v_order_id end,
            'quantity', private.txt((v_qty ->> v_name)::numeric),
            'unit', case when v_lot_kind = 'fent' then 'm' else v_unit end,
            'cost_per_unit', private.txt(v_value), 'sources', v_sources);
        v_creates := v_creates || (case v_lot_kind when 'printed' then 'plot:' when 'packed' then 'klot:'
                                   else 'flot:' end || (v_kept ->> 'id'));
    end loop;

    for v_take in select value from jsonb_array_elements(v_takes) loop
        v_line := v_lines -> ((v_take ->> 1)::int - 1);
        v_need := (v_take ->> 2)::numeric;
        v_key := case v_line ->> 'stage' when 'Grey' then 'than_id' else 'printed_lot_id' end;
        v_source := jsonb_build_object(v_key, v_line ->> 'item_id', 'quality_id', v_line ->> 'quality_id',
                                       'grade', v_line ->> 'grade');
        n := n + 1;
        perform private.movement(ctx, n, 'process_receipt', 'at_processor', -v_need, 'm', v_who,
            v_source || jsonb_strip_nulls(jsonb_build_object('processor_party_id', v_issue.party_id,
                'issue_id', v_issue.id, 'input_stage', lower(v_line ->> 'stage'),
                'design_id', v_issue.data ->> 'design_id')));
        if v_take ->> 0 = 'returned' then
            n := n + 1;
            perform private.movement(ctx, n, 'process_receipt',
                case v_line ->> 'stage' when 'Grey' then 'grey_cloth' else 'printed' end, v_need, 'm', v_who,
                v_source);
        end if;
    end loop;
    for v_lot in select value from jsonb_array_elements(v_lots) loop
        n := n + 1;
        perform private.movement(ctx, n, 'process_receipt',
            case v_lot ->> 'kind' when 'fent' then 'fents' else v_lot ->> 'kind' end,
            (v_lot ->> 'quantity')::numeric, v_lot ->> 'unit', v_who,
            jsonb_strip_nulls(jsonb_build_object((v_lot ->> 'kind') || '_lot_id', v_lot ->> 'id',
                'quality_id', v_lot ->> 'quality_id', 'grade', v_lot ->> 'grade',
                'design_id', v_lot ->> 'design_id')));
    end loop;

    v_party := private.need_party(v_issue.party_id::text, null);
    v_due := coalesce(nullif(d ->> 'due_date', '')::date, v_on + v_party.credit_days);
    if v_bill > 0 then
        v_bill_id := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'process_receipt',
            'direction', 'payable', 'party_id', v_party.id,
            'bill_no', coalesce(nullif(btrim(d ->> 'bill_no'), ''), ctx ->> 'source_no'),
            'due_date', v_due, 'total', v_bill));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'process_bill',
            'party_id', v_party.id, 'debit', 0, 'credit', v_bill));
        perform private.apply_advances(ctx, v_party.id, v_bill_id, v_claim_amount);
    end if;

    v_uses := array['issue:' || v_issue.id];
    if v_close then  -- the loss and the cost count the earlier receipts, so they cannot change under it
        v_uses := v_uses || b.tokens;
    end if;
    return private.result(
        jsonb_strip_nulls(jsonb_build_object('debit_note_id', d -> 'debit_note_id',
                                             'debit_note_no', d -> 'debit_note_no'))
        || jsonb_build_object('date', ctx ->> 'date', 'issue_id', v_issue.id, 'party_id', v_party.id,
            'process_type_id', v_issue.data -> 'process_type_id', 'design_id', v_issue.data -> 'design_id',
            'colour_way', coalesce(v_issue.data ->> 'colour_way', ''), 'quality_id', v_quality, 'owner', v_owner,
            'owner_party_id', v_issue.data -> 'owner_party_id', 'packing_spec_id', v_spec.id,
            'output_unit', v_unit, 'good', private.txt((v_qty ->> 'good')::numeric),
            'rejected', private.txt((v_qty ->> 'rejected')::numeric), 'returned', private.txt(v_returned),
            'fents', private.txt((v_qty ->> 'fents')::numeric), 'close', v_close, 'claim_loss', v_claim,
            'claim_amount', private.txt(v_claim_amount), 'bill', private.txt(v_bill),
            'expected_bill', private.txt(v_expected), 'bill_no', btrim(coalesce(d ->> 'bill_no', '')),
            'due_date', v_due, 'notes', btrim(coalesce(d ->> 'notes', '')), 'meters_sent', private.txt(v_sent),
            'received_before', private.txt(b.received), 'still_before', private.txt(v_still))
        || jsonb_build_object('good_m', private.txt((v_m ->> 'good')::numeric),
            'rejected_m', private.txt((v_m ->> 'rejected')::numeric),
            'meters_used', case when v_unit <> 'm' then
                private.txt((v_m ->> 'good')::numeric + (v_m ->> 'rejected')::numeric) end,
            'received_total', private.txt(v_consumed), 'loss', private.txt(v_loss),
            'loss_pct', private.txt(v_loss_pct), 'cloth_cost', private.txt(v_cloth),
            'charge', private.txt(v_charge), 'cost_per_meter', private.txt(v_per_m),
            'cost_per_unit', private.txt(v_per_m * v_per), 'issue_cost_per_meter', private.txt(v_issue_pm),
            'issue_cost_per_unit', private.txt(v_issue_pm * v_per), 'lots', v_lots),
        v_party.id, v_uses, v_creates);
end $$;

revoke all on function private.doc_process_receipt(jsonb, jsonb) from public, anon, authenticated;

update public.app_setting set value = value || '["cost_per_unit"]'::jsonb
 where key = 'cost_fields' and not value ? 'cost_per_unit';
update public.app_setting set value = value || '["cost_per_meter", "cloth_cost", "charge",
    "issue_cost_per_unit", "issue_cost_per_meter"]'::jsonb
 where key = 'cost_fields' and not value ? 'cloth_cost';

-- over-receipt above the allowance waits for the Owner (PF-19, CC-25)
create or replace function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select case p_type
        when 'advance' then private.large_advance((d ->> 'amount')::numeric)
        when 'pay_worker' then private.large_advance((d ->> 'new_advance')::numeric)
        when 'process_receipt' then private.over_receipt((d ->> 'received_total')::numeric,
                                                         (d ->> 'still_before')::numeric)
    end
$$;

-- the whole list, as domain/features.py has it
create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_yarn_return' then 'job_work'
        when 'process_issue' then 'processing'
        when 'process_receipt' then 'processing'
        when 'client_beams' then 'job_work'
        when 'direct_beam' then 'direct_beam_receipt'
        when 'waste_sale' then 'legacy_waste_sale'
        when 'earning_adjustment' then 'contract_pay'
        when 'attendance' then 'attendance_register'
        when 'contract_sheet' then 'contract_pay'
    end
$$;

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'process_receipt' then 'processing.process_receipt'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'process_receipt' then return private.doc_process_receipt(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)', $a$p_type <> 'sizing_output'$a$,
         $b$p_type not in ('sizing_output', 'process_receipt')$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
