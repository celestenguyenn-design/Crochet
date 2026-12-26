-- Run when Celeste says "publish": "Shop my favorites" becomes "Best Sellers" with the four she picked:
-- Kissing Bears, Orange Dragon, Leafy Fox, Brown Fox.
-- Before: featured = Leafy Fox, Pink Ribbon Fox, Package Panda, Orange Dragon; sort_order = Bears 1, Dragon 0, Leafy Fox -1.
update public.products p set featured = false where featured;
update public.products p set featured = true, sort_order = v.pos
  from (values ('81670e67-155b-48b0-aac3-1ac99442db28'::uuid, -5), ('0ee0b062-a78f-4b73-bf38-4a9945496b0d'::uuid, -4), ('4c4402f1-ac51-43c3-9ae2-743e96052616'::uuid, -3), ('94a62516-c335-4d9e-b66b-8d5a0090f3fb'::uuid, -2)) v(id, pos) where p.id = v.id;
update public.settings set home_sections = (select jsonb_agg(case when e->>'id' = 's2' then jsonb_set(e, '{settings,title}', '"Best Sellers"') else e end order by o)
  from jsonb_array_elements(home_sections) with ordinality t(e, o)) where id = 1;
