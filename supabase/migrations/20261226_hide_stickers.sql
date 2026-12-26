-- Run when Celeste says "publish": takes the 5 digital sticker packs off the site. Hidden, not deleted (no orders ever had one).
update public.products set active = false where category_id = (select id from public.categories where slug = 'stickers');
update public.categories set show_in_menu = false where slug = 'stickers';
