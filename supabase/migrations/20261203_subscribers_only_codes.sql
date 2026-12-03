-- Discount codes that only work for people on the email list (e.g. WELCOME10, the sign-up thank-you code).
-- The checkout email must match an email in subscribers.
alter table public.discount_codes add column if not exists subscribers_only boolean not null default false;
update public.discount_codes set subscribers_only = true where code = 'WELCOME10';

do $patch$
declare d text := pg_get_functiondef('public.place_order(text,text,text,text,text,jsonb,text,text,jsonb,boolean,uuid)'::regprocedure); o text;
begin
  if position('subscribers_only' in d) > 0 then return; end if;  -- already patched
  o := d;
  d := replace(d, '      raise exception ''Code % is for first orders only — thanks for coming back! 💕'', v_code.code;
    end if;',
    '      raise exception ''Code % is for first orders only — thanks for coming back! 💕'', v_code.code;
    end if;
    if v_code.subscribers_only and not exists (select 1 from public.subscribers where lower(email) = lower(trim(p_email))) then
      raise exception ''Code % is a thank-you for joining my email list 💌 Sign up at the bottom of any page with this same email, then try again.'', v_code.code;
    end if;');
  if d = o then raise exception 'subscribers_only patch failed'; end if;
  execute d;
end
$patch$;
