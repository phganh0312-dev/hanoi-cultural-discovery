-- Apply after 006_personal_memories.sql. Stores only each account's companion name.
ALTER TABLE `User`
    ADD COLUMN Dino_name VARCHAR(32) NOT NULL DEFAULT 'Dino';
