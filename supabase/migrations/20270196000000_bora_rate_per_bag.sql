-- Bora Entry: Rate per Bag is another way to type the price on the PC. The server still receives rate_per_10 only;
-- this row lets a Field Visibility rule name the column. It is revealed by (and so hidden with) the price.
insert into public.field_def (key, required, has_default, flag, system) values
    ('bora_entry.rate_per_bag', false, false, null, false);

update public.field_def set reveals = reveals || '{bora_entry.rate_per_bag}'::text[]
 where key = 'bora_entry.rate_per_10';

update public.field_def set reveals = reveals || '{bora_entry.rate_per_bag}'::text[]
 where key = 'bora_entry.amount';
