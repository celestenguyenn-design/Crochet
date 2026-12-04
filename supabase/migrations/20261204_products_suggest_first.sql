-- Products the owner wants suggested first in "You might also like" (product pages) and "Add a little something?" (cart).
alter table products add column if not exists suggest_first boolean not null default false;
-- Applied 2026-12-04 with the Pipe Cleaner Flower Pot and Package Panda Clay Keychain set to true.
