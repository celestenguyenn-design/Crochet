-- 2026-12-21: the owner doesn't charge tax on local pickups (she pays that tax herself on the return;
-- the dashboard Sales tax report still counts pickup sales as NY taxable).
alter table public.settings add column if not exists tax_on_pickup boolean not null default true;
update public.settings set tax_on_pickup = false where id = 1;
do $p$
declare d text := pg_get_functiondef('public.place_order(text,text,text,text,text,jsonb,text,text,jsonb,boolean,uuid)'::regprocedure); o text := d;
begin
  if position('tax_on_pickup' in d) > 0 then return; end if;
  d := replace(d, 'if v_fulfill = ''pickup'' then
      v_tax_county := v_s.tax_pickup_county;', 'if v_fulfill = ''pickup'' and coalesce(v_s.tax_on_pickup, true) then
      v_tax_county := v_s.tax_pickup_county;');
  if d = o then raise exception 'pickup patch failed'; end if;
  execute d;
end
$p$;
