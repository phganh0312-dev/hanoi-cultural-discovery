# Database design

This document describes the live MySQL schema `do_an_1`, read from `information_schema` and `SHOW CREATE TABLE`. `schema.sql` and `ERD.png` were generated from the same metadata. The document describes structure only; it contains no account or diary rows.

## Data groups

| Group | Tables |
| --- | --- |
| Content catalog | `category`, `place`, `tag`, `place_tag` |
| Events | `event`, `event_schedule`, `event_tag` |
| Accounts and activity | `user`, `auth_session`, `favorite`, `user_favorite`, `place_visit`, `place_review` |
| Personal map and diary | `personal_place`, `personal_diary_entry`, `personal_diary_image` |

## Tables and fields

### `auth_session`

Issued login sessions and revocation state.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Jti` | `char(36)` | No | - | PK |
| `User_id` | `bigint unsigned` | No | - | Index, FK -> `user.User_id` |
| `Expires_at` | `datetime` | No | - | - |
| `Revoked_at` | `datetime` | Yes | - | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Auth_session_User_Status` (non-unique: `User_id`, `Revoked_at`, `Expires_at`); `PRIMARY` (unique: `Jti`)

### `category`

Categories used to classify public cultural places.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Category_id` | `varchar(10)` | No | - | PK |
| `Name` | `varchar(150)` | No | - | - |

**Indexes:** `PRIMARY` (unique: `Category_id`)

### `event`

Events associated with a place.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Event_id` | `varchar(10)` | No | - | PK |
| `Place_id` | `varchar(10)` | No | - | Index, FK -> `place.Place_id` |
| `Name` | `varchar(255)` | No | - | - |
| `Event_type` | `varchar(150)` | Yes | - | - |
| `Description` | `text` | Yes | - | - |
| `Registration_url` | `varchar(500)` | Yes | - | - |
| `Min_price` | `decimal(12,2)` | Yes | - | - |
| `Max_price` | `decimal(12,2)` | Yes | - | - |

**Indexes:** `fk_event_place` (non-unique: `Place_id`); `PRIMARY` (unique: `Event_id`)

### `event_schedule`

Dates and times associated with an event.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Schedule_id` | `varchar(10)` | No | - | PK |
| `Event_id` | `varchar(10)` | No | - | Index, FK -> `event.Event_id` |
| `Day_of_week` | `varchar(30)` | Yes | - | - |
| `Start_time` | `time` | Yes | - | - |
| `End_time` | `time` | Yes | - | - |
| `Start_date` | `date` | Yes | - | - |
| `End_date` | `date` | Yes | - | - |

**Indexes:** `fk_schedule_event` (non-unique: `Event_id`); `PRIMARY` (unique: `Schedule_id`)

### `event_tag`

Many-to-many links between events and tags.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Event_id` | `varchar(10)` | No | - | PK, FK -> `event.Event_id` |
| `Tag_id` | `varchar(10)` | No | - | PK, FK -> `tag.Tag_id` |

**Indexes:** `fk_eventtag_tag` (non-unique: `Tag_id`); `PRIMARY` (unique: `Event_id`, `Tag_id`)

### `favorite`

Saved places with an independent record ID.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Favorite_id` | `bigint unsigned` | No | - | PK |
| `User_id` | `bigint unsigned` | No | - | Index, FK -> `user.User_id` |
| `Place_id` | `varchar(10)` | No | - | Index, FK -> `place.Place_id` |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Favorite_Place` (non-unique: `Place_id`); `PRIMARY` (unique: `Favorite_id`); `uq_Favorite_User_Place` (unique: `User_id`, `Place_id`)

### `personal_diary_entry`

A user-owned diary entry associated with a system or personal place.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Diary_entry_id` | `bigint unsigned` | No | - | PK |
| `User_id` | `bigint unsigned` | No | - | Index, FK -> `personal_place.User_id`, FK -> `user.User_id` |
| `Place_id` | `varchar(10)` | Yes | - | Index, FK -> `place.Place_id` |
| `Personal_place_id` | `bigint unsigned` | Yes | - | Index, FK -> `personal_place.Personal_place_id` |
| `Content` | `text` | No | - | - |
| `Entry_date` | `date` | No | - | - |
| `Emotion` | `enum('Bình yên','Vui vẻ','Hoài niệm','Bất ngờ','Hứng thú','Khác')` | No | `Khác` | - |
| `Image_url` | `varchar(500)` | Yes | - | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |
| `Updated_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Personal_diary_Personal_place_Owner` (non-unique: `Personal_place_id`, `User_id`); `idx_Personal_diary_Place` (non-unique: `Place_id`); `idx_Personal_diary_User_Date` (non-unique: `User_id`, `Entry_date`, `Diary_entry_id`); `PRIMARY` (unique: `Diary_entry_id`)

### `personal_diary_image`

Images attached to a user-owned diary entry.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Diary_image_id` | `bigint unsigned` | No | - | PK |
| `Diary_entry_id` | `bigint unsigned` | No | - | Index, FK -> `personal_diary_entry.Diary_entry_id` |
| `User_id` | `bigint unsigned` | No | - | Index, FK -> `user.User_id` |
| `Image_url` | `varchar(500)` | No | - | - |
| `Sort_order` | `tinyint unsigned` | No | `1` | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Personal_diary_image_Entry_Order` (non-unique: `Diary_entry_id`, `Sort_order`, `Diary_image_id`); `idx_Personal_diary_image_User` (non-unique: `User_id`); `PRIMARY` (unique: `Diary_image_id`)

### `personal_place`

A map location created by one user.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Personal_place_id` | `bigint unsigned` | No | - | PK |
| `User_id` | `bigint unsigned` | No | - | Index, FK -> `user.User_id` |
| `Name` | `varchar(160)` | No | - | - |
| `Description` | `text` | Yes | - | - |
| `Visit_date` | `date` | Yes | - | - |
| `Latitude` | `decimal(10,7)` | No | - | - |
| `Longitude` | `decimal(10,7)` | No | - | - |
| `Image_url` | `varchar(500)` | Yes | - | - |
| `Personal_note` | `text` | Yes | - | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |
| `Updated_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Personal_place_User_Created` (non-unique: `User_id`, `Created_at`); `PRIMARY` (unique: `Personal_place_id`); `uq_Personal_place_Owner` (unique: `Personal_place_id`, `User_id`)

### `place`

Public cultural place details and coordinates.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Place_id` | `varchar(10)` | No | - | PK |
| `Name` | `varchar(255)` | No | - | - |
| `Category_id` | `varchar(10)` | Yes | - | Index, FK -> `category.Category_id` |
| `Address` | `varchar(255)` | Yes | - | - |
| `Ward` | `varchar(150)` | Yes | - | - |
| `Latitude` | `decimal(16,13)` | Yes | - | - |
| `Longitude` | `decimal(16,13)` | Yes | - | - |
| `Min_price` | `decimal(12,2)` | Yes | - | - |
| `Max_price` | `decimal(12,2)` | Yes | - | - |
| `Open_time` | `time` | Yes | - | - |
| `Close_time` | `time` | Yes | - | - |
| `Opening_days` | `varchar(255)` | Yes | - | - |
| `Description` | `text` | Yes | - | - |
| `Information_page` | `varchar(500)` | Yes | - | - |
| `Phone` | `varchar(50)` | Yes | - | - |
| `Image_url` | `varchar(500)` | Yes | - | - |

**Indexes:** `fk_place_category` (non-unique: `Category_id`); `PRIMARY` (unique: `Place_id`)

### `place_review`

A user rating and comment for a place.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `User_id` | `bigint unsigned` | No | - | PK, FK -> `user.User_id` |
| `Place_id` | `varchar(10)` | No | - | PK, FK -> `place.Place_id` |
| `Rating` | `tinyint unsigned` | No | - | - |
| `Review_text` | `varchar(2000)` | No | - | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |
| `Updated_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_Place_review_Place_Created` (non-unique: `Place_id`, `Created_at`); `PRIMARY` (unique: `User_id`, `Place_id`)

### `place_tag`

Many-to-many links between places and tags.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Place_id` | `varchar(10)` | No | - | PK, FK -> `place.Place_id` |
| `Tag_id` | `varchar(10)` | No | - | PK, FK -> `tag.Tag_id` |

**Indexes:** `fk_placetag_tag` (non-unique: `Tag_id`); `PRIMARY` (unique: `Place_id`, `Tag_id`)

### `place_visit`

The recorded visits of a user to places.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `User_id` | `bigint unsigned` | No | - | PK, FK -> `user.User_id` |
| `Place_id` | `varchar(10)` | No | - | PK, FK -> `place.Place_id` |
| `Visited_at` | `datetime` | No | - | - |

**Indexes:** `fk_Place_visit_Place` (non-unique: `Place_id`); `idx_Place_visit_Recent` (non-unique: `User_id`, `Visited_at`); `PRIMARY` (unique: `User_id`, `Place_id`)

### `tag`

Topic and characteristic labels for places or events.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `Tag_id` | `varchar(10)` | No | - | PK |
| `Name` | `varchar(150)` | No | - | - |
| `Tag_group` | `varchar(100)` | Yes | - | - |
| `Description` | `text` | Yes | - | - |

**Indexes:** `PRIMARY` (unique: `Tag_id`)

### `user`

Accounts, access role, account state, and companion name.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `User_id` | `bigint unsigned` | No | - | PK |
| `Username` | `varchar(32)` | No | - | UQ |
| `Password_hash` | `varchar(255)` | No | - | - |
| `Display_name` | `varchar(80)` | No | - | - |
| `Role` | `enum('user','admin')` | No | `user` | - |
| `Status` | `enum('active','locked')` | No | `active` | - |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |
| `Avatar_url` | `varchar(500)` | Yes | - | - |
| `Dino_name` | `varchar(32)` | No | `Dino` | - |

**Indexes:** `PRIMARY` (unique: `User_id`); `uq_User_Username` (unique: `Username`)

### `user_favorite`

Composite-key links between users and favorite places.

| Field | Type | Nullable | Default | Keys |
| --- | --- | --- | --- | --- |
| `User_id` | `bigint unsigned` | No | - | PK, FK -> `user.User_id` |
| `Place_id` | `varchar(10)` | No | - | PK, FK -> `place.Place_id` |
| `Created_at` | `timestamp` | No | `CURRENT_TIMESTAMP` | - |

**Indexes:** `idx_User_favorite_Place` (non-unique: `Place_id`); `PRIMARY` (unique: `User_id`, `Place_id`)

## Foreign-key relationships

Each item is a live foreign-key constraint. Cardinality is shown from parent to child as `1:N`.

- `user` (`User_id`) **1:N** `auth_session` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `event` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE RESTRICT`.
- `event` (`Event_id`) **1:N** `event_schedule` (`Event_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `event` (`Event_id`) **1:N** `event_tag` (`Event_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `tag` (`Tag_id`) **1:N** `event_tag` (`Tag_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `favorite` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `favorite` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `personal_place` (`Personal_place_id`, `User_id`) **1:N** `personal_diary_entry` (`Personal_place_id`, `User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `personal_diary_entry` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `personal_diary_entry` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `personal_diary_entry` (`Diary_entry_id`) **1:N** `personal_diary_image` (`Diary_entry_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `personal_diary_image` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `personal_place` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `category` (`Category_id`) **1:N** `place` (`Category_id`); `ON UPDATE CASCADE`, `ON DELETE RESTRICT`.
- `place` (`Place_id`) **1:N** `place_review` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `place_review` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `place_tag` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `tag` (`Tag_id`) **1:N** `place_tag` (`Tag_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `place_visit` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `place_visit` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.
- `place` (`Place_id`) **1:N** `user_favorite` (`Place_id`); `ON UPDATE CASCADE`, `ON DELETE CASCADE`.
- `user` (`User_id`) **1:N** `user_favorite` (`User_id`); `ON UPDATE NO ACTION`, `ON DELETE CASCADE`.

## Demo data

`seed_demo.sql` includes only public categories, cultural places, tags, events, event schedules, and their mapping rows. It excludes rows from `user`, `auth_session`, `favorite`, `user_favorite`, `place_visit`, `place_review`, `personal_place`, `personal_diary_entry`, and `personal_diary_image`. Those tables are present in the schema but receive no demo rows.

Both `favorite` and `user_favorite` exist in the live database and are represented separately; this documentation does not merge or remove them.

See [README](README.md) for local setup.
