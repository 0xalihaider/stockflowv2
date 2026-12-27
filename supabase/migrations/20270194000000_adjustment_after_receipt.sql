-- BUG-13 (PRD Part 4 §4.6; BR-06, INV-R10): an At processor stock adjustment cannot be edited or cancelled once cloth
-- was received on that issue after it: cloth would appear at the processor again. Cancel the receipt first.
-- A trigger, because an edit and a cancel in sf_save_document both set the old version aside with this update, and its
-- handler turns the exception into a 'rejected' result, so nothing of the change is kept.
-- "After" is by posting order (change_id), taken under the posting lock. A close that took nothing posts no movement;
-- its entry time is used. Keep in step with services/ops/receipt.py later_receipts.

create function private.adjustment_after_receipt() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_first bigint;
    v_later text;
begin
    select min(change_id) into v_first from public.stock_movement where source_id = old.id;
    select string_agg(r.doc_no, ', ' order by r.doc_no) into v_later
      from public.document r
     where r.doc_type = 'process_receipt' and r.status = 'active' and r.data ->> 'issue_id' = old.data ->> 'issue_id'
       and coalesce((select min(change_id) from public.stock_movement m where m.source_id = r.id) > v_first,
                    r.created_at > old.created_at);
    if v_later is not null then
        perform private.block('entry', 'cannot change: already used by ' || v_later || '; cancel that receipt first');
    end if;
    return new;
end $$;

create trigger adjustment_after_receipt before update of status on public.document
for each row when (old.doc_type = 'stock_adjustment' and old.data ->> 'place' = 'at_processor'
                   and old.status = 'active' and new.status = 'cancelled')
execute function private.adjustment_after_receipt();
