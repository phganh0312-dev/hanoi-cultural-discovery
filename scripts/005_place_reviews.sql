-- Apply after 001_auth_tables.sql. Creates an empty table for user-submitted reviews.
CREATE TABLE IF NOT EXISTS Place_review (
    User_id BIGINT UNSIGNED NOT NULL,
    Place_id VARCHAR(10) COLLATE utf8mb4_unicode_ci NOT NULL,
    Rating TINYINT UNSIGNED NOT NULL,
    Review_text VARCHAR(2000) COLLATE utf8mb4_unicode_ci NOT NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (User_id, Place_id),
    KEY idx_Place_review_Place_Created (Place_id, Created_at),
    CONSTRAINT fk_Place_review_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_Place_review_Place
        FOREIGN KEY (Place_id) REFERENCES Place (Place_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_Place_review_Rating CHECK (Rating BETWEEN 1 AND 5)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
