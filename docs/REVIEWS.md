# Place reviews

Apply `scripts/005_place_reviews.sql` after `scripts/001_auth_tables.sql`:

```powershell
Get-Content scripts/005_place_reviews.sql | mysql -u root -p do_an_1
```

`Place_review` stores one rating and comment per user and place. The composite primary key enforces that limit; foreign keys cascade when a user or place is deleted. Ratings are constrained to 1–5. The migration creates an empty table and does not add sample reviews.

## API

- `GET /places/{place_id}/reviews`: public average, count, and reviews.
- `GET /auth/reviews/{place_id}`: the signed-in user's review, if any.
- `POST /places/{place_id}/reviews`: create a review; requires login.
- `PUT /auth/reviews/{place_id}`: edit the signed-in user's review.
- `DELETE /auth/reviews/{place_id}`: delete the signed-in user's review.

Comments are required, trimmed, and limited to 2,000 characters. All write operations use the authenticated user's ID and cannot modify another user's review.
