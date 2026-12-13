# ผลเปรียบเทียบก่อนแก้ 402c81e

**OBSERVED จากซอร์ส** คอลัมน์ Actual เป็นพฤติกรรมฐานเดิม คอลัมน์ Expected เป็นข้อสรุป **DERIVED** เพื่อรักษาข้อมูล บรรทัด PHP อ้าง revision 40ef242 ตารางนี้บันทึกก่อนเปลี่ยนโค้ด

| ID | Feature | Legacy PHP | Current System | Expected | Actual | Status | Priority |
|---|---|---|---|---|---|---|---|
| E01 | PATCH สาขา | manage_data.php 95–98 เขียนเต็มแถว | api.py save_specialties ลบทุกคู่ก่อนเพิ่ม | แก้ gyn:n 1 ช่อง คงอีก 25 | เหลือ 1 เสีย 25 | DIFFERENT | P0 |
| E02 | ป้องกันเขียนทับข้ามหน้า | manage_data.php 86–92,100–107 REPLACE | indicators/page.js ส่ง PUT ไม่มีค่าก่อนแก้ และ api.py ตรวจเดือนเฉพาะเมื่อส่ง previous | A เปิด 1/20 B เปลี่ยน 2/20 A ส่ง 3/20 ต้องให้โหลดใหม่ | คำขอหลังเขียนทับได้ | PARTIAL | P0 |
| E03 | แผลกดทับที่ขาด | insert_data.php 519–541 ช่องว่าง, manage_data.php 86 ส่งตรง | entries/page.js initialValues ใส่ 0 และ performSave ส่งทุกครั้ง | แก้เฉพาะเตียงเมื่อไม่มีแถวต้องยังไม่มีแถว | สร้าง 0/0 โดยไม่ได้กรอก | DIFFERENT | P1 |
| E04 | วันที่และรหัสเวร | myclass.php 6–9 อ่านวันปฏิทิน, insert_data.php 156 เลือกจากตาราง | schemas.py ตรวจรูปแบบเฉพาะ str และไม่จำกัด PK ด้านบน | POST วันเลข 0 หรือเวร 2147483648 ต้อง 422 | Pydantic แปลงเป็น 1970 หรือส่งเกิน int4 ไป DB | PARTIAL | P1 |
| E05 | ยอดและวันนอน | insert_data.php 52–55,95–98,191–197 | census.js, dashboard.mjs และ reports.py | PT 20+7−6 กับ A&D 2 | 21/23 | MATCH | P1 |
| E06 | ย้อนกรอก | insert_data.php 191 | api.py open_entry_form | ขาดเช้าแต่มีบ่าย ให้ใช้บ่าย | ใช้บ่ายแม้ไม่ยืนยัน | MATCH | P1 |
| E07 | ประเภทผิวหนังและ GYN | manage_data.php 41,55,83 อ่านชื่อผิดและสลับค่า | page.js ใช้คู่รหัส | skin:n 13 กับ s 14 | เก็บแยก | DIFFERENT | P1 |
| E08 | เตียงและประเภท | insert_data.php 250–260, edit_data.php 246–255 | schemas.py และ entry-workspace.mjs | เตียง 0 ปฏิเสธ ประเภทต่างให้เตือน | ตามข้อกำหนดใหม่ | DIFFERENT | P2 |

แนวแก้และกรณีทดสอบ E01 ใช้ปรับเฉพาะคู่ใน S1, E02 ตรวจค่าต้นฉบับใต้ lock ใน I1–I3, E03 แยกไม่มีคู่จากศูนย์ใน UI1, E04 จำกัด input ใน V1 ส่วน E05–06 ใช้ TC01–10 และ TC-SHIFT ไม่เปลี่ยนสูตร E07–08 รักษาข้อดีระบบใหม่ด้วย S1 และ V1
