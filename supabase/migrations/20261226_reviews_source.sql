-- Reviews brought over from Etsy / Facebook Marketplace.
alter table public.reviews
  add column if not exists source text,            -- 'Etsy', 'Facebook Marketplace'; null = left on this website
  add column if not exists reviewed_on date,       -- when the customer originally wrote it
  add column if not exists product_id uuid references public.products(id) on delete set null,
  add column if not exists product_sort integer not null default 100;  -- lower = shown first on the product page
create index if not exists reviews_product_id_idx on public.reviews(product_id);
