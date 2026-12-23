# ผลทดสอบ Phase 3

เริ่มจาก 402c81e ทดสอบโค้ด 95355d8 และชุด integration ที่เก็บใน 0563b52 ใช้ข้อมูลสมมติทั้งหมด PostgreSQL 17.12 ใหม่บน loopback พอร์ตสุ่ม ไม่ใช้ DATABASE_URL เดิม

| คำสั่ง / การทดลอง | ก่อน | หลัง | สถานะ |
|---|---|---|---|
| unittest discover | 38 ผ่าน exit 0 | 39 ผ่าน exit 0 | VERIFIED |
| npm run test:ui | 50 ผ่าน exit 0 | 65 ผ่าน exit 0 | VERIFIED |
| npm run build | exit 1 | exit 1 | BLOCKED เครือข่ายดาวน์โหลด Sarabun |
| next build --webpack ใช้ CSS ของ Sarabun ในเครื่อง | ไม่รัน baseline นี้ | exit 0 สร้าง static 12/12 | VERIFIED เฉพาะวิธีนี้ |
| run_daily_workflow.exercise | 683 ผ่าน | 683 ผ่าน | VERIFIED |
| run_phase3_entries | กรณี S1 ล้มเพราะเหลือ 1 คู่ | 123 HTTP ผ่าน และตรวจ SQL, การตอบชนกัน 3 คู่แยกต่างหาก exit 0 | VERIFIED |
| run_phase2_database_mapping | ใช้หลักฐาน Phase 2 | fresh, 0008 → 0009, กระทบยอด, ป้องกัน downgrade ผ่าน exit 0 | VERIFIED |
| run_report_parity.exercise | HTTP 276 ผ่าน ค่า 88/94 | HTTP 276 ผ่าน ค่า 88/94 | DIFFERENT เท่าเดิม exit 1 |
| check_productivity.py | ผลเดิม Phase 2 ต่าง 4/12 | ต่าง 4/12 exit 1 | DIFFERENT อยู่ใน Phase 7 |

รอบทดสอบไม่เพิ่ม dependency ในโครงการ ใช้ adapter POSIX นอก repo สำหรับสองสคริปต์เดิมที่ตั้งชื่อเครื่องมือ Windows โดยเรียก seed และ exercise จริง เก็บผลนอก repo ในชุดรายงานให้ตัวบันทึกเก็บทุกผลก่อนคืน exit 1 เพื่อเทียบทั้ง 94 ค่า ไม่มีการเปลี่ยน expected

**ข้อแตกต่างที่มีอยู่เดิม** R01 พิมพ์รวมจำหน่าย NB คาด 0 ได้ 2 วันนอน NB คาด 4 ได้ 2 ส่วน R09 หน้าจอค่ารายวันหอ 10/12/13/28 คาด 46.43 ได้ 35.71/57.14/57.14/35.71 ตามลำดับ แถวเดือนหอ 28 ในการเทียบคู่เดียวกันคาด 57.14 ได้ 35.71 จำนวน 4 นับตามคู่วันและเดือน ไม่บวกซ้ำกับ check_productivity

## ต้นฉบับ

- REA 7.1.0 ใช้ extract_js.py และ analyze-javascript-application --detail complete ตาม codex/rea/README.md ผล 7/7 ไฟล์ 39,641 AST nodes ไม่มี parse failure ดู [หลักฐานและข้อจำกัด](README.md)
- PHP CLI 8.4.27 ใช้ check_legacy_daily.py โดยเปลี่ยนปลายทาง OUT ไปพื้นที่ส่วนตัว ตรวจ 13 นิพจน์เวรและ 11 จุดในซอร์ส ผ่าน เพิ่มการแยกเฉพาะเลขคณิตที่ผ่านการตรวจอักขระใน insert_data.php 194–197 และ edit_data.php 188–193 รัน 13 ชุด × 2 กลุ่มผ่าน 26/26 ไม่ include หน้า PHP
- รัน JavaScript ที่แยกจากฟอร์มใน Node โดยจำลอง document.frm2, confirm และ alert แยกจากการวิเคราะห์ REA ผ่านเพิ่ม 26 และแก้ 26 ตรวจ chkData ของทั้งสองหน้าด้วย ไม่รันระบบโรงพยาบาลเดิมเต็มชุด

## Chromium 156 และ Next.js

ใช้ Playwright กับ Next start และ FastAPI จริง ส่งต่อ /api/v1 ไปยังบริการทดสอบโดยไม่จำลองคำตอบ หน่วงการเปิดครั้งแรกเพื่อตรวจ disabled ทดสอบ UI1 ผ่านทั้งสร้าง เปิดซ้ำ แก้ เปลี่ยนหอ/วัน/เวร ตัวเลขไทย ๒๕ กลายเป็น 25 วันที่ พ.ศ. คีย์ Enter ขยับ PT → NB ตรวจเตียง 0 เตือนคู่แผลกดทับไม่ครบ dialog, Toast และดับเบิลคลิกส่งคำขอเดียวต่อการบันทึก ตรวจ GET หลังโหลดใหม่และ PUT จาก /indicators ทั้งสองคู่ ไม่พบ pageerror

| ความกว้าง px | ขนาดช่องกรอก 100% / 125% | ล้นแนวนอน 100% / 125% | ปุ่มบันทึก |
|---|---|---|---|
| 360 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |
| 390 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |
| 768 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |
| 1024 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |
| 1440 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |
| 1920 | 16 / 20 px | 0 / 0 px | อยู่ในความกว้างจอ |

ทำ workflow เขียนจริงที่ 1440 ส่วนเมทริกซ์ 12 กรณีใช้หน้าเปิดซ้ำของเวรบ่าย ตรวจช่องและตำแหน่งปุ่ม ไม่ใช่การพิมพ์บนเครื่องมือถือจริง บันทึกภาพสมมติ 12 ภาพและหลักฐานดิบในพื้นที่ส่วนตัวนอก Git เท่านั้น

## ทำซ้ำจาก root

ตั้ง PG_BIN ให้ชี้โฟลเดอร์ที่มี initdb และ pg_ctl ของ PostgreSQL สำหรับทดสอบ และเตรียมไลบรารีตามแพ็กเกจของเครื่อง

```bash
(cd backend && env -u DATABASE_URL APP_ENV=test ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
(cd backend && ../../.inpatient-rea/venv/bin/python -m tests.run_phase3_entries --pg-bin "$PG_BIN")
(cd backend && ../../.inpatient-rea/venv/bin/python -m tests.run_phase2_database_mapping --pg-bin "$PG_BIN")
../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py
```

ทางเลือก build ที่ตรวจใน Cloud นี้ใช้ NEXT_FONT_GOOGLE_MOCKED_RESPONSES ชี้ไปยังไฟล์นอก repo ที่อ้าง CSS และไฟล์ Sarabun ในเครื่อง แล้วใช้ npm run build -- --webpack การตรวจ UI ใช้ harness ภายนอก ขั้นตอนทำซ้ำด้วยผู้ใช้สมมติอยู่ใน [UI1](TEST_CASES.md)
