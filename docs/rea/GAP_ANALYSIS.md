# ตารางช่องว่าง Phase 1

API ในตารางอยู่ใต้ `/api/v1` Stated parity ใช้ซอร์ส revision ปัจจุบันและผลทดสอบใน [TEST_RESULTS](TEST_RESULTS.md) Priority P0 คือความถูกต้องข้อมูลร้ายแรง P1 สูตร/ฟังก์ชันหลัก P2 ความสามารถรอง P3 การแสดงผล

| ID | Feature | Legacy File | New File | API | Status | Gap | Priority |
|---|---|---|---|---|---|---|---|
| W01 | เข้า ออก และสิทธิ์อ่าน | login_check.php:20–37,menu.php:14–45 | api.py:178–259, permissions.py:11–77 | /auth/login, /auth/logout | MATCH | ทดสอบจำกัด scope 8 บัญชี การให้หลายหอเป็นความสามารถใหม่ | P2 |
| W02 | สร้างและแก้ไขเวร | insert_data.php:180–197,manage_data.php:79–109 | api.py:650–683,744–769,816–847 | /entry-form, /entries/{id} | MATCH | ต่างรูปแบบ validation และการป้องกันเขียนซ้ำ ผล readback P1 ผ่าน | P1 |
| W03 | ยืนยัน ส่งกลับ และ audit | confirm_data_save.php:12–16,return_save.php:10–12 | api.py:784–815,849–898 | /entries/{id}/confirm, /return, /events | DIFFERENT | รุ่นใหม่มีเหตุผลและเหตุการณ์ พร้อม admin scope | P1 |
| W04 | ตัวนับสาขาและสถานะข้อมูล | manage_data.php:41,55,83,97 | api.py:158–177,630–648, models.py:192–203 | /entries | DIFFERENT | PHP อ่านชื่อ GYN ผิดและ insert SKIN สามัญใช้พิเศษ รุ่นใหม่ map ตามช่อง | P0 |
| W05 | ข่าว | news_save.php:14–24 | api.py:440–487 | /news | MATCH | ร่าง/เผยแพร่และผู้ประกาศผ่านชุดทดสอบสมมติ | P2 |
| W06 | ความพึงพอใจภายนอก | menu.php:21 | lib/satisfaction.mjs, components/shell/ShellFrame.jsx | URL ภายนอก | UNVERIFIED | รุ่นใหม่มีทางเข้าที่ตั้งค่าได้ จับคู่บัญชีและสิทธิ์เข้า contentment ยังขาดสัญญาปลายทาง | P2 |
| W07 | ประวัติ migrate | db/db_inpatient.sql:40–167 | app/cli, models.py:253–319 | /entries/{id}/events | PARTIAL | คีย์เก่าและ nullable ต้องตรวจ dedup/provenance ด้วย fixtures; รอบนี้ตรวจ DDL และซอร์ส | P0 |
| R01 | รายวัน NB | report_day.php:299–302,report/report_day_r.php:156,275–278 | reports.py:49–79,81–169 | /reports/summary/daily | DIFFERENT | Print D_NB คาด 0 จริง 2, PD_NB คาด 4 จริง 2 ตรวจ HTTP | P1 |
| R02 | รายวันทุกตึก | report_day_all.php:137–176,report/report_day_all_r.php:107–149 | reports.py:116–131, report-view.mjs:122–139 | /reports/summary/daily-all | PARTIAL | ยอดต่อหอตรง ใหม่เพิ่มแถวรวมตาม scope และ Excel XML มีช่องลงชื่อของ R02 | P2 |
| R03 | รายเดือน NB/เตียง | report_month.php:228–242,399,546–607,764,766; report/report_month_r.php:286,508,698,700 | reports.py:149–156,291–307 | /reports/summary/monthly | PARTIAL | ฐานเตียงและตัวกรอง P1 ตรง; NB สะสมต่างตามบล็อก PHP | P1 |
| R04 | คงพยาบาลวัน | on_pt_day.php:314,497; report/on_pt_day_r.php:262,445 | reports.py:81–169 | /reports/summary/census-day | PARTIAL | ย้าย NB และลำดับกลุ่มหอกระทบการรวม | P1 |
| R05 | คงพยาบาลเดือน | on_pt.php:267–294,451,764; report/on_pt_r.php:325,410,638,723 | reports.py:98–113,331–335 | /reports/summary/census-month | PARTIAL | ค่าเฉลี่ย PT แบบช่วงตรง ส่วน NB print/Excel และยอด NB บางแถวต่าง | P1 |
| R06 | Turnover | bed_turn_overrate.php:123–224,report/bed_turn_overrate_r.php:77–177 | reports.py:170–216 | /reports/summary/turnover | PARTIAL | รายหอตรง ตัวรวม PHP GROUP BY ไม่กำหนดแถวฐานเตียง | P1 |
| R07 | LOS | los.php:131–174,report/los_r.php:86–129 | reports.py:180–205 | /reports/summary/los | MATCH | ค่าบวกใน fixture ตรง แสดงศูนย์/เดือนขาดต้องตรวจเพิ่ม | P1 |
| R08 | ครองเตียง | bed_rate.php:141–188,361–369,report/bed_rate_r.php:95–148 | occupancy.py:131–248 | /reports/occupancy | PARTIAL | ฐานแถวรวมเลือกคนละวิธีและปัด tie คนละแบบ รอเกณฑ์ฐานเตียงย้อนหลัง | P1 |
| R09 | Productivity แยกช่อง | productivity.php:177–229,report/productivity_r.php:125–169 | reports.py:219–237 | /reports/summary/productivity | DIFFERENT | จอ 4/12 กรณีต่าง พิมพ์และ Excel ตรงนิพจน์เท่าที่ตรวจ | P1 |
| R09A | Productivity แถวรวม | productivity.php:233–324,report/productivity_r.php:173–264 | reports.py:228–237 | /reports/summary/productivity | MISSING | มีใน PHP เมื่อ kk=1 แต่ใหม่ไม่มี; เกณฑ์ประเภท 5 ต้องยืนยัน | P2 |
| R09B | เอกสารพิมพ์ PHP R09 เต็ม | report/productivity_r.php:76–82 | components/ReportViewer.jsx | /reports/summary/productivity | BLOCKED | PHP อ่านตัวแปรผล SQL ผิดก่อนถึงนิพจน์ ไม่มีผลเต็มในหลักฐานรอบนี้ | P1 |
| R10 | สาขา | report_split_patient.php:199–267,report/split_patient_r.php:108–113,248–253,566 | reports.py:240–273 | /reports/summary/specialty | PARTIAL | ใหม่ 13 สาขาและรวมทุกหอ Print/Excel PHP มีช่องที่หายและอ่านแถวเดียว | P1 |
| R11 | Skill Mix | power_rate.php:120–143,report/power_rate_r.php:78–101 | reports.py:170–185 | /reports/summary/skill-mix | PARTIAL | ค่าปกติ 60 ตรง ฐานศูนย์เมื่อมีแถว PHP 0.00 ใหม่ null | P2 |
| R12 | ชั่วโมงต่อวันนอน | hour_per_sleep.php:120–171,report/hour_per_sleep_r.php:78–129 | reports.py:170–185 | /reports/summary/nursing-hours | PARTIAL | ค่าปกติ 8.33 ตรง ฐานศูนย์เมื่อมีแถว PHP 0.00 ใหม่ null | P2 |
| R13 | แผลกดทับอัตรา | pressure_rate.php:115–174,report/pressure_rate_r.php:64–121 | reports.py:170–175 | /reports/summary/pressure | DIFFERENT | 0/0 PHP จอ 0.00 ใหม่ null ตาม D08; 3/60 ตรง | P2 |
| R14 | แผลกดทับรายละเอียด | report/pressure_detail.php:45–119 | reports.py:310–326 | /reports/summary/pressure-detail | MATCH | แถววันที่ขาด/ศูนย์/อธิกสุรทินตรงหลักฐานข้อมูล ไม่มี Excel PHP เฉพาะ | P2 |
| R15 | รีแอดมิต Excel | readmit_rate.php:70,116–166; report/readmit_rate_r.php | lib/report-view.mjs:122–139, reports.py:175–176 | /reports/summary/readmission | DIFFERENT | PHP Excel เปิด bed-rate; UI ใหม่ออก readmission ค่าแจกรายหอ/รวมตามสูตร | P1 |

## เพิ่มเติมจาก Phase 2

[Database gaps DB01–DB13](database/DATABASE_GAPS.md) บันทึกหลักฐานระดับ schema และ importer แก้ 6 กลุ่ม ได้แก่ provenance ของ data_all/readmit, timezone และ occurrence ของประวัติยืนยัน, หัวข่าวที่เกิน 240, ดัชนี crosswalk และ reason code ข้อจำกัด late provenance, NULL ตัวนับ, คีย์ซ้ำและฐานเตียงย้อนหลังรอตรวจ staged export ตามเฟสงาน

## Phase 3 · [ตารางก่อนและหลัง](daily-entry/DAILY_ENTRY_GAPS.md)

E01–04 และ E09 FIXED ทดสอบแล้ว ป้องกันสูญเสียสาขา ป้องกันทับค่าข้ามหน้า แยกแผลกดทับที่ยังไม่ได้บันทึก ตรวจวันและ PK และไม่เพิ่มรุ่นเมื่อมีเพียง NULL ส่วน E05–06 MATCH E07–08 คงการป้องกันความผิดพลาดของระบบใหม่ ไม่แก้สูตรรายงาน

## Phase 4

[W4-01 ถึง W4-09](workflow/WORKFLOW_GAPS.md) บันทึกก่อนและหลัง การจัดการสิทธิ์ยังใช้กฎเดิมสำหรับรายงาน ไม่มีการแก้สูตร

## Phase 5

ค่าที่ต่างจาก PHP ใน R01/R03/R04/R05 102 เซลล์อธิบายได้ตามตัวแปรเดิม การตัดตัวหารศูนย์ และกติกาที่เลือก R02 สูตรแถวเวรตรง 120/120 [รายละเอียด](report-analysis/CELL_COMPARISON.md)

## Phase 6 · 13 ธันวาคม 2569

แก้ R06-F02 และ R08-F02/F13/F16/F17 รวม 5 รหัส คงความต่างการแสดงศูนย์ใน R07-F12 และ R08-F14 ส่วนฐานเตียงและการขาดดึกวันที่ 1 ยังรอการตัดสิน [ผลต่างตามช่องทาง](bed-statistics/CELL_COMPARISON.md)

## Phase 7 · ผลปิดช่องว่าง R09

| ID | ผลล่าสุด | หลักฐาน |
|---|---|---|
| R09 | FIXED และ VERIFIED ตามตัวอย่าง | [F33–35](reports/R09.md) จาก 4/12 คู่ต่างเหลือ 0/12 |
| R09A | MATCH เส้นทางปกติ · BLOCKED เกณฑ์เปิด F36 | ทุกหอแสดงแยกตามสิทธิ์ เมื่อบังคับ kk=1 จอ PHP ว่าง 31 ช่อง |
| R09B | BLOCKED เฉพาะเอกสาร PHP เต็ม | PHP 8.4 หยุดก่อนแสดงตัวเลขทั้ง 2 โหมด [ผลตรวจนิพจน์และเอกสารใหม่](phases/PHASE-07-PRODUCTIVITY.md) |

## Phase 8 · ผลล่าสุด

R10 FIXED ยอด NB ในแถวรวมและลำดับ และคงความต่างที่ตั้งใจเรื่องรวมทุกหอ/13 สาขา เอกสาร PHP พิเศษช่วงหลายเดือน BLOCKED ที่บรรทัด 566 R11 และ R12 FIXED ฐานศูนย์ ตรวจค่าทั้งสามช่องทางแล้ว [ผลก่อนและหลัง](phases/PHASE-08-SPECIALTY-STAFFING.md)

## Phase 9 · ผลล่าสุด

R13 FIXED ลิงก์รายละเอียดของเดือนที่มีข้อมูลแต่ฐานศูนย์ จอคงขีดตาม D08 R14 VERIFIED วันขาด วันบันทึก 0 และปีอธิกสุรทิน R15 VERIFIED หัวรายงานและค่าร้อยละใน Excel XML ที่ดาวน์โหลดจริง PHP เดิมชี้ R08 จึงแยกจากการนับ parity [ผลตรวจ Phase 9](phases/PHASE-09-INDICATORS.md)

## Phase 10 · รูปแบบเอกสาร

ปิดช่องว่างหัว Excel XML ข้อมูลโรงพยาบาล ขอบเขตหอและสถานะ ทวนเวรใบพิมพ์ R02 แสดงทศนิยมตามรายงานและแก้พื้นหลัง PDF ตรวจครบ R01–R15 ตาม P1 และกรณีเสริม ข้อจำกัดการเทียบเอกสารเดิมแยกตามรายงาน [ผลตรวจ](phases/PHASE-10-DOCUMENTS.md)

## Phase 11 · ข้อมูลย้อนหลัง

W07, DB08 และ DB11 · FIXED และ VERIFIED สำหรับข้อมูลจำลอง ปิดช่องว่าง dry run ประวัติที่ไม่นับรายการเดิม การตรวจคีย์ซ้ำเมื่อค่าบางแถวผิด และการกระทบยอดที่อาจผ่านแม้จับคู่เวรผิด ยังไม่มี export ยืนยันขอบเขตข้อมูลจริง · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

FIXED การดึงฟอนต์ขณะ build ข้อความแจ้งเตือนเล็กเกินเกณฑ์และข้อความล้นเซลล์บนจอเล็ก คงข้อจำกัดเชิงธุรกิจ R06–R09 และข้อจำกัดเอกสารเดิมตาม [ผล QA](FINAL_QA.md)
