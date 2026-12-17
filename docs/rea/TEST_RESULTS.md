# ผลทดสอบรอบ Phase 0

คำสั่งรันบน revision `74507b6` ใช้เฉพาะข้อมูลสมมติและถอด DATABASE_URL จากกระบวนการทดสอบ Python

| Test Case | Expected | Actual | Status |
|---|---|---|---|
| backend unittest discover | ผ่านทุกข้อ | 38/38, exit 0 | VERIFIED |
| frontend npm run test:ui | ผ่านทุกข้อ | 50/50, exit 0 | VERIFIED |
| frontend npm run build | สร้าง routes production | Sarabun จาก Google Fonts โหลดไม่ได้, exit 1 | BLOCKED |
| uv pip check --python REA venv | dependencies เข้ากัน | 32 packages, exit 0 | VERIFIED |
| REA CLI --version | มี CLI | 7.1.0, exit 0 | VERIFIED |
| check_productivity.py | ตรงเกณฑ์จอ/พิมพ์/Excel | 8/12 ตรง, 4/12 ต่าง, exit 1 | DIFFERENT |

| หอ | จอคาดหวัง วัน/เดือน | จอจริง วัน/เดือน |
|---|---|---|
| 10 | 46.43 / 35.71 | 35.71 / 35.71 |
| 12 | 46.43 / 57.14 | 57.14 / 57.14 |
| 13 | 46.43 / 57.14 | 57.14 / 57.14 |
| 28 | 46.43 / 57.14 | 35.71 / 35.71 |

พิมพ์และ Excel ตรงนิพจน์คาดหวังในสคริปต์ทุกหอ การเปรียบเทียบนี้เรียกฟังก์ชัน Python ด้วย fixture ทดสอบ ไม่ได้สร้างเอกสาร PHP

REA CLI `analyze-javascript-application --detail complete --json` วิเคราะห์ไฟล์จากฟอร์มและไลบรารี 7 ไฟล์จบด้วย exit 0 Evidence ID `ev_acbed703c1e4cf4f14349eb76de9a40c0bad23e4b3d8e80b79c785d9376e0891` หลักฐานเต็มเก็บนอก Git

## ทดสอบเพิ่มเติม Phase 1

| Test Case | Expected | Actual | Status |
|---|---|---|---|
| Build ทางเลือก Next.js | Compile และสร้าง routes | `npm run build -- --webpack` และ `NEXT_FONT_GOOGLE_MOCKED_RESPONSES` ชี้ fixture Sarabun ในเครื่อง สร้าง 12 routes, exit 0 | VERIFIED เมื่อใช้ fixture |
| FastAPI workflow + PostgreSQL สมมติ | ครบวงจรและขอบเขต 8 บัญชี | 683 assertions ผ่าน, exit 0; ใช้ `run_daily_workflow.exercise` และทดสอบ migration 0005→head→0005→head | VERIFIED |
| FastAPI รายงาน | HTTP ถูกและค่าเทียบตรงเกณฑ์ | 276 HTTP assertions ผ่าน; ค่าผ่าน 88/94 และต่าง 6/94, exit 1 จากตัวรวบรวมผล | DIFFERENT |
| Chromium ระบบใหม่ | UI, print, PDF, Excel XML ตาม model ของ API | 15/15 รายงานผ่านการเทียบเซลล์หน้าจอ/print DOM/ค่ากับชนิดเซลล์ XML, ดาวน์โหลด XML 15 ไฟล์ และสร้าง PDF 15 ไฟล์ 40 หน้า A4 แนวนอน | VERIFIED |
| PHP legacy report probe | render ตารางตามแต่ละทาง | 61 การเรียกใน MariaDB แยก จบ 56; R09 print/Excel 2 ครั้งอ่าน fetch_row บน null และ R03 ไม่มีจำหน่ายในเดือนทดสอบ 3 ช่องทางหารศูนย์ PHP 8, ทั้ง 5 exit 255 | PARTIAL |
| PHP carry-forward | สมการที่ดึงจากต้นฉบับและ source contracts | 13/13 ชุดเลขคณิต + 11/11 เงื่อนไขซอร์ส, exit 0 | VERIFIED |
| PHP productivity arithmetic | อ่านค่าน้ำหนักจาก PHP ทีละช่องและช่วง | 24/24 นิพจน์รันได้, ต่างจากค่าระบบใหม่ 5/24 ค่า = 4/12 กรณีหอ/ช่องทาง | DIFFERENT |
| สลับลำดับ seed เตียง PHP | ถ้าฐานแน่นอน ค่าแถวรวมควรคงเดิม | หอ 10 คง 3.48 และ 40.00%; แถวรวม R06 6.87→6.07 และ R08 66.67%→57.14% | DIFFERENT |

### การเทียบค่าตามช่องทางทั้งสองระบบ

ใช้ `compare_report_evidence.py` กับ HTML ที่ PHP รันและ JSON ที่ FastAPI ส่งครั้งนี้ สคริปต์รายงาน **1,882 รายการเปรียบเทียบ**, เท่ากัน 1,676 และต่าง 206 รายการ โดยเดิมในสคริปต์มีคำอธิบาย 141 และไม่มีคำอธิบาย 65 รายการ สรุปสาเหตุของ 65 รายการจากการไล่ซอร์สรอบนี้ด้านล่าง ตัวนับรวมทั้งการแสดงผล กรณี error/misroute และค่าตัวเลข จึงใช้คนละตัวหารกับ 94 assertions ของ API

| ความต่าง | จำนวน | หลักฐาน |
|---|---:|---|
| R01 วันนอน NB | 2 | Print และ Excel ค่า PHP 4 → ใหม่ 2 |
| R04 ย้ายตึก NB ตกจากตัวสะสม | 18 | 6 ช่องต่อ channel ได้แก่ จำหน่าย คงเหลือ วันนอน ในแถวหอ A และแถวรวม |
| R05 ย้ายตึก NB ตก และ avg_nb P/E | 38 | Screen 12, Print 13, Excel 13; PHP ค่าเฉลี่ย NB รายหอ P/E เขียนใส่ตัวแปร `abg_nb` |
| R09 Screen | 7 | 2 ค่า P1 (หอ A วัน 1 = 63.49 → 52.78; วัน 2 = 62.30 → 51.59) และสูตรแยกรัน 5 ค่า (4 กรณีจอ) |

141 รายการที่ comparator อธิบายไว้ประกอบด้วย R08 แสดงจำนวนเวรเมื่อข้อมูลไม่ครบ 126, R06 ฐานเตียงแถวรวม 6, R10 ขอบเขตสาขาหลายหอ 5, R09 ไฟล์ PHP ทำงานไม่จบ 2, R13 การแสดง 0/0 1 และ R15 Excel ผิดชนิด 1 กรณี `R14` เมื่อ harness เรียก HTML เดิมด้วย `ac=p/e` ถือเป็นการตรวจข้อมูลรายละเอียดซ้ำ เพราะ PHP ไม่มีช่องทางเอกสารเฉพาะ

### วิธีทำซ้ำ

1. Baseline ใช้คำสั่งใน [Master Prompt ข้อ 21](../../codex/rea/MASTER_PROMPT.md#21-การทดสอบ) และ `check_productivity.py` ที่ checkout ใช้ Python venv ของ REA ตรวจ expected/actual ตามตารางข้างต้น
2. สำหรับ Linux นำ `exercise`/fixture จาก `run_daily_workflow.py` และ `run_report_parity.py` มาใช้กับ PostgreSQL cluster ใหม่ (initdb, pg_ctl, asyncpg สร้างฐาน, Alembic, FastAPI ที่ loopback) ทุกครั้ง ชุด daily ต้องสร้างข่าวก่อน migration 0006 เพื่อทดสอบ publisher เดิมที่ไม่มีค่า ชุด reports เก็บผลตรวจค่าที่ต่างต่อจนครบ โดยไม่ปรับ expected
3. Chromium ใช้สำเนา `frontend/tests/browser/report-parity.cjs` ชี้ Playwright/Chromium บน Linux และ API ฐานสมมติ ตรวจ 15 รายงานหลักที่ viewport 1440 รวมตำแหน่ง XML header ของ R02 ที่มีบรรทัดลงชื่อเพิ่ม ผลนี้ครอบคลุม print DOM และ PDF ที่ render กับ XML ที่ดาวน์โหลด ไม่ครอบคลุม 120 responsive cases ของชุดเก่าหรือการเปิดด้วย Microsoft Excel
4. PHP ใช้ `legacy_report_probe.py` กับ PHP 8.4.27 + mysqli และ MariaDB 11.8.9 ที่แตกแพ็กเกจใน Workspace เริ่ม MariaDB ใหม่ด้วย Unix socket ส่วนตัวและ skip-networking อ่านเฉพาะ CREATE TABLE ทั้ง 10 จาก DDL และ seed P1/edge จาก fixture แทนที่ connection, session และ layout includes ในสำเนาทดสอบ พร้อมตรวจ bytes ของไฟล์รายงานเดิมก่อนเรียก มี shim `split`, `mysql_fetch_row` และ bareword แบบ PHP5 ตาม probe เดิม ใช้ SQL mode ว่างเพื่อทดสอบคิวรี GROUP BY รุ่นเดิม
5. ใช้ `check_legacy_daily.py --php <PHP CLI>` แยกทดสอบเลขคณิตฟอร์มและ source contracts และ `compare_report_evidence.py` ชี้ผล HTML/API เอกเทศ ผู้ทดสอบสามารถปรับตำแหน่ง output ให้อยู่นอก repo เหมือนรอบนี้

ผลเก็บในพื้นที่งานส่วนตัว ตัวอย่างสังเคราะห์และสรุปเท่านั้นอยู่ใน Git

## Phase 2

ตรวจ fresh/upgrade/downgrade 0009, PostgreSQL constraints, import/reconcile/rerun, สำรองและกู้คืนบนฐานสมมติผ่าน Runbook และค่า expected/actual อยู่ใน [Database test results](database/DATABASE_TEST_RESULTS.md) Backend ผ่าน 38/38, frontend 50/50 ขณะที่ build ปกติยังติด Sarabun และ Webpack + fixture ผ่าน

## Phase 3

[ผลก่อนและหลัง](daily-entry/TEST_RESULTS.md) และ [ตัวอย่าง](daily-entry/TEST_CASES.md) ใช้ฐานสมมติแยก ทดสอบสูตร 14 รายการ ยกยอด 20 กรณี SQL อ่านกลับ 28+26+4 ช่อง การชนกันสามคู่ และ Chromium 12 รูปแบบจอ ผ่านตามขอบเขต ส่วน build ปกติและรายงานมีปัญหาเดิม

## Phase 4

[ผล Phase 4](workflow/TEST_RESULTS.md) และ [TC01–35](workflow/TEST_CASES.md) ใช้ PostgreSQL แยกเท่านั้น

## Phase 5

[ผล Phase 5](report-analysis/TEST_RESULTS.md) · [Regression](report-analysis/REGRESSION_RESULTS.md) · [ความต่างรายเซลล์](report-analysis/CELL_COMPARISON.md)

## Phase 6 · 13 ธันวาคม 2569

[วิธีทดสอบและขอบเขต](bed-statistics/TEST_RESULTS.md) · [การถดถอย](bed-statistics/REGRESSION_RESULTS.md) · [เทียบรายเซลล์](bed-statistics/CELL_COMPARISON.md) ผ่าน 62 backend, 71 UI, 81 HTTP Phase 6, 56 ชุดหน้าจอ ผลตรง 450/504 เซลล์ มีข้อจำกัดตามรายงาน

## Phase 7 · R09

[ผลก่อนและหลัง พร้อมคำสั่งตรวจซ้ำ](phases/PHASE-07-PRODUCTIVITY.md) · [ตารางรายวันและเดือน](reports/R09.md) ค่ารายงานรวมผ่าน 96/96 จากเดิม 92/96 ชุด HTTP R09 ผ่าน 58/58 ตัวเลขจอ PDF และ XML ผ่านอย่างละ 124/124 ตามหลักฐานที่ระบุ เฉพาะ PHP เดิมโหมดพิมพ์และ Excel หยุดก่อนแสดงตัวเลข

## Phase 8 · R10–R12

Phase 8 HTTP 62/62, ค่า PHP R11/R12 ตรง 1,404/1,404, เบราว์เซอร์/PDF/Excel XML ตรง API 366 ช่องต่อช่องทางของสามรายงาน ผลเดิม 278 HTTP และ 96/96 ค่ายังผ่าน [ผลทดสอบและคำสั่ง](phases/PHASE-08-SPECIALTY-STAFFING.md)

## Phase 9 · ตัวชี้วัด

PHP ตรง 467/471 ช่องและต่างโดยตั้งใจ 4 ช่อง Phase 9 HTTP 83/83 และชุดรายงานเดิม 278 HTTP กับ 96/96 ค่า ผ่านลิงก์ R13 → R14 และไฟล์ Excel R15 ที่ดาวน์โหลดจริง [ผลและคำสั่ง](phases/PHASE-09-INDICATORS.md)

## Phase 10 · PDF และ Excel XML

R01–R15 และ 7 กรณีเสริมผ่าน Chromium และตัวอ่านไฟล์จริง PDF 22 ไฟล์ 64 หน้า A4 แนวนอน เทียบ 4,047/4,047 ช่อง Excel XML 22 ไฟล์เทียบ 3,393/3,393 ช่อง รวม Number 2,527 ช่อง ตรวจสิทธิ์เพิ่ม 2 ขอบเขตและเปิด XML ตัวอย่าง 7 ไฟล์ด้วย LibreOffice Calc Regression backend 66, UI 76, R09 12/12, P1 278 HTTP/96 ค่า, workflow 683 และ Phase 2–9 ผ่าน Webpack 12 routes ผ่านด้วย Sarabun ในเครื่อง [ผลรายงานและคำสั่ง](phases/PHASE-10-DOCUMENTS.md)

## Phase 11 · ข้อมูลย้อนหลัง

ผ่าน 31/31 แถวหลัก กระทบยอดหกตารางทั้งก่อนและหลัง restore ข้ามซ้ำ 31/31 รายการ กู้ก่อนและหลังตรง 18 ตารางต่อฐาน พบความคลาดเคลื่อนจำลอง 6/6 Backend 73 UI 76 workflow 683 Phase 2–10 ผ่าน Webpack 12 routes ผ่านเฉพาะฟอนต์ในเครื่อง Build ปกติ exit 1 · [ผล Phase 11](phases/PHASE-11-MIGRATION.md)

## Phase 12 · 14 ธันวาคม 2569

[ผลจริง แยกคำสั่งและช่องทาง](FINAL_QA.md) · [วิธีรันซ้ำ](phases/PHASE-12-QA.md) ผล build และ R09 ในช่วงแรกของเอกสารเป็นประวัติก่อนแก้

## Phase 12 Fix QA · 14 ธันวาคม 2569

[รายงานผลตรวจรับและตารางครบชุด](PHASE12_FIX_QA.md) — ทวนซ้ำหลังเสริม `ShellFrame.jsx` (`2a98410`) และชุด Regression Tests (`800518a`): Backend 73/73, Frontend 76/76, Production Build 12/12 Routes (Turbopack, `@fontsource/sarabun` 400–700), R09 0/12, Daily Workflow 683, E2E Browser (`daily-workflow` 8/35, `daily-readback` 5/14, `phase12` 105), Mock HTTP Browser (`entry-editing` 20, `history` 16, `indicators` 18, `reports` 18, `text-size` 9 groups: Sarabun 400–700, Login Alert 16/18/20px, Sticky Header 0/21 overlap, Sticky News 0/9), Phase 10 `--responsive` 278 HTTP / 96 values / **315/315 responsive**, เปิดซ้ำหลังปิด Browser 22 PDF (64 หน้า, 4,047 ช่อง) + 24 Excel XML (22 หลัก 3,393 ช่อง / 2,527 numeric + 2 สิทธิ์), Negative Tests 8/8, Fault-Injection 3/3 และ PHP Comparison 1,882 (207 explained, 0 unexpected) ผ่านครบ exit 0
