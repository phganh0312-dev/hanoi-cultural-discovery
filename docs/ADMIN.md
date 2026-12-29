# Admin dashboard

Open `/admin` with an active administrator session. The page is also linked from the account menu for accounts whose database `Role` is `admin`.

Before using the dashboard, apply migrations `001_auth_tables.sql`, `002_profile_activity.sql`, and `003_favorites.sql`; the summary uses the `Favorite` table and place editor uses `Place.Image_url`.

Every route under `/admin` uses `Depends(require_admin)`. The frontend guard is for navigation and does not replace the backend check. Account responses select only public fields; there is no password or password-hash output. The status endpoint only accepts a lock flag, and an administrator cannot lock their own account or modify another administrator. No admin API changes account roles.

## Admin API

- `GET /admin/dashboard`: counts for places, accounts, favorites, and events.
- `GET /admin/accounts?q=...`: search by username with `limit` and `offset` pagination.
- `PATCH /admin/accounts/{user_id}/status`: body `{ "locked": true }` or `{ "locked": false }`.
- `GET /admin/data/{places|categories|tags|events}`: list management records.
- `POST /admin/data/{entity}`, `PUT /admin/data/{entity}/{id}`, `DELETE /admin/data/{entity}/{id}`: create, update, and delete records.

Place forms include the image URL and map coordinates. They can upload a PNG, JPG, or WebP image up to 8 MB; the backend validates the image and serves it from `/media`. The place record stores its image URL in MySQL. Event records are linked to an existing place. Deleting a category or place still referenced by records returns a conflict instead of silently removing related data.

Uploaded files are stored in `app/uploads`; keep this directory on persistent storage when deploying the API. The `python-multipart` and `Pillow` packages are required for uploads.
