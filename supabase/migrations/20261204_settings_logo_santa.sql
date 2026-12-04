-- Santa hat on the animated header logo for the holidays (Dashboard → Settings).
alter table settings add column if not exists logo_santa boolean not null default false;
