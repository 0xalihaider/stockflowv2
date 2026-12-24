-- IV-20 (INV-R4): the server's beam check did not know Opening Beams and reported each as stock without a beam.
do $$
declare
    v_src text := pg_get_functiondef('private.check_beam_length()'::regprocedure);
    v_old text := $a$'client_beams'$a$;
begin
    if position(v_old in v_src) = 0 or position('opening_beams' in v_src) > 0 then
        raise exception 'private.check_beam_length is not as expected';
    end if;
    execute replace(v_src, v_old, $b$'client_beams', 'opening_beams'$b$);
end $$;
