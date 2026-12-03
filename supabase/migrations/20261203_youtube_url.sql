-- YouTube channel link shown with the Instagram/TikTok icons.
alter table settings add column if not exists youtube_url text not null default '';
