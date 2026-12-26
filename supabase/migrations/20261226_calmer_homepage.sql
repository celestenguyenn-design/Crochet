-- Run when Celeste says "publish": calmer homepage. Old look: backups/calmer-before-2026-12-26.json
update public.settings set cursor_style = 'off', cursor_sparkles = false, pointer_style = 'off', holiday_mascot = '', logo_santa = false,
  home_sections = (select jsonb_agg(case e->>'type'
    when 'image_banner' then jsonb_set(e, '{settings,mascot}', '"hide"')
    when 'scenes' then jsonb_set(e, '{settings}', (e->'settings') || '{"photo1":"assets/photos/thumbs/make-crochet.jpg","photo2":"assets/photos/thumbs/make-flowers.jpg","photo3":"assets/photos/thumbs/make-clay.jpg","cap1":"Crochet","cap2":"Flowers","cap3":"Clay","cap4":""}')
    -- The phones-only photo row showed the same three categories a second time.
    when 'showcase' then jsonb_set(e, '{enabled}', 'false')
    else e end order by o) from jsonb_array_elements(home_sections) with ordinality t(e, o))
where id = 1;
