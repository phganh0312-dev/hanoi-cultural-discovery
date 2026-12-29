-- Apply after 005_place_reviews.sql. This migration only adds private-memory tables.
CREATE TABLE IF NOT EXISTS Personal_place (
    Personal_place_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    User_id BIGINT UNSIGNED NOT NULL,
    Name VARCHAR(160) NOT NULL,
    Description TEXT NULL,
    Visit_date DATE NULL,
    Latitude DECIMAL(10,7) NOT NULL,
    Longitude DECIMAL(10,7) NOT NULL,
    Image_url VARCHAR(500) NULL,
    Personal_note TEXT NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (Personal_place_id),
    UNIQUE KEY uq_Personal_place_Owner (Personal_place_id, User_id),
    KEY idx_Personal_place_User_Created (User_id, Created_at),
    CONSTRAINT fk_Personal_place_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT chk_Personal_place_Latitude CHECK (Latitude BETWEEN -90 AND 90),
    CONSTRAINT chk_Personal_place_Longitude CHECK (Longitude BETWEEN -180 AND 180)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Personal_diary_entry (
    Diary_entry_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    User_id BIGINT UNSIGNED NOT NULL,
    Place_id VARCHAR(10) COLLATE utf8mb4_unicode_ci NULL,
    Personal_place_id BIGINT UNSIGNED NULL,
    Content TEXT NOT NULL,
    Entry_date DATE NOT NULL,
    Emotion ENUM('Bình yên', 'Vui vẻ', 'Hoài niệm', 'Bất ngờ', 'Hứng thú', 'Khác') NOT NULL DEFAULT 'Khác',
    Image_url VARCHAR(500) NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (Diary_entry_id),
    KEY idx_Personal_diary_User_Date (User_id, Entry_date, Diary_entry_id),
    KEY idx_Personal_diary_Place (Place_id),
    KEY idx_Personal_diary_Personal_place_Owner (Personal_place_id, User_id),
    CONSTRAINT fk_Personal_diary_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_Personal_diary_Place
        FOREIGN KEY (Place_id) REFERENCES Place (Place_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_Personal_diary_Personal_place
        FOREIGN KEY (Personal_place_id, User_id)
        REFERENCES Personal_place (Personal_place_id, User_id)
        ON DELETE CASCADE
    -- Exactly one parent is validated by DiaryEntryInput. MySQL does not allow
    -- CHECK constraints to reference columns participating in cascading FKs.
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
