-- Twinkling Christmas lights strung across the header (Dashboard → Settings).
alter table settings add column if not exists header_lights boolean not null default false;
