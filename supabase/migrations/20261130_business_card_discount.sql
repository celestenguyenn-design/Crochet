-- Business-card discount code: 10% off, any order on the website, unlimited uses, no expiry.
insert into discount_codes (code, percent_off, min_subtotal_cents, active, first_order_only)
values ('HOOKED10', 10, 0, true, false)
on conflict do nothing;
