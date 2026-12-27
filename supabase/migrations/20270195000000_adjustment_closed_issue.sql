-- PRD Part 7 §3.1, INV-R10: no stock adjustment at the processor on a closed issue: it would leave cloth there.
-- Closed as the app shows it (services/ops/receipt.py issue_status): a receipt closed it, or all that was sent has come
-- back. A trigger on the movement, so a new entry, an edit and a direct call are all covered; a cancel posts only
-- reversals (reverses_id set) and stays allowed. Keep in step with services/ops/inventory.py StockAdjustment.

create function private.adjustment_on_closed_issue() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_issue public.document;
begin
    select * into v_issue from public.document where id = new.issue_id;
    if exists (
        select 1 from public.document r
         where r.doc_type = 'process_receipt' and r.status = 'active' and r.data ->> 'issue_id' = new.issue_id::text
        having bool_or(r.data ->> 'close' = 'true')
            or sum((r.data ->> 'received_total')::numeric) >= (v_issue.data ->> 'meters')::numeric
    ) then
        perform private.block('issue_id', v_issue.doc_no || ' is closed; cancel the receipt that closed it first');
    end if;
    return new;
end $$;

create trigger adjustment_on_closed_issue before insert on public.stock_movement
for each row when (new.place = 'at_processor' and new.source_type = 'adjustment' and new.reverses_id is null)
execute function private.adjustment_on_closed_issue();
