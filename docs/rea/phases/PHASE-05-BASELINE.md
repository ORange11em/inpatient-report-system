# Phase 5.0 · ข้อมูลอ้างอิงก่อนแก้รายงาน

GitHub และ local ตรงกันที่ Phase 4 `d1d3b9bcd95e427dcac6071636b57906b292b2fa` บน feature/rea-inpatient-migration ต้นฉบับ `40ef242` อ่านอย่างเดียว ตรวจเอกสาร Master Prompt, การจับคู่ฐานและสิทธิ์ Phase 2–4, P1, D01–D08 และไฟล์รายงานทั้งสองปลายทาง

| ID | หน้าจอที่ menu.php เรียก | ใบพิมพ์และ Excel |
|---|---|---|
| R01 | report_day.php | report/report_day_r.php |
| R02 | report_day_all.php | report/report_day_all_r.php |
| R03 | report_month.php | report/report_month_r.php |
| R04 | on_pt_day.php | report/on_pt_day_r.php |
| R05 | on_pt.php | report/on_pt_r.php |

ปลายทาง legacy ใช้ query ac=p หรือ ac=e รายละเอียด HTTP ใหม่และหลักฐานอยู่ในเอกสารราย Report ID การเข้าถึง R04–05 ใช้ผู้ดูแลตาม Phase 4

**OBSERVED** REA 7.1.0 วิเคราะห์ JavaScript 7 artifacts, 38,035 AST nodes, parse failure 0. Evidence ID `ev_88870f2923df22bef6b392ed98b1d726f0582acd6f898590e48ee735c1251519` แยก script จาก 10 ไฟล์ที่ตรวจและรวมไลบรารีที่อ้างถึง ตรวจ form/filter/พิมพ์/ส่งออกจาก PHP และ HTML โดยตรง หลักฐานดิบอยู่นอก Git

Backend 39 และ Frontend 66 ผ่าน Build ปกติติด Google Fonts Sarabun, HTTP 276/276, ค่าตรง 88/94 โดย R01 พิมพ์ NB ต่าง 2 assertions และ R09 ต่าง 4 ตรวจ PHP 15 ช่องทางด้วย P1 และ MariaDB ส่วนตัวสำเร็จทุกช่องทาง ใช้ไฟล์ report ที่ byte ตรงกับต้นฉบับพร้อม shim สำหรับ PHP 8.4, session/connection ในพื้นที่ทดสอบ รายละเอียด NULL, หอช่วงข้ามปี และค่า HTML ที่ต่างยังแยกตรวจในรายงาน
