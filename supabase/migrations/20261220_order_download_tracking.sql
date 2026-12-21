-- Track whether a pattern buyer opened their download page / tapped Download (shown in the dashboard).
alter table public.orders
  add column if not exists dl_page_at timestamptz,
  add column if not exists downloaded_at timestamptz,
  add column if not exists last_downloaded_at timestamptz,
  add column if not exists download_count int not null default 0;
comment on column public.orders.dl_page_at is 'First time the buyer opened their order page and got download links';
comment on column public.orders.downloaded_at is 'First time the buyer tapped Download';
