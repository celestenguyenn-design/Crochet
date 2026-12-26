-- Run only when Celeste says "publish": shows the imported Etsy + Facebook reviews and moves them up the homepage.
update public.reviews set visible = true where source = 'Etsy' or (source = 'Facebook Marketplace' and sort_order < 200); -- 200 = review doesn't say it's handmade, waiting for her OK
update public.settings set home_sections = (
  select jsonb_agg(sec order by pos) from (
    select case when e->>'type' = 'image_banner'
        then jsonb_set(e, '{settings}', (e->'settings') || '{"note":"153 of 154 Etsy reviews are 5 stars","note_link":"https://www.etsy.com/shop/HookedByCeleste"}'::jsonb)
        else e end as sec,
      -- "Happy Customers" goes right after "Shop my favorites"
      case when e->>'id' = 's5' then (select o2 + 0.5 from jsonb_array_elements(home_sections) with ordinality x(e2, o2) where e2->>'id' = 's2') else o end as pos
    from jsonb_array_elements(home_sections) with ordinality t(e, o)) q)
where id = 1;
