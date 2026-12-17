# หลัง Phase 12 · รอรับรองเกณฑ์ทางธุรกิจ

อ่าน [ผล QA](FINAL_QA.md), [ผลทวนซ้ำและ Regression Fix QA](PHASE12_FIX_QA.md), [ความคืบหน้า](PROGRESS.md), [รายการตรวจ](MASTER_CHECKLIST.md), [คำตัดสิน](DECISIONS.md), [ทะเบียนสูตร](FORMULA_CATALOG.md), [ปัญหาค้าง](KNOWN_ISSUES.md) และ [ขั้นตอนทวนผล](phases/PHASE-12-QA.md) พร้อม AGENTS.md, frontend/AGENTS.md, codex/rea/README.md และ [MASTER_PROMPT](../../codex/rea/MASTER_PROMPT.md) ตรวจ remote สาขาพัฒนาก่อนทำงาน

1. เจ้าของสถิติเตียงยืนยัน R06/R08 ว่าจะเลือกฐานรวมอย่างไรเมื่อจำนวนเตียงเปลี่ยน และ R07 ควรทำอย่างไรเมื่อยอดดึกวันที่ 1 ขาด ทวน [SQL และกรณีสลับลำดับ](bed-statistics/LEGACY_SQL_AMBIGUITY.md) ก่อนแก้ backend/app/reports.py และ backend/tests/run_phase6_statistics.py
2. เจ้าของ R09 ยืนยัน [F36 และสูตรแยกช่องทาง](reports/R09.md) ก่อนแก้โค้ดรายงานและ backend/tests/run_phase7_productivity.py ตรวจ PHP พิมพ์/Excel ที่หยุดกลางทาง รวมถึง R03 กรณีไม่มีจำหน่าย อย่าใช้ตัวเลขจาก API แทนหลักฐานเดิม
3. หลังมีคำตัดสิน อัปเดต DECISIONS, FORMULA_CATALOG, reports/Rxx, ค่าอิสระและทะเบียนผลต่าง ทวน R01–R15 ใหม่ทั้งจอ พิมพ์ PDF และ XML พร้อมสิทธิ์และจอทั้ง 7 ขนาด × 3 ระดับข้อความ (315 กรณี) ใช้ข้อมูลจำลองบนฐานแยกเท่านั้น
4. ทวนการจัดเก็บไฟล์บนเครื่องปลายทางตาม [ปัญหาค้าง](KNOWN_ISSUES.md) และเปิด PDF/XML จากดิสก์ซ้ำทุกครั้งพร้อม `--negative-tests`
5. ก่อนอนุมัติใช้จริงต้องมี UAT และแผนตรวจความครบของข้อมูล บัญชีและการกู้คืน ดู [Phase 11](phases/PHASE-11-MIGRATION.md) ผลซ้อมจำลองมีข้อยกเว้นที่คาด 3 รายการ ยังไม่ครอบคลุมข้อมูลจริง ห้าม merge หรือ deploy ตามงานนี้

## คำสั่งเริ่มตรวจจาก root

```bash
py="$PWD/../.inpatient-rea/venv/bin/python"
(cd backend && "$py" -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
"$py" codex/rea/check_productivity.py
```

คาดว่า backend 73/73, UI 76/76, build 12/12 และ Productivity 12/12 ผ่าน ตามด้วยชุด browser และการเทียบ PHP ในคู่มือ เมื่อใช้ fixture เดิมควรพบผลต่าง 207 จาก 1,882 และความต่างนอกทะเบียน 0 ตรวจสาเหตุก่อนเปลี่ยนตัวเลขทุกครั้ง

<details>
<summary>ประวัติการส่งต่องานหลัง Phase 11 (ก่อนเริ่ม QA)</summary>

### Phase 12 · QA และ regression รอคำสั่ง

Phase 11 เสร็จบนฐานจำลอง โค้ดที่ตรวจ remote แล้ว `d399a726ad0227381d6f93b98751fbe6df5f064b` มีคอมมิตเอกสารตามหลัง ยังไม่ได้เริ่ม Phase 12

1. เมื่อได้รับคำสั่ง ให้ตรวจ git status, fetch และเทียบ SHA บน `feature/rea-inpatient-migration` อ่าน AGENTS.md, frontend/AGENTS.md, codex/rea/README.md และ [MASTER_PROMPT ข้อ 20–25](../../codex/rea/MASTER_PROMPT.md) ตามลำดับข้อ 2 รวม [PROGRESS](PROGRESS.md), [MASTER_CHECKLIST](MASTER_CHECKLIST.md), [DECISIONS](DECISIONS.md), [FORMULA_CATALOG](FORMULA_CATALOG.md), [KNOWN_ISSUES](KNOWN_ISSUES.md), [Phase 10](phases/PHASE-10-DOCUMENTS.md) และ [Phase 11](phases/PHASE-11-MIGRATION.md)
2. เริ่ม QA ด้วยบัญชีจำลองบนฐานแยก ตรวจ login/logout, dashboard, บันทึก/แก้ไข/ยืนยัน/ส่งกลับ, history, indicators, reports, occupancy, users, master data, ข่าว, พิมพ์, Excel, ขอบเขตหอและข้อผิดพลาด ตรวจภาษาไทย วันที่ พ.ศ. และการปรับขนาดข้อความที่ 360, 390, 768, 1024, 1280, 1440 และ 1920px
3. อ่านและแก้ตามหลักฐานที่ `frontend/app/`, `frontend/components/`, `frontend/lib/`, `frontend/styles/`, `backend/app/{api,permissions,reports,occupancy}.py` เพิ่ม regression ใน `backend/tests/` และ `frontend/tests/browser/` ดู daily-workflow.cjs, entry-editing.cjs, history.cjs, indicators.cjs, report-parity.cjs, text-size.cjs เก็บไฟล์ดิบไว้นอก Git
4. ตรวจเกณฑ์เตียง R06/R08 แถวรวมและข้อมูลดึกขาด R09 F36 ตามคำตัดสินล่าสุด คงความต่าง PHP พิมพ์/Excel ของ R09, R10, R14, R15 ห้ามใช้ PHP ที่ชี้ฐานจริงหรือแก้ค่าคาดหวังให้ผ่าน Phase 11 มีข้อยกเว้นจำลองที่คาด 3 รายการ และไม่มีหลักฐาน export จริง

#### คำสั่งเริ่มตรวจจาก root

```bash
py="$PWD/../.inpatient-rea/venv/bin/python"
(cd backend && "$py" -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
"$py" codex/rea/check_productivity.py
```

คาด backend 73, UI 76, R09 ตรง 12/12 และ build ปกติยังอาจติด K01 ใช้ [คำสั่ง Webpack และชุด Phase 11](phases/PHASE-11-MIGRATION.md) ตรวจ 12 routes, 31 แถว รันซ้ำ 0 และ restore สองฐาน กระทบยอด 6/6 รัน [ชุดเอกสาร Phase 10](phases/PHASE-10-DOCUMENTS.md) คาด 278 HTTP, 96 ค่า และ 22 คู่ PDF/XML เพิ่ม `--responsive` ใน run_phase10_documents สำหรับตรวจรายงานระหว่าง QA ตรวจความกว้างที่เหลือแยกด้วย

<details>
<summary>ประวัติส่งต่อก่อนเริ่ม Phase 11</summary>

# Phase 11 · ข้อมูลย้อนหลัง รอคำสั่ง

Phase 10 เสร็จตามชุดตรวจ PDF และ Excel XML R01–R15 คอมมิตโค้ด `ea063177d7e007092606d30aff9a2fbdd1eda03c` ตรงกับ GitHub หลัง push ก่อนเริ่มงานครั้งต่อไปให้ fetch และเทียบ SHA ล่าสุดของ `feature/rea-inpatient-migration` อ่าน AGENTS.md, codex/rea/README.md, [Master Prompt ข้อ 19](../../codex/rea/MASTER_PROMPT.md), [ความคืบหน้า](PROGRESS.md) และ [รายการตรวจ](MASTER_CHECKLIST.md) [ผลและ Regression Phase 10](phases/PHASE-10-DOCUMENTS.md)

1. เมื่อได้รับคำสั่งให้เริ่ม ให้ตรวจงานค้างและ inventory ใน `backend/app/cli/` สำหรับ `data_all`, `data_confirm`, `data_split_patient`, `pressure`, `readmit` และ `tb_news` เทียบ [การแมปฐานข้อมูล](DATABASE_MAPPING.md) และ [ข้อจำกัดจาก Phase 2](database/DATABASE_TEST_RESULTS.md)
2. ตรวจ CSV, encoding, legacy ID, mapping หอ เวร และบัญชี วันที่และเขตเวลา ค่า NULL เทียบศูนย์ การจัดการข้อมูลซ้ำและความสัมพันธ์ อ้างอิง provenance ของวันที่และ occurrence ของประวัติจาก Phase 2
3. ใช้ข้อมูลสมมติบนฐานทดสอบแยก ทำ dry run → นำเข้า → กระทบยอดจำนวนและค่าตามชนิดข้อมูล → นำเข้าซ้ำ → สำรองและกู้คืน ตรวจข้อมูลและสิทธิ์หลัง restore บันทึกสิ่งที่ยืนยันได้กับข้อจำกัดจากการไม่มีไฟล์จริง
4. คง Regression ล่าสุด backend 66, frontend 76, ชุดรายงาน 278 HTTP และ 96 ค่า และเอกสาร 22 กรณี ตรวจเพิ่มเติมตาม Phase 11 เฉพาะเมื่อได้รับคำสั่ง

<details>
<summary>ประวัติการส่งต่อก่อนเริ่ม Phase 10</summary>

# Phase 10 · ตรวจ PDF และ Excel R01–R15 รอคำสั่ง

Phase 9 เสร็จตามขอบเขตทดสอบ ตรวจ remote ของโค้ดที่ `cedc500` แล้ว ให้ fetch และเทียบ SHA ของ `feature/rea-inpatient-migration` กับ GitHub ก่อนเริ่ม อ่าน AGENTS.md, codex/rea/README.md, MASTER_PROMPT.md ข้อ 18, PROGRESS.md, MASTER_CHECKLIST.md และเอกสารรายงานเดิม [ผล Phase 9](phases/PHASE-09-INDICATORS.md)

1. เมื่อได้รับคำสั่งให้เริ่ม ตรวจ PDF และ Excel XML จริงให้ครบ R01–R15 จากข้อมูลสมมติ ใช้ ReportViewer.jsx, components/reports/ReportTables.jsx, lib/report-view.mjs และ frontend/tests/browser/report-parity.cjs เป็นจุดเริ่ม
2. เทียบหัวรายงาน โรงพยาบาล หอ ช่วงวันที่และปีงบ หัว/ลำดับคอลัมน์ ยอดรวม หน่วย ทศนิยม ภาษาไทย การแบ่งหน้า A4 และชนิด Number ใน Excel ทวนว่าศูนย์เป็นตัวเลขและ null เป็นช่องว่าง ระบุรายงานและช่องทางที่เทียบเอกสารเดิมไม่ได้
3. รักษาเกณฑ์แยกช่องทาง R09 เอกสารเก่าของ R10 พิเศษช่วงหลายเดือนหยุดที่บรรทัด 566 R14 ไม่มีปุ่มส่งออกเฉพาะใน PHP และปุ่ม Excel เดิม R15 เปิด R08 เก็บความต่างตาม [KNOWN_ISSUES](KNOWN_ISSUES.md)
4. รัน Regression คาด backend 66, UI 74, Phase 8 HTTP 62, Phase 9 HTTP 83 และชุดรายงาน 278 HTTP กับ 96 ค่า Build ปกติยังติด Sarabun ใช้ Webpack กับฟอนต์ในเครื่องสำหรับทดสอบได้

<details>
<summary>ประวัติการส่งต่อก่อนเริ่ม Phase 9</summary>

# Phase 9 · R13–R15 รอคำสั่ง

Phase 8 เสร็จตามขอบเขตทดสอบ ตรวจ remote ของโค้ดที่ `ec75f98` แล้ว ครั้งถัดไปให้ fetch และเทียบ SHA ของสาขา `feature/rea-inpatient-migration` กับ remote อ่าน AGENTS.md, codex/rea/README.md, MASTER_PROMPT.md ข้อ 17, PROGRESS.md, MASTER_CHECKLIST.md, DECISIONS.md และ FORMULA_CATALOG.md

1. เมื่อได้รับคำสั่งให้เริ่ม ใช้ [R13](reports/R13.md), [R14](reports/R14.md) และ [R15](reports/R15.md) พร้อมเกณฑ์ D08 และไฟล์ PHP ตามข้อ 17 ตรวจตัวตั้ง ตัวหาร วันที่ไม่มีแถวเทียบกับแถวศูนย์ ขอบเขตหอและลิงก์ส่งออก
2. รักษาผลตรวจ [Phase 8](phases/PHASE-08-SPECIALTY-STAFFING.md) โดยรัน backend 66, UI 72, Phase 8 HTTP 62, Phase 7 HTTP 58 และรายงานเดิม 278 HTTP กับ 96 ค่า ใช้ฐานสมมติแยก
3. ข้อจำกัดที่ส่งต่อให้ติดตามตาม [KNOWN_ISSUES.md](KNOWN_ISSUES.md) เอกสารเก่า R10/R09 และ build ปกติยังมีข้อจำกัด ผล Webpack กับ Sarabun ในเครื่องผ่าน

<details>
<summary>ประวัติการส่งต่อก่อนเริ่ม Phase 8</summary>

# Phase 8 · R10–R12 รอคำสั่ง

Phase 7 เสร็จตาม [ผลตรวจ R09](phases/PHASE-07-PRODUCTIVITY.md) ตรวจ remote ของโค้ดที่ `4aa0a8e` แล้ว ให้ fetch สาขา `feature/rea-inpatient-migration` และเทียบ SHA เอกสารล่าสุดกับ GitHub ก่อนทำงาน ห้ามเขียนทับการเปลี่ยนแปลงเดิม

1. อ่าน AGENTS.md, codex/rea/README.md, MASTER_PROMPT.md ข้อ 2, 16, 21–25 และ [สถานะ](PROGRESS.md) [รายการตรวจ](MASTER_CHECKLIST.md) [คำตัดสิน](DECISIONS.md) [สูตร F37–40](FORMULA_CATALOG.md) [ข้อค้าง](KNOWN_ISSUES.md) เมื่อได้รับคำสั่งให้เริ่ม จึงตรวจทีละรายงาน
2. [R10](reports/R10.md) เทียบ report_split_patient.php กับ report/split_patient_r.php ตรวจ 13 สาขาสามัญและพิเศษ แถวหลายหอ เวรบ่ายขาด และยอดปลายช่วง ตรวจกรณีเอกสารเดิมใช้แถวเดียวและลำดับแถวที่ต่างกันระหว่างฐานทดสอบ
3. [R11](reports/R11.md) ตรวจ power_rate.php และ report/power_rate_r.php แยกบุคลากรที่นับและยกเว้น [R12](reports/R12.md) ตรวจ hour_per_sleep.php และ report/hour_per_sleep_r.php แยกชั่วโมงกับตัวหารวันนอน ตรวจไม่มีแถวเทียบฐานศูนย์ที่ PHP ให้ 0.00 แต่ใหม่อาจเป็น null
4. เทียบ backend/app/reports.py, api.py, frontend/components/ReportViewer.jsx, components/reports/ReportTables.jsx และ lib/report-view.mjs แก้เฉพาะข้อที่มีหลักฐาน เพิ่ม tests และบันทึกผลแยกช่องทาง ห้ามขยายสิทธิ์ข้ามหอ
5. รัน [คำสั่ง regression](phases/PHASE-07-PRODUCTIVITY.md#วิธีตรวจซ้ำ) และ run_report_parity บนฐานแยก คาด backend 66, UI 71, R09 ต่าง 0/12, Phase 7 HTTP 58, parity HTTP 278 และ 96/96 ค่า P1 เดิมตรวจ MED 5 และ 18, R11 60 และ R12 8.33 เก็บเกณฑ์ R09 และข้อค้าง R06–08 ไว้ Build ปกติใน Cloud ยังดึง Sarabun ไม่ได้

<details>
<summary>ประวัติการส่งต่อก่อนเริ่ม Phase 7</summary>

# Phase 7 · R09 Productivity รอคำสั่ง

1. ตรวจสถานะ Git และ SHA ปลายสาขา feature/rea-inpatient-migration หลัง fetch เทียบ ls-remote อ่าน AGENTS.md, codex/rea/MASTER_PROMPT.md ข้อ 15, [ผล Phase 6](phases/PHASE-06-BED-STATISTICS.md), [R09](reports/R09.md) และ [ข้อค้าง](KNOWN_ISSUES.md)
2. เมื่อได้รับคำสั่ง ตรวจ productivity.php, report/productivity_r.php และ productivity_r.php ระดับราก แยกปลายทางจริงของเมนู จอ พิมพ์ Excel ตรวจน้ำหนักผู้ป่วย 5–1 ชั่วโมง บุคลากร วัน เวร การรวมเดือนและทุกหอ
3. เทียบ backend/app/reports.py กับ ReportViewer และ report-view.mjs ใช้ fixture เดิมและตรวจสี่ค่าที่ค้างใน run_report_parity ก่อนแก้ ไม่เปลี่ยน expected เพื่อให้ผ่าน
4. [Baseline](bed-statistics/REGRESSION_RESULTS.md) ล่าสุด 62 backend, 71 UI, HTTP Phase 6 จำนวน 81 และรายงานรวม 278 ค่าตรง 92/96 Build ปกติดึง Sarabun ไม่ได้ ใช้ Webpack และฟอนต์ทดสอบได้
5. เก็บสถานะ R06-F05 R07-F02 R08-F15 ไว้จนมีคำตัดสิน สูตรครองเตียงยังชั่วคราว ห้ามให้การปรับ R09 เปลี่ยน R01–R08

<details>
<summary>ประวัติการส่งต่อก่อนเริ่ม Phase 6</summary>

# ส่งต่องาน Phase 6 · รอคำสั่ง

1. Fetch และเทียบ SHA สาขาพัฒนากับ GitHub อ่าน AGENTS.md และ Master Prompt ข้อ 14 กับ [Phase 5](phases/PHASE-05-DAILY-MONTHLY-REPORTS.md)
2. แยก R06 turnover, R07 LOS และ R08 occupancy อ่าน [R06](reports/R06.md), [R07](reports/R07.md), [R08](reports/R08.md) และ bed-report-parity.md เทียบช่องทางจริง ใช้ผล ordering เดิมเป็นจุดเริ่มต้นในการออกแบบ fixture ที่สลับลำดับเขียน
3. ตรวจขอบเขตหอ 12/13/16, snapshot ท้ายงวด, เปลี่ยนเตียงกลางเดือน ปีงบประมาณ ข้อมูลขาด ตัวหารศูนย์และ NULL สูตรคอลัมน์อัตราที่อยู่ใน R01–R05 มีเกณฑ์เฉพาะแยกกัน
4. รัน [Regression](report-analysis/REGRESSION_RESULTS.md) ค่าปัจจุบัน 47/68 unit, 64 HTTP Phase 5, 278 HTTP รายงานรวม และผลต่าง R09 สี่ค่าเดิม

<details>
<summary>ประวัติส่งต่องาน Phase 5</summary>

# ส่งต่องาน Phase 5 · รอคำสั่ง

1. Fetch และตรวจ SHA สาขาพัฒนา อ่าน AGENTS.md และ codex/rea/MASTER_PROMPT.md ข้อ 13 รวม [Phase 4](phases/PHASE-04-WORKFLOW.md) และ [ข้อจำกัด](KNOWN_ISSUES.md)
2. เริ่ม R01–R05 แยกรายวัน รายเดือน และคงพยาบาล จอ พิมพ์ Excel อ่านรายงานแต่ละฉบับใน reports และแค็ตตาล็อกสูตรก่อนแก้
3. ยืนยัน R01 พิมพ์ NB ที่ต่างสองค่าและจุดต้องตรวจ R03–R05 ใช้ข้อมูล P1 พิสูจน์ช่องทาง ไม่เปลี่ยน Phase 3 หรือสิทธิ์ Phase 4 ระหว่างแก้สูตร
4. รัน [ชุด regression](workflow/TEST_RESULTS.md) คาด 39 backend, 66 frontend, 683 workflow, 123 Phase 3 HTTP, 166 Phase 4 HTTP

<details>
<summary>ประวัติ Phase 4</summary>

# ส่งต่องาน Phase 4 · รอคำสั่ง

สาขา feature/rea-inpatient-migration ให้ fetch และตรวจ SHA กับ GitHub ก่อนทำงาน อ่าน AGENTS.md, codex/rea/MASTER_PROMPT.md ข้อ 12, [สถานะ](PROGRESS.md), [Phase 3](phases/PHASE-03-DAILY-ENTRY.md), [ธุรกรรม](daily-entry/DATA_INTEGRITY.md) และ [ข้อจำกัด](KNOWN_ISSUES.md)

1. เมื่อได้รับคำสั่ง ตรวจ login_check.php, sess_uin.php, menu.php, confirm_data.php, confirm_data_save.php, return.php, return_save.php, no_confirm.php และข่าว เทียบ permissions.py, api.py, AuthProvider, entries, history และหน้าผู้ดูแล
2. แยกสิทธิ์ผู้บันทึก ผู้ดูรายงาน ผู้ดูแล และผู้ใช้หลายหอ ตรวจวงจรบันทึก → ยืนยัน → ส่งกลับพร้อมเหตุผล → แก้ → ยืนยันซ้ำ การเปลี่ยนรุ่น รายการค้างและเหตุการณ์ย้อนหลัง ตรวจ session, logout และลิงก์ความพึงพอใจตามขอบเขตที่ได้รับ
3. ก่อนแก้รีรัน [คำสั่งทดสอบ](daily-entry/TEST_RESULTS.md) คาด backend 39, frontend 65, workflow 683, phase3 HTTP 123 และการชนกัน 3 คู่ ห้ามทำให้การบันทึกข้ามหน้ากลับมาเขียนทับกัน
4. ไม่มีสูตรรายเวรค้าง แยก R01/R09 ซึ่งต่างเดิมออกจาก regression งานสิทธิ์ อย่าแก้รายงานข้ามเฟส

<details>
<summary>ประวัติการส่งต่อ Phase 3</summary>

# ส่งต่องาน Phase 3

เมื่อได้รับคำสั่งให้เริ่ม ให้ fetch สาขา `feature/rea-inpatient-migration` และตรวจ SHA ก่อนอ่าน [Phase 2](phases/PHASE-02-DATABASE.md), [Database gaps](database/DATABASE_GAPS.md) และ [กฎธุรกิจ](BUSINESS_RULES.md)

1. ตรวจ `insert_data.php:14–100,180–197`, `edit_data.php:174–260` และ `manage_data.php:79–109` เทียบ `frontend/app/entries/page.js`, `lib/census.js`, `lib/entry-workspace.mjs`, `api.py` และ `schemas.py`
2. ทดสอบด้วย fixture สมมติว่า **ยอดยกไป** หักจำหน่าย 5 ทาง ส่วน **วันนอน** เพิ่ม A&D แยก PT/NB เก็บผลดึก/เช้า/บ่าย, เวรที่ขาด, ข้ามวัน/เดือน, ย้อนกรอก, แก้รายการยืนยันแล้ว และเตียงจากรายการเวรล่าสุด
3. ตรวจช่องประเภท 1–5 และ HN/RN/TN/PN/AID, สาขา/pressure เฉพาะบ่าย และ readmit ระดับหอ/เดือน ตรวจ empty/zero แยกจากข้อมูลขาด
4. รันชุด `run_phase2_database_mapping.py` เพื่อปกป้อง provenance และ regression ของ import จากนั้นรัน backend unittest, frontend tests และ daily workflow บนฐานแยก

กรณี R01/R03–R05 NB, R06/R08 ฐานเตียง และ R09 น้ำหนักตามช่องทางอยู่ในเฟสรายงาน ใช้ [แค็ตตาล็อกสูตร](FORMULA_CATALOG.md) เป็นแหล่งอ้างอิง

<details>
<summary>บันทึกส่งต่อจาก Phase 1</summary>

# ส่งต่องาน Phase 2

เมื่อได้รับคำสั่งให้เริ่ม Phase 2 ให้ sync `feature/rea-inpatient-migration` และตรวจ SHA กับ GitHub จากนั้นอ่าน `PROGRESS.md`, `MASTER_CHECKLIST.md`, `DECISIONS.md`, `FORMULA_CATALOG.md`, `phases/PHASE-01-ANALYSIS.md` และความต่างทั้งหมดใน `GAP_ANALYSIS.md`

1. เริ่มจาก W07 และ crosswalk ใน `DATABASE_MAPPING.md` ตรวจ `db/db_inpatient.sql` เทียบ `models.py`, `backend/app/cli/import_legacy*.py`, `reconcile_legacy*.py` และ Alembic head `0008_user_and_ward_names` สร้าง mapping รายฟิลด์ระบุ PK/FK, uniqueness, defaults, NULL, legacy ward/shift codes, วันที่ พ.ศ./ค.ศ. และประวัติยืนยัน
2. ใช้ fixture สมมติให้มีคีย์เวรซ้ำ, ตัวนับว่าง, เตียง NULL, เวร 1–3 ที่ PK ใหม่ไม่เท่ารหัสเดิม, หอไม่รู้จักและประวัติผู้ยืนยันที่จับคู่ไม่ได้ ทดสอบ dry-run → import → reconcile → rerun คาดผลรวมเท่าเดิมและรันซ้ำไม่เพิ่มรายการ บันทึก reason code ของแถวที่ต้องตัดสิน
3. ตรวจ key และความหมายของความจุเตียงย้อนหลังแยกจาก `daily_entries.amount_bed` บันทึกผล R06/R08 order test ไว้เป็น fixture สำหรับ Phase 6 เก็บข้อ R01/R03–R05 NB สำหรับ Phase 5 และ R09 สำหรับ Phase 7
4. รัน backend unittest และ frontend unit ตาม baseline คาด 38 และ 50 ผ่านบน revision เดิม รัน `../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py` คาด exit 1 และ R09 ต่าง 4/12 เพราะสูตรยังไม่อยู่ในขอบเขต Phase 2

ผลและวิธีทำซ้ำของ Phase 1 อยู่ใน [TEST_RESULTS](TEST_RESULTS.md) และ [Known issues](KNOWN_ISSUES.md)

</details>

</details>

</details>

</details>

</details>

</details>

</details>

</details>

</details>

</details>

</details>
