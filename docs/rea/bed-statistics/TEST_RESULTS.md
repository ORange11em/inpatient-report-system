# ผลการทดสอบ Phase 6

ชุดทดสอบใช้ข้อมูลสมมติทั้งหมด ดู [TC-01 ถึง TC-40](TEST_FIXTURES.md) และ [ข้อแตกต่าง](CELL_COMPARISON.md)

| วิธี | ผลที่สังเกต |
|---|---|
| Python unittest | 62 ผ่าน เพิ่ม 15 จาก baseline ก่อนแก้เคยตรวจพบ R06 ลำดับแถวผิด R08 ปัดลง ค่าเฉลี่ยขาดฐานเป็นศูนย์และ 0/0 ครบ |
| Node UI | 71 ผ่าน เพิ่ม 3 ตรวจสถานะใน XML ค่าศูนย์ หน่วยและตัวหาร |
| FastAPI กับ PostgreSQL 17 ชั่วคราว | run_phase6_statistics ตรวจ HTTP 81 ครั้ง ผ่าน รวม role, status, return, PK เวร, 9 ชุดกรองและลำดับ รวมถึงตรวจช่องทาง R06/R07 ด้วยพารามิเตอร์ channel |
| PHP และ MariaDB | ต้นฉบับ 6 ไฟล์ตรวจไบต์ก่อนรัน ชุดหลักและกรณีเสริมรวม 21 สถานการณ์ × 3 รายงาน × 3 ช่องทาง = 189 ครั้ง ตารางแต่ละรายงานให้ค่าเดียวกันทั้งสามช่องทางในสถานการณ์เดียวกัน รันสคริปต์ซ้ำ 9 สถานการณ์ 81 ครั้งผ่าน ไม่นับซ้ำเป็นชุดใหม่ |
| ทศนิยม | 11 จำนวน × 4 ระดับ ทวนกับ PHP ได้ 44 คู่ |
| Chromium headless | 4 เส้นทาง × 7 ความกว้าง × 2 ขนาดตัวอักษร = 56 ชุด ตรวจตัวเลขหลังเปลี่ยนขนาด หน้ากว้างไม่ล้น เลื่อนตารางได้ และหัวตารางมี position sticky |
| ส่งออก | 5 ชุด ตรวจ XML ด้วย DOMParser และประเภทข้อมูล เทียบทุกช่องกับ API ตรวจตารางพิมพ์และอ่าน PDF ชุดละ 1 หน้า แก้จำนวนเวรปี 2188/2190 ที่เคยตัดขึ้นบรรทัดใหม่แล้วตรวจซ้ำ |
| เปลี่ยนตัวกรอง | หน่วงคำขอ unconfirmed แล้วเปลี่ยน URL เป็น all ด้วย popstate ครบสามรายงาน ผลคำขอก่อนหน้าไม่ทับคำขอหลัง ตรวจสถานะกำลังโหลด ข้อมูลว่างและข้อผิดพลาดจำลอง |

ทดสอบ /reports?kind=turnover, /reports?kind=los, /reports?kind=occupancy และ /occupancy ด้วยบัญชี admin สมมติ ปี 2570 ที่ 360, 390, 768, 1024, 1280, 1440, 1920 px ตัวอักษร 100 และ 125% เพิ่มกรณี R08 confirmed หนึ่งชุด จอเล็กเลือกมุมมองตาราง Browser ส่ง selected=2027-09-30 หรือ fiscal_year_end=2027 จริง ทดสอบสิทธิ์แยกที่ API

## วิธีรันซ้ำ

ใช้ environment ทดสอบที่เตรียม dependency แล้ว กำหนด PG_BIN เป็นไดเรกทอรีที่มี initdb และ pg_ctl พร้อม library ของ PostgreSQL ในเครื่องทดสอบ

```bash
(cd backend && env -u DATABASE_URL APP_ENV=test ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd backend && env -u DATABASE_URL APP_ENV=test ../../.inpatient-rea/venv/bin/python -m tests.run_phase6_statistics --pg-bin "$PG_BIN")
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
```

[ชุด PHP](../../../backend/tests/run_phase6_legacy.py) ใช้ python -m tests.run_phase6_legacy จาก backend บนเครื่อง XAMPP ที่ตั้งค่าเหมือน legacy_report_probe.py รอบนี้ใช้ exercise เดียวกันกับ adapter Linux ฐาน MariaDB เฉพาะ Unix socket สร้างจาก CREATE TABLE เท่านั้น สำเนา report คงเดิม แทนที่การเชื่อมต่อ session และส่วนหัวด้วยข้อมูลจำลอง ใช้ PHP 8.4.27 และตัวช่วยรองรับคำสั่งเก่า ไม่ได้ตรวจ PHP 5.6 จริง หลักฐาน REA ดู [baseline](../phases/PHASE-06-BASELINE.md)

Chromium ใช้ Next production build แบบฟอนต์ในเครื่องและส่งต่อคำขอไป API ทดสอบ มีเฉพาะผลสรุปใน Git ไม่มีไฟล์ดิบ ไม่ยืนยัน Microsoft Excel บนเดสก์ท็อป เครื่องพิมพ์จริง หรือเครื่อง production
