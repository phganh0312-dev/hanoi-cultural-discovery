-- Apply after 001_auth_tables.sql. Stores a user's saved places and recent visits.
CREATE TABLE IF NOT EXISTS User_favorite (
    User_id BIGINT UNSIGNED NOT NULL,
    Place_id VARCHAR(10) NOT NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (User_id, Place_id),
    KEY idx_User_favorite_Place (Place_id),
    CONSTRAINT fk_User_favorite_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_User_favorite_Place
        FOREIGN KEY (Place_id) REFERENCES Place (Place_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Place_visit (
    User_id BIGINT UNSIGNED NOT NULL,
    Place_id VARCHAR(10) NOT NULL,
    Visited_at DATETIME NOT NULL,
    PRIMARY KEY (User_id, Place_id),
    KEY idx_Place_visit_Recent (User_id, Visited_at),
    CONSTRAINT fk_Place_visit_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_Place_visit_Place
        FOREIGN KEY (Place_id) REFERENCES Place (Place_id)
        ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
