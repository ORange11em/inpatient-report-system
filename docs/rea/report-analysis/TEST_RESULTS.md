# ผลทดสอบ Phase 5

| ชุด | ผล |
|---|---|
| Backend unittest | 47 ผ่าน |
| Frontend npm run test:ui | 68 ผ่าน |
| HTTP Phase 5 กับ PostgreSQL 17.12 | 64 ผ่าน |
| PHP 8.4 + MariaDB ส่วนตัว | R01–R05 15 ช่องทางและ R05 ช่วงเดือนเพิ่ม 3 ผ่าน |
| คู่เปรียบเทียบ | 2,946 เซลล์ ตรง 2,844 และอธิบายความต่าง 102 |
| Chromium 156 + Next.js + FastAPI | เทียบครบข้อมูลตาราง Screen / Print DOM / Excel XML ทั้ง 5 รายงาน |
| Responsive | 360, 390, 768, 1024, 1280, 1440, 1920 px ที่ 100% และ 125% จำนวน 70 รูปแบบ ไม่มีหน้าล้นแนวนอน |
| ไฟล์ | PDF 5 ฉบับ 25 หน้า อ่านข้อความได้ด้วย pdftotext; Excel XML 5 ฉบับ ตรวจชนิด Number/String และหัวตาราง |
| Build | ปกติติดดาวน์โหลด Sarabun เหมือน baseline; แบบ Webpack ใช้ฟอนต์ในเครื่องสร้าง static 12 หน้า |

```bash
(cd backend && ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
(cd backend && ../../.inpatient-rea/venv/bin/python -m tests.run_phase5_reports --pg-bin "$PG_BIN")
```

PG_BIN ชี้ไปโฟลเดอร์ initdb และ pg_ctl สคริปต์สร้างฐานแยกทุกครั้ง ไม่ใช้ DATABASE_URL ของผู้เรียก ผล browser ตรวจรายการที่มีข้อมูลด้วยบัญชีผู้ดูแลและตรวจสิทธิ์ตามบทบาท/เงื่อนไขว่างผ่าน HTTP การแบ่งหน้า PDF และการเปิดใน Excel โปรแกรมจริงอยู่ใน Phase 10

รอบตรวจ Chromium เพิ่มผ่านการเปลี่ยนชนิดรายงาน ล้างค่ารายงานเก่า เลือกทุกเวร R02 โหลดและแสดงหน้าไม่มีข้อมูล/ข้อผิดพลาดแบบควบคุม ผู้ใช้ report_reader เห็นเพียงหอ A และไม่มีตัวเลือก R04 ในเมนู ฝั่ง API ตรวจ R04/R05 ทั้งสามช่องทางแยกกัน
