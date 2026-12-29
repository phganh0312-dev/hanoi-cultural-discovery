# My Favorites

The My Favorites page stores each saved place in MySQL. A user can save the same place only once, remove it later, and open its map location from the profile card. Favorite cards show the place name, address, short description, and an image when `Place.Image_url` is set. Places without a photo use a local illustrated cover.

## Database migration

Run this after `001_auth_tables.sql` and `002_profile_activity.sql`:

```powershell
Get-Content scripts/003_favorites.sql | mysql -u root -p do_an_1
```

The migration creates `Favorite` with `Favorite_id`, `User_id`, `Place_id`, and `Created_at`, adds a unique key for `(User_id, Place_id)`, and adds the nullable `Place.Image_url` field. It copies rows from the earlier `User_favorite` table so existing saved places are retained.

To show actual photos instead of the illustrated fallback, populate `Place.Image_url` with an image URL for each place.

## API

- `GET /auth/favorites`
- `POST /auth/favorites/{place_id}`
- `DELETE /auth/favorites/{place_id}`

All three endpoints require the signed-in user's HttpOnly session cookie.
