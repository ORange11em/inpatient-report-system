# ความคืบหน้า

## Phase 12 Fix QA · ทวนซ้ำ 5 งานและขยาย Regression Tests 14 ธันวาคม 2569

- Current Phase 12 (Fix QA) · Current Report R01–R15, Login, Entries และเอกสารส่งออก · Current Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดและชุดทดสอบ [`2a98410`](https://github.com/ORange11em/inpatient-report-system/commit/2a98410) (`ShellFrame.jsx` ResizeObserver guard) และ [`800518a`](https://github.com/ORange11em/inpatient-report-system/commit/800518a) (Regression Tests 315 responsive / 21 sticky / 3 login alert / 8 negative tests) บนฐาน `a59704e`
- Completed Tasks ยืนยันซ้ำ Task 1 (`@fontsource/sarabun` 400–700), Task 2 (Login Alert 16/18/20px × 7 ขนาดจอ), Task 3 (รายงาน 315/315 กรณี), เสริม guard Task 4 (`ShellFrame.jsx`, 0/21 overlap + 0/9 sticky news), และยกระดับ Task 5 (`text-size.cjs`, `report-parity.cjs`, `verify-report-documents.py` + Negative Tests 8/8 + Fault-Injection 3/3)
- Modified Files `frontend/components/shell/ShellFrame.jsx`, `frontend/tests/browser/{text-size.cjs,report-parity.cjs,verify-report-documents.py}` และเอกสาร QA ใน [PHASE12_FIX_QA](PHASE12_FIX_QA.md)
- Tests Passed backend 73/73, UI 76/76, build 12/12, R09 0/12, workflow 683, E2E (`daily-workflow` 8/35, `daily-readback` 5/14, `phase12` 105), Mock HTTP (`entry-editing` 20, `history` 16, `indicators` 18, `reports` 18, `text-size` 9 groups/21 sticky/9 news/3 alert), Phase 10 `--responsive` (278 HTTP, 96 values, **315/315 responsive**), PDF 22/64 หน้า/4,047 ช่อง, Excel XML 24 ฉบับ (22 หลัก 3,393 ช่อง/2,527 numeric + 2 สิทธิ์), Negative Tests 8/8, Fault-Injection 3/3, PHP comparison 1,882 (207 explained, 0 unexpected)
- Tests Failed 0 ในชุดระบบใหม่ (PHP เดิมยังคง 5/61 exit 255 ที่ R09 print/excel และ R03 bed-edge-zero ตามเดิม)
- Remaining Issues / Blocked Items เงื่อนไขธุรกิจ R06/R08 ฐานเตียงรวม, R07 ยอดดึกขาด, R09 F36 และการทำ UAT/ข้อมูลจริงยังคง BLOCKED ก่อนเปิดใช้งานจริง
- Next Task [รับรองเกณฑ์ทางธุรกิจและทวนผล](NEXT_TASK.md) · [รายงาน Phase 12 Fix QA](PHASE12_FIX_QA.md)

## Phase 12 · ตรวจรับบนข้อมูลจำลอง 14 ธันวาคม 2569

- Current Phase 12 · Current Report R01–R15 และวงจรบันทึกข้อมูล · Current Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดที่ตรวจ SHA ตรงกับ GitHub ก่อนเพิ่มตัวตรวจเอกสาร f2fa21e และบันทึกผล [ba53562ba5f7d3225a66c2327a0c0ce6ebe65bb2](https://github.com/ORange11em/inpatient-report-system/commit/ba53562ba5f7d3225a66c2327a0c0ce6ebe65bb2) บนฐานสาขา [4f70f2a](https://github.com/ORange11em/inpatient-report-system/commit/4f70f2a8a32a7b42839d795e91c962406bf75247) รวมการปรับ UI 4 คอมมิตหลัง c392cc8
- Completed Tasks ทวน Phase 0–11 เทียบ PHP และ JS ด้วย REA ตรวจสูตร สิทธิ์ API และจอ ทดสอบเอกสารและย้ายข้อมูล แก้ build ฟอนต์ไทย ขนาดแจ้งเตือน ตารางล้นและส่วนหัวทับแถบเวร
- Modified Files `frontend/app`, `frontend/components/shell/ShellFrame.jsx`, `frontend/styles`, `frontend/package*.json`, `frontend/tests/browser`, `backend/tests` และเอกสารที่เชื่อมจาก [FINAL_QA](FINAL_QA.md)
- Tests Passed backend 73/73, UI 76/76, build 12/12, workflow 683 ข้อ, browser 7 ความกว้าง, PDF 22 และ Excel XML 22 ฉบับ นำเข้าจำลอง 31/31 แถว กู้คืน 18/18 ตารางสองรอบ
- Tests Failed พบปัญหาที่แก้ในระบบใหม่และชุดทดสอบตาม [ผลแยกคำสั่ง](FINAL_QA.md) พบไฟล์เสีย R01 และ R09 หนึ่งรอบ สร้างใหม่ตรวจผ่าน ต้นเหตุยังไม่ยืนยัน ส่วน PHP จำนวน 5 จาก 61 ครั้งยังจบผิดพลาดที่ R03 และ R09 ผลเทียบ 1,882 รายการตรง 1,675 ต่าง 207
- Remaining Issues / Blocked Items เงื่อนไข R06/R08, R07 และ R09 F36 ยังต้องยืนยัน ไม่รับรองการเปิดใช้งานจริง การย้ายข้อมูลจริง หรือความตรงกับ PHP ทุกกรณี
- Next Task [รับรองเกณฑ์และทวนผล](NEXT_TASK.md) · [ขั้นตอนทดสอบ](phases/PHASE-12-QA.md)

## Phase 11 · เสร็จตามขอบเขตฐานทดสอบแยก 14 ธันวาคม 2569

- Current Phase 11 · Current Report งานย้ายข้อมูล W07 ครบ 6 ตารางและทวน R01–R15 · Current Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดและคู่มือ [d399a726ad0227381d6f93b98751fbe6df5f064b](https://github.com/ORange11em/inpatient-report-system/commit/d399a726ad0227381d6f93b98751fbe6df5f064b) ตรง GitHub ก่อนบันทึกเอกสาร ฐานก่อนเริ่ม `850c7416cc53036d89192b9b3a142392a530bffa`
- Completed Tasks ตรวจ PHP และ DDL 84 ช่อง ตรวจ CSV และคีย์ซ้ำ เพิ่มกระทบยอดประวัติ ทวนสิทธิ์ รายงาน และข้อมูลทุกตารางก่อนและหลัง restore แยกการทดสอบความคลาดเคลื่อนในสำเนาที่สาม
- Modified Files `backend/app/cli/{legacy_csv,import_legacy*,reconcile_legacy*}.py`, `backend/tests/{test_phase11_migration,run_rollout_rehearsal}.py`, `backend/docs/legacy_import.md`, `OPERATIONS_GUIDE_TH.md` และเอกสารใน docs/rea
- Tests Passed ข้อมูลหลัก 31/31 แถว รันซ้ำเพิ่ม 0 กระทบยอดหลัง restore 6/6 ตรวจพบความต่าง 6/6 สำรองก่อนและหลัง กู้คืนข้อมูลตรง 18/18 ตารางทั้งสองชุด Backend 73 UI 76 workflow 683 Phase 2–10 ผ่าน Webpack 12 routes
- Tests Failed กรณีแยก parent กับ entry_id รอบแรกทับกัน ปรับ fixture แล้วผ่าน Build ปกติยังติด K01 โหลด Sarabun ไม่ได้
- Remaining Issues / Blocked Items ไม่มี export จริง จำนวนซ้ำจริงและความครบของบัญชีจริงยัง UNVERIFIED ข้อค้างสูตรและเอกสาร PHP คงตาม [KNOWN_ISSUES](KNOWN_ISSUES.md)
- Next Task [Phase 12 รอคำสั่ง](NEXT_TASK.md) · [หลักฐานและผลแยกคำสั่ง](phases/PHASE-11-MIGRATION.md)


## Phase 10 · PDF และ Excel R01–R15 เสร็จตามขอบเขตทดสอบ

- Branch `feature/rea-inpatient-migration` · ฐานก่อนเริ่ม `4406da7b8e5b239c00a3b37136f408806b818c6a` · คอมมิตโค้ดที่ยืนยันกับ GitHub `ea063177d7e007092606d30aff9a2fbdd1eda03c`
- เพิ่มข้อมูลหัว Excel XML และรูปแบบทศนิยม ทวนหอและเวรทุกส่วนของ R02 และใช้พื้นหลังขาวเฉพาะโหมดพิมพ์ เทียบสูตรและข้อแตกต่าง PHP จากหลักฐาน Phase 0–9
- ตรวจไฟล์จริง 22 กรณี ครบ R01–R15 และกรณีเสริม PDF 64 หน้า 4,047 ช่อง Excel XML 3,393 ช่องและขอบเขตสิทธิ์อีก 2 กรณี Backend 66, UI 76, P1 278 HTTP/96 ค่า, workflow 683 และ Phase 2–9 ผ่าน
- Build Webpack ผ่าน 12 routes ด้วย Sarabun ในเครื่อง Build ปกติยังติดโหลด Sarabun ผลเทียบช่องทางเดิมของ R09, R10, R14 และ R15 มีข้อจำกัดที่บันทึกไว้
- [หลักฐานและคำสั่งรันซ้ำ](phases/PHASE-10-DOCUMENTS.md) · [Phase 11 รอคำสั่ง](NEXT_TASK.md)

## Phase 9 · R13–R15 เสร็จตามขอบเขตทดสอบ

- Current Phase 9 · Current Reports R13, R14, R15 · Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดและชุดทดสอบ `cedc500280f6f385538d57254d989786cc016c15` ก่อนเริ่ม `941583162c37351db3b8934cf8e7dc66dade5f1d`
- Completed Tasks เทียบสูตร PHP 3 รายงาน แยกมีรายการฐานศูนย์จากเดือนว่าง คืนลิงก์ R13 ไป R14 ตามรหัสหอ ตรวจปฏิทินและไฟล์ Excel XML ของ R15
- Modified Files `backend/app/reports.py`, `backend/tests/run_phase9_indicators.py`, `frontend/components/ReportViewer.jsx`, `frontend/components/reports/ReportTables.jsx`, `frontend/lib/report-view.mjs`, `frontend/tests/report-view.test.mjs` และเอกสาร REA
- Tests Passed backend 66, UI 74, Phase 9 HTTP 83, รายงานเดิม 278 HTTP และ 96/96 ค่า, workflow 683, Phase 2–8, เบราว์เซอร์ R13–R15, Webpack 12/12
- Tests Failed / Blocked Items Turbopack โหลด Sarabun ไม่ได้ เอกสาร R14 เดิมไม่มีปุ่มส่งออกเฉพาะ Excel R15 เดิมชี้ R08
- Remaining Issues ตรวจเอกสารครบ 15 รายงานในเฟสถัดไป ผลต่าง 4/471 ช่องใน PHP ตามเกณฑ์ที่บันทึกไว้ ข้อค้างจาก Phase 6–8 อยู่ใน [KNOWN_ISSUES](KNOWN_ISSUES.md)
- Next Task [Phase 10 รอคำสั่ง](NEXT_TASK.md) · [ผล Phase 9](phases/PHASE-09-INDICATORS.md)

## ประวัติ Phase 8 · R10–R12 เสร็จตามขอบเขตทดสอบ

- Current Phase 8 · Current Reports R10, R11, R12 · Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดและชุดทดสอบ `ec75f98376212409621fb148f7a85c9113ff3625` ก่อนเริ่ม `7ee25167e80556719eb2e6b4ede12afe14f86a7c`
- Completed Tasks แยกคงเหลือ NB จากยอดสาขา NB กำหนดเวรท้ายและลำดับ R10 ให้แน่นอน ทวนประเภทห้องและช่วงข้อมูลบนใบพิมพ์ แก้ R11/R12 ฐานศูนย์เป็น 0.00
- Modified Files `backend/app/reports.py`, `backend/tests/run_phase8_staffing.py`, `frontend/lib/report-view.mjs`, `frontend/tests/report-view.test.mjs` และเอกสาร REA
- Tests Passed backend 66, UI 72, Phase 8 HTTP 62, รายงานรวม HTTP 278 และค่า 96/96, daily workflow 683, Phase 2–7 ผ่าน
- Tests Failed / Blocked Items เอกสาร PHP R10 พิเศษช่วงหลายเดือนหยุดที่บรรทัด 566 และ build Turbopack ติด Sarabun โดย Webpack กับฟอนต์ในเครื่องผ่าน
- Remaining Issues ผลเอกสารและความต่าง PHP R10 อยู่ใน [สรุป Phase 8](phases/PHASE-08-SPECIALTY-STAFFING.md) ข้อค้าง Phase 6–7 ยังคงเดิม
- Next Task [Phase 9 รอคำสั่ง](NEXT_TASK.md)

## ประวัติ Phase 7 · R09 Productivity เสร็จตามขอบเขตทดสอบ

- Current Phase 7 · Current Report R09 · Current Branch `feature/rea-inpatient-migration`
- Last Verified Commit โค้ดและชุดทดสอบบน GitHub `4aa0a8e12ffd8a37182c3f4223ade0ed0bb4ecc9` ก่อนเริ่ม `dbe73fbb51c06da9298b50f64075b951e82c3b49` ตรง GitHub ตรวจประวัติ Phase 0–6 แล้ว ไม่พบงาน Phase 7 ค้าง
- Completed Tasks ตรวจ F33–F36 และแยกสูตรจอรายวันกับรวมเดือน คงสูตรพิมพ์และ Excel ตามไฟล์ที่ปุ่มเรียกจริง
- Modified Files `backend/app/reports.py`, `backend/tests/{test_inpatient_rules,test_productivity,run_phase7_productivity}.py` และเอกสารใน `docs/rea/`
- Tests Passed ค่ารายงาน 96/96 จาก 278 HTTP, R09 12/12 คู่และ 58 HTTP, backend 66, UI 71, workflow 683, Phase 2–6, Webpack พร้อม Sarabun ในเครื่อง จอ PDF และ Excel XML ตรงอย่างละ 124/124 ช่องตามหลักฐานคนละประเภท
- Tests Failed / Blocked Items build ปกติดึง Sarabun ไม่ได้และ PHP พิมพ์/Excel เดิมล้มบรรทัด 81 ตรวจได้เฉพาะนิพจน์หลังจุดนั้น
- Remaining Issues ยังไม่มีเกณฑ์เปิดแถวรวมทุกหอ F36 คงข้อค้าง Phase 6 และสูตร R08 ชั่วคราว
- [หลักฐานและผลทดสอบ](phases/PHASE-07-PRODUCTIVITY.md) · [ผลแยกช่องทาง](reports/R09.md) · Next Task [Phase 8 รอคำสั่ง](NEXT_TASK.md)

## ประวัติ Phase 6 · ตรวจ R06 ถึง R08-F18 แล้ว

สาขา feature/rea-inpatient-migration ยืนยัน remote ของชุดทดสอบล่าสุด 434c1f8 แล้ว ตรวจ 40 รหัส แก้ 5 รหัส รอเกณฑ์ 3 รหัส ส่วนต่างปีไม่มีคู่ PHP ผล 450/504 ช่องตรงหลังแก้ [ผลรวม](phases/PHASE-06-BED-STATISTICS.md) · [ไฟล์](bed-statistics/IMPLEMENTATION_SUMMARY.md) · [ผลที่ยังต่าง](bed-statistics/REGRESSION_RESULTS.md) · [งานถัดไป](NEXT_TASK.md)

Build ปกติติด Google Fonts และ R09 ต่างเดิม 4 ค่า ยังไม่เริ่ม Phase 7

- [R06](reports/R06.md) R06 แยกการเลือกเตียงตามวันและรหัสเวร ทดสอบ 52 backend และ 69 UI รอเกณฑ์ฐานรวม F05 · SHA ก่อนงานนี้ 45c5c51

- [R07](reports/R07.md) R07 ตรวจ LOS ตามสถานะและแยกยอดยกมาต่อเดือน ทดสอบ 56 backend และ 70 UI รอคำตัดสิน F02 · SHA ก่อนงานนี้ 272b96c

- [R08](reports/R08.md) R08 แก้การปัดและแยกฐานที่ขาด ทดสอบ 62 backend, 71 UI, HTTP 81 รอ F15 และการอนุมัติสูตรชั่วคราว · SHA ก่อนงานนี้ faaf49a

## ประวัติ Phase 5
- Subphase 5.0–5.5 ส่งครบตามกรณีทดสอบ R01–R05 ตรวจ remote ของงานโค้ดและชุดทดสอบที่ 3b9f1c7 แล้ว
- สูตรรายงาน 22 กลุ่ม ช่องว่าง 5 กลุ่มแก้แล้วตามหลักฐาน ค่าที่ต่างโดยตั้งใจ 102 จาก 2,946 เซลล์ [รายงาน](phases/PHASE-05-DAILY-MONTHLY-REPORTS.md)
- Backend 47, Frontend 68, HTTP Phase 5 64, Chromium 70 รูปแบบ Build Webpack ฟอนต์ในเครื่องผ่าน
- [รายชื่อไฟล์](report-analysis/IMPLEMENTATION_SUMMARY.md) · [ข้อค้าง](KNOWN_ISSUES.md) · [งานถัดไป](NEXT_TASK.md)

## ประวัติ Phase 4

- Subphase 4.1–4.18 ตรวจและแก้ W4-01–07 สาขา feature/rea-inpatient-migration เริ่มจาก Remote SHA 5942a232cdda9f347f97a6fe2613d62e3b76834b
- Remote SHA ชุดทดสอบก่อนปิดเอกสาร 11ddc6c0333e20dcb7a3e0d95cee43ab15ad31a9
- 39 Backend 66 Frontend 166 Phase 4 HTTP 123 Phase 3 HTTP ผล Chromium 12 รูปแบบจอ [ผลเต็ม](workflow/TEST_RESULTS.md)
- [ไฟล์ที่เปลี่ยน](workflow/IMPLEMENTATION_SUMMARY.md) ไม่มีสูตรรายเวรค้าง Build ปกติ BLOCKED และผลต่างรายงานเดิม 6 ค่า [ข้อจำกัด](KNOWN_ISSUES.md)
- [พร้อมส่งต่อ Phase 5](NEXT_TASK.md) เมื่อได้รับคำสั่ง

## สถานะปัจจุบัน · Phase 3 เสร็จตามขอบเขตทดสอบ

- Current Phase 3 ถึง 3.16 เสร็จการตรวจรับและส่งต่อ Current Report ไม่มีการแก้สูตรรายงาน
- Branch `feature/rea-inpatient-migration` ตรวจ remote ชุดทดสอบล่าสุดก่อนเอกสารปิดเฟสที่ `0563b520a66746b3b62a2608c9bc636c69c90982` โค้ดใช้งานที่ 95355d8
- สูตรตรง 14/14 เหลือ 0 ในขอบเขตนี้ กรณียกยอดผ่าน 20/20 แก้ E01–04 และ E09 [รายชื่อไฟล์](daily-entry/IMPLEMENTATION_SUMMARY.md)
- Backend 39, Frontend 65, workflow 683, HTTP ชุดใหม่ 123, การชนกัน 3 คู่ และจอ 12 กรณีผ่าน Build ปกติติด Sarabun แต่ Webpack พร้อมฟอนต์ในเครื่องผ่าน รายงานต่าง 6/94 เท่าเดิม [ผลเต็ม](daily-entry/TEST_RESULTS.md)
- Phase 4 รอคำสั่ง [ส่งต่องาน](NEXT_TASK.md) ข้อความด้านล่างเป็นประวัติ ณ เวลาทำงานแต่ละช่วง

## ประวัติ · Phase 2 เสร็จตามขอบเขตทดสอบ

| Subphase | Completed Tables / Fields | ผล / สิ่งที่เหลือ |
|---|---|---|
| 2.1–2.2 | Legacy 10/106; PostgreSQL 17/146 หลัง migration | dictionary, DDL, ORM, constraints และความสัมพันธ์ตรวจแล้ว |
| 2.3–2.7 | 106 mapping rows; map 99; excluded 7; missing 0 | จับคู่คีย์ หอ เวร สถานะ เวลา บัญชี และ 26 ช่องสาขา |
| 2.8–2.9 | DB01–DB13 และ revision 0009 | แก้ DB01–DB06; สรุปข้อควรตรวจต่อใน DATABASE_GAPS |
| 2.10 | test databases แยก fresh/upgrade และ synthetic import | 38 backend, 50 frontend, 683 HTTP/workflow; build ปกติ BLOCKED ที่ font |

- Current Phase 2 และ Current Subphase 2.10 ตรวจรับเสร็จ Phase 3 รอคำสั่ง
- Current Branch `feature/rea-inpatient-migration`; verified remote ก่อนเริ่ม Phase 2 ที่ `0acf1ab27a6b744a29c40262392c161d89897c43`
- Modified Files ดู [Phase 2](phases/PHASE-02-DATABASE.md) และ [CHANGELOG](CHANGELOG.md)
- Remaining Issues วันที่ต้นทางของแถวเก่าที่ไม่มีหลักฐาน, หอ/เวร/บัญชีที่ต้องกระทบกับ export จริง, หัวข้อรายงานค้างจาก Phase 1
- Next Task [ตรวจงานประจำวัน Phase 3](NEXT_TASK.md)

<details>
<summary>บันทึก Phase 1 และจุดเริ่ม Phase 2</summary>

- Current Phase: 1 งานวิเคราะห์เสร็จและบันทึกข้อจำกัด Phase 2 รอคำสั่ง
- Current Report: R01–R15 ตรวจเส้นทาง สูตร และผลตามช่องทางแล้ว
- Current Branch: `feature/rea-inpatient-migration`
- Last Verified Commit ก่อนเริ่ม Phase 1: `cb57f78bd4fd50e52cc5611cb8189ab097ffaa2c` ตรงกับ Remote SHA เมื่อ Push Phase 0; ใช้ git ls-remote ตรวจ head ปัจจุบันหลัง Push Phase 1
- Completed Tasks: ตรวจ PHP 56 ไฟล์ระดับ inventory/source, 20 หัวข้องาน, 46 สูตร/รายการคำนวณและวันที่, REA JavaScript 7 ไฟล์ และตรวจ legacy/new runtime ด้วยข้อมูลสมมติ
- Modified Files: เอกสารหลัก 14 ไฟล์, เอกสารเฟส 2 ไฟล์, เอกสารรายงาน 15 ไฟล์
- Tests Passed: backend 38/38, frontend 50/50, API workflow 683, HTTP report 276, browser รายงาน 15 ช่องทางจอ/พิมพ์/XML, legacy 56/61 calls
- Tests Failed / Different: Build ปกติ Google Fonts, R09 4/12, ค่า API 6/94 และ พบไฟล์เสีย R01 และ R09 หนึ่งรอบ สร้างใหม่ตรวจผ่าน ต้นเหตุยังไม่ยืนยัน ส่วน PHP จำนวน 5 จาก 61 ครั้งตาม [รายละเอียด](TEST_RESULTS.md)
- Remaining Issues: ตัวอย่าง NB, R09, ฐานเตียงและชุดแสดงค่า 0/NULL ใน [ช่องว่าง](GAP_ANALYSIS.md)
- Blocked Items: เอกสาร R09 แบบเต็มจาก PHP, ผลระบบ contentment จริง และการเทียบข้อมูลย้อนหลังจริง
- Next Task: [Phase 2 จับคู่และทดสอบความถูกต้องของข้อมูล](NEXT_TASK.md)

## Phase 2 · 2.1 สำรวจ DDL และความสัมพันธ์

ตรวจ DDL 10 ตารางจาก PHP revision เดิม เทียบเส้นทางอ่านเขียนและระดับข้อมูล เริ่มพจนานุกรมรายฟิลด์ใน `database/` ตรวจ PostgreSQL head 0008 แล้วพบ index ที่ migration สร้างแต่ ORM ไม่ประกาศ งานถัดไปคือเทียบทุกฟิลด์และยืนยันช่องว่างด้วยฐานสมมติ


</details>

## Phase 3 · 3.1–3.12 ตรวจระบบก่อนแก้

สาขา feature/rea-inpatient-migration ตรวจ remote 402c81e แล้ว อ่าน Master Prompt, คู่มือ parity และ UI, ผล Phase 0–2, mapping และรายงาน ครอบคลุมสูตร PT/NB 14 รายการจากซอร์ส รอผลทดสอบข้ามชั้น ดู daily-entry/LEGACY_WORKFLOW.md, CURRENT_WORKFLOW.md และ DAILY_ENTRY_GAPS.md ก่อนแก้ E01–04

REA 7.1.0 ผ่าน 7 ไฟล์ PHP CLI ผ่าน 13 นิพจน์และ 11 ข้อตรวจซอร์ส Backend 38 และ UI 50 ผ่าน workflow 683 ผ่าน รายงาน 276 คำขอ ค่าตรง 88/94 ขาด R01 สองข้อ R09 สี่ข้อ Build ปกติติด Google Fonts งานถัดไปทดสอบสูตรและจำลองการเขียนข้อมูลชนกัน

### จุดตรวจสูตร 3.3–3.5 และ 3.14

ตรวจ remote 352768c แล้ว เพิ่ม backend/tests/daily_formula_cases.json, test_daily_formulas.py และ frontend/tests/daily-formulas.test.mjs ใช้ตัวอย่างอิสระ 13 ชุดสลับสองกลุ่ม ตรวจ PHP เฉพาะนิพจน์เพิ่มและแก้ 26 ครั้ง และ JavaScript แยกสองหน้าในฟอร์มจำลอง ทดสอบ Python 1 ชุดย่อย 26 กรณีและ Node 14 ผ่าน เหลือทดสอบการเลือกต้นทางจริง 20 กรณีกับ PostgreSQL

### จุดตรวจ 3.13–3.16

ตรวจ remote f0cb1ec แล้ว ก่อนแก้ S1 ข้อมูลเหลือ 1/26 ช่อง การแก้เดือนโดยไม่ส่งค่าต้นทางได้ 200 และ PATCH ที่มีเฉพาะส่วนเสริม NULL เพิ่มรุ่นโดยไม่เปลี่ยนข้อมูล แก้ใน backend/app/api.py, schemas.py, frontend/app/entries และ indicators, lib/api.js, entry-workspace.mjs พร้อม daily-formulas.test.mjs

ผลหลังแก้ 39 backend, 65 frontend, 683 workflow ผ่าน การอ่านกลับ 28+26+4 ค่าตรงกัน PostgreSQL ตรวจการเขียนจากสองบัญชีและ rollback ผ่าน ตรวจ Phase 2 ผ่าน Build ใช้ฟอนต์ในเครื่อง รายงานยังต่าง 6 ค่าเดิม เตรียมเก็บชุดทดสอบและผลตรวจรับ

### ชุดทดสอบรับงาน

ตรวจ remote 95355d8 แล้ว เพิ่ม backend/tests/run_phase3_entries.py แยก PostgreSQL ชั่วคราวและใช้ HTTP จริง ตรวจ 123 สถานะ HTTP ผ่าน พร้อมตรวจ SQL และการชนกันจริง 3 คู่แยกจากจำนวนดังกล่าว Chromium ผ่าน 6 ความกว้าง × 2 ระดับตัวอักษร งานคงเหลือสรุปผลและส่งต่องาน
