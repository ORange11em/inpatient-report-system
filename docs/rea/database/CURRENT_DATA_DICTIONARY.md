# พจนานุกรมข้อมูล PostgreSQL

ที่ Alembic head 0009 ด้านล่างเป็นคอลัมน์ที่ประกาศโดย ORM ชนิด PostgreSQL, nullable, PK และค่าเริ่มต้น ค่าที่มีเฉพาะตอน Python สร้าง record แยกจาก server default

## shift_types

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `INTEGER` | NO | YES | `sequence (SERIAL)` | — | — |
| `code` | `VARCHAR(32)` | NO | — | `—` | — | — |
| `display_name` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `legacy_shift_id` | `SMALLINT` | YES | — | `—` | — | — |
| `display_order` | `SMALLINT` | NO | — | `0` | 0 | — |
| `is_active` | `BOOLEAN` | NO | — | `true` | True | — |

## users

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `username` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `username_normalized` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `full_name` | `VARCHAR(160)` | YES | — | `—` | — | — |
| `password_hash` | `VARCHAR(255)` | NO | — | `—` | — | — |
| `is_active` | `BOOLEAN` | NO | — | `true` | True | — |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |

## wards

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `code` | `VARCHAR(32)` | NO | — | `—` | — | — |
| `name` | `VARCHAR(160)` | NO | — | `—` | — | — |
| `short_name` | `VARCHAR(40)` | YES | — | `—` | — | — |
| `legacy_code` | `VARCHAR(64)` | YES | — | `—` | — | — |
| `report_group` | `SMALLINT` | NO | — | `1` | — | — |
| `display_order` | `INTEGER` | NO | — | `0` | — | — |
| `is_active` | `BOOLEAN` | NO | — | `true` | True | — |

## announcements

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `title` | `VARCHAR(255)` | NO | — | `—` | — | — |
| `body` | `TEXT` | NO | — | `—` | — | — |
| `published` | `BOOLEAN` | NO | — | `—` | False | — |
| `version` | `INTEGER` | NO | — | `—` | 1 | — |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
| `updated_by` | `UUID` | YES | — | `—` | — | users.id / ON DELETE SET NULL |
| `publisher_username` | `VARCHAR(80)` | YES | — | `—` | — | — |

## auth_sessions

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `user_id` | `UUID` | NO | — | `—` | — | users.id / ON DELETE CASCADE |
| `token_hash` | `VARCHAR(64)` | NO | — | `—` | — | — |
| `csrf_token_hash` | `VARCHAR(64)` | YES | — | `—` | — | — |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
| `expires_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `—` | — | — |
| `revoked_at` | `TIMESTAMP WITH TIME ZONE` | YES | — | `—` | — | — |

## daily_entries

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `ward_id` | `UUID` | NO | — | `—` | — | wards.id |
| `service_date` | `DATE` | NO | — | `—` | — | — |
| `shift_type_id` | `INTEGER` | NO | — | `—` | — | shift_types.id |
| `status` | `VARCHAR(16)` | NO | — | `unconfirmed` | unconfirmed | — |
| `version` | `INTEGER` | NO | — | `1` | 1 | — |
| `amount_bed` | `INTEGER` | YES | — | `—` | — | — |
| `pt_on` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_in` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_move` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_home` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_move_b` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_send` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_dead` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_non_voluntary` | `INTEGER` | NO | — | `0` | 0 | — |
| `pt_ad` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_on` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_in` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_move` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_home` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_move_b` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_send` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_dead` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_non_voluntary` | `INTEGER` | NO | — | `0` | 0 | — |
| `nb_ad` | `INTEGER` | NO | — | `0` | 0 | — |
| `patient_type1` | `INTEGER` | NO | — | `0` | 0 | — |
| `patient_type2` | `INTEGER` | NO | — | `0` | 0 | — |
| `patient_type3` | `INTEGER` | NO | — | `0` | 0 | — |
| `patient_type4` | `INTEGER` | NO | — | `0` | 0 | — |
| `patient_type5` | `INTEGER` | NO | — | `0` | 0 | — |
| `em_hn` | `INTEGER` | NO | — | `0` | 0 | — |
| `em_rn` | `INTEGER` | NO | — | `0` | 0 | — |
| `em_tn` | `INTEGER` | NO | — | `0` | 0 | — |
| `em_pn` | `INTEGER` | NO | — | `0` | 0 | — |
| `em_aid` | `INTEGER` | NO | — | `0` | 0 | — |
| `created_by` | `UUID` | NO | — | `—` | — | users.id |
| `updated_by` | `UUID` | NO | — | `—` | — | users.id |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
| `legacy_updated_at` | `TIMESTAMP WITH TIME ZONE` | YES | — | `—` | — | — |

## migration_batches

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `source_system` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `source_checksum` | `VARCHAR(128)` | NO | — | `—` | — | — |
| `state` | `VARCHAR(24)` | NO | — | `—` | — | — |
| `rows_seen` | `INTEGER` | NO | — | `0` | 0 | — |
| `rows_imported` | `INTEGER` | NO | — | `0` | 0 | — |
| `rows_rejected` | `INTEGER` | NO | — | `0` | 0 | — |
| `rows_skipped` | `INTEGER` | NO | — | `0` | 0 | — |
| `rows_failed` | `INTEGER` | NO | — | `0` | 0 | — |
| `table_results` | `JSON` | YES | — | `—` | — | — |
| `created_by` | `UUID` | NO | — | `—` | — | users.id |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |

## pressure_daily

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `ward_id` | `UUID` | NO | YES | `—` | — | wards.id / ON DELETE CASCADE |
| `service_date` | `DATE` | NO | YES | `—` | — | — |
| `stage2_4_cases` | `INTEGER` | NO | — | `—` | — | — |
| `at_risk_patient_days` | `INTEGER` | NO | — | `—` | — | — |
| `updated_by` | `UUID` | NO | — | `—` | — | users.id |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |

## readmission_monthly

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `ward_id` | `UUID` | NO | YES | `—` | — | wards.id / ON DELETE CASCADE |
| `reporting_month` | `DATE` | NO | YES | `—` | — | — |
| `readmit_count` | `INTEGER` | NO | — | `—` | — | — |
| `discharge_count` | `INTEGER` | NO | — | `—` | — | — |
| `updated_by` | `UUID` | NO | — | `—` | — | users.id |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
| `legacy_service_date` | `DATE` | YES | — | `—` | — | — |

## user_global_roles

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `user_id` | `UUID` | NO | YES | `—` | — | users.id / ON DELETE CASCADE |
| `role_code` | `VARCHAR(32)` | NO | YES | `—` | — | — |

## user_ward_roles

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `user_id` | `UUID` | NO | YES | `—` | — | users.id / ON DELETE CASCADE |
| `ward_id` | `UUID` | NO | YES | `—` | — | wards.id / ON DELETE CASCADE |
| `role_code` | `VARCHAR(32)` | NO | YES | `—` | — | — |

## ward_capacity_history

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `ward_id` | `UUID` | NO | YES | `—` | — | wards.id / ON DELETE CASCADE |
| `effective_from` | `DATE` | NO | YES | `—` | — | — |
| `effective_to` | `DATE` | YES | — | `—` | — | — |
| `bed_count` | `INTEGER` | NO | — | `—` | — | — |
| `created_by` | `UUID` | NO | — | `—` | — | users.id |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |

## legacy_confirmation_records

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `source_row_hash` | `VARCHAR(64)` | NO | — | `—` | — | — |
| `migration_batch_id` | `UUID` | NO | — | `—` | — | migration_batches.id / ON DELETE CASCADE |
| `entry_id` | `UUID` | YES | — | `—` | — | daily_entries.id / ON DELETE SET NULL |
| `ward_id` | `UUID` | YES | — | `—` | — | wards.id / ON DELETE SET NULL |
| `service_date` | `DATE` | YES | — | `—` | — | — |
| `legacy_shift_id` | `SMALLINT` | YES | — | `—` | — | — |
| `legacy_account_ref` | `VARCHAR(80)` | YES | — | `—` | — | — |
| `actor_id` | `UUID` | YES | — | `—` | — | users.id / ON DELETE SET NULL |
| `confirmed_at` | `TIMESTAMP WITH TIME ZONE` | YES | — | `—` | — | — |

## legacy_import_issues

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `migration_batch_id` | `UUID` | NO | — | `—` | — | migration_batches.id / ON DELETE CASCADE |
| `source_table` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `source_row_hash` | `VARCHAR(64)` | NO | — | `—` | — | — |
| `reason_code` | `VARCHAR(80)` | NO | — | `—` | — | — |

## legacy_key_map

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `source_system` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `source_table` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `source_key_hash` | `VARCHAR(64)` | NO | — | `—` | — | — |
| `target_table` | `VARCHAR(80)` | NO | — | `—` | — | — |
| `target_id` | `UUID` | NO | — | `—` | — | — |
| `migration_batch_id` | `UUID` | YES | — | `—` | — | migration_batches.id / ON DELETE SET NULL |

## specialty_counts

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `entry_id` | `UUID` | NO | YES | `—` | — | daily_entries.id / ON DELETE CASCADE |
| `specialty_code` | `VARCHAR(24)` | NO | YES | `—` | — | — |
| `category_code` | `VARCHAR(1)` | NO | YES | `—` | — | — |
| `count_value` | `INTEGER` | NO | — | `0` | 0 | — |

## submission_events

| ฟิลด์ | ชนิด PostgreSQL | Nullable | PK | DB default | ORM default | FK |
|---|---|---|---|---|---|---|
| `id` | `UUID` | NO | YES | `—` | ฟังก์ชัน | — |
| `entry_id` | `UUID` | NO | — | `—` | — | daily_entries.id / ON DELETE CASCADE |
| `actor_id` | `UUID` | NO | — | `—` | — | users.id |
| `action_code` | `VARCHAR(16)` | NO | — | `—` | — | — |
| `from_status` | `VARCHAR(16)` | YES | — | `—` | — | — |
| `to_status` | `VARCHAR(16)` | NO | — | `—` | — | — |
| `reason` | `TEXT` | YES | — | `—` | — | — |
| `occurred_at` | `TIMESTAMP WITH TIME ZONE` | NO | — | `now()` | — | — |
