-- What a card (Stripe) customer actually paid with, e.g. "Apple Pay (Visa ••4242)", "Cash App Pay", "Klarna".
-- Filled in by the card-pay edge function when Stripe confirms the payment.
alter table public.orders add column if not exists paid_with text;
