-- Apply once after 001_auth_tables.sql. Stores the signed-in user's profile image URL.
ALTER TABLE `User`
    ADD COLUMN Avatar_url VARCHAR(500) NULL DEFAULT NULL;
