# ผลทดสอบ Phase 4

ใช้ฐานสมมติ PostgreSQL 17.12, FastAPI HTTP และบัญชีสมมติ แยกจากบริการเดิม Baseline ยืนยันจาก 5942a23 ก่อนแก้

| ชุด | ก่อน | หลัง | สถานะ |
|---|---|---|---|
| Backend unittest | 39 | 39 | ผ่าน |
| Frontend npm run test:ui | 65 | 66 | ผ่าน |
| Daily Workflow เดิม | 683 | 683 | ผ่าน |
| Phase 4 HTTP และ SQL | เพิ่มใหม่ | 166 HTTP พร้อมการตรวจ SQL และจำนวนแยก | ผ่าน |
| Phase 3 HTTP และ SQL | 123 จากจุดส่งต่อ | 123 พร้อม 20 กรณียกยอดและ 3 คู่ชนกัน | ผ่าน |
| Phase 2 mapping | ผ่านในเฟสเดิม | fresh, upgrade, metadata และ guarded downgrade ผ่าน | ผ่าน |
| Legacy Confirmation Rehearsal | ผ่านในเฟสเดิม | dry run, apply, rerun ผ่าน | ผ่าน |
| นิพจน์ PHP แบบแยก | ผลเฟสเดิม | 13 กรณีและ 11 จุดซอร์ส | ผ่าน |
| รายงาน | HTTP 276 และค่า 88/94 | HTTP 276 และค่า 88/94 | R01 พิมพ์ NB 2 ค่า และ R09 จอ 4 คู่ต่างเดิม |
| Build ปกติ | exit 1 ที่ Sarabun | exit 1 จุดเดิม | BLOCKED |
| Build Webpack ใช้ Sarabun ในเครื่อง | — | 12 หน้า | ผ่าน |

## เบราว์เซอร์

ใช้ Chromium 156 เชื่อม Next.js และ FastAPI จริง เปิด /login, /entries, /history, /, /indicators, /reports, /occupancy, /users, /admin/master และ /maintenance ทดสอบวงจรบันทึก ยกเลิกกล่องยืนยัน ดับเบิลคลิก ส่งกลับ อ่านเหตุผล กรองเวร ยอดค้าง สร้าง/เปิดอ่าน/แก้/ลบข่าว ปิด/เปิดหอ เมนู admin เทียบผู้อ่าน ลิงก์ความพึงพอใจ ออกจากระบบ และเปลี่ยนหน้าหลัง API ส่ง 401 ที่ควบคุมได้

หน้า /history ตรวจ 360, 390, 768, 1024, 1440 และ 1920 px ที่ตัวอักษร 100% และ 125% รวม 12 กรณี ไม่พบหน้าล้นแนวนอน หลักฐานภาพสมมติเก็บนอก Git ทดสอบเส้นทางอื่นเพื่อยืนยันว่าเปิดได้และตรวจเฉพาะ interaction ที่ระบุด้านบน ยังไม่มีหลักฐาน responsive ครบทุกเส้นทาง การทดสอบ Pagination แบบใช้เมาส์และคีย์บอร์ดครบรอบอยู่ในขอบเขตจำกัด ผล offset ตรวจผ่าน API

ยืนยันโหมดปิดปรับปรุงโดยรัน Next.js แยกพร้อม flag=true แล้วตรวจ HTML ของ /login, /entries และ /maintenance พบหน้าประกาศทั้งสาม เส้นทางปกติใช้ build ที่ flag ปิดในชุด Chromium

## ทำซ้ำจาก root

```bash
(cd backend && env -u DATABASE_URL APP_ENV=test ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
(cd backend && ../../.inpatient-rea/venv/bin/python -m tests.run_phase4_workflow --pg-bin "$PG_BIN")
(cd backend && ../../.inpatient-rea/venv/bin/python -m tests.run_phase3_entries --pg-bin "$PG_BIN")
```

PG_BIN เป็นโฟลเดอร์เครื่องมือ PostgreSQL ที่รองรับเครื่องที่ใช้ สคริปต์ใหม่ใช้ initdb และ pg_ctl สร้างฐาน localhost ด้วยรหัสสุ่ม ไม่อ่าน DATABASE_URL ของผู้เรียก สคริปต์เดิมที่อ้าง .exe ใช้ตัวเชื่อม POSIX ในพื้นที่ทดสอบโดยไม่แก้ expected
