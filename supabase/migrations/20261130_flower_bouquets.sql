-- 2026-11-30: add the Rose Bouquet ($50) and Daisy Bouquet ($30) to Pipe Cleaner Flowers.
-- stock null = made to order. Option "photo" numbers are 1-based positions in [image_url, ...images].
insert into public.products
  (name, description, price_cents, image_url, images, stock, active, sort_order, featured, category_id, options, allow_pickup, allow_shipping, ships_by)
values
(
  'Rose Bouquet (6 Roses)',
  E'A bouquet of 6 handmade pipe cleaner roses that never wilt, wrapped and tied with a bow. Pick any rose color you like and the wrapping paper color.\n\n🌹 What you get\n- 6 roses in the color of your choice\n- Wrapped in light pink, light blue, or white paper\n- Want mixed colors? Choose "Mixed" and tell me the colors in the order notes\n\n🎁 Great For\n- Birthdays, anniversaries, Valentine''s Day, graduations, and Mother''s Day\n- A forever bouquet for someone who has everything\n\n💐 Why You''ll Love It\n- No water, no wilting, lasts year-round\n- Handmade with care, so each bouquet is a little bit unique',
  5000,
  'assets/photos/flower-bouquet-red-roses.jpg',
  array[]::text[],
  null, true, 14, false,
  '7605175b-a9eb-4c1a-8132-c21552e66539',
  '[
    {"name":"Rose color","values":[
      {"label":"Red","price_delta_cents":0},{"label":"Dark Red","price_delta_cents":0},{"label":"Burgundy","price_delta_cents":0},
      {"label":"Pink","price_delta_cents":0},{"label":"Light Pink","price_delta_cents":0},{"label":"Hot Pink","price_delta_cents":0},
      {"label":"Peach","price_delta_cents":0},{"label":"Orange","price_delta_cents":0},{"label":"Yellow","price_delta_cents":0},
      {"label":"White","price_delta_cents":0},{"label":"Cream","price_delta_cents":0},{"label":"Lavender","price_delta_cents":0},
      {"label":"Purple","price_delta_cents":0},{"label":"Light Blue","price_delta_cents":0},{"label":"Blue","price_delta_cents":0},
      {"label":"Green","price_delta_cents":0},{"label":"Mixed (tell me in the order notes)","price_delta_cents":0}]},
    {"name":"Wrapping paper","values":[
      {"label":"Light Pink","price_delta_cents":0},{"label":"Light Blue","price_delta_cents":0},{"label":"White","price_delta_cents":0}]}
  ]'::jsonb,
  true, true, ''
),
(
  'Daisy Bouquet (4 Daisies)',
  E'A sweet little bouquet of 4 handmade pipe cleaner daisies that never wilt, wrapped and tied with a bow. Pick your daisy color (see the color chart photo) and the wrapping paper color.\n\n🌼 What you get\n- 4 daisies in the color of your choice\n- Wrapped in light pink, light blue, or white paper\n- Want mixed colors? Choose "Mixed" and tell me the colors in the order notes\n\n🎁 Great For\n- Teacher appreciation, best friend, or "just because" gifts\n- Birthdays, graduations, and Mother''s Day\n\n💐 Why You''ll Love It\n- No water, no wilting, lasts year-round\n- Handmade with care, so each bouquet is a little bit unique',
  3000,
  'assets/photos/flower-bouquet-pink-red.jpg',
  array['assets/photos/flower-bouquet-burgundy-sunflower.jpg','https://i.etsystatic.com/51191243/r/il/b63afd/7542863058/il_fullxfull.7542863058_89jh.jpg'],
  null, true, 15, false,
  '7605175b-a9eb-4c1a-8132-c21552e66539',
  '[
    {"name":"Daisy color","values":[
      {"label":"#1 - Orange","photo":3,"price_delta_cents":0},{"label":"#2 - Dark Blue","photo":3,"price_delta_cents":0},
      {"label":"#3 - Red","photo":3,"price_delta_cents":0},{"label":"#4 - Dark Orange","photo":3,"price_delta_cents":0},
      {"label":"#5 - Light Pink","photo":3,"price_delta_cents":0},{"label":"#6 - Burgundy","photo":3,"price_delta_cents":0},
      {"label":"#7 - White","photo":3,"price_delta_cents":0},{"label":"#8 - Off Pink","photo":3,"price_delta_cents":0},
      {"label":"#9 - Dark Red","photo":3,"price_delta_cents":0},{"label":"#10 - Light Purple","photo":3,"price_delta_cents":0},
      {"label":"#11 - Green","photo":3,"price_delta_cents":0},{"label":"#12 - Light Blue","photo":3,"price_delta_cents":0},
      {"label":"Mixed (tell me in the order notes)","price_delta_cents":0}]},
    {"name":"Wrapping paper","values":[
      {"label":"Light Pink","price_delta_cents":0},{"label":"Light Blue","price_delta_cents":0},{"label":"White","price_delta_cents":0}]}
  ]'::jsonb,
  true, true, ''
)
returning id, name, price_cents;

-- Flower section picture: the red roses photo (was flower-bouquet-pink-red.jpg).
update public.categories set image_url = 'assets/photos/flower-bouquet-red-roses.jpg' where id = '7605175b-a9eb-4c1a-8132-c21552e66539';

-- Rose Bouquet: price $40, mention the 2 leaves.
update public.products set price_cents=4000,
 description = replace(description, E'- 6 roses in the color of your choice\n', E'- 6 roses in the color of your choice\n- 2 leaves at the top, one in the left corner and one in the right corner\n')
where id='0869017b-3e0e-43a0-acba-35bde66c3151';

-- Rose Bouquet photos: new red garden photo (main) + lavender garden photo; Lavender option shows photo 2, Red/Dark Red photo 1. Flower section uses the new red photo.
update products set image_url='assets/photos/flower-bouquet-red-roses-garden.jpg',
 images=array['assets/photos/flower-bouquet-lavender-roses-garden.jpg'],
 options = jsonb_set(options, '{0,values}', (select jsonb_agg(case when v->>'label'='Lavender' then v || '{"photo":2}'::jsonb when v->>'label' in ('Red','Dark Red') then v || '{"photo":1}'::jsonb else v end order by ord) from jsonb_array_elements(options->0->'values') with ordinality t(v,ord)))
where id='0869017b-3e0e-43a0-acba-35bde66c3151';
update categories set image_url='assets/photos/flower-bouquet-red-roses-garden.jpg' where id='7605175b-a9eb-4c1a-8132-c21552e66539';

-- Daisy Bouquet: burgundy garden photo (main) + pink garden photo + color chart; mention 4 small daisies + 2 leaves. Flower section uses the burgundy daisy photo.
update products set image_url='assets/photos/flower-bouquet-burgundy-daisies-garden.jpg',
 images=array['assets/photos/flower-bouquet-pink-daisies-garden.jpg','https://i.etsystatic.com/51191243/r/il/b63afd/7542863058/il_fullxfull.7542863058_89jh.jpg'],
 description = replace(description, E'- 4 daisies in the color of your choice\n', E'- 4 daisies in the color of your choice\n- 4 small white daisies and 2 leaves\n')
where id='cfb824a6-6e04-4f2d-937e-f70fba30793b';
update categories set image_url='assets/photos/flower-bouquet-burgundy-daisies-garden.jpg' where id='7605175b-a9eb-4c1a-8132-c21552e66539';
-- User changed her mind: flower section stays on the red roses garden photo.
update categories set image_url='assets/photos/flower-bouquet-red-roses-garden.jpg' where id='7605175b-a9eb-4c1a-8132-c21552e66539';

-- Pipe Cleaner Flower Pot: made to order (was sold out, stock 0).
update products set stock=null where id='ff4dce13-2ccf-4bd2-a68d-fc1ad0ae6e9a';

-- Daisy Flower Frame ($35), id 6f69278d-7c34-414f-9e93-33dad405cd7d. Created hidden (active=false) until its main photo is added.
-- Options: Daisy color #1-#12 (photo 2 = color chart), Handwritten note Yes (checkout notes, up to 15 words) / No note.
update products set image_url='assets/photos/daisy-flower-frame-yellow.jpg', active=true where id='6f69278d-7c34-414f-9e93-33dad405cd7d';

-- Pattern prices: Gengie, Baby Egg (Togepi), Poli, Jiggly no-sew patterns now $3.
update products set price_cents=300 where digital and name in ('Gengie No Sew Pattern (PDF)','Baby Egg No Sew Pattern (PDF)','Poli Swirly Tadpole Pattern (PDF)','Jiggly Pink Puff No Sew Pattern (PDF)');

-- Pattern listings split from the Pokemon bundle (pages 9-12 Azurill, 17-21 Spheal), $3, hidden until the PDFs are uploaded in the dashboard:
-- f675ff4e-90ee-4d7f-8ab9-d1c929899095 'Blue Bouncy Mouse Pattern (PDF)' (Azurill), 7951d4c3-5966-414f-af1a-542db81541d9 'Chubby Ice Seal Pattern (PDF)' (Spheal).
-- The PDFs are in the owner's Google Drive (Azurill-hookedbyceleste.pdf, Spheal-hookedbyceleste.pdf), not in this public repo.
-- PDFs uploaded to pattern-files (patterns/azurill-hookedbyceleste.pdf, patterns/spheal-hookedbyceleste.pdf) via a one-off edge function
-- "tmp-pattern-upload", which was then redeployed as a do-nothing stub (can be deleted in the Supabase dashboard). Listings switched on:
update products set file_path='patterns/azurill-hookedbyceleste.pdf', active=true where id='f675ff4e-90ee-4d7f-8ab9-d1c929899095';
update products set file_path='patterns/spheal-hookedbyceleste.pdf', active=true where id='7951d4c3-5966-414f-af1a-542db81541d9';

-- Azurill/Spheal pattern listings: real photos first, pattern cover page second.
update products set image_url='assets/photos/pattern-azurill-photo.jpg', images=array['assets/photos/pattern-azurill-cover.jpg'] where id='f675ff4e-90ee-4d7f-8ab9-d1c929899095';
update products set image_url='assets/photos/pattern-spheal-photo.jpg', images=array['assets/photos/pattern-spheal-cover.jpg'] where id='7951d4c3-5966-414f-af1a-542db81541d9';
-- Daisy Flower Frame: only the frame photo (color chart removed).
update products set images=array[]::text[],
 options = jsonb_set(options, '{0,values}', (select jsonb_agg(v - 'photo' order by ord) from jsonb_array_elements(options->0->'values') with ordinality t(v,ord))),
 description = replace(description, ' (see the color chart photo)', '')
where id='6f69278d-7c34-414f-9e93-33dad405cd7d';
