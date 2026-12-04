-- Custom animated mouse pointer ('panda' or 'off'), picked in Dashboard → Settings.
alter table settings add column if not exists pointer_style text not null default 'off';
