-- Apply after 006_personal_memories.sql.
-- Keeps the existing Image_url as the first photo for compatibility and stores extra photos here.
CREATE TABLE IF NOT EXISTS Personal_diary_image (
    Diary_image_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    Diary_entry_id BIGINT UNSIGNED NOT NULL,
    User_id BIGINT UNSIGNED NOT NULL,
    Image_url VARCHAR(500) NOT NULL,
    Sort_order TINYINT UNSIGNED NOT NULL DEFAULT 1,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Diary_image_id),
    KEY idx_Personal_diary_image_Entry_Order (Diary_entry_id, Sort_order, Diary_image_id),
    KEY idx_Personal_diary_image_User (User_id),
    CONSTRAINT fk_Personal_diary_image_Entry
        FOREIGN KEY (Diary_entry_id) REFERENCES Personal_diary_entry (Diary_entry_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_Personal_diary_image_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
