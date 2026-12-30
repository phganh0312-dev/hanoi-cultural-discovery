-- HanoiCulturalMap: structure-only snapshot from the connected MySQL database.
-- No rows, credentials, or user data are included.
SET NAMES utf8mb4;
CREATE DATABASE IF NOT EXISTS `do_an_1` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `do_an_1`;

-- Table: user
CREATE TABLE `user` (
  `User_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `Username` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Display_name` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Role` enum('user','admin') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'user',
  `Status` enum('active','locked') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'active',
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `Avatar_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Dino_name` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Dino',
  PRIMARY KEY (`User_id`),
  UNIQUE KEY `uq_User_Username` (`Username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: auth_session
CREATE TABLE `auth_session` (
  `Jti` char(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  `User_id` bigint unsigned NOT NULL,
  `Expires_at` datetime NOT NULL,
  `Revoked_at` datetime DEFAULT NULL,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`Jti`),
  KEY `idx_Auth_session_User_Status` (`User_id`,`Revoked_at`,`Expires_at`),
  CONSTRAINT `fk_Auth_session_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: category
CREATE TABLE `category` (
  `Category_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`Category_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: place
CREATE TABLE `place` (
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Category_id` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Address` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Ward` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Latitude` decimal(16,13) DEFAULT NULL,
  `Longitude` decimal(16,13) DEFAULT NULL,
  `Min_price` decimal(12,2) DEFAULT NULL,
  `Max_price` decimal(12,2) DEFAULT NULL,
  `Open_time` time DEFAULT NULL,
  `Close_time` time DEFAULT NULL,
  `Opening_days` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Description` text COLLATE utf8mb4_unicode_ci,
  `Information_page` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Phone` varchar(50) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Image_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  PRIMARY KEY (`Place_id`),
  KEY `fk_place_category` (`Category_id`),
  CONSTRAINT `fk_place_category` FOREIGN KEY (`Category_id`) REFERENCES `category` (`Category_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: event
CREATE TABLE `event` (
  `Event_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Name` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Event_type` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Description` text COLLATE utf8mb4_unicode_ci,
  `Registration_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Min_price` decimal(12,2) DEFAULT NULL,
  `Max_price` decimal(12,2) DEFAULT NULL,
  PRIMARY KEY (`Event_id`),
  KEY `fk_event_place` (`Place_id`),
  CONSTRAINT `fk_event_place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: event_schedule
CREATE TABLE `event_schedule` (
  `Schedule_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Event_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Day_of_week` varchar(30) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Start_time` time DEFAULT NULL,
  `End_time` time DEFAULT NULL,
  `Start_date` date DEFAULT NULL,
  `End_date` date DEFAULT NULL,
  PRIMARY KEY (`Schedule_id`),
  KEY `fk_schedule_event` (`Event_id`),
  CONSTRAINT `fk_schedule_event` FOREIGN KEY (`Event_id`) REFERENCES `event` (`Event_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: tag
CREATE TABLE `tag` (
  `Tag_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Name` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Tag_group` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Description` text COLLATE utf8mb4_unicode_ci,
  PRIMARY KEY (`Tag_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: event_tag
CREATE TABLE `event_tag` (
  `Event_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Tag_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`Event_id`,`Tag_id`),
  KEY `fk_eventtag_tag` (`Tag_id`),
  CONSTRAINT `fk_eventtag_event` FOREIGN KEY (`Event_id`) REFERENCES `event` (`Event_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_eventtag_tag` FOREIGN KEY (`Tag_id`) REFERENCES `tag` (`Tag_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: favorite
CREATE TABLE `favorite` (
  `Favorite_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `User_id` bigint unsigned NOT NULL,
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`Favorite_id`),
  UNIQUE KEY `uq_Favorite_User_Place` (`User_id`,`Place_id`),
  KEY `idx_Favorite_Place` (`Place_id`),
  CONSTRAINT `fk_Favorite_Place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_Favorite_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: personal_place
CREATE TABLE `personal_place` (
  `Personal_place_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `User_id` bigint unsigned NOT NULL,
  `Name` varchar(160) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Description` text COLLATE utf8mb4_unicode_ci,
  `Visit_date` date DEFAULT NULL,
  `Latitude` decimal(10,7) NOT NULL,
  `Longitude` decimal(10,7) NOT NULL,
  `Image_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Personal_note` text COLLATE utf8mb4_unicode_ci,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `Updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`Personal_place_id`),
  UNIQUE KEY `uq_Personal_place_Owner` (`Personal_place_id`,`User_id`),
  KEY `idx_Personal_place_User_Created` (`User_id`,`Created_at`),
  CONSTRAINT `fk_Personal_place_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE,
  CONSTRAINT `chk_Personal_place_Latitude` CHECK ((`Latitude` between -(90) and 90)),
  CONSTRAINT `chk_Personal_place_Longitude` CHECK ((`Longitude` between -(180) and 180))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: personal_diary_entry
CREATE TABLE `personal_diary_entry` (
  `Diary_entry_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `User_id` bigint unsigned NOT NULL,
  `Place_id` varchar(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Personal_place_id` bigint unsigned DEFAULT NULL,
  `Content` text COLLATE utf8mb4_unicode_ci NOT NULL,
  `Entry_date` date NOT NULL,
  `Emotion` enum('Bình yên','Vui vẻ','Hoài niệm','Bất ngờ','Hứng thú','Khác') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'Khác',
  `Image_url` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `Updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`Diary_entry_id`),
  KEY `idx_Personal_diary_User_Date` (`User_id`,`Entry_date`,`Diary_entry_id`),
  KEY `idx_Personal_diary_Place` (`Place_id`),
  KEY `idx_Personal_diary_Personal_place_Owner` (`Personal_place_id`,`User_id`),
  CONSTRAINT `fk_Personal_diary_Personal_place` FOREIGN KEY (`Personal_place_id`, `User_id`) REFERENCES `personal_place` (`Personal_place_id`, `User_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_Personal_diary_Place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_Personal_diary_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: personal_diary_image
CREATE TABLE `personal_diary_image` (
  `Diary_image_id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `Diary_entry_id` bigint unsigned NOT NULL,
  `User_id` bigint unsigned NOT NULL,
  `Image_url` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Sort_order` tinyint unsigned NOT NULL DEFAULT '1',
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`Diary_image_id`),
  KEY `idx_Personal_diary_image_Entry_Order` (`Diary_entry_id`,`Sort_order`,`Diary_image_id`),
  KEY `idx_Personal_diary_image_User` (`User_id`),
  CONSTRAINT `fk_Personal_diary_image_Entry` FOREIGN KEY (`Diary_entry_id`) REFERENCES `personal_diary_entry` (`Diary_entry_id`) ON DELETE CASCADE,
  CONSTRAINT `fk_Personal_diary_image_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: place_review
CREATE TABLE `place_review` (
  `User_id` bigint unsigned NOT NULL,
  `Place_id` varchar(10) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `Rating` tinyint unsigned NOT NULL,
  `Review_text` varchar(2000) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci NOT NULL,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `Updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`User_id`,`Place_id`),
  KEY `idx_Place_review_Place_Created` (`Place_id`,`Created_at`),
  CONSTRAINT `fk_Place_review_Place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_Place_review_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE,
  CONSTRAINT `chk_Place_review_Rating` CHECK ((`Rating` between 1 and 5))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: place_tag
CREATE TABLE `place_tag` (
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Tag_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  PRIMARY KEY (`Place_id`,`Tag_id`),
  KEY `fk_placetag_tag` (`Tag_id`),
  CONSTRAINT `fk_placetag_place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_placetag_tag` FOREIGN KEY (`Tag_id`) REFERENCES `tag` (`Tag_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: place_visit
CREATE TABLE `place_visit` (
  `User_id` bigint unsigned NOT NULL,
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Visited_at` datetime NOT NULL,
  PRIMARY KEY (`User_id`,`Place_id`),
  KEY `idx_Place_visit_Recent` (`User_id`,`Visited_at`),
  KEY `fk_Place_visit_Place` (`Place_id`),
  CONSTRAINT `fk_Place_visit_Place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_Place_visit_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Table: user_favorite
CREATE TABLE `user_favorite` (
  `User_id` bigint unsigned NOT NULL,
  `Place_id` varchar(10) COLLATE utf8mb4_unicode_ci NOT NULL,
  `Created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`User_id`,`Place_id`),
  KEY `idx_User_favorite_Place` (`Place_id`),
  CONSTRAINT `fk_User_favorite_Place` FOREIGN KEY (`Place_id`) REFERENCES `place` (`Place_id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_User_favorite_User` FOREIGN KEY (`User_id`) REFERENCES `user` (`User_id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
