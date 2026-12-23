# เส้นทางข้อมูลระบบใหม่

**OBSERVED ที่ฐาน 402c81e** อ่านร่วมกับ [ตารางรายฟิลด์](../DATABASE_MAPPING.md) และ [กฎการบันทึก](../BUSINESS_RULES.md) ตำแหน่งไฟล์ด้านล่างใช้ชื่อฟังก์ชันเพื่อให้ตามได้หลังแก้

1. AuthProvider ให้ผู้ใช้และ CSRF หน้า frontend/app/entries/page.js โหลด GET /api/v1/wards และ /shifts?include_inactive=true เลือก preferredWard จาก workspace.mjs หรือ query ของประวัติ ใช้ ThaiDatePicker และ thai-date.mjs แสดง พ.ศ. เก็บวัน ISO เลือก PK ของเวรแล้วตรวจ legacy_shift_id แยกต่างหาก สถานะปุ่มอ่าน /reports/daily
2. EntryContextBar → open → lib/api.js ส่ง cookie แบบ no-store ไป GET /entry-form ด้วย ward_id, service_date, shift_type_id ส่วน api.py open_entry_form ตรวจสิทธิ์ อ่านแถวจริงก่อนค้นยอดยกมา ถ้ามีรายการให้ใช้ entry เป็นหลัก ค่า pt_on/nb_on/amount_bed นอก entry เป็นคำแนะนำสำหรับรายการใหม่เท่านั้น
3. show → initialValues → EntryNumberInput เปลี่ยนเลขไทยเป็นเลขอารบิก เก็บสตริงระหว่างแก้และตรวจ required/รูปแบบ/ช่วง useEntryEditing จัดการ Tab/Enter ร่างแยกผู้ใช้ หอ วัน เวร id และรุ่น อายุ 7 วัน เปลี่ยนบริบทต้องยืนยันหากยังไม่บันทึก
4. EntryFlowSummary รวมแต่ละกลุ่ม entryReview ใช้ dashboard.mjs closingCount แสดงคงเหลือและเตือน census.js patientDays คิดแยกอีกชุดในฐานเดิม ฝั่ง Python ใช้ reports.py closing_count ตอนเปิดเวรใหม่และ summarize ตอนอ่านรายงาน ค่ารวมไม่ใช่คอลัมน์รับเขียน
5. save ตรวจคู่รายเดือนและเปิด ConfirmDialog ส่วน performSave ส่ง JSON ผ่าน POST /entries หรือ PATCH /entries/{id} พร้อม expected_version และ CSRF ตัวนับแปลงเป็น Number ก่อนส่ง
6. backend/app/schemas.py DailyEntryCreate/Patch → api.py create_entry/patch_entry → permissions.py ตรวจหอ → lock_active_ward_for_write → models.py ผ่าน AsyncSession ใน db.py หลักและส่วนเสริมใช้ transaction เดียว รอ commit แล้ว serialize_entry คืน id, version, status, ตัวนับ เตียงและสาขา
7. show ใช้ผลบันทึก รีเซ็ตร่างและแจ้ง Toast ตรวจอีกครั้งด้วย GET /entries, /entries/{id}, /entries/{id}/events และ /entry-form สำหรับคู่รายวัน/เดือน นอกหน้าฟอร์มมี GET/PUT /indicators/pressure และ /indicators/readmission ส่วนยืนยันและส่งกลับเปลี่ยนสถานะและรุ่น

| กลุ่ม | state → JSON → PostgreSQL → อ่านกลับ |
|---|---|
| on, in, move, home, move_b, send, dead, non_voluntary, ad | prefix pt_ หรือ nb_ ตลอดทั้ง 18 ช่อง → daily_entries → entry ชื่อเดิม |
| ประเภทและบุคลากร | patient_type1–5 และ em_hn/rn/tn/pn/aid รวม 10 → daily_entries → entry |
| เตียง | amount_bed → daily_entries.amount_bed → entry ก่อนค่าเสนอ |
| สาขา | code:n และ code:s → specialties รายการ specialty_code, category_code, count_value → specialty_counts → entry.specialties |
| แผลกดทับ | stage2_4_cases, at_risk_patient_days → pressure → pressure_daily → form.pressure |
| กลับมารักษาซ้ำ | readmit_count, discharge_count → readmission กับ previous_readmission สำหรับตรวจชนกัน → readmission_monthly → form.readmission |

**DERIVED** เปรียบเทียบข้ามชั้นด้วยชุดตัวเลขเดียวกันและตรวจฐานโดยตรง เพราะผลแสดงหลังบันทึกบางส่วนมาจาก state เดิม **UNKNOWN** ความสอดคล้องของข้อมูลใช้งานจริงที่อยู่นอก fixture
