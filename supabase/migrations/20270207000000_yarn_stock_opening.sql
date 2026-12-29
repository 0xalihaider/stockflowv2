-- BUG-09: Yarn Stock shows Opening Stock in its own column; it takes Field Visibility like the others.

insert into public.field_def (key, required, has_default, flag, system) values
    ('yarn_stock.opening', false, false, null, false);
