-- Run when Celeste says "publish": puts "Happy Customers" back near the bottom, right after Instagram.
update public.settings set home_sections = (
  select jsonb_agg(e order by case when e->>'id' = 's5'
    then (select o2 + 0.5 from jsonb_array_elements(home_sections) with ordinality x(e2, o2) where e2->>'id' = 'sig') else o end)
  from jsonb_array_elements(home_sections) with ordinality t(e, o)) where id = 1;
