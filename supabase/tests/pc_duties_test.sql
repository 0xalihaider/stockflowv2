-- P3-14 (SYNC-23): the server enforces "always"; "while offline" can only be checked on the PC. Rolled back.
begin;
do $$
begin
    update public.app_setting set value = '{"sales_invoice": "A"}' where key = 'pc_duties';
    assert private.pc_duty_refusal('sales_invoice', 'B') is null, 'the default mode refused an upload';
    update public.app_setting set value = '"off"' where key = 'pc_duties_mode';
    assert private.pc_duty_refusal('sales_invoice', 'B') is null;
    update public.app_setting set value = '"always"' where key = 'pc_duties_mode';
    assert private.pc_duty_refusal('sales_invoice', 'B') like '%PC A only%';
    assert private.pc_duty_refusal('sales_invoice', null) like '%PC A only%';
    assert private.pc_duty_refusal('sales_invoice', 'A') is null;
    assert private.pc_duty_refusal('bora_entry', 'B') is null;
    raise notice 'PC duty checks passed';
end $$;
rollback;
