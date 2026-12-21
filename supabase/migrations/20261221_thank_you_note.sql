-- Owner's personal thank-you note, shown to buyers once they have paid (order page + card-order email).
alter table public.settings add column if not exists thank_you_note text not null default '';

-- Past-customers-only discount codes + the private code shown under the thank-you note.
alter table public.discount_codes add column if not exists past_buyers_only boolean not null default false;
alter table public.private_settings add column if not exists thank_you_code text not null default '';

-- place_order was patched in place (applied 2026-12-21 via migration "past_buyers_only_discount"):
-- right before the subscribers_only check it now has
--     if v_code.past_buyers_only and not exists (
--       select 1 from public.orders where lower(email) = lower(trim(p_email)) and payment_status = 'paid' and status <> 'cancelled') then
--       raise exception 'Code % is a thank-you for past customers 💕 Please use the same email you used for your earlier order.', v_code.code;
--     end if;
-- lookup_order also returns 'thank_you_code' (private_settings.thank_you_code) once an order is paid in full.
-- The code row itself (THANKYOU10, 10%, past_buyers_only) was added from the dashboard side, not here.
