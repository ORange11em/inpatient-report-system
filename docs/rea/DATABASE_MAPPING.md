# Mapping รายฟิลด์ Phase 2

แหล่งข้อมูล PHP revision `40ef242ae0a0e993b8de71bd4ff70ccb92099add` เลขบรรทัด DDL ใน [Legacy dictionary](database/LEGACY_DATA_DICTIONARY.md) ชนิดปลายทางตรวจตาม [PostgreSQL dictionary](database/CURRENT_DATA_DICTIONARY.md)

นับสถานะต่อฟิลด์ต้นทางหนึ่งครั้ง Mapped คือ MATCH, RENAMED, TRANSFORMED, SPLIT, MERGED, DERIVED และ DIFFERENT ที่มีปลายทางพร้อมขอบเขต Excluded และ Missing แยกออกจากยอด Mapped

| Legacy Table | New Table | Total Fields | Mapped | Missing | Excluded | Status |
|---|---|---:|---:|---:|---:|---|
| account | CSV crosswalk, users, user_ward_roles + user_global_roles | 5 | 4 | 0 | 1 | PARTIAL |
| data_all | daily_entries | 35 | 35 | 0 | 0 | PARTIAL |
| data_confirm | legacy_confirmation_records | 5 | 5 | 0 | 0 | VERIFIED MAPPING |
| data_split_patient | specialty_counts | 28 | 28 | 0 | 0 | VERIFIED MAPPING |
| pressure | pressure_daily | 4 | 4 | 0 | 0 | VERIFIED MAPPING |
| readmit | readmission_monthly | 5 | 5 | 0 | 0 | VERIFIED MAPPING |
| tb_month | Application | 4 | 4 | 0 | 0 | VERIFIED MAPPING |
| tb_news | legacy_key_map, announcements | 7 | 7 | 0 | 0 | VERIFIED MAPPING |
| wage_type | shift_types | 3 | 2 | 0 | 1 | PARTIAL |
| ward | wards | 10 | 5 | 0 | 5 | PARTIAL |

รวม 106 ฟิลด์ · DERIVED 4 · DIFFERENT 2 · INTENTIONALLY_EXCLUDED 7 · MATCH 10 · MERGED 4 · RENAMED 34 · SPLIT 35 · TRANSFORMED 10

## account

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| account | id | int(11) | CSV crosswalk | legacy_account_id | CSV VARCHAR | เก็บ id เป็น alias ในไฟล์ crosswalk; PostgreSQL ใช้ UUID | TRANSFORMED | login_check.php:20–38; menu.php:14–45; import_legacy_accounts.py; DDL :23 |
| account | user_login | varchar(20) | users | username,username_normalized | VARCHAR(80), VARCHAR(80) | คงชื่อแสดงและสร้าง normalized สำหรับ lookup; alias แยกใน crosswalk | SPLIT | login_check.php:20–38; menu.php:14–45; import_legacy_accounts.py; DDL :24 |
| account | pass_login | varchar(20) | — | — | — | แยกข้อมูลรับรอง; สมัครด้วย hash ใหม่และปฏิเสธคอลัมน์รหัสผ่านใน CSV | INTENTIONALLY_EXCLUDED | login_check.php:20–38; menu.php:14–45; import_legacy_accounts.py; DDL :25 |
| account | user_name | varchar(150) | users | full_name | VARCHAR(160) | ชื่อแสดงของบัญชี nullable | RENAMED | login_check.php:20–38; menu.php:14–45; import_legacy_accounts.py; DDL :26 |
| account | ward | varchar(4) | user_ward_roles + user_global_roles | ward_id,role_code | UUID, VARCHAR(32), VARCHAR(32) | รหัส 00 → system_admin; หออื่นเป็น ward_recorder เฉพาะหอที่ map ได้; ไม่สร้าง role จากรายงาน | SPLIT | login_check.php:20–38; menu.php:14–45; import_legacy_accounts.py; DDL :27 |

## data_all

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| data_all | ward | varchar(4) | daily_entries | ward_id | UUID | จับ wards.legacy_code เป็น UUID | TRANSFORMED | manage_data.php:79–109; import_legacy.py; DDL :41 |
| data_all | idate | date | daily_entries | service_date | DATE | วันที่บริการ ISO ค.ศ. หลังฟอร์มเดิมแปลง พ.ศ. | RENAMED | manage_data.php:79–109; import_legacy.py; DDL :42 |
| data_all | wage_type_id | int(1) | daily_entries | shift_type_id | INTEGER | lookup legacy_shift_id 1/2/3 เป็น PK จริง | TRANSFORMED | manage_data.php:79–109; import_legacy.py; DDL :43 |
| data_all | on_pt | int(11) | daily_entries | pt_on | INTEGER | ยกมาจากเวรก่อน PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :44 |
| data_all | on_nb | int(11) | daily_entries | nb_on | INTEGER | ยกมาจากเวรก่อน NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :45 |
| data_all | in_pt | int(11) | daily_entries | pt_in | INTEGER | รับใหม่ PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :46 |
| data_all | in_nb | int(11) | daily_entries | nb_in | INTEGER | รับใหม่ NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :47 |
| data_all | move_pt | int(11) | daily_entries | pt_move | INTEGER | รับย้าย PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :48 |
| data_all | move_nb | int(11) | daily_entries | nb_move | INTEGER | รับย้าย NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :49 |
| data_all | home_pt | int(11) | daily_entries | pt_home | INTEGER | จำหน่ายกลับบ้าน PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :50 |
| data_all | home_nb | int(11) | daily_entries | nb_home | INTEGER | จำหน่ายกลับบ้าน NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :51 |
| data_all | move_b_pt | int(11) | daily_entries | pt_move_b | INTEGER | จำหน่ายย้ายตึก PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :52 |
| data_all | move_b_nb | int(11) | daily_entries | nb_move_b | INTEGER | จำหน่ายย้ายตึก NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :53 |
| data_all | send_pt | int(11) | daily_entries | pt_send | INTEGER | ส่งต่อ PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :54 |
| data_all | send_nb | int(11) | daily_entries | nb_send | INTEGER | ส่งต่อ NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :55 |
| data_all | dead_pt | int(11) | daily_entries | pt_dead | INTEGER | เสียชีวิต PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :56 |
| data_all | dead_nb | int(11) | daily_entries | nb_dead | INTEGER | เสียชีวิต NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :57 |
| data_all | non_voluntary_pt | int(11) | daily_entries | pt_non_voluntary | INTEGER | ไม่สมัครใจอยู่ PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :58 |
| data_all | non_voluntary_nb | int(11) | daily_entries | nb_non_voluntary | INTEGER | ไม่สมัครใจอยู่ NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :59 |
| data_all | ad_pt | int(11) | daily_entries | pt_ad | INTEGER | รับและจำหน่ายวันเดียว A&D PT; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :60 |
| data_all | ad_nb | int(11) | daily_entries | nb_ad | INTEGER | รับและจำหน่ายวันเดียว A&D NB; นับ 0 ได้ | RENAMED | manage_data.php:8–25,81,95; report_day.php:196–210; import_legacy.py COUNTER_FIELDS; DDL :61 |
| data_all | patient_type5 | int(11) | daily_entries | patient_type5 | INTEGER | ประเภทผู้ป่วย 5 ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :62 |
| data_all | patient_type4 | int(11) | daily_entries | patient_type4 | INTEGER | ประเภทผู้ป่วย 4 ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :63 |
| data_all | patient_type3 | int(11) | daily_entries | patient_type3 | INTEGER | ประเภทผู้ป่วย 3 ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :64 |
| data_all | patient_type2 | int(11) | daily_entries | patient_type2 | INTEGER | ประเภทผู้ป่วย 2 ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :65 |
| data_all | patient_type1 | int(11) | daily_entries | patient_type1 | INTEGER | ประเภทผู้ป่วย 1 ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :66 |
| data_all | amount_bed | int(11) | daily_entries | amount_bed | INTEGER | ค่าเตียง snapshot รายเวร; NULL ใน CSV ว่างคง NULL; ค่า 0 ถูกปฏิเสธ | DIFFERENT | manage_data.php:79–109; import_legacy.py; DDL :67 |
| data_all | em_hn | int(11) | daily_entries | em_hn | INTEGER | บุคลากร HN ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :68 |
| data_all | em_rn | int(11) | daily_entries | em_rn | INTEGER | บุคลากร RN ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :69 |
| data_all | em_tn | int(11) | daily_entries | em_tn | INTEGER | บุคลากร TN ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :70 |
| data_all | em_pn | int(11) | daily_entries | em_pn | INTEGER | บุคลากร PN ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :71 |
| data_all | em_aid | int(11) | daily_entries | em_aid | INTEGER | บุคลากร AID ต่อเวร; รับ 0 และตรวจ int32 | MATCH | manage_data.php:26–36; productivity.php:133–201; schemas.py COUNTER_FIELDS; DDL :72 |
| data_all | i_status | int(1) | daily_entries | status | VARCHAR(16) | 0/ว่าง → unconfirmed, 1 → confirmed; ส่งกลับใช้ unconfirmed และ event ใหม่ | TRANSFORMED | manage_data.php:79–109; import_legacy.py; DDL :73 |
| data_all | last_date | datetime | daily_entries | updated_at,legacy_updated_at | TIMESTAMP WITH TIME ZONE, TIMESTAMP WITH TIME ZONE | เวลาแก้ล่าสุด ตีความ Bangkok ถ้าไม่มี offset; เก็บหลักฐานแยกหลังแก้ด้วย API | SPLIT | manage_data.php:79–109; import_legacy.py; DDL :74 |
| data_all | user_update | varchar(20) | daily_entries | created_by,updated_by | UUID, UUID | จับบัญชี active ผ่าน crosswalk เมื่อมี; fallback เป็นผู้ดำเนินการนำเข้า คอลัมน์ผู้สร้างใช้เพื่อรองรับระบบใหม่ | SPLIT | manage_data.php:79–109; import_legacy.py; DDL :75 |

## data_confirm

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| data_confirm | ward | varchar(4) | legacy_confirmation_records | ward_id,entry_id | UUID, UUID | รหัสหอ → UUID และร่วมจับคู่รายการเวร | SPLIT | confirm_data_save.php:11–14; import_legacy_confirmations.py; DDL :90 |
| data_confirm | idate | date | legacy_confirmation_records | service_date,entry_id | DATE, UUID | วันบริการ ISO และร่วมจับคู่รายการเวร | SPLIT | confirm_data_save.php:11–14; import_legacy_confirmations.py; DDL :91 |
| data_confirm | wage_type_id | int(1) | legacy_confirmation_records | legacy_shift_id,entry_id | SMALLINT, UUID | รหัสเวรเดิมคงใน history; ใช้ lookup เพื่อค้นรายการเวร | SPLIT | confirm_data_save.php:11–14; import_legacy_confirmations.py; DDL :92 |
| data_confirm | cdate | datetime | legacy_confirmation_records | confirmed_at | TIMESTAMP WITH TIME ZONE | เวลา Asia/Bangkok เมื่อไม่มี offset; ค่าว่างคง NULL | TRANSFORMED | confirm_data_save.php:11–14; import_legacy_confirmations.py; DDL :93 |
| data_confirm | cuser | varchar(20) | legacy_confirmation_records | legacy_account_ref,actor_id | VARCHAR(80), UUID | เก็บรหัสผู้ยืนยันและ lookup ผู้ใช้จริง; ไม่ทราบบัญชีให้ actor เป็น NULL | SPLIT | confirm_data_save.php:11–14; import_legacy_confirmations.py; DDL :94 |

## data_split_patient

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| data_split_patient | ward | varchar(4) | specialty_counts | entry_id | UUID | จับร่วมกับอีกฟิลด์และรหัสเวร 3 เพื่อหา entry | MERGED | manage_data.php:82–84,96–98; import_legacy_supplements.py; DDL :106 |
| data_split_patient | idate | date | specialty_counts | entry_id | UUID | จับร่วมกับอีกฟิลด์และรหัสเวร 3 เพื่อหา entry | MERGED | manage_data.php:82–84,96–98; import_legacy_supplements.py; DDL :107 |
| data_split_patient | obs_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว obs สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :108 |
| data_split_patient | nb_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว nb สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :109 |
| data_split_patient | gyn_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว gyn สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :110 |
| data_split_patient | surg_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว surg สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :111 |
| data_split_patient | med_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว med สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :112 |
| data_split_patient | psych_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว psych สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :113 |
| data_split_patient | skin_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว skin สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :114 |
| data_split_patient | ped_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ped สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :115 |
| data_split_patient | ortho_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ortho สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :116 |
| data_split_patient | eye_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว eye สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :117 |
| data_split_patient | ent_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ent สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :118 |
| data_split_patient | dent_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว dent สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :119 |
| data_split_patient | neuro_surg_n | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว neuro_surg สามัญ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :120 |
| data_split_patient | obs_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว obs พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :121 |
| data_split_patient | nb_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว nb พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :122 |
| data_split_patient | gyn_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว gyn พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :123 |
| data_split_patient | surg_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว surg พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :124 |
| data_split_patient | med_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว med พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :125 |
| data_split_patient | psych_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว psych พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :126 |
| data_split_patient | skin_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว skin พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :127 |
| data_split_patient | ped_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ped พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :128 |
| data_split_patient | ortho_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ortho พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :129 |
| data_split_patient | eye_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว eye พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :130 |
| data_split_patient | ent_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว ent พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :131 |
| data_split_patient | dent_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว dent พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :132 |
| data_split_patient | neuro_surg_s | int(11) | specialty_counts | specialty_code,category_code,count_value | VARCHAR(24), VARCHAR(1), INTEGER | แถว neuro_surg พิเศษ; คงค่าที่ export รวม 0 | SPLIT | manage_data.php:37–65,83,97; report_split_patient.php:216,390; SPLIT_FIELDS; DDL :133 |

## pressure

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| pressure | ward | varchar(4) | pressure_daily | ward_id | UUID | จับ UUID ผ่านรหัสหอ | TRANSFORMED | manage_data.php:67–68,86; pressure_rate.php:115–137; DDL :145 |
| pressure | idate | date | pressure_daily | service_date | DATE | วันบันทึกแผลกดทับ (ISO) | RENAMED | manage_data.php:67–68,86; pressure_rate.php:115–137; DDL :146 |
| pressure | do_pressure | int(10) | pressure_daily | stage2_4_cases | INTEGER | จำนวนครั้งแผลกดทับ ตามชื่อในระบบใหม่ | RENAMED | manage_data.php:67–68,86; pressure_rate.php:115–137; DDL :147 |
| pressure | risk_pressure | int(10) | pressure_daily | at_risk_patient_days | INTEGER | วันนอนผู้ป่วยเสี่ยง | RENAMED | manage_data.php:67–68,86; pressure_rate.php:115–137; DDL :148 |

## readmit

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| readmit | ward | varchar(4) | readmission_monthly | ward_id | UUID | จับ UUID ผ่านรหัสหอ | TRANSFORMED | manage_data.php:89–92,105–107; readmit_rate.php:116–166; import_legacy_supplements.py; DDL :161 |
| readmit | month1 | varchar(7) | readmission_monthly | reporting_month | DATE | YYYY-MM → วันที่ 1 ของเดือนรายงาน | TRANSFORMED | manage_data.php:89–92,105–107; readmit_rate.php:116–166; import_legacy_supplements.py; DDL :162 |
| readmit | idate | date | readmission_monthly | legacy_service_date | DATE | วันจากฟอร์มที่ใช้แก้ข้อมูลล่าสุดในต้นทาง เป็น Date แยกจาก updated_at; ข้อมูลก่อน 0009 ใช้ fallback เมื่อเข้าเงื่อนไข | RENAMED | manage_data.php:89–92,105–107; readmit_rate.php:116–166; import_legacy_supplements.py; DDL :163 |
| readmit | readmit_amount | int(5) | readmission_monthly | readmit_count | INTEGER | จำนวนกลับมารักษาซ้ำของเดือนรายงาน | RENAMED | manage_data.php:89–92,105–107; readmit_rate.php:116–166; import_legacy_supplements.py; DDL :164 |
| readmit | discharge_amount | int(5) | readmission_monthly | discharge_count | INTEGER | ฐานจำนวนจำหน่ายตามแบบกรอก | RENAMED | manage_data.php:89–92,105–107; readmit_rate.php:116–166; import_legacy_supplements.py; DDL :165 |

## tb_month

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| tb_month | month_id | varchar(2) | Application | เดือน/ป้าย/ลำดับ | Application value | เลขเดือนจาก date/monthrange | DERIVED | bed_rate.php:87; report/pressure_detail.php:30; occupancy.py:119; thai-date.mjs; DDL :178 |
| tb_month | month_fname | varchar(50) | Application | เดือน/ป้าย/ลำดับ | Application value | ชื่อเต็มจาก Thai date formatter | DERIVED | bed_rate.php:87; report/pressure_detail.php:30; occupancy.py:119; thai-date.mjs; DDL :179 |
| tb_month | month_sname | varchar(4) | Application | เดือน/ป้าย/ลำดับ | Application value | ชื่อย่อจาก formatter/รูปแบบรายงาน | DERIVED | bed_rate.php:87; report/pressure_detail.php:30; occupancy.py:119; thai-date.mjs; DDL :180 |
| tb_month | ordering | int(2) | Application | เดือน/ป้าย/ลำดับ | Application value | ลำดับปีงบ ต.ค.–ก.ย. จาก fiscal_year_months | DERIVED | bed_rate.php:87; report/pressure_detail.php:30; occupancy.py:119; thai-date.mjs; DDL :181 |

## tb_news

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| tb_news | id | int(11) | legacy_key_map | source_key_hash,target_id | VARCHAR(64), UUID | แฮชรหัสข่าวเดิม เชื่อม UUID ข่าว | TRANSFORMED | news_save.php:14–23; import_legacy_supplements.py; DDL :206 |
| tb_news | title_news | varchar(255) | announcements | title | VARCHAR(255) | ข้อความหัวข่าว 1–255 ตัวอักษรหลัง trim | RENAMED | news_save.php:14–23; import_legacy_supplements.py; DDL :207 |
| tb_news | detail_news | text | announcements | body | TEXT | เนื้อหาข่าว; ช่องว่างถูกปฏิเสธ | RENAMED | news_save.php:14–23; import_legacy_supplements.py; DDL :208 |
| tb_news | status_news | varchar(1) | announcements | published | BOOLEAN | 0/1 → boolean | TRANSFORMED | news_save.php:14–23; import_legacy_supplements.py; DDL :209 |
| tb_news | date_news | date | announcements | created_at | TIMESTAMP WITH TIME ZONE | รวมวันและเวลา Bangkok; วันที่หายปฏิเสธ | MERGED | news_save.php:14–23; import_legacy_supplements.py; DDL :210 |
| tb_news | time_news | time | announcements | created_at | TIMESTAMP WITH TIME ZONE | รวมวันและเวลา Bangkok; เวลาไม่ทราบใช้เที่ยงคืนพร้อม issue | MERGED | news_save.php:14–23; import_legacy_supplements.py; DDL :211 |
| tb_news | user_update | varchar(20) | announcements | updated_by,publisher_username | UUID, VARCHAR(80) | จับ UUID และชื่อ snapshot ผ่าน crosswalk; ไม่มีที่ยืนยันให้ NULL | SPLIT | news_save.php:14–23; import_legacy_supplements.py; DDL :212 |

## wage_type

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| wage_type | wage_type_id | int(1) | shift_types | legacy_shift_id | SMALLINT | เทียบรหัส 1/2/3 กับ PK ใหม่ | RENAMED | DDL wage_type:224–229; report_day.php:196; migration 0003; reports.py; DDL :225 |
| wage_type | wage_type_name | varchar(10) | shift_types | display_name | VARCHAR(80) | ชื่อเวรสำหรับฟอร์มและรายงานใหม่ | RENAMED | DDL wage_type:224–229; report_day.php:196; migration 0003; reports.py; DDL :226 |
| wage_type | wage_type_names | varchar(2) | — | — | — | ชื่อย่อใช้แสดงใน PHP เดิม; ใหม่ใช้ display_name แบบเดียวในเวรและรายงาน | INTENTIONALLY_EXCLUDED | DDL wage_type:224–229; report_day.php:196; migration 0003; reports.py; DDL :227 |

## ward

| Legacy Table | Legacy Field | Legacy Type | New Table | New Field | New Type | Transformation | Status | Evidence |
|---|---|---|---|---|---|---|---|---|
| ward | ward | varchar(4) | wards | legacy_code | VARCHAR(64) | คงรหัสเดิมเป็น lookup อ้างอิง | RENAMED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :243 |
| ward | name | varchar(250) | wards | name | VARCHAR(160) | ชื่อเต็มใน catalog; target 160 ต้องตรวจความยาวก่อนรับชื่อจาก export รอบจริง | DIFFERENT | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :244 |
| ward | old_code | varchar(3) | — | — | — | รหัสเก่าซ้อนกับ ward; ไม่พบการอ้างในการอ่าน PHP ที่ตรวจ | INTENTIONALLY_EXCLUDED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :245 |
| ward | spclty | varchar(2) | — | — | — | metadata หอ; รายงานใช้สาขาจาก data_split_patient | INTENTIONALLY_EXCLUDED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :246 |
| ward | bedcount | int(11) | — | — | — | ค่าตั้งต้นไม่มีวันที่มีผล จึงไม่สร้าง ward_capacity_history จากค่านี้; รายงานใช้ amount_bed | INTENTIONALLY_EXCLUDED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :247 |
| ward | shortname | varchar(20) | wards | short_name | VARCHAR(40) | ชื่อย่อแบบ nullable ใน migration 0008 | RENAMED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :248 |
| ward | sss_code | varchar(10) | — | — | — | รหัสสังกัด ไม่มีการอ่านใช้ใน PHP ที่ตรวจ | INTENTIONALLY_EXCLUDED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :249 |
| ward | hos_guid | varchar(38) | — | — | — | รหัสอ้างอิงภายนอก ไม่มีการอ่านใช้ใน PHP ที่ตรวจ | INTENTIONALLY_EXCLUDED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :250 |
| ward | ward_group | int(1) | wards | report_group | SMALLINT | กลุ่มรายงานอ้างอิง 0/1/2 ตาม catalog | RENAMED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :251 |
| ward | ordering | int(3) | wards | display_order | INTEGER | ลำดับจาก catalog อ้างอิง | RENAMED | DDL ward:242–254; menu.php:21; migrations 0003/0005/0008; PHP schema audit; DDL :252 |

<details>
<summary>สรุปจาก Phase 0–1</summary>

# ภาพรวมการจับคู่ฐานข้อมูล

| Legacy DDL | เป้าหมายที่มีในระบบใหม่ |
|---|---|
| data_all | daily_entries ต่อหอ วันบริการ และเวร |
| data_confirm | legacy_confirmation_records; submission_events บันทึกการเปลี่ยนสถานะในระบบใหม่ |
| data_split_patient | specialty_counts ต่อรายการเวรและสาขา |
| pressure | pressure_daily ต่อหอและวัน |
| readmit | readmission_monthly ต่อหอและเดือน |
| tb_news | announcements |
| ward | wards และ ward_capacity_history เมื่อมีวันที่มีผล |
| wage_type | shift_types จับคู่ด้วย legacy_shift_id |
| account | users และสิทธิ์แบบ global/ตามหอ พร้อม crosswalk ผู้ใช้เมื่อจำเป็น |
| tb_month | ตัวช่วยวันเดือนในโค้ดใหม่ |

อ้างอิง `db/db_inpatient.sql:22,40,89,105,144,160,177,205,224,242` และ `backend/app/models.py:34–319` การเทียบ constraints เริ่มใน Phase 2

## คีย์และความหมายข้อมูลที่ยืนยันจาก DDL

| Legacy / ที่มา | ฟิลด์และคีย์หลัก | ปลายทาง / หลักฐาน |
|---|---|---|
| data_all :40–79 | ward varchar(4), idate date, wage_type_id int; index แยก ไม่ได้ประกาศ PK/unique ร่วม; ตัวนับ nullable | daily_entries FK UUID หอ, FK integer เวร, service_date, unique 3 ฟิลด์, counter integer nonnegative, amount_bed nullable หรือ >0; models.py:136–190 |
| สถานะ/ยอดเวร | i_status 0/1, last_date, user_update; on_pt/on_nb ถึง ad_pt/ad_nb, patient_type1…5, em_* | status string, updated_at และ event provenance; เปลี่ยนชื่อ `on_pt → pt_on` ตาม schema และ CLI ตรวจ blank แยกจาก 0 |
| data_confirm :89–95 | ward/idate/wage_type_id อ้างคีย์ธุรกิจ; cdate, cuser nullable; ไม่มี PK | legacy_confirmation_records เก็บ audit เก่าและ mapping ผู้ใช้แบบ nullable; submission_events สำหรับเหตุการณ์ใหม่ models.py:237–251,288–305 |
| data_split_patient :105–134 | ward, idate, 26 คอลัมน์ *_n/*_s nullable ไม่มีคีย์ unique | specialty_counts คีย์ entry_id+specialty_code+category_code แถวต่อสาขา; จับกับเวรบ่ายก่อน import models.py:192–203 |
| pressure :144–150 | PK ward+idate, do_pressure/risk_pressure nullable | pressure_daily PK ward_id+service_date, stage2_4_cases/at_risk_patient_days เป็น int nonnegative; แถว 0/0 เป็นข้อมูล มีข้อยกเว้นสำหรับ NULL |
| readmit :160–167 | PK ward+month1 varchar(7); idate คือวันเขียน; readmit_amount/discharge_amount nullable | readmission_monthly PK ward_id+reporting_month วันแรกเดือน; readmit_count/discharge_count; การนำเข้าเก็บวันที่ต้นทางแยกตาม provenance |
| tb_news :205–214 | id PK, title_news/detail_news, status_news, date_news/time_news และ user_update | announcements UUID, published boolean, created_at และ publisher_username; mapping ผู้เผยแพร่ผ่าน crosswalk |
| ward :242–254 | ward PK, name/shortname, ward_group, ordering, bedcount, รหัสอ้างอิง | wards.legacy_code/short_name/report_group/display_order; ward_capacity_history มี effective_from/to B ของรายงานเดิมมาจาก data_all.amount_bed คนละเรื่องกับความจุอ้างอิง |
| wage_type :224–229 | wage_type_id PK, wage_type_name/names | shift_types.legacy_shift_id unique; ทดสอบใช้ surrogate id ที่ต่าง 1/2/3 |
| account :22–29 | user_login PK, id เป็นคอลัมน์แยก nullable, ward เป็น scope | users/roles/auth_sessions, ใช้บัญชีใหม่ที่จับคู่ explicit และเก็บ password hash ของระบบใหม่; ไม่ใช้ค่ารหัสจาก DDL |
| tb_month :177–183 | month_id PK, ชื่อเต็ม/ย่อ, ordering | thai-date.mjs และ occupancy.fiscal_year_months; ปี พ.ศ. แสดงโดยใช้ +543 |

Phase 2 ควรทำ field-level crosswalk และชุดทดสอบซ้ำ/NULL/คีย์ชนกันกับข้อมูลสมมติ โดยตรวจ `backend/docs/legacy_import.md` และ `docs/parity-phase-5-import.md` ก่อนเปลี่ยน migration

</details>

## Phase 11 · ข้อมูลย้อนหลัง

ตรวจชื่อช่อง DDL หกตาราง 35 + 5 + 28 + 4 + 5 + 7 = 84 ช่อง ตัวอ่าน data_all รับทั้ง on_pt และ pt_on โดยไม่ยอมให้ส่งทั้งคู่ในไฟล์เดียว แยกวันที่ต้นทางจากวันที่แก้ข้อมูลและตรวจ parent ของเวรบ่ายด้วย legacy_shift_id ใช้ schema 0009 เดิม · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

ทวนบน PostgreSQL 17 แยก ไม่มีการแก้ schema การทดสอบนำเข้าซ้ำและกู้คืนดู [FINAL_QA](FINAL_QA.md) ห้ามอนุมานความครบของข้อมูลจริงจาก 31 แถวจำลอง
