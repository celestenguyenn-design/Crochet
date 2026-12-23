-- Brown Fox Crochet Keychain: new watermarked main photo, reel, and pattern credit.
-- Run only once the photo and video files are live on hookedbyceleste.com.
update products set
  images = array[image_url] || images,
  image_url = 'https://hookedbyceleste.com/assets/products/crochet/eevee-keychain-photo.jpg',
  video_url = 'https://hookedbyceleste.com/assets/videos/eevee-keychain.mp4',
  video_poster = 'https://hookedbyceleste.com/assets/videos/eevee-keychain-poster.jpg',
  description = replace(description, 'Pattern: yuvals.crochet', 'Pattern by @yuvalscrochet')
where id = '94a62516-c335-4d9e-b66b-8d5a0090f3fb'
  and image_url not like '%eevee-keychain-photo.jpg';
