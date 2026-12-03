-- Orders can be marked as paid on Etsy, in cash, or other (set by hand in the dashboard).
alter table public.orders drop constraint orders_payment_method_check;
alter table public.orders add constraint orders_payment_method_check check (payment_method = any (array['zelle','venmo','paypal','pickup','card','etsy','cash','other']));
