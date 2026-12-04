-- Allow the SpriteCook picture backgrounds (winter / crochet / clouds) in settings.bg_style.
alter table settings drop constraint settings_bg_style_check;
alter table settings add constraint settings_bg_style_check check (bg_style = any (array['classic','easy','blush','cream','lavender','dots','picnic','mint','peach','butter','sky','oatmeal','winter','crochet','clouds']));
