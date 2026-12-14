-- Holiday mascot picker (dashboard Settings → Holiday mascot). Replaces the old logo_santa checkbox
-- (kept and synced so older cached pages still show the Santa logo at Christmas).
alter table public.settings add column if not exists holiday_mascot text not null default '';
update public.settings set holiday_mascot = 'christmas' where logo_santa and holiday_mascot = '';
