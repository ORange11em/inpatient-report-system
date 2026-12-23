# Phase 7 · ผลผลิตทางการพยาบาล R09

**แก้ F33 และ F34 แล้ว ตรวจ F35 ถึงระดับนิพจน์ และคง F36 ตามเส้นทางปกติ** รายละเอียดอยู่ใน [รายงาน R09](../reports/R09.md) และ [แค็ตตาล็อกสูตร](../FORMULA_CATALOG.md#productivity-สาขา-บุคลากร-ตัวชี้วัด-r09r15)

## หลักฐานก่อนแก้

- ตรวจ remote และประวัติเต็มบน `feature/rea-inpatient-migration` ถึง `dbe73fbb51c06da9298b50f64075b951e82c3b49` มี Phase 0–6 และผลต่าง R09 จาก Phase 1 ไม่มีงาน Phase 7 ค้าง HEAD ของโค้ดที่ทดสอบและตรวจ remote แล้วคือ [4aa0a8e](https://github.com/ORange11em/inpatient-report-system/commit/4aa0a8e12ffd8a37182c3f4223ade0ed0bb4ecc9)
- **Observed** ที่ฐานเดิม `backend/app/reports.py:240–258` รับ channel แต่เลือกน้ำหนักพิมพ์ทุกครั้ง ใน `check_productivity.py` ต่าง 4/12 คู่หอและช่องทาง คิดเป็น 5/24 ค่าเพราะหอ 28 ต่างทั้งวันและเดือน [หลักฐานก่อนแก้](../reports/R09.md#ผลเดิมจาก-phase-1)
- **Observed** PHP revision `40ef242ae0a0e993b8de71bd4ff70ccb92099add` อ่าน PHP และ SQL โดยตรง ใช้ PHP CLI 8.4.27 และ MariaDB 11.8.9 แยกผ่าน socket ในพื้นที่ส่วนตัว สร้างตารางจาก DDL เฉพาะ ward และ data_all ใช้ข้อมูลสมมติ สำเนาไฟล์รายงานตรงกับต้นฉบับทุกไบต์ แยกตัวเชื่อมต่อและส่วนประกอบหน้าจอ
- REA CLI 7.1.0 ตรวจ JavaScript แบบ static ใช้ผลฟอร์มเดิม 7 ไฟล์หลังตรวจ manifest จาก `extract_js.py` ตรงกัน Evidence ID `ev_c1614a2c013d2c4701c5e693470aac69a2d986ef022c88da725e041ba6f34a11` มีข้อจำกัดการติดตาม alias วิเคราะห์ ReportViewer.jsx, ReportTables.jsx และ report-view.mjs เพิ่ม 3 ไฟล์ 7,757 โหนด AST ไม่มี parse failure Evidence ID `ev_acbb12540e353ed815199a3e1463617b36f3db61bd9cecfa55c2ddf4bc1066d3` ขอบเขตเฉพาะไฟล์ที่เลือก ผลรันเบราว์เซอร์ตรวจแยกกัน
- **Derived** เกณฑ์ D02 เดิมที่ใช้สูตรเดียวขัดกับ Master Prompt ข้อ 15 และพฤติกรรม PHP จึงแยกจอ พิมพ์ และ Excel ตามปลายทางใน [คำตัดสิน](../DECISIONS.md) ขอบเขตหอยึด D03

## การแก้ไข

- [reports.py](../../../backend/app/reports.py#L240) สะสมเฉพาะจำนวนผู้ป่วยห้าประเภทและบุคลากรห้าประเภทต่อหอและวัน ก่อนรวมตัวนับเข้าเดือน แยกน้ำหนักวันกับเดือน ใช้การปัดเศษเดิม ไม่เปลี่ยน summarize, fiscal_value, schema, สิทธิ์ หรือสัญญา API
- [test_productivity.py](../../../backend/tests/test_productivity.py) ทดสอบสองวันที่ชั่วโมงต่างกัน สลับลำดับรายการ เวรเดียว 5 ประเภท × 5 ตำแหน่ง ไม่มีรายการ ฐานศูนย์ NULL และ 3.125 → 3.13
- [test_inpatient_rules.py](../../../backend/tests/test_inpatient_rules.py#L61) หลังแก้พบข้อทดสอบเดิมใช้ D02 กับจอด้วย จึงรัน PHP แยก 16 นิพจน์สำหรับประเภท 5 จำนวน 3 คน บุคลากร 6 คน-เวร จอวันได้ 28.57 ทุกหอ จอเดือนหอ 10 ได้ 17.86 ส่วน 12/13/28 ได้ 28.57 แยก assertion จอตามหลักฐาน คงเกณฑ์พิมพ์และ Excel เดิม ไม่แก้ check_productivity หรือ run_report_parity
- [run_phase7_productivity.py](../../../backend/tests/run_phase7_productivity.py) ใช้ PostgreSQL และ FastAPI ชั่วคราว ทดสอบ 4 หอทุกช่องทาง ผู้ดูแล ผู้อ่านหอ 28 การปฏิเสธข้ามหอ 403 หอ 22 ที่ report_group เป็นศูนย์ และ channel ผิด 422
- หน้าเว็บเดิมแยกคำขอและเลือกช่องทางถูกต้องแล้ว ไม่แก้ frontend

## ผลตรวจด้วยข้อมูลสมมติ

| Test Case | Expected | Actual | Status |
|---|---|---|---|
| check_productivity.py | ต่าง 0/12 | ก่อน 4/12 exit 1 → หลัง 0/12 exit 0 และ PHP 24/24 ค่าตรง | VERIFIED |
| backend unittest / frontend test:ui | ผ่านทุกข้อ | ก่อน 62 และ 71 หลัง 66 และ 71 ตามลำดับ exit 0 ทั้งสองชุด | VERIFIED |
| run_report_parity | 278 HTTP และ 96 assertions | ก่อน 92/96 exit 1 → หลัง 96/96 และ 278 HTTP exit 0 | VERIFIED |
| run_phase7_productivity | 58 HTTP และตรวจค่า | 58/58 exit 0 รวม ก.พ. ปีอธิกสุรทิน | VERIFIED |
| run_phase2_database_mapping | อัปเกรด นำเข้า กระทบยอด ป้องกัน downgrade ที่ข้อมูลสูญหาย | ผ่าน exit 0 | VERIFIED |
| run_phase3_entries / run_phase4_workflow | 123 / 166 HTTP | 123 / 166 exit 0 | VERIFIED |
| run_phase5_reports / run_phase6_statistics | 64 / 81 HTTP | 64 / 81 exit 0 | VERIFIED |
| run_daily_workflow | 683 และ migration | 683/683 exit 0 | VERIFIED |
| Chromium จอเทียบ PHP | 4 หอ × 31 ค่า | 124/124 ตรง ไม่มีหน้าล้นที่ 360, 390, 768, 1024, 1280, 1440, 1920px | VERIFIED |
| PDF เทียบนิพจน์พิมพ์ | 124 ค่า | 124/124 อ่านกลับด้วย pdftotext จาก A4 แนวนอน 4 หน้า | VERIFIED เฉพาะตัวเลข |
| Excel XML เทียบนิพจน์ส่งออก | 124 ค่า Number | 124/124 อ่านกลับจากไฟล์ดาวน์โหลด | VERIFIED เฉพาะตัวเลข |
| PHP เดิม ac=p และ ac=e | สร้างตารางจบ | 0/2 จบ ทั้งคู่ exit 255 บรรทัด 81 | BLOCKED |
| npm run build | สำเร็จ | ก่อนและหลัง exit 1 โหลด Sarabun ไม่ได้ | BLOCKED |
| Webpack และ Sarabun ในเครื่อง | สำเร็จ | 12/12 ขั้นสร้างหน้า exit 0 | VERIFIED |

เทียบผล API 34 ตารางก่อนและหลัง พบ 30 ตารางเหมือนเดิมทันที อีก 2 ตาราง occupancy ต่างเฉพาะ UUID ของฐานชั่วคราว และ specialty ต่างลำดับแถวแต่ข้อมูลตรงเมื่อจับคู่ จึงตรง 33 ตารางหลังจัดลำดับและตัด UUID ออกจากการเทียบ เฉพาะจอ productivity เปลี่ยนค่าตัวเลขใน P1 หอ A วันที่ 1 และ 2 จาก 52.78/51.59 เป็น 63.49/62.30 รวมเดือน 52.30 เท่าเดิม พิมพ์และ Excel ไม่เปลี่ยน

## วิธีตรวจซ้ำ

จาก root ตั้ง PG_BIN ให้ชี้โฟลเดอร์ที่มี initdb และ pg_ctl ใช้ฐานทดสอบชั่วคราวเท่านั้น

```bash
py="$PWD/../.inpatient-rea/venv/bin/python"
PG_BIN="${PG_BIN:-$PWD/../.inpatient-tools/node_modules/@embedded-postgres/linux-x64/native/bin}"
export NEXT_TELEMETRY_DISABLED=1
"$py" codex/rea/check_productivity.py
(cd backend && "$py" -m unittest discover -s tests -p 'test_*.py' -t .)
(cd backend && "$py" -m tests.run_phase7_productivity --pg-bin "$PG_BIN")
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
(cd frontend && NEXT_FONT_GOOGLE_MOCKED_RESPONSES="$PWD/../../.inpatient-tools/sarabun.cjs" npm run build -- --webpack)
```

ชุดเดิมที่อ้าง .exe ใช้ตัวเรียก Linux ภายนอก repo สำหรับ PostgreSQL และ HTTP ใช้ exercise เดิมของ run_report_parity ก่อนแก้เก็บทุกผลต่างจนจบ หลังแก้ใช้ assertion เดิม ส่วน run_daily_workflow เปลี่ยนเฉพาะวิธีเรียกเครื่องมือฐานชั่วคราวและการหยุดบริการ การทดสอบ Chromium ส่งคำขอไป FastAPI ทดสอบจริงผ่าน Playwright และใช้ build Webpack เก็บหลักฐานดิบไว้นอก Git

**Unknown** ยังยืนยันเอกสารเดิมฉบับเต็มบน PHP 5.6 หรือการเปิดยอดรวม F36 ที่โรงพยาบาลไม่ได้ คง R06-F05, R07-F02, R08-F15 และสถานะชั่วคราวของ R08 ตาม [Phase 6](PHASE-06-BED-STATISTICS.md) [ส่งต่องาน Phase 8](../NEXT_TASK.md) โดยยังไม่เริ่มงาน
