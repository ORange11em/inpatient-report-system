# Phase 0 · เตรียมโครงการ

GitHub `main` ที่ `7ef7286` และ `codex/rea-setup` ที่ `74507b6` ตรวจด้วย ls-remote และ fetch ประวัติสมบูรณ์ สองคอมมิตเหนือ main เพิ่ม Markdown, setup และชุดตรวจ REA จึงสร้างสาขาพัฒนาจาก setup โดยไม่ต้อง merge

Workspace ใช้ Python 3.12.14, Node 24.22.3, npm 11.19.1, REA 7.1.0, Next.js 16.4.6 และ React/React DOM 19.3.1 เวอร์ชัน dependency ที่ติดตั้งตรวจด้วย npm ls และ uv pip check ไม่มี PHP/MariaDB ใน PATH มี PostgreSQL แบบ embedded แยกจากตัวติดตั้งระบบ ใช้ PHP ต้นฉบับที่ symlink `../inpatient` เทียบซอร์ส

## เอกสารต้นทาง

- `AGENTS.md`, `codex/rea/{README,MASTER_PROMPT}.md` กำหนดข้อจำกัด แยกหลักฐาน และขั้นส่ง GitHub
- `README.md`, `OPERATIONS_GUIDE_TH.md`, `backend/README.md`, `frontend/AGENTS.md` ระบุ stack การเริ่มระบบ และฐาน PostgreSQL
- `INPATIENT_PARITY_TH.md`, `docs/system-architecture-and-flow.md`, `docs/ui-{progress,spec}.md` ระบุ D01/D02/D03/D08 และพฤติกรรม UI/สิทธิ์
- `docs/parity-phase-{3-daily-workflow,4-reports,5-import,6-acceptance}.md`, `docs/parity-fixtures-phase-1.md` แยกผลรันเดิมและ fixture P1
- `docs/{bed-report-parity,productivity-report-parity}.md` บันทึกเปลี่ยนเตียงและน้ำหนักแยกช่องทาง `backend/docs/legacy_import.md` กำหนด crosswalk และ reconciliation

ผลทดสอบอยู่ใน [TEST_RESULTS](../TEST_RESULTS.md) และ inventory ใน [SYSTEM_MAPPING](../SYSTEM_MAPPING.md) ผลทดสอบเดิมที่มาจากเอกสารอ้างอิงเป็นหลักฐานย้อนหลัง
