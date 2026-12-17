# Inpatient REA

สถานะสาขาพัฒนา 14 ธันวาคม 2569 ดู [ผล Phase 12](../../docs/rea/FINAL_QA.md) และ [ขั้นตอนรันซ้ำ](../../docs/rea/phases/PHASE-12-QA.md) ผลต่าง R09 ที่ระบุในขั้นตั้งค่าด้านล่างเป็น baseline เก่า บนสาขาพัฒนาคาด 0/12 ความต่าง

ใช้สาขา `codex/rea-setup` ของ `ORange11em/inpatient-report-system` เป็นโครงการสำหรับแกะระบบผู้ป่วยใน ชุดนี้เตรียมไฟล์ให้ Codex Cloud ใช้ซ้ำ การเผยแพร่ Environment อยู่ในหน้าตั้งค่าของบัญชี

## ตั้งค่าครั้งแรก

1. เปิด **Settings → Codex Cloud → Environments** แล้วสร้าง Environment ชื่อ **Inpatient REA** เลือก repo นี้และสาขา `codex/rea-setup` สำหรับการตั้งค่าและเริ่มงาน ใช้โฟลเดอร์แยกที่มีพื้นที่เขียนได้ข้าง repo
2. ใช้ Node.js 24.22.1 ขึ้นไปในรุ่น 24.x, npm, Git และ Python 3.11+ พร้อม uv หรือ venv และ pip ช่วงติดตั้งต้องเข้าถึง github.com, registry.npmjs.org, pypi.org และ files.pythonhosted.org โดยไม่ต้องใช้รหัสฐานข้อมูล
3. ในแชตตั้งค่าให้รันคำสั่งด้านล่างจาก root ของ repo หากมีช่อง Setup script ให้ใส่คำสั่งเดียวกัน ทดสอบจนเห็น Inpatient REA ready แล้วบันทึกและเลือก **Publish** เมื่อมีให้เลือก
4. ในแชตใหม่เลือก **Inpatient REA** และสาขาข้างต้น ตรวจซ้ำด้วยชุดคำสั่งตรวจรับด้านล่าง ผลในแชตใหม่จึงเป็นหลักฐานว่า snapshot หรือ setup script ทำงานข้ามแชตได้

```bash
bash codex/rea/setup.sh
```

สคริปต์ตรวจและใช้ของเดิมเมื่อรันซ้ำ ติดตั้งทักษะจริงจาก [morluto/rea](https://github.com/morluto/rea/tree/4acbc17e9058441e635265adefe10b968f2d8fe8/.agents/skills/reverse-engineer-anything) พร้อม LICENSE ลงใน .agents/skills/ ของ repo ดึงเฉพาะ [php/inpatient](https://github.com/thelosechanathip/php_5.6.26/tree/40ef242ae0a0e993b8de71bd4ff70ccb92099add/php/inpatient) และสร้างลิงก์ ../inpatient สำหรับอ่านเทียบ หากมีไฟล์ชื่อเดียวกันอยู่แล้วสคริปต์จะหยุดเพื่อป้องกันเขียนทับ

ไฟล์ติดตั้งอยู่ใน ../.inpatient-rea/ ข้าง repo รวม REA CLI 7.1.0 กับ Python venv สำหรับตรวจสูตร ไม่มีการลงทะเบียน MCP หรือเริ่มฐานข้อมูล เครื่องมือชุดนี้เน้นอ่านซอร์สและตรวจสูตรแบบออฟไลน์ การเปิดเว็บจริงต้องตั้งค่าเพิ่มตาม [README หลัก](../../README.md)

## ตรวจรับและเริ่มงาน

```bash
test -r .agents/skills/reverse-engineer-anything/SKILL.md && test -r ../inpatient/menu.php && echo "Sources ready"
../.inpatient-rea/cli/node_modules/.bin/rea --version
../.inpatient-rea/venv/bin/python codex/rea/check_productivity.py
```

ที่ commit ต้นทาง `7ef7286` คาดว่าเห็น Sources ready และ 7.1.0 คำสั่งสุดท้ายตรวจผลธุรกิจแยกจากการติดตั้ง จะคืน exit code 1 เมื่อพบผลต่างของ R09 อย่าใส่คำสั่งนี้ในขั้นติดตั้ง

> ใช้ $reverse-engineer-anything อ่าน AGENTS.md และ codex/rea/README.md ตรวจ R09 ต่อจากผลเดิม เทียบรายวันและรวมเดือนแยกจอ พิมพ์ Excel ของหอ 10, 12, 13 และ 28 ให้แสดงหลักฐานก่อนเสนอแก้สูตร

## สรุปงานที่ตรวจแล้ว

- ก่อนเพิ่มชุดตั้งค่า ทดสอบหน้าบ้านผ่าน 50 ข้อ หลังบ้านผ่าน 38 ข้อ ผลเหล่านี้ไม่ครอบคลุมการตรวจสูตรแยกช่องทาง
- REA อ่าน JavaScript 7 ไฟล์ จากหน้าเพิ่มและแก้ไขกับไลบรารีที่อ้างถึง พบ calPatientPT, calPatientNB และ chkData ทั้งสองหน้า ยอดยกไปเวรถัดไปหักจำหน่าย 5 กลุ่ม ส่วนวันนอนบวก A&D ด้วย ดู insert_data.php บรรทัด 52–55, 95–98, 191–197 และ frontend/lib/census.js
- จับคู่เส้นทางรายงาน 15 แบบใน menu.php และ frontend/lib/report-view.mjs แล้ว ยังต้องตรวจผลจริงแยกช่องทาง รวมถึง R06 กับ R08 เมื่อเปลี่ยนจำนวนเตียงกลางเดือน และ R15 ที่ปุ่ม Excel ใน readmit_rate.php บรรทัด 70 ชี้ไป bed_rate_r.php
- R09 ใช้เกณฑ์ใน backend/tests/run_report_parity.py บรรทัด 99–105 ที่ revision ข้างต้น ตรวจฟังก์ชันใน backend/app/reports.py บรรทัด 219–237 พบผลต่างหน้าจอ 4 จาก 12 กรณี วันตัวอย่างคาด 46.43% ทุกหอ แต่หอ 10 และ 28 ได้ 35.71% หอ 12 และ 13 ได้ 57.14% ส่วนรวมเดือนหอ 28 คาด 57.14% แต่ได้ 35.71% สาเหตุคือฟังก์ชันใช้สูตรพิมพ์ร่วมทุกช่องทาง ตรวจ productivity.php บรรทัด 183–189, 216–222 เทียบ report/productivity_r.php บรรทัด 125–131, 156–162
- ยังไม่ได้เปิด PHP/MySQL จริงหรือยืนยันเอกสารพิมพ์เดิมทั้งฉบับ ผลนี้ใช้เฉพาะข้อมูลสมมติ ไม่มีการโอนฐานข้อมูลจริง

## วิเคราะห์ JavaScript อีกครั้งเมื่อซอร์สเปลี่ยน

```bash
state="$(cd ../.inpatient-rea && pwd)"
run_dir=$(mktemp -d "$state/forms-XXXXXX")
python3 codex/rea/extract_js.py "$run_dir/js" > "$run_dir/inputs.json"
(cd "$state" && cli/node_modules/.bin/rea analyze-javascript-application "$run_dir/js" --detail complete --json > "$run_dir/forms.json")
```

เก็บหลักฐานไว้ในพื้นที่ส่วนตัวเท่านั้น การเปลี่ยนแปลงหลัง Publish อาจอยู่เฉพาะเครื่องของแชตนั้น ควรเก็บสรุปที่ผ่านการตรวจข้อมูลส่วนตัวแล้วไว้ใน Git ตามสิทธิ์ที่ได้รับก่อนย้ายแชต
