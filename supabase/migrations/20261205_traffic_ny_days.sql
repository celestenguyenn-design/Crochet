-- Group traffic by New York calendar days (was UTC, so evening visits landed on the next day).
-- 'day' is returned as local noon text ("YYYY-MM-DDT12:00:00") so browsers show the right date.
create or replace function public.traffic_summary(p_days integer default 30)
 returns jsonb
 language plpgsql
 stable security definer
 set search_path to ''
as $function$
declare
  tz text := 'America/New_York';
  since timestamptz := now() - make_interval(days => greatest(1, least(p_days, 365)));
  today_start timestamptz := date_trunc('day', now() at time zone tz) at time zone tz;
begin
  if not public.is_admin() then raise exception 'not allowed'; end if;
  return jsonb_build_object(
    'views', (select count(*) from public.page_views where created_at >= since),
    'visitors', (select count(distinct visitor) from public.page_views where created_at >= since and visitor <> ''),
    'today_views', (select count(*) from public.page_views where created_at >= today_start),
    'today_visitors', (select count(distinct visitor) from public.page_views where created_at >= today_start and visitor <> ''),
    'daily', (select coalesce(jsonb_agg(jsonb_build_object('day', to_char(g.d, 'YYYY-MM-DD') || 'T12:00:00', 'views', coalesce(v.n_views, 0), 'visitors', coalesce(v.n_visitors, 0)) order by g.d), '[]')
              from generate_series((since at time zone tz)::date, (now() at time zone tz)::date, interval '1 day') as g(d)
              left join (select (created_at at time zone tz)::date as dd, count(*) as n_views, count(distinct visitor) as n_visitors
                         from public.page_views where created_at >= since group by 1) v on v.dd = g.d::date),
    'pages', (select coalesce(jsonb_agg(x order by x.views desc), '[]') from (
              select path, count(*) as views from public.page_views where created_at >= since group by path order by 2 desc limit 15) x),
    'sources', (select coalesce(jsonb_agg(x order by x.views desc), '[]') from (
              select source, count(*) as views, count(distinct visitor) as visitors from public.page_views where created_at >= since group by source order by 2 desc limit 12) x),
    'devices', (select coalesce(jsonb_agg(x), '[]') from (
              select device, count(distinct visitor) as visitors from public.page_views where created_at >= since and device <> '' group by device) x)
  );
end;
$function$;
