# พจนานุกรมข้อมูล MySQL ต้นฉบับ

จาก DDL ที่ตรวจ 10 ตาราง อ่านคำนิยามเท่านั้น ความยาวใน `INT(n)` คือ display width ไม่ใช่ขอบเขตตัวเลข ดู [คีย์/ดัชนี](LEGACY_SCHEMA.md)

## account

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `id` | `int(11)` | YES | `NULL` | — | 23 | เก็บ id เป็น alias ในไฟล์ crosswalk; PostgreSQL ใช้ UUID |
| `user_login` | `varchar(20)` | NO | `''` | — | 24 | คงชื่อแสดงและสร้าง normalized สำหรับ lookup; alias แยกใน crosswalk |
| `pass_login` | `varchar(20)` | YES | `NULL` | — | 25 | แยกข้อมูลรับรอง; สมัครด้วย hash ใหม่และปฏิเสธคอลัมน์รหัสผ่านใน CSV |
| `user_name` | `varchar(150)` | YES | `NULL` | — | 26 | ชื่อแสดงของบัญชี nullable |
| `ward` | `varchar(4)` | YES | `NULL` | — | 27 | รหัส 00 → system_admin; หออื่นเป็น ward_recorder เฉพาะหอที่ map ได้; ไม่สร้าง role จากรายงาน |

## data_all

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | YES | `NULL` | — | 41 | จับ wards.legacy_code เป็น UUID |
| `idate` | `date` | YES | `NULL` | — | 42 | วันที่บริการ ISO ค.ศ. หลังฟอร์มเดิมแปลง พ.ศ. |
| `wage_type_id` | `int(1)` | YES | `NULL` | — | 43 | lookup legacy_shift_id 1/2/3 เป็น PK จริง |
| `on_pt` | `int(11)` | YES | `NULL` | — | 44 | ยกมาจากเวรก่อน PT; นับ 0 ได้ |
| `on_nb` | `int(11)` | YES | `NULL` | — | 45 | ยกมาจากเวรก่อน NB; นับ 0 ได้ |
| `in_pt` | `int(11)` | YES | `NULL` | — | 46 | รับใหม่ PT; นับ 0 ได้ |
| `in_nb` | `int(11)` | YES | `NULL` | — | 47 | รับใหม่ NB; นับ 0 ได้ |
| `move_pt` | `int(11)` | YES | `NULL` | — | 48 | รับย้าย PT; นับ 0 ได้ |
| `move_nb` | `int(11)` | YES | `NULL` | — | 49 | รับย้าย NB; นับ 0 ได้ |
| `home_pt` | `int(11)` | YES | `NULL` | — | 50 | จำหน่ายกลับบ้าน PT; นับ 0 ได้ |
| `home_nb` | `int(11)` | YES | `NULL` | — | 51 | จำหน่ายกลับบ้าน NB; นับ 0 ได้ |
| `move_b_pt` | `int(11)` | YES | `NULL` | — | 52 | จำหน่ายย้ายตึก PT; นับ 0 ได้ |
| `move_b_nb` | `int(11)` | YES | `NULL` | — | 53 | จำหน่ายย้ายตึก NB; นับ 0 ได้ |
| `send_pt` | `int(11)` | YES | `NULL` | — | 54 | ส่งต่อ PT; นับ 0 ได้ |
| `send_nb` | `int(11)` | YES | `NULL` | — | 55 | ส่งต่อ NB; นับ 0 ได้ |
| `dead_pt` | `int(11)` | YES | `NULL` | — | 56 | เสียชีวิต PT; นับ 0 ได้ |
| `dead_nb` | `int(11)` | YES | `NULL` | — | 57 | เสียชีวิต NB; นับ 0 ได้ |
| `non_voluntary_pt` | `int(11)` | YES | `NULL` | — | 58 | ไม่สมัครใจอยู่ PT; นับ 0 ได้ |
| `non_voluntary_nb` | `int(11)` | YES | `NULL` | — | 59 | ไม่สมัครใจอยู่ NB; นับ 0 ได้ |
| `ad_pt` | `int(11)` | YES | `NULL` | — | 60 | รับและจำหน่ายวันเดียว A&D PT; นับ 0 ได้ |
| `ad_nb` | `int(11)` | YES | `NULL` | — | 61 | รับและจำหน่ายวันเดียว A&D NB; นับ 0 ได้ |
| `patient_type5` | `int(11)` | YES | `NULL` | — | 62 | ประเภทผู้ป่วย 5 ต่อเวร; รับ 0 และตรวจ int32 |
| `patient_type4` | `int(11)` | YES | `NULL` | — | 63 | ประเภทผู้ป่วย 4 ต่อเวร; รับ 0 และตรวจ int32 |
| `patient_type3` | `int(11)` | YES | `NULL` | — | 64 | ประเภทผู้ป่วย 3 ต่อเวร; รับ 0 และตรวจ int32 |
| `patient_type2` | `int(11)` | YES | `NULL` | — | 65 | ประเภทผู้ป่วย 2 ต่อเวร; รับ 0 และตรวจ int32 |
| `patient_type1` | `int(11)` | YES | `NULL` | — | 66 | ประเภทผู้ป่วย 1 ต่อเวร; รับ 0 และตรวจ int32 |
| `amount_bed` | `int(11)` | YES | `NULL` | — | 67 | ค่าเตียง snapshot รายเวร; NULL ใน CSV ว่างคง NULL; ค่า 0 ถูกปฏิเสธ |
| `em_hn` | `int(11)` | YES | `NULL` | — | 68 | บุคลากร HN ต่อเวร; รับ 0 และตรวจ int32 |
| `em_rn` | `int(11)` | YES | `NULL` | — | 69 | บุคลากร RN ต่อเวร; รับ 0 และตรวจ int32 |
| `em_tn` | `int(11)` | YES | `NULL` | — | 70 | บุคลากร TN ต่อเวร; รับ 0 และตรวจ int32 |
| `em_pn` | `int(11)` | YES | `NULL` | — | 71 | บุคลากร PN ต่อเวร; รับ 0 และตรวจ int32 |
| `em_aid` | `int(11)` | YES | `NULL` | — | 72 | บุคลากร AID ต่อเวร; รับ 0 และตรวจ int32 |
| `i_status` | `int(1)` | YES | `NULL` | — | 73 | 0/ว่าง → unconfirmed, 1 → confirmed; ส่งกลับใช้ unconfirmed และ event ใหม่ |
| `last_date` | `datetime` | YES | `NULL` | — | 74 | เวลาแก้ล่าสุด ตีความ Bangkok ถ้าไม่มี offset; เก็บหลักฐานแยกหลังแก้ด้วย API |
| `user_update` | `varchar(20)` | YES | `NULL` | — | 75 | จับบัญชี active ผ่าน crosswalk เมื่อมี; fallback เป็นผู้ดำเนินการนำเข้า คอลัมน์ผู้สร้างใช้เพื่อรองรับระบบใหม่ |

## data_confirm

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | YES | `NULL` | — | 90 | รหัสหอ → UUID และร่วมจับคู่รายการเวร |
| `idate` | `date` | YES | `NULL` | — | 91 | วันบริการ ISO และร่วมจับคู่รายการเวร |
| `wage_type_id` | `int(1)` | YES | `NULL` | — | 92 | รหัสเวรเดิมคงใน history; ใช้ lookup เพื่อค้นรายการเวร |
| `cdate` | `datetime` | YES | `NULL` | — | 93 | เวลา Asia/Bangkok เมื่อไม่มี offset; ค่าว่างคง NULL |
| `cuser` | `varchar(20)` | YES | `NULL` | — | 94 | เก็บรหัสผู้ยืนยันและ lookup ผู้ใช้จริง; ไม่ทราบบัญชีให้ actor เป็น NULL |

## data_split_patient

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | YES | `NULL` | — | 106 | จับร่วมกับอีกฟิลด์และรหัสเวร 3 เพื่อหา entry |
| `idate` | `date` | YES | `NULL` | — | 107 | จับร่วมกับอีกฟิลด์และรหัสเวร 3 เพื่อหา entry |
| `obs_n` | `int(11)` | YES | `NULL` | — | 108 | แถว obs สามัญ; คงค่าที่ export รวม 0 |
| `nb_n` | `int(11)` | YES | `NULL` | — | 109 | แถว nb สามัญ; คงค่าที่ export รวม 0 |
| `gyn_n` | `int(11)` | YES | `NULL` | — | 110 | แถว gyn สามัญ; คงค่าที่ export รวม 0 |
| `surg_n` | `int(11)` | YES | `NULL` | — | 111 | แถว surg สามัญ; คงค่าที่ export รวม 0 |
| `med_n` | `int(11)` | YES | `NULL` | — | 112 | แถว med สามัญ; คงค่าที่ export รวม 0 |
| `psych_n` | `int(11)` | YES | `NULL` | — | 113 | แถว psych สามัญ; คงค่าที่ export รวม 0 |
| `skin_n` | `int(11)` | YES | `NULL` | — | 114 | แถว skin สามัญ; คงค่าที่ export รวม 0 |
| `ped_n` | `int(11)` | YES | `NULL` | — | 115 | แถว ped สามัญ; คงค่าที่ export รวม 0 |
| `ortho_n` | `int(11)` | YES | `NULL` | — | 116 | แถว ortho สามัญ; คงค่าที่ export รวม 0 |
| `eye_n` | `int(11)` | YES | `NULL` | — | 117 | แถว eye สามัญ; คงค่าที่ export รวม 0 |
| `ent_n` | `int(11)` | YES | `NULL` | — | 118 | แถว ent สามัญ; คงค่าที่ export รวม 0 |
| `dent_n` | `int(11)` | YES | `NULL` | — | 119 | แถว dent สามัญ; คงค่าที่ export รวม 0 |
| `neuro_surg_n` | `int(11)` | YES | `NULL` | — | 120 | แถว neuro_surg สามัญ; คงค่าที่ export รวม 0 |
| `obs_s` | `int(11)` | YES | `NULL` | — | 121 | แถว obs พิเศษ; คงค่าที่ export รวม 0 |
| `nb_s` | `int(11)` | YES | `NULL` | — | 122 | แถว nb พิเศษ; คงค่าที่ export รวม 0 |
| `gyn_s` | `int(11)` | YES | `NULL` | — | 123 | แถว gyn พิเศษ; คงค่าที่ export รวม 0 |
| `surg_s` | `int(11)` | YES | `NULL` | — | 124 | แถว surg พิเศษ; คงค่าที่ export รวม 0 |
| `med_s` | `int(11)` | YES | `NULL` | — | 125 | แถว med พิเศษ; คงค่าที่ export รวม 0 |
| `psych_s` | `int(11)` | YES | `NULL` | — | 126 | แถว psych พิเศษ; คงค่าที่ export รวม 0 |
| `skin_s` | `int(11)` | YES | `NULL` | — | 127 | แถว skin พิเศษ; คงค่าที่ export รวม 0 |
| `ped_s` | `int(11)` | YES | `NULL` | — | 128 | แถว ped พิเศษ; คงค่าที่ export รวม 0 |
| `ortho_s` | `int(11)` | YES | `NULL` | — | 129 | แถว ortho พิเศษ; คงค่าที่ export รวม 0 |
| `eye_s` | `int(11)` | YES | `NULL` | — | 130 | แถว eye พิเศษ; คงค่าที่ export รวม 0 |
| `ent_s` | `int(11)` | YES | `NULL` | — | 131 | แถว ent พิเศษ; คงค่าที่ export รวม 0 |
| `dent_s` | `int(11)` | YES | `NULL` | — | 132 | แถว dent พิเศษ; คงค่าที่ export รวม 0 |
| `neuro_surg_s` | `int(11)` | YES | `NULL` | — | 133 | แถว neuro_surg พิเศษ; คงค่าที่ export รวม 0 |

## pressure

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | NO | `''` | — | 145 | จับ UUID ผ่านรหัสหอ |
| `idate` | `date` | NO | `'0000-00-00'` | — | 146 | วันบันทึกแผลกดทับ (ISO) |
| `do_pressure` | `int(10)` | YES | `NULL` | — | 147 | จำนวนครั้งแผลกดทับ ตามชื่อในระบบใหม่ |
| `risk_pressure` | `int(10)` | YES | `NULL` | — | 148 | วันนอนผู้ป่วยเสี่ยง |

## readmit

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | NO | `''` | — | 161 | จับ UUID ผ่านรหัสหอ |
| `month1` | `varchar(7)` | NO | `''` | — | 162 | YYYY-MM → วันที่ 1 ของเดือนรายงาน |
| `idate` | `date` | NO | `'0000-00-00'` | — | 163 | วันจากฟอร์มที่ใช้แก้ข้อมูลล่าสุดในต้นทาง เป็น Date แยกจาก updated_at; ข้อมูลก่อน 0009 ใช้ fallback เมื่อเข้าเงื่อนไข |
| `readmit_amount` | `int(5)` | YES | `NULL` | — | 164 | จำนวนกลับมารักษาซ้ำของเดือนรายงาน |
| `discharge_amount` | `int(5)` | YES | `NULL` | — | 165 | ฐานจำนวนจำหน่ายตามแบบกรอก |

## tb_month

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `month_id` | `varchar(2)` | NO | `''` | — | 178 | เลขเดือนจาก date/monthrange |
| `month_fname` | `varchar(50)` | YES | `NULL` | — | 179 | ชื่อเต็มจาก Thai date formatter |
| `month_sname` | `varchar(4)` | YES | `NULL` | — | 180 | ชื่อย่อจาก formatter/รูปแบบรายงาน |
| `ordering` | `int(2)` | YES | `NULL` | — | 181 | ลำดับปีงบ ต.ค.–ก.ย. จาก fiscal_year_months |

## tb_news

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `id` | `int(11)` | NO | `—` | YES | 206 | แฮชรหัสข่าวเดิม เชื่อม UUID ข่าว |
| `title_news` | `varchar(255)` | YES | `NULL` | — | 207 | ข้อความหัวข่าว 1–255 ตัวอักษรหลัง trim |
| `detail_news` | `text` | YES | `—` | — | 208 | เนื้อหาข่าว; ช่องว่างถูกปฏิเสธ |
| `status_news` | `varchar(1)` | YES | `NULL` | — | 209 | 0/1 → boolean |
| `date_news` | `date` | YES | `NULL` | — | 210 | รวมวันและเวลา Bangkok; วันที่หายปฏิเสธ |
| `time_news` | `time` | YES | `NULL` | — | 211 | รวมวันและเวลา Bangkok; เวลาไม่ทราบใช้เที่ยงคืนพร้อม issue |
| `user_update` | `varchar(20)` | YES | `NULL` | — | 212 | จับ UUID และชื่อ snapshot ผ่าน crosswalk; ไม่มีที่ยืนยันให้ NULL |

## wage_type

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `wage_type_id` | `int(1)` | NO | `'0'` | — | 225 | เทียบรหัส 1/2/3 กับ PK ใหม่ |
| `wage_type_name` | `varchar(10)` | YES | `NULL` | — | 226 | ชื่อเวรสำหรับฟอร์มและรายงานใหม่ |
| `wage_type_names` | `varchar(2)` | YES | `NULL` | — | 227 | ชื่อย่อใช้แสดงใน PHP เดิม; ใหม่ใช้ display_name แบบเดียวในเวรและรายงาน |

## ward

| ฟิลด์ | ชนิด DDL | Nullable | Default | Auto increment | บรรทัด | ความหมาย |
|---|---|---|---|---|---:|---|
| `ward` | `varchar(4)` | NO | `''` | — | 243 | คงรหัสเดิมเป็น lookup อ้างอิง |
| `name` | `varchar(250)` | YES | `NULL` | — | 244 | ชื่อเต็มใน catalog; target 160 ต้องตรวจความยาวก่อนรับชื่อจาก export รอบจริง |
| `old_code` | `varchar(3)` | YES | `NULL` | — | 245 | รหัสเก่าซ้อนกับ ward; ไม่พบการอ้างในการอ่าน PHP ที่ตรวจ |
| `spclty` | `varchar(2)` | YES | `NULL` | — | 246 | metadata หอ; รายงานใช้สาขาจาก data_split_patient |
| `bedcount` | `int(11)` | YES | `NULL` | — | 247 | ค่าตั้งต้นไม่มีวันที่มีผล จึงไม่สร้าง ward_capacity_history จากค่านี้; รายงานใช้ amount_bed |
| `shortname` | `varchar(20)` | YES | `NULL` | — | 248 | ชื่อย่อแบบ nullable ใน migration 0008 |
| `sss_code` | `varchar(10)` | YES | `NULL` | — | 249 | รหัสสังกัด ไม่มีการอ่านใช้ใน PHP ที่ตรวจ |
| `hos_guid` | `varchar(38)` | YES | `NULL` | — | 250 | รหัสอ้างอิงภายนอก ไม่มีการอ่านใช้ใน PHP ที่ตรวจ |
| `ward_group` | `int(1)` | YES | `NULL` | — | 251 | กลุ่มรายงานอ้างอิง 0/1/2 ตาม catalog |
| `ordering` | `int(3)` | YES | `NULL` | — | 252 | ลำดับจาก catalog อ้างอิง |
