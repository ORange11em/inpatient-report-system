# Phase 4 · Workflow and Permissions

ฐาน 5942a23 จาก Phase 3 ตรวจ workflow ตั้งแต่เข้าสู่ระบบจนออก และยืนยัน/ส่งกลับแบบเต็มวงจรบนฐานสมมติ ดู [หลักฐาน REA](../workflow/README.md) และ [ตารางเทียบก่อนและหลัง](../workflow/WORKFLOW_GAPS.md)

| กลุ่มงาน | ผล | สถานะ |
|---|---|---|
| 4.1–4.5 | Workflow PHP และระบบใหม่ 4 roles ตรวจ session เมนูและสิทธิ์แบบจำกัดหอ | VERIFIED ตามชุดทดสอบ |
| 4.6–4.10 | สถานะสองค่า วงจร A–E เหตุผลและ audit จาก PostgreSQL | VERIFIED |
| 4.11–4.14 | บัญชี สิทธิ์ ข้อมูลหลัก ข่าว และลิงก์สมมติ | VERIFIED สำหรับส่วนในระบบ ปลายทางพอใจ UNVERIFIED |
| 4.15–4.16 | แก้ 7 จุดตาม [ช่องว่าง](../workflow/WORKFLOW_GAPS.md) | FIXED |
| 4.17–4.18 | [TC01–35](../workflow/TEST_CASES.md), HTTP 166 และ Chromium | VERIFIED ตามกรณี |
| Regression | [ผลก่อน/หลัง](../workflow/TEST_RESULTS.md) สูตร Phase 3 และชุดรายงานได้ผลเท่าเดิม | ผ่านตามกรณี Build ปกติ BLOCKED ที่ฟอนต์ |

การปิดหอระงับการเขียนและเปลี่ยนสถานะเวร พร้อมรักษาการอ่านประวัติตามสิทธิ์ ใช้ Schema เดิม Phase 5 รอคำสั่ง [ส่งต่องาน](../NEXT_TASK.md)
