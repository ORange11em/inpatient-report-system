# Phase 11 · ข้อมูลย้อนหลังและการกู้คืน

14 ธันวาคม 2569 · VERIFIED บนข้อมูลจำลองเท่านั้น · `feature/rea-inpatient-migration` จาก `850c7416cc53036d89192b9b3a142392a530bffa` ตรวจโค้ดกับ GitHub ที่ [d399a72](https://github.com/ORange11em/inpatient-report-system/commit/d399a726ad0227381d6f93b98751fbe6df5f064b)

## Observed · หลักฐานต้นทาง

อ่าน PHP ที่ `40ef242ae0a0e993b8de71bd4ff70ccb92099add` จากลิงก์ข้าง repo โดยไม่เปิดฐานเดิม ตรวจเส้นทางเมนูบันทึก ยืนยัน ส่งกลับและข่าว เทียบ [mapping รายฟิลด์](../DATABASE_MAPPING.md) กับคอลัมน์ DDL ของหกตาราง รวม 84/84 ชื่อหลังเปลี่ยนตำแหน่ง PT/NB ไม่พบคำสั่ง INSERT ของหกตารางในไฟล์ SQL ชุดนี้

| ตารางและบรรทัด db/db_inpatient.sql | หลักฐานกลไก PHP | คีย์และค่าที่ตรวจปลายทาง |
|---|---|---|
| data_all 40–80 · 35 ช่อง | manage_data.php 81,95 เขียนรายเวร มี index แยก ไม่มี unique ทั้งชุด | ward + idate + wage_type_id → daily_entries ผ่าน legacy_code และ legacy_shift_id ตรวจ 28 ตัวนับ เตียง สถานะ ผู้สร้าง/ผู้แก้ และ legacy_updated_at |
| data_confirm 89–95 · 5 ช่อง | confirm_data_save.php 11–14 เพิ่มประวัติและเปลี่ยนสถานะ ส่วน return_save.php 10 คืนสถานะเป็น 0 | ไม่มี PK ใช้ hash แถวที่ trim แล้วกับลำดับ occurrence ตรวจ entry_id, หอ, วันที่, เวรเดิม, บัญชีเดิม, actor_id และ confirmed_at แยกจาก i_status |
| data_split_patient 105–135 · 28 ช่อง | manage_data.php 82–84,96–98 ผูกเวรบ่าย | หอ + วัน → เวรเดิม 3 ตรวจ parent และ 13×2 คู่ใน specialty_counts รวมช่องศูนย์ ปฏิเสธหากขาดเวรบ่าย |
| pressure 144–150 · 4 ช่อง | manage_data.php 86,100 ใช้ REPLACE | หอ + วัน → pressure_daily ตรวจ UUID ที่คำนวณจากคีย์ จำนวนครั้ง วันเสี่ยง และแถวฐานศูนย์ |
| readmit 160–167 · 5 ช่อง | manage_data.php 90–91,105–106 ตัดเดือนจากวันที่แล้ว REPLACE | หอ + month1 → readmission_monthly วันแรกของเดือน เก็บ idate แยก ตรวจจำนวนกลับซ้ำ จำหน่ายและวันที่ต้นทาง |
| tb_news 205–214 · 7 ช่อง | news_save.php 15,18,21 สร้าง แก้ และลบ แก้แล้วคงวันเวลาเริ่มต้น | id เดิม → legacy_key_map → announcements ตรวจชื่อ เนื้อหา สถานะ เวลา ผู้แก้และชื่อผู้ประกาศ |

`account` บรรทัด 22–28 มี PK เป็น user_login ส่วน id ว่างได้ ตรวจ `login_check.php:30–33` พบ session ใช้ user_login นำไปเขียน cuser ใน `confirm_data_save.php:12` จึงต้องตรวจทั้ง alias และ ID ห้ามย้ายรหัสผ่าน อ่าน [บัญชีและสถานะ](../database/USER_AND_STATUS_MAPPING.md) ประกอบ

**หลักฐาน REA** ใช้ extract_js.py แยกใหม่ เทียบเนื้อหา 7/7 ไฟล์กับชุดที่มีอยู่ตรงกัน ใช้ REA 7.1.0 inspect-analysis-view กับ Evidence `ev_c1614a2c013d2c4701c5e693470aac69a2d986ef022c88da725e041ba6f34a11` ได้ summary `ev_915412c499fcd7427264355a48baaadb485fb2f8c365e9c70d27f60e36d4ca73` อ่าน JS ได้ 7 ไฟล์ พบ calPatientPT, calPatientNB, chkData เป็นหลักฐาน static ขอบเขตกราฟบางส่วนติดเพดาน semantic nodes และ alias การจับคู่ฐานอ้าง PHP/DDL โดยตรง การรันจริงในเฟสนี้ใช้ FastAPI และ PostgreSQL ทดสอบ

## Derived · ข้อสรุปและการแก้ไข

- `backend/app/cli/legacy_csv.py:15–89` ตรวจ header ซ้ำ ความกว้างแถว UTF-8/BOM และคอลัมน์รหัสผ่าน ใช้ไบต์ชุดเดียวตอน hash และอ่าน CSV ตัวนำเข้าเวรรับชื่อ suffix จาก PHP 18 ช่องและชื่อ normalized ตาม template รักษาเลขศูนย์นำหน้ารหัสหอ
- ตัวนำเข้าเดิมนับคีย์ซ้ำเฉพาะแถวที่ผ่านการตรวจตัวเลข ทำให้แถวดีอาจเข้าไปก่อนตรวจพบแถวชน ขณะนี้นับจากคีย์ก่อนตรวจ payload ทั้งห้าตารางที่ใช้คีย์ธุรกิจ เก็บเหตุการณ์ยืนยันซ้ำที่ต้นทางมีจริงตาม occurrence เดิม ไม่เปลี่ยน daily status ตามประวัติ
- `import_legacy_confirmations.py:47–166` ใช้กฎตรวจบัญชีและเวลาร่วมกับตัวนำเข้าอื่น เวลาท้องถิ่นใช้ UTC+7 ค่า offset ชัดเจนคงตามต้นทาง ค่าไม่ถูกต้องมี reason code ผล dry run นับรายการที่เคยนำเข้าเป็นข้าม และรายงาน invalid เหมือน apply
- `reconcile_legacy_confirmations.py:19–53` เพิ่มการเทียบประวัติและข้อยกเว้นตาม batch ส่วน `reconcile_legacy.py` ตรวจความสัมพันธ์และผู้บันทึกด้วย map และ digest ของ batch ใหม่ `reconcile_legacy_supplements.py` ตรวจเวรบ่าย ข้อมูลผู้แก้ข่าว และที่มาวัน readmit ตัวนำเข้าใหม่ระบุว่ามีช่องวันที่แยก จึงตรวจพบวันที่หายแม้ updated_at ยังเป็นเที่ยงคืน เก็บ fallback สำหรับ batch เก่าตาม Phase 2 ใช้ Alembic 0009 เดิม
- แยกการจับคู่ผู้ดำเนินการออกจากผู้ยืนยัน/ผู้ประกาศที่ไม่ทราบ ใน daily_entries ผู้สร้างและผู้แก้เป็นฟิลด์บังคับ จึงคง fallback เดิมเป็นผู้รันเมื่อไม่มี mapping พร้อมนับแยกใน account_counts ห้ามอ้างผู้รันว่าเป็นผู้แก้เดิมเมื่อไม่มีหลักฐาน
- คู่มือปฏิบัติงานเดิมที่ระบุว่ารองรับเฉพาะเวรขัดกับโค้ด แก้แล้ว ดู[คำสั่งและเงื่อนไขไฟล์](../../../backend/docs/legacy_import.md) และ [ขั้นตอนสำรอง](../../../OPERATIONS_GUIDE_TH.md)

## ผลทดลองบน PostgreSQL 17.12 แยกชั่วคราว

ใช้ P1 จำลอง หอ 2 แห่ง เวร 3 รหัสที่ PK ใหม่ไม่เท่ารหัสเดิม ทำ dry run ก่อน apply ของแต่ละตาราง ตรวจความสัมพันธ์หลังมี parent และตรวจจำนวนก่อนกับหลัง dry run ใช้ batch แรกในการกระทบยอด

| Test case และช่วงต้นทาง ค.ศ. | Expected | Actual | Status |
|---|---|---|---|
| data_all 31 ต.ค.–2 พ.ย. 2026 | 13 เวร ยืนยัน 8 รอยืนยัน 5 | dry 13 เข้า 13 เทียบตรง ข้ามซ้ำ 13 | VERIFIED |
| data_confirm 1 พ.ย. | 3 ประวัติ ไม่มี actor 2 ขาดเวลา 1 | dry 3 เข้า 3 ตรง 3 dry ซ้ำ 0 ข้าม 3 | VERIFIED |
| data_split_patient 31 ต.ค.–2 พ.ย. | 5 แถว → 130 ค่า สามัญ 11 พิเศษ 4 | dry 5 เข้า 5 ตรง 130 ค่า ข้าม 5 | VERIFIED |
| pressure 31 ต.ค.–2 พ.ย. | 4 แถว 3 ครั้ง 65 วันเสี่ยง มีฐานศูนย์ 1 แถว | dry 4 เข้า 4 ตรง ข้าม 4 | VERIFIED |
| readmit ต.ค.–พ.ย. | 4 แถว กลับซ้ำ 4 จำหน่าย 80 วันที่เดิม 4 | dry 4 เข้า 4 ตรง ข้าม 4 | VERIFIED |
| tb_news 1–2 พ.ย. | เผยแพร่ 1 ร่าง 1 | dry 2 เข้า 2 ตรง ข้าม 2 | VERIFIED |
| รวมชุดหลัก | 31 แถวต้นทาง ไม่เพิ่มข้อมูลซ้ำ | เข้า 31 ข้ามซ้ำ 31 ใหม่ 0 ข้อยกเว้นคง 3 batch จาก 6 เป็น 12 | VERIFIED |
| กลุ่มหอ, หอ/วัน, หอ/วัน/เวร, หอ/เดือน | 2, 5, 13, 4 กลุ่ม | ตรง 24/24 กลุ่ม รวม NULL และสถานะ | VERIFIED |
| กรณีแยกหลังจบชุดหลัก | เวรผิด 3, pressure ผิด 2, เตียงว่างผ่าน 1 | ปฏิเสธ 5 เพิ่มเวร 1 คง NULL ตรวจชื่อ PHP และค่าครบ 18 ช่อง | VERIFIED |
| ข้อมูลซ้ำและ parent | คีย์เดียวกันเวร 1 กับ 01 แถวหนึ่งตัวนับว่าง และสาขาไม่มีเวรบ่าย | dry run ไม่รับทั้งคู่และแจ้ง afternoon_daily_entry_not_found | VERIFIED |
| สิทธิ์และไฟล์ | ปฏิเสธผู้รันที่ไม่ใช่ admin และไฟล์เปลี่ยน | ปฏิเสธ 3 ตัวนำเข้าและ checksum ไม่ตรง exit 2 | VERIFIED |
| กู้คืนหลัง / ก่อนนำเข้า | เทียบทุกตารางกับ snapshot ของแต่ละจุด | ตรง 18/18 ทั้งสองฐาน หลังนำเข้ามีเวร 14 ก่อนนำเข้ามี 0 | VERIFIED |
| เทียบซ้ำหลัง restore / จงใจทำให้ต่างบนฐานที่สาม | CLI exit 0 และ 1 ตามลำดับ | match 6/6 และตรวจพบความต่าง 6/6 | VERIFIED |

ข้อยกเว้น 3 รายการในชุดหลักมาจากเวลายืนยันขาด 1 และบัญชีไม่มี mapping ในประวัติและข่าวอย่างละ 1 ค่า NULL ตรงตามที่คาด ผล match บอกความตรงกับต้นทาง ข้อยกเว้นยังต้องตรวจแยกต่างหาก

สำรองด้วย pg_dump custom ก่อนและหลัง ตรวจรายการด้วย pg_restore --list และ SHA-256 กู้ด้วย --exit-on-error --no-owner ไปยังฐานใหม่สองแห่ง เทียบ digest ของทุกแถวเรียงลำดับใน public รวมสิทธิ์และ revision ยืนยันว่า reconciliation ไม่เปลี่ยนข้อมูล ตรวจ HTTP ก่อนและหลัง restore ผู้ดูรายงานหอ A เห็นคงเหลือ PT 12 เทียบผู้ดูแลรวม 18 ขอหอ B ได้ 403 เห็นข่าวเผยแพร่เพียง 1 ฉบับ R13 เดือน พ.ย. หอ A เท่ากับ 3×1000/60 = 50 และ R15 รวม พ.ย. เท่ากับ 3×100/50 = 6% คงสูตรเดิม

การทดลองเปลี่ยนวันทุกเวรพร้อมล้าง entry_id ทำให้การค้นหา parent ไม่พบทุกเวร จึงแยกสาเหตุไม่ได้และ assertion แรกไม่ผ่าน ปรับ fixture ให้เลื่อนเฉพาะเวรบ่าย คงการตรวจ entry_id ของเวรอื่น และตรวจวัน ผู้แก้ เวลา ยอดแผล วันที่ readmit กับผู้แก้ข่าวบนฐานสำเนาที่สาม ผ่านโดยไม่ลดค่าคาดหวัง

## คำสั่งตรวจซ้ำและ regression

จาก root ใช้ Python ของโครงการและเครื่องมือ PostgreSQL รุ่นเดียวกัน ถ้า client อยู่ไดเรกทอรีเดียวกับ server ให้ละ --pg-client-bin ใช้ --out ที่ยังไม่มีและอยู่นอก repo ตัวอย่างนี้ใช้ตำแหน่งในเครื่องทดสอบ

```bash
py="$PWD/../.inpatient-rea/venv/bin/python"
pg="$PWD/../.inpatient-tools/node_modules/@embedded-postgres/linux-x64/native/bin"
clients="$PWD/../work/pg/usr/lib/postgresql/17/bin"
out="$(mktemp -d)/proof"
(cd backend && "$py" -m tests.run_phase2_database_mapping --pg-bin "$pg")
(cd backend && "$py" tests/run_rollout_rehearsal.py --pg-bin "$pg" --pg-client-bin "$clients" --out "$out")
(cd backend && "$py" -m unittest discover -s tests -p 'test_*.py' -t .)
(cd frontend && npm run test:ui)
(cd frontend && npm run build)
(cd frontend && NEXT_FONT_GOOGLE_MOCKED_RESPONSES="$PWD/../../.inpatient-tools/sarabun.cjs" npm run build -- --webpack)
```

| ชุด | ผลจริงและ exit code |
|---|---|
| Backend / UI ก่อนแก้ → หลังแก้ | 66 → 73 และ 76 → 76 ผ่านทั้งหมด exit 0 ทุกคำสั่ง |
| Build ก่อนและหลัง | ปกติ exit 1 โหลด Sarabun จาก Google Fonts ไม่สำเร็จ · Webpack ฟอนต์ในเครื่อง 12 routes exit 0 ทั้งสองรอบ |
| Phase 2 / rollout | exit 0 ทั้งคู่ รวม fresh/upgrade/downgrade, leap day, 28 ตัวนับ, 26 สาขา, occurrence ซ้ำ และทดสอบทั้งหกตาราง |
| Daily workflow | 683 assertions exit 0 ใช้ตัวเรียกชั่วคราวนอก repo แทนชื่อ .exe ด้วย binary Linux และจบหลัง HTTP |
| tests.run_phase3_entries, run_phase4_workflow, run_phase5_reports, run_phase6_statistics, run_phase7_productivity, run_phase8_staffing, run_phase9_indicators | ใช้ python -m tests.ชื่อชุด --pg-bin ตามตัวอย่าง ผ่าน 123, 166, 64, 81, 58, 62, 83 HTTP assertions ทุกคำสั่ง exit 0 |
| check_productivity.py และ [Phase 10](PHASE-10-DOCUMENTS.md) | R09 ต่าง 0/12, P1 278 HTTP, 96 ค่า, PDF/XML 22 คู่ PDF 64 หน้า 4,047 ช่อง XML 3,393 ช่อง สิทธิ์ 2 กรณี ตัวสร้างและตัวตรวจ exit 0 |

## Unknown · ขอบเขตที่ยังไม่ยืนยัน

ไม่มี export จริง จึงไม่ทราบจำนวนซ้ำ ช่วงเวลา encoding และความครบถ้วนของบัญชีจริง ยังไม่ทดสอบปริมาณระดับโรงพยาบาล ตัวอ่านเก็บ CSV ในหน่วยความจำ ห้ามอนุมานว่า snapshot ที่แยกช่วงแต่มี event เหมือนกันรวมได้โดยไม่ตรวจซ้ำ ไม่มีการทดสอบ cutover, replay รายการหลัง backup หรือความพร้อม production ข้อค้างสูตรและเอกสารเดิมดู [KNOWN_ISSUES](../KNOWN_ISSUES.md) ขั้นถัดไป [Phase 12 รอคำสั่ง](../NEXT_TASK.md)
