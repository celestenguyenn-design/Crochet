-- 2026-12-01: personalization boxes (free-text product options, e.g. initials).
-- products.options may now contain {"name":"Initials","type":"text","required":true,"max":20,"placeholder":"…","hint":"…","values":[]}.
-- place_order was patched in place (anchor: the "values = 0 then continue" line) so text options are trimmed,
-- length-capped (max, default 40, at most 200), required when "required" is true, saved in order_items.options,
-- and shown in the item name as "Name: value". The patch, as applied:
do $do$
declare d text; old text := $o$      if jsonb_array_length(coalesce(v_opt->'values','[]'::jsonb)) = 0 then continue; end if;$o$;
new text := $n$      if v_opt->>'type' = 'text' then  -- personalization box (e.g. initials): free text, saved with the item
        v_val := left(regexp_replace(trim(coalesce(v_chosen->>(v_opt->>'name'), '')), '\s+', ' ', 'g'),
                      greatest(1, least(coalesce((v_opt->>'max')::int, 40), 200)));
        if v_val = '' then
          if coalesce((v_opt->>'required')::boolean, false) then
            raise exception 'Please fill in "%" for "%"', v_opt->>'name', v_product.name;
          end if;
          continue;
        end if;
        v_clean := v_clean || jsonb_build_object(v_opt->>'name', v_val);
        v_labels := v_labels || case when v_labels = '' then '' else ', ' end || (v_opt->>'name') || ': ' || v_val;
        continue;
      end if;
      if jsonb_array_length(coalesce(v_opt->'values','[]'::jsonb)) = 0 then continue; end if;$n$;
begin
  select pg_get_functiondef(p.oid) into d from pg_proc p join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.proname = 'place_order';
  if position('personalization box' in d) > 0 then return; end if;
  if position(old in d) = 0 then raise exception 'place_order: anchor not found'; end if;
  execute replace(d, old, new);
end $do$;

-- 2026-12-01 (traffic cleanup): automated test-browser bursts (4+ views in under 2 minutes, all "direct")
-- were moved out of page_views into public.page_views_removed (RLS on, no policies, admin-only via SQL).
-- 172 views / 21 visitors. Undo with: insert into page_views select <page_views columns> from page_views_removed;
-- From now on common.js skips navigator.webdriver / headless / bot user agents, and ?owner=1 marks a browser as the owner's.
-- 2026-12-01 (traffic cleanup, round 2): another 144 views / ~90 visitors moved to page_views_removed (reason column says why):
-- automated test loops (a new "direct"/"google" visitor every few seconds on the same device), page pairs 1-3 s apart,
-- Claude's own site checks on 2026-12-01, and the owner's phone (visitor 2odej6lao87mwybsmja, before the dashboard was set up on it).
-- After cleanup: 124 views from ~77 visitors (Nov 26 - Dec 1).
