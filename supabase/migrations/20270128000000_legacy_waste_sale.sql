-- P6R-19 (BR-42, BR-43, ADR-0004 §3): Waste Sale is behind legacy_waste_sale. Off: the guard of PF-02 refuses a new
-- or edited WS-; a cancel only updates the row, so a saved one can still be undone. Same map as domain/features.py.
create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_beams' then 'job_work'
        when 'waste_sale' then 'legacy_waste_sale'
    end
$$;
