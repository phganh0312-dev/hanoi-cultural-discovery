-- Apply to the existing do_an_1 database. This migration only adds auth tables.
CREATE TABLE IF NOT EXISTS `User` (
    User_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    Username VARCHAR(32) NOT NULL,
    Password_hash VARCHAR(255) NOT NULL,
    Display_name VARCHAR(80) NOT NULL,
    Role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
    Status ENUM('active', 'locked') NOT NULL DEFAULT 'active',
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (User_id),
    UNIQUE KEY uq_User_Username (Username)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS Auth_session (
    Jti CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    User_id BIGINT UNSIGNED NOT NULL,
    Expires_at DATETIME NOT NULL,
    Revoked_at DATETIME NULL DEFAULT NULL,
    Created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Jti),
    KEY idx_Auth_session_User_Status (User_id, Revoked_at, Expires_at),
    CONSTRAINT fk_Auth_session_User
        FOREIGN KEY (User_id) REFERENCES `User` (User_id)
        ON DELETE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
