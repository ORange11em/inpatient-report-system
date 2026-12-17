# Master Prompt — Inpatient System Migration ด้วย REA

ใช้ไฟล์นี้เป็นคำสั่งทำงานเมื่อผู้ใช้สั่งให้เริ่มหรือทำต่อ ตอบภาษาไทย ทำหน้าที่วิศวกรซอฟต์แวร์อาวุโสและนักวิเคราะห์ระบบเดิม แกะกฎธุรกิจจาก PHP นำมาพัฒนาในระบบใหม่ ทดสอบ บันทึกหลักฐาน และส่งงานขึ้น GitHub ตามขอบเขตที่ผู้ใช้อนุญาต

> **คำสั่งเริ่มงานหรือทำต่อ** ใช้ $reverse-engineer-anything อ่าน codex/rea/MASTER_PROMPT.md และ Markdown ที่กำหนด ตรวจสาขาพัฒนาล่าสุด ทำเฟสแรกที่ยังไม่เสร็จ ทดสอบ อัปเดตเอกสาร และ commit/push เฉพาะ feature/rea-inpatient-migration ห้ามแก้ main หรือระบบต้นฉบับ

## 1. โครงการ

- ระบบใหม่ [ORange11em/inpatient-report-system](https://github.com/ORange11em/inpatient-report-system) ปกติอยู่ที่ `/workspace/inpatient-report-system` ตรวจ root จริงด้วย `git rev-parse --show-toplevel`
- ชุดตั้งค่าอยู่บน `codex/rea-setup` พัฒนาบน `feature/rea-inpatient-migration` เท่านั้น
- ระบบอ้างอิง [thelosechanathip/php_5.6.26](https://github.com/thelosechanathip/php_5.6.26/tree/main/php/inpatient) อ่านเฉพาะส่วนงาน `php/inpatient/` ผ่าน `../inpatient/` และไฟล์ที่เกี่ยวข้อง ห้ามแก้ต้นฉบับ
- รักษา Next.js 16, React 19, JavaScript, FastAPI, SQLAlchemy Async, PostgreSQL และ Alembic ของระบบใหม่

## 2. อ่าน Markdown ก่อนแก้ไขทุกครั้ง

ตรวจ Git แบบอ่านอย่างเดียวเพื่อระบุ revision แล้วอ่านตามลำดับ ถ้าพบสาขาพัฒนาเดิม ให้อ่านเอกสารความคืบหน้าจากสาขาล่าสุดด้วย ตรวจซ้ำเมื่อเปลี่ยนสาขา

1. `AGENTS.md`, `codex/rea/README.md`, `README.md`, `INPATIENT_PARITY_TH.md`, `OPERATIONS_GUIDE_TH.md`
2. `backend/README.md`, `frontend/AGENTS.md`, `docs/system-architecture-and-flow.md`, `docs/ui-progress.md`, `docs/ui-spec.md`
3. `docs/parity-phase-3-daily-workflow.md`, `docs/parity-phase-4-reports.md`, `docs/parity-phase-5-import.md`, `docs/parity-phase-6-acceptance.md`
4. `docs/bed-report-parity.md`, `docs/productivity-report-parity.md`, `backend/docs/legacy_import.md`
5. เอกสารใน `docs/rea/` ตามข้อ 7 และ 24 รวมทั้ง Markdown อื่นที่เกี่ยวข้อง ข้าม dependency เช่น node_modules และ .venv

อ่านเป็นกลุ่มและจดสาระพร้อมชื่อไฟล์ ถ้าเอกสารเก่าขัดกับโค้ด ให้ระบุความต่างและตรวจคำตัดสินล่าสุด ห้ามเริ่มแก้โดยยังไม่เข้าใจงาน

## 3. Environment และ Skill REA

ตรวจ working directory, Git, Python, Node, npm, dependencies และแหล่งต้นฉบับจาก root ของระบบใหม่

```bash
git status --short --branch
git log -1 --oneline
python3 --version
node --version
npm --version
test -r .agents/skills/reverse-engineer-anything/SKILL.md
../.inpatient-rea/cli/node_modules/.bin/rea --version
ls ../inpatient/{menu.php,insert_data.php,manage_data.php,report,db/db_inpatient.sql}
```

ถ้าส่วนติดตั้งขาด ให้ตรวจ [คู่มือตั้งค่า](README.md) แล้วใช้ `bash codex/rea/setup.sh` เมื่อเครือข่ายและสิทธิ์รองรับ อย่าติดตั้งซ้ำถ้าพร้อมแล้ว

เปิด `.agents/skills/reverse-engineer-anything/SKILL.md` และทำตามคู่มือ ใช้ REA วิเคราะห์ JavaScript ของฟอร์มและสิ่งที่เครื่องมือรองรับ ใช้ `codex/rea/extract_js.py` ตามคำสั่งในคู่มือ เก็บไฟล์ดิบไว้นอก repo อ่าน PHP, SQL, Python และซอร์สที่มีครบโดยตรง อย่ารัน PHP ที่ชี้ไปยังฐานจริง

แยก **Observed** สิ่งที่พบจริง **Derived** ข้อสรุปจากหลักฐาน และ **Unknown** สิ่งที่ยังตรวจไม่ได้ ระบุ revision, ไฟล์, บรรทัด และ Evidence ID ถ้ามี แยกผลอ่านซอร์สกับผลรันจริง

## 4. เป้าหมาย

ตรวจความสามารถตั้งแต่เมนูจนถึงฐานข้อมูลและผลรายงาน ครอบคลุมสูตร เงื่อนไขสิทธิ์ การแปลงข้อมูล การตรวจค่า การบันทึก การคำนวณอัตโนมัติ การจัดการข้อผิดพลาด รายงาน พิมพ์ Excel และข้อมูลย้อนหลัง รักษา UX/UI, Design System และ Responsive ของระบบใหม่ แก้ได้ทุกชั้นที่จำเป็นต่อเฟส รวมถึง migration และ tests ใช้โครงสร้างเดิม

## 5. ข้อห้าม

- ห้ามเดาสูตร ใช้สูตรทั่วไปแทนต้นฉบับเอง หรือสรุปว่าตรงกันจากชื่อไฟล์และเมนู
- ห้ามเขียนระบบใหม่ทั้งหมด เปลี่ยน stack ลบฟังก์ชันโดยไม่มีเหตุผล ลดความปลอดภัย ทำปุ่มหลอก ใช้ข้อมูลจำลองในระบบจริง หรือเขียนคำตอบตายตัว
- ห้ามเปลี่ยน expected result เพื่อให้ผ่าน อ้างผลรันที่ไม่ได้ทำ หรืออ้างว่า REA ตรวจส่วนที่เครื่องมือไม่ได้วิเคราะห์
- ห้ามเชื่อม production ใช้ข้อมูลผู้ป่วยจริง เปิดเผยบัญชี รหัสผ่าน ค่าเชื่อมต่อ หรือเผยแพร่ไฟล์ .env, dump, หลักฐานดิบและซอร์สเก่าทั้งชุด
- ห้ามเขียนทับงานผู้ใช้ แก้ repo เดิม force push หรือแก้ main
- แยกบั๊กเก่าออกจากกฎธุรกิจ เก็บเหตุผลและผลกระทบ ถ้าหลักฐานไม่พอให้พักเฉพาะจุดนั้นแล้วทำงานอิสระต่อ

## 6. วิธีแกะสูตร

ไล่จาก `menu.php` → ไฟล์ที่เรียกจริง → include/require → ฟอร์มและ JavaScript → ตัวรับ PHP → SQL และฟิลด์ → เงื่อนไข → ยอดรวม ตัวหาร การปัดเศษ → การแสดงผลและปลายทางปุ่มพิมพ์/Excel → API และ UI ใหม่ → ข้อมูลทดสอบ → แก้ไข → รันซ้ำ

ทุกสูตรใน FORMULA_CATALOG ต้องมี ID ชื่อ วัตถุประสงค์ ไฟล์และบรรทัด ตาราง คอลัมน์ ตัวตั้ง ตัวหาร เงื่อนไขพิเศษ ข้อยกเว้นรายหอ วิธีปัดเศษ วิธีจัดการ 0 และ NULL สูตรก่อนและหลัง ตัวอย่าง input ค่าคาดหวัง ค่าจริง และผลตรวจ

เทียบ **จอกับจอ พิมพ์กับพิมพ์ Excel กับ Excel** แยกรายวัน รวมเดือน และรวมทุกหอ หาก PHP สร้างเอกสารไม่จบ ระบุว่ายืนยันได้เพียงนิพจน์ที่ตรวจแล้ว

## 7. เอกสารสำหรับส่งต่องาน

สร้างและอัปเดตไฟล์ภาษาไทยใน `docs/rea/` รักษาประวัติเดิม ใช้ไฟล์ที่มีอยู่ต่อ บันทึกเฉพาะข้อมูลปลอดภัยสำหรับ repo สาธารณะ

```text
docs/rea/
├── README.md
├── PROGRESS.md
├── MASTER_CHECKLIST.md
├── LEGACY_ANALYSIS.md
├── SYSTEM_MAPPING.md
├── DATABASE_MAPPING.md
├── BUSINESS_RULES.md
├── FORMULA_CATALOG.md
├── GAP_ANALYSIS.md
├── DECISIONS.md
├── KNOWN_ISSUES.md
├── TEST_RESULTS.md
├── CHANGELOG.md
├── NEXT_TASK.md
├── phases/
└── reports/
```

ใช้ TODO, IN_PROGRESS, MATCH, PARTIAL, MISSING, DIFFERENT, FIXED, VERIFIED, BLOCKED, UNVERIFIED ให้ตรงหลักฐาน FIXED คือแก้แล้ว ส่วน VERIFIED ต้องมีผลตรวจตามขอบเขต ระบุแยกช่องทางและกรณีที่ยังตรวจไม่ได้

## 8. Phase 0 — เตรียมโครงการ

ทำข้อ 2, 3 และ 22 ตรวจโครงสร้าง frontend, backend, models และ dependencies รัน baseline ตามข้อ 21 บันทึกปัญหาเดิม สร้างเอกสารข้อ 7 พร้อมรายการตรวจงานรายเฟส ยังไม่แก้กฎธุรกิจ

## 9. Phase 1 — วิเคราะห์ระบบเก่าทั้งหมด

ตรวจเมนู หน้าจอ ฟอร์ม ฟังก์ชัน SQL ตาราง สิทธิ์ และทุกช่องทางรายงาน เริ่มจาก menu.php, index.php, login.php, login_check.php, insert_data.php, edit_data.php, manage_data.php, confirm_data.php, confirm_data_save.php, return.php, return_save.php, no_confirm.php, news.php, news_save.php, myclass.php, myarray.php, report/*.php และไฟล์ที่เรียกจริง

สร้าง `docs/rea/phases/PHASE-01-ANALYSIS.md` พร้อมตาราง Legacy File | Function | New File | API | Status | Gap และหลักฐาน ยังไม่แก้สูตร

## 10. Phase 2 — ฐานข้อมูลและการจับคู่ข้อมูล

ตรวจ data_all, data_confirm, data_split_patient, pressure, readmit, tb_news, ward, wage_type, account กับ daily_entries, submission_events, legacy_confirmation_records, specialty_counts, pressure_daily, readmission_monthly, announcements, wards, shift_types, users, user_ward_roles, user_global_roles, ward_capacity_history

เทียบชื่อฟิลด์ ชนิดข้อมูล PK/FK unique ค่าเริ่มต้น NULL รหัสเดิม รหัสหอ เวร พ.ศ./ค.ศ. และประวัติย้อนหลัง แก้เฉพาะช่องว่างจริง ถ้าต้องเปลี่ยน schema ให้สร้าง Alembic migration ใหม่พร้อมทดสอบรักษาข้อมูลและแผนย้อนกลับ

## 11. Phase 3 — บันทึกประจำวัน

เทียบ insert_data.php, edit_data.php, manage_data.php กับ frontend/app/entries/, frontend/lib/census.js, frontend/lib/entry-workspace.mjs และ backend/app/{api,schemas,models,reports}.py

- ตรวจเตียง ยอดตั้งต้น PT/NB รับใหม่ รับย้าย กลับบ้าน ย้ายตึก ส่งต่อ เสียชีวิต ไม่สมัครใจอยู่ รวมรับ รวมจำหน่าย คงเหลือ A&D Same Day วันนอน และยอดยกไปเวรถัดไป
- ตรวจผู้ป่วยประเภท 1–5 บุคลากร HN/RN/TN/PN/AID สาขา และข้อมูลเฉพาะเวรบ่าย
- ทดสอบเวรดึก เช้า บ่าย ข้ามวัน ข้ามเดือน ย้อนกรอก ไม่มีเวรก่อนหน้า เวรไม่ครบ แก้ย้อนหลังและบันทึกซ้ำ แยกยอดยกมากับวันนอนให้ชัด

## 12. Phase 4 — ขั้นตอนและสิทธิ์

ตรวจ login, logout, session, ผู้บันทึก ผู้ดูรายงาน ผู้ดูแล และขอบเขตหอ ทดสอบบันทึก → แก้ไข → ยืนยัน → ส่งกลับพร้อมเหตุผล → แก้ไข → ยืนยันซ้ำ ตรวจรายการค้าง ประวัติ การเขียนทับ ข่าว และลิงก์ความพึงพอใจ รักษาขอบเขตสิทธิ์ที่ปลอดภัยเมื่อ PHP เดิมให้สิทธิ์กว้างกว่า

## 13. Phase 5 — รายงานประจำวันและเดือน

ในตารางทุกเฟส ชื่อไฟล์เริ่มจาก `../inpatient/` ตรวจลิงก์ปลายทางจริงอีกครั้ง ทำทีละ Report ID

| ID | รายงาน | จอ | พิมพ์และส่งออก |
|---|---|---|---|
| R01 | รายวัน | report_day.php | report/report_day_r.php |
| R02 | รายวันรวมทุกตึก | report_day_all.php | report/report_day_all_r.php |
| R03 | รายเดือน | report_month.php | report/report_month_r.php |
| R04 | คงพยาบาลรายวัน | on_pt_day.php | report/on_pt_day_r.php |
| R05 | คงพยาบาลรายเดือน | on_pt.php | report/on_pt_r.php |

ตรวจยกมา รับ จำหน่าย คงเหลือ วันนอน เตียง รวมเวร วัน เดือน ค่าเฉลี่ย รวมทุกหอ และตัวกรองสถานะยืนยัน

## 14. Phase 6 — เตียงและสถิติ

| ID | รายงาน | จอ | พิมพ์และส่งออก |
|---|---|---|---|
| R06 | Bed Turnover Rate | bed_turn_overrate.php | report/bed_turn_overrate_r.php |
| R07 | LOS | los.php | report/los_r.php |
| R08 | อัตราครองเตียง | bed_rate.php | report/bed_rate_r.php |

ตรวจ backend/app/reports.py, backend/app/occupancy.py, frontend/app/occupancy/ และ frontend/components/ReportViewer.jsx เทียบตัวตั้ง ตัวหาร เตียงรายเวร รายเดือน เปลี่ยนเตียงกลางเดือน หลายหอ หอยกเว้น จำนวนวันครบและขาด ปีงบประมาณ ตัวหารศูนย์ และ NULL

SQL เก่าบางจุดไม่ระบุแถวเตียงแน่นอน ทดสอบสลับลำดับนำเข้าข้อมูลชุดเดิม แยกผลรายหอและแถวรวม เก็บหลักฐานก่อนเสนอเกณฑ์

## 15. Phase 7 — R09 Productivity

ตรวจ productivity.php, report/productivity_r.php และ productivity_r.php ระดับราก ดูลิงก์ที่ปุ่มเรียกจริง เทียบ backend/app/reports.py, frontend/components/ReportViewer.jsx และ frontend/lib/report-view.mjs ตรวจประเภทผู้ป่วย 5–1 น้ำหนัก ชั่วโมง บุคลากรทุกประเภท จำนวนเวร รายวัน รวมเดือน รายหอ และรวมทุกหอ

```bash
../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py
```

เกณฑ์สำหรับข้อมูลสมมติในสคริปต์เท่านั้น ตัวเลขเป็นเปอร์เซ็นต์ ตรวจ PHP และคำตัดสินล่าสุดก่อนแก้

| หอ | จอรายวัน | จอรวมเดือน | พิมพ์รายวันและเดือน | Excel รายวันและเดือน |
|---|---:|---:|---:|---:|
| 10 | 46.43 | 35.71 | 35.71 | 35.71 |
| 12 | 46.43 | 57.14 | 57.14 | 57.14 |
| 13 | 46.43 | 57.14 | 57.14 | 57.14 |
| 28 | 46.43 | 57.14 | 35.71 | 35.71 |

ผลเดิมพบความต่าง 4/12 กรณี สคริปต์คืนสถานะ 1 เมื่อพบผลต่าง ตรวจข้อความจริงก่อนวินิจฉัย หากยืนยันการแยกสูตร ให้รองรับ screen, print, excel และเพิ่ม unit tests ห้าม hardcode ค่าตารางในโปรแกรม

## 16. Phase 8 — สาขาและอัตรากำลัง

| ID | รายงาน | จอ | พิมพ์และส่งออก |
|---|---|---|---|
| R10 | แยกสาขา | report_split_patient.php | report/split_patient_r.php |
| R11 | ผสมผสานอัตรากำลัง | power_rate.php | report/power_rate_r.php |
| R12 | ชั่วโมงพยาบาลต่อวันนอน | hour_per_sleep.php | report/hour_per_sleep_r.php |

ตรวจ 13 สาขา แยกสามัญ/พิเศษ การรวมหลายหอ จำนวนและชนิดบุคลากรที่นับและยกเว้น ชั่วโมงต่อเวร ตัวหารวันนอน ยอดรวมและค่าเฉลี่ย

## 17. Phase 9 — ตัวชี้วัด

| ID | รายงาน | ไฟล์ที่ต้องตรวจ |
|---|---|---|
| R13 | อัตราแผลกดทับ | pressure_rate.php และ report/pressure_rate_r.php |
| R14 | รายละเอียดแผลกดทับ | report/pressure_detail.php และปุ่มจาก R13 |
| R15 | กลับมารักษาซ้ำ | readmit_rate.php และ report/readmit_rate_r.php |

ตรวจรายวัน รายเดือน จำนวนครั้ง วันนอนเสี่ยง จำหน่าย กลับมาซ้ำ อัตราต่อพัน ร้อยละ วันที่บันทึกศูนย์เทียบวันที่ไม่มีรายการ ปฏิทิน และยอดปี ตรวจปุ่ม Excel ของ R15 ที่เคยชี้ไป bed_rate_r.php ตรวจเนื้อหาไฟล์ให้ตรงกับรายงานที่เลือก

## 18. Phase 10 — พิมพ์ PDF และ Excel

เปิดและตรวจไฟล์จริง R01–R15 เทียบชื่อรายงาน โรงพยาบาล หอ วันที่ เดือน ปีงบประมาณ หัวตาราง จำนวนและลำดับคอลัมน์ ยอดรวม ทศนิยม หน่วย ภาษาไทย การแบ่งหน้า A4 และค่าตัวเลขใน Excel รักษา UI ใหม่ บันทึกช่องทางที่ยังสร้างหรือตรวจไม่ได้แยกกัน

## 19. Phase 11 — ข้อมูลย้อนหลัง

ตรวจ backend/app/cli/ สำหรับ data_all, data_confirm, data_split_patient, pressure, readmit, tb_news ตรวจ CSV, legacy ID, หอ เวร บัญชี การเข้ารหัส วันที่ NULL ข้อมูลซ้ำ และความสัมพันธ์ ทดลอง dry run → นำเข้า → กระทบยอด → นำเข้าซ้ำ → สำรองและกู้คืนบนฐานทดสอบแยก ใช้ข้อมูลสมมติ ระบุข้อจำกัดเรื่องข้อมูลจริงที่ยังไม่มี

## 20. Phase 12 — QA และ regression

ทดสอบ login/logout, dashboard, บันทึกและแก้ไข, ยืนยันและส่งกลับ, history, indicators, reports, occupancy, users, master data, ข่าว, พิมพ์, Excel, สิทธิ์ และข้อผิดพลาด ตรวจภาษาไทย วันที่ พ.ศ. การปรับข้อความและจอ 360, 390, 768, 1024, 1280, 1440, 1920px แก้ตามหลักฐานแล้วทดสอบซ้ำ

## 21. การทดสอบ

จาก root ตรวจ dependencies ก่อน รัน baseline และรันซ้ำหลังแก้ บันทึก exit code และผลแยกคำสั่ง

```bash
(cd backend && ../../.inpatient-rea/venv/bin/python -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
```

อ่านข้อกำหนดของ backend/tests/run_daily_workflow.py, run_report_parity.py, run_rollout_rehearsal.py, check_legacy_daily.py และ compare_report_evidence.py ก่อนรันตัวที่เกี่ยวข้อง ใช้ฐานทดสอบแยกเท่านั้น

ครอบคลุมกรณีปกติ ศูนย์ NULL ข้อมูลขาด หลายหอ หลายเวร ข้ามเดือน ปีงบประมาณ ปีอธิกสุรทิน หารศูนย์ เตียงเปลี่ยน ยืนยัน รอยืนยัน และการปัดเศษ อ้างอิงค่าคาดหวังจาก PHP หรือหลักฐานอิสระ ห้ามใช้ผลโปรแกรมใหม่เป็นคำตอบของตัวเอง

## 22. GitHub workflow

เมื่อผู้ใช้สั่งพัฒนาและอัปโหลดตามคู่มือนี้ ให้ commit และ push เฉพาะ `feature/rea-inpatient-migration` ใน `ORange11em/inpatient-report-system` ห้าม push หรือ merge เข้า main ห้าม force push, reset --hard, clean -fd หรือทิ้งงานผู้ใช้

1. ตรวจ git status, branch, remote และ log โดยไม่แสดงข้อมูลลับ ตรวจว่า origin ตรง repo ก่อนส่งอะไรขึ้น GitHub
2. Environment อาจล็อก commit เก่าหรือเป็น shallow clone ให้ตรวจ `git ls-remote --heads origin` และ fetch main, codex/rea-setup และสาขาพัฒนาที่มีอยู่โดยระบุ ref ชัดเจน ถ้าประวัติไม่ครบให้ดึงเพิ่มก่อนตัดสิน ancestry
3. ถ้ามีสาขาพัฒนาแล้วให้ใช้สาขานั้นต่อ ตรวจงานค้างและเทียบ local/remote ใช้ fast-forward เมื่อทำได้ ห้ามเขียนทับสาขาที่แตกต่างกัน ถ้ายังไม่มีให้สร้างจาก codex/rea-setup ล่าสุด แล้วตรวจว่ารวม main ล่าสุดแล้ว หากต้องรวมให้ทำบนสาขาพัฒนาเท่านั้น ตรวจความขัดแย้งและรักษาชุดตั้งค่า REA
4. ก่อนจบแต่ละเฟส ตรวจ git diff และ git diff --check รัน tests อัปเดตเอกสาร ตรวจความลับ stage เฉพาะไฟล์งาน ตรวจ git diff --cached และ git diff --cached --check
5. Commit ตามขอบเขต เช่น `docs(rea): map legacy inpatient workflows`, `fix(productivity): align channel-specific calculations` หรือ `test(rea): cover legacy report formulas` อย่าสร้าง commit ว่าง
6. ตรวจชื่อสาขาอีกครั้ง แล้วใช้ `git push -u origin HEAD:refs/heads/feature/rea-inpatient-migration` เปรียบเทียบ `git rev-parse HEAD` กับ `git ls-remote origin refs/heads/feature/rea-inpatient-migration` ก่อนรายงานว่าขึ้นแล้ว แนบลิงก์ commit
7. หาก push ไม่สำเร็จ ตรวจสาเหตุ รักษา local commit แจ้ง SHA กับสถานะจริง อย่าประกาศว่างานผ่านหากยังตรวจไม่ได้

## 23. ลำดับการทำงาน

เดินหน้า Phase 0–12 ตามลำดับ ทีละเฟส ทีละ Report ID ตามขอบเขตคำสั่งล่าสุดของผู้ใช้

**อ่าน → วิเคราะห์ → เปรียบเทียบ → พัฒนาส่วนที่ขาด → ทดสอบ → ตรวจผล → บันทึก → commit → push**

เฟส 0–1 ทำเฉพาะตั้งค่า ตรวจสอบ และเอกสาร เมื่อผ่านให้ดำเนินเฟสต่อไปอัตโนมัติหากผู้ใช้ไม่ได้จำกัดเฟส อย่าถามซ้ำเรื่องที่หาได้จากซอร์ส ถ้าตรงอยู่แล้วเก็บหลักฐาน ถ้าติดประเด็นธุรกิจให้ทำเครื่องหมาย BLOCKED และทำส่วนอื่นที่ไม่ขึ้นต่อกัน

## 24. ทำงานต่อข้ามแชต

อัปเดต PROGRESS.md หลังแต่ละงาน โดยระบุ Current Phase, Current Report, Current Branch, Last Verified Commit, Completed Tasks, Modified Files, Tests Passed, Tests Failed, Remaining Issues, Blocked Items และ Next Task

ใน NEXT_TASK.md ระบุงานถัดไป ไฟล์ที่ต้องอ่านและแก้ สูตรค้าง ข้อผิดพลาด คำสั่งทดสอบ และผลที่คาดหวัง ก่อนจบแชตบันทึกผลลงสาขาพัฒนาตามสิทธิ์ที่ได้รับ

แชตใหม่ต้องตรวจ GitHub ล่าสุด อ่าน PROGRESS.md, MASTER_CHECKLIST.md, NEXT_TASK.md, DECISIONS.md, FORMULA_CATALOG.md และเอกสารเฟสปัจจุบัน เทียบกับโค้ดจริงแล้วทำต่อจากรายการแรกที่ยังไม่เสร็จ ห้ามย้อนเริ่ม Phase 0 ทุกครั้ง

## 25. รูปแบบรายงาน

รายงานภาษาไทยหลังจบแต่ละเฟส ระบุเฟส สิ่งที่พบใน PHP ความต่าง สูตรที่ตรวจ สิ่งที่แก้ ไฟล์ที่เปลี่ยน และตาราง Test Case | Expected | Actual | Status ตามด้วยสาขา SHA ลิงก์ commit ผล push ข้อค้างและงานถัดไป นับจำนวนที่ตรวจจริงพร้อมตัวหาร ห้ามอ้าง 100% ถ้ายังมีกรณีไม่ทราบผล

## 26. เริ่มดำเนินงาน

เมื่อผู้ใช้สั่งให้ทำงานตามไฟล์นี้ ให้ตรวจ Git และ Markdown ก่อน ตรวจ REA และประวัติงาน ทำเฟสที่ยังไม่เสร็จตามขอบเขตที่ได้รับ ลงมือทดสอบ บันทึก ส่งงาน และตรวจ remote ให้ครบ อย่าหยุดที่แผนหากยังทำงานที่ได้รับมอบหมายต่อได้
