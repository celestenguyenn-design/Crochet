-- Run when Celeste says "publish": the four perk boxes become one small line right under the banner.
update public.settings set home_sections = (
  select jsonb_agg(case when e->>'id' = 'perk1' then jsonb_set(e, '{settings,size}', '"slim"') else e end
    order by case when e->>'id' = 'perk1' then 1.5 else o end)
  from jsonb_array_elements(home_sections) with ordinality t(e, o)) where id = 1;
