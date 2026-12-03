-- Sign-up thank-you code (WELCOME10) moved out of public settings: only shown after joining the list.
alter table public.private_settings add column if not exists signup_offer_code text not null default '';
update public.private_settings p set signup_offer_code = s.signup_offer_code from public.settings s where p.id = 1 and s.id = 1 and coalesce(s.signup_offer_code,'') <> '' and p.signup_offer_code = '';
create or replace function public.join_list(p_email text, p_source text default '')
returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_email text := lower(trim(coalesce(p_email, '')));
begin
  if v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' or length(v_email) > 200 then raise exception 'Please check your email address'; end if;
  if not exists (select 1 from public.subscribers where lower(email) = v_email) then
    insert into public.subscribers (email, source) values (v_email, left(coalesce(p_source, ''), 40));
  end if;
  return jsonb_build_object('code', (select signup_offer_code from public.private_settings where id = 1));
end $$;
revoke all on function public.join_list(text, text) from public;
grant execute on function public.join_list(text, text) to anon, authenticated;
-- After the new site code is live: update public.settings set signup_offer_code = '' where id = 1;
