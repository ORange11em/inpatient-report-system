# Phase 1 · วิเคราะห์ระบบผู้ป่วยในเดิม

ขอบเขตตรวจ 20 หัวข้อด้านล่างและรายงาน 15/15 รายงานที่สืบเส้นทางจริง มี 46 รายการในแค็ตตาล็อก ครอบคลุมสูตรธุรกิจ วิธีรวมข้อมูลและการแปลงปฏิทิน รายงานแยกหลักฐาน PHP จากการเรียก API ใหม่ ด้วยข้อมูลสมมติ P1 และกรณีขอบ PHP/MariaDB สมมติ render จบ 56 จาก 61 การเรียก ข้อจำกัด R09 และ R03 อยู่ในผลทดสอบ

| ID | Legacy File | Function | New File | API | Status | Gap / หลักฐาน |
|---|---|---|---|---|---|---|
| A01 | index.php:1–64, header.php, footer.php, close.php | โครงระบบและหน้าแรก | app/page.js, app/maintenance/page.js | GET /news | MATCH | เส้นทางหน้าหลักและหน้า maintenance มีในซอร์สทั้งสองระบบ |
| A02 | menu.php:3–61 | เมนูตามบทบาทและความพึงพอใจ | components/shell/ShellFrame.jsx, lib/satisfaction.mjs | GET /auth/me, /entries/pending-count | PARTIAL | ลิงก์ปลายทางภายนอกต้องตรวจบัญชีจริง ระบบใหม่ส่งรหัสหอเมื่อกำหนด URL |
| A03 | login.php:25–40, login_check.php:20–37, sess_uin.php:1–8, logout.php:2–5 | Login/session/logout | app/login/page.js, api.py:90–278, permissions.py:11–31 | POST /auth/login, /auth/logout | MATCH | วงจรเข้าสู่ระบบทำงานในชุด HTTP; รุ่นใหม่บังคับ token expiry/CSRF |
| A04 | account_data.php:3–8, menu.php:14–45 | สิทธิ์ผู้บันทึก/ผู้ดูแล | api.py:283–436, permissions.py:34–77 | GET /admin/users, /wards | DIFFERENT | บทบาทตามหอหลายหอแยกจาก global roles; ทดสอบ 8 บัญชี |
| A05 | insert_data.php:176–197, manage_data.php:79–109 | Workflow ทั้งวัน | app/entries/page.js, app/history/page.js | GET /entry-form, /entries | MATCH | ชุด HTTP ยืนยันวงจรสร้าง แก้ ยืนยัน ส่งกลับ ยืนยันซ้ำ |
| A06 | insert_data.php:125–269, manage_data.php:79–94 | เพิ่มข้อมูล | schemas.py, api.py:744–769 | POST /entries | MATCH | P1 มี 13 แถว; เขียนตัวนับรวมและข้อมูลเสริม; duplicate ใหม่ 409 |
| A07 | edit_data.php:174–260, manage_data.php:94–109 | แก้ข้อมูล | api.py:816–847, app/history/page.js | PATCH /entries/{id} | MATCH | ฟังก์ชันเดิมมี; ใหม่ตรวจรุ่นและล็อก entry ยืนยันแล้วที่บริการ |
| A08 | confirm_data.php:42–61, confirm_data_save.php:10–16 | ยืนยัน/รายการค้าง | api.py:685–723,849–869 | POST /entries/{id}/confirm | MATCH | เพิ่ม event และ reject รุ่นผิด HTTP |
| A09 | return.php:97–132, return_save.php:7–12, no_confirm.php:69–76 | ส่งกลับและตรวจซ้ำ | api.py:872–898 | POST /entries/{id}/return | DIFFERENT | ใหม่บันทึกเหตุผล บังคับบทบาทผู้ดูแล และเก็บ event |
| A10 | index.php:54–73,news.php:36–63,news_save.php:14–24,news_detail.php:13–17 | ข่าวประกาศ | app/page.js, api.py:440–487 | GET/POST /news; PUT/DELETE /news/{id} | MATCH | ทดสอบร่าง/เผยแพร่/แก้/ลบและผู้ประกาศจริง |
| A11 | insert_data.php:194–197, report_day.php:196–205 | ยอดผู้ป่วยและยกยอด | lib/census.js, reports.py:44–79 | GET /entry-form, /reports/summary/daily | MATCH | สมการหลักตรง สูตรตามช่องทาง NB อยู่ใน A12 |
| A12 | report_day.php:299–308,report/report_day_r.php:156,275–284 | วันนอน | reports.py:49–73,81–169 | GET /reports/summary/daily, /monthly | DIFFERENT | R01 Print NB ค่าคาด 4 / จริง 2 และจำหน่าย 0 / 2 |
| A13 | bed_turn_overrate.php:123–224,bed_rate.php:141–188,361–369 | ฐานเตียง | reports.py:170–216, occupancy.py:131–248 | GET /reports/summary/turnover, /reports/occupancy | PARTIAL | ฐานแถวรวม PHP ไม่กำหนดแถว; occupancy ยังชั่วคราว |
| A14 | power_rate.php:120–143, hour_per_sleep.php:120–171,productivity.php:177–229 | ตัวนับบุคลากรและสถิติ | reports.py:170–237 | GET /reports/summary/{kind} | PARTIAL | R11/R12 ปกติตรง; R09 จอแตกต่าง |
| A15 | manage_data.php:37–66,82–85,96–99, report_split_patient.php:199–267 | สาขา | models.py:192–203, reports.py:240–273 | GET /reports/summary/specialty | DIFFERENT | 13 สาขาใหม่ครบทั้งช่อง GYN/SKIN และ Excel; พิมพ์เก่าขาด NEURO SURG |
| A16 | manage_data.php:67–68,86,100; pressure_rate.php:115–174; report/pressure_detail.php:45–119 | แผลกดทับ | reports.py:170–175,310–326 | GET/PUT /indicators/pressure, GET /reports/summary/pressure{-detail} | PARTIAL | ค่า P1 ตรง เดิมฐาน 0 บางช่อง 0.00 ใหม่ null ตาม D08 |
| A17 | manage_data.php:89–92,104–107,readmit_rate.php:116–166 | กลับมารักษาซ้ำ | models.py:221–234, reports.py:175–176 | GET/PUT /indicators/readmission, GET /reports/summary/readmission | MATCH | เกณฑ์ตัวนับ 28 วันจากแบบกรอก ไม่มีรายการระดับคนในระบบรายงาน |
| A18 | db/db_inpatient.sql:22–254, manage_data.php:79–109 | SQL และข้อมูลย้อนหลัง | models.py, app/cli | API อ้างอิงตารางตามงาน | PARTIAL | DDL 10 ตาราง ตรวจคีย์/nullable สำคัญ ข้อมูลย้อนหลังและ dedup เป็น Phase 2/11 |
| A19 | report/*.php, productivity.php:90 | พิมพ์รายงาน | components/ReportViewer.jsx, components/reports/ReportTables.jsx | GET /reports/summary/{kind}?channel=print | PARTIAL | ช่อง R01/R09 และกรณี R04/R13/R15 ไม่มี auto-print เดิม ดูรายงานรายตัว |
| A20 | report/*.php,readmit_rate.php:70 | ส่งออก Excel | lib/report-view.mjs:115–139 | GET /reports/summary/{kind}?channel=excel | DIFFERENT | เดิม HTML .xls ใหม่ XML และ R15 ออกชนิด readmission ตามที่เลือก |

สถานะหลักคือ MATCH 9, PARTIAL 6, DIFFERENT 5 สำหรับหัวข้อด้านบน โดย MATCH เป็นฟังก์ชันหลักตามหลักฐานของแถวนั้น ไม่ใช่ความเท่าเทียมเต็มทุกกรณี ส่วนที่ขาดจริงและข้อจำกัดอยู่ใน [GAP_ANALYSIS](../GAP_ANALYSIS.md) และ [KNOWN_ISSUES](../KNOWN_ISSUES.md)
