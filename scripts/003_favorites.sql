-- Apply after 002_profile_activity.sql. Adds a stable Favorite_id and image URLs.
ALTER TABLE Place
    ADD COLUMN Image_url VARCHAR(500) NULL;

CREATE TABLE IF NOT EXISTS Favorite (
    Favorite_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    User_id BIGINT UNSIGNED NOT NULL,
    Place_id VARCHAR(10) NOT NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Favorite_id),
    UNIQUE KEY uq_Favorite_User_Place (User_id, Place_id),
    KEY idx_Favorite_Place (Place_id),
    CONSTRAINT fk_Favorite_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_Favorite_Place
        FOREIGN KEY (Place_id) REFERENCES Place (Place_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Preserve favorites created before this table was introduced.
INSERT IGNORE INTO Favorite (User_id, Place_id, Created_at)
SELECT User_id, Place_id, Created_at
FROM User_favorite;
