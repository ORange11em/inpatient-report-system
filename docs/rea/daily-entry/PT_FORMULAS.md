# สูตร PT ต่อหนึ่งหอ หนึ่งวัน หนึ่งเวร

**OBSERVED** ตรวจ calPatientPT ทั้งหน้าเพิ่มและแก้ เทียบคำสั่งเลือกยอดเปิด, นิพจน์แก้ไข และแถวรายวันจาก PHP 40ef242 โดยตรง ตารางนี้ใช้ตัวอย่าง TC01 และค่าใน backend/tests/daily_formula_cases.json ช่องไม่ได้ระบุเป็น 0 ในตัวอย่าง

| ตัวแปร | ความหมาย | data_all → daily_entries | Input |
|---|---|---|---|
| O | ตั้งต้น | on_pt → pt_on | 20 |
| I | รับใหม่ | in_pt → pt_in | 5 |
| M | รับย้าย | move_pt → pt_move | 2 |
| H | กลับบ้าน | home_pt → pt_home | 3 |
| B | ย้ายตึก | move_b_pt → pt_move_b | 1 |
| S | ส่งต่อ | send_pt → pt_send | 1 |
| V | เสียชีวิต | dead_pt → pt_dead | 0 |
| X | ไม่สมัครใจอยู่ | non_voluntary_pt → pt_non_voluntary | 1 |
| A | A&D | ad_pt → pt_ad | 2 |

manage_data.php 8–25,81,95 เก็บตัวนับดิบ ไม่เก็บ patient_day_pt ค่าที่คำนวณเป็นจำนวนเต็ม ไม่มีตัวหาร การปัดเศษ หรือน้ำหนักเฉพาะหอ JavaScript เก่ากำหนดช่องว่างเป็น 0 เฉพาะระหว่างคำนวณ ระบบใหม่บังคับตัวนับในฟอร์มและไม่รับ NULL ที่คอลัมน์เหล่านี้

| Formula ID | ชื่อและจุดประสงค์ | PHP และบรรทัด | ต้นฉบับ | ก่อน 402c81e | หลัง 95355d8 | คาด | จริง | การทดสอบและสถานะ |
|---|---|---|---|---|---|---:|---:|---|
| F-PT-01 | ตั้งต้น ใช้ยอดเปิดที่แก้ได้ (O) | insert_data.php 191–196, edit_data.php 176 | O จาก C ต้นทางหรือแถวเดิม | O จาก C ต้นทางหรือแถวเดิม | O จาก C ต้นทางหรือแถวเดิม | 20 | 20 | UI1, TC-SHIFT · MATCH |
| F-PT-02 | รวมรับ วัดผู้ป่วยเข้า (R) | insert_data.php 52, edit_data.php 188 | I + M | I + M | I + M | 7 | 7 | UI1, summarize · MATCH |
| F-PT-03 | รวมที่ให้การพยาบาล ก่อนหักออก (T) | edit_data.php 188, insert_data.php 52 | O + I + M | O + I + M | O + I + M | 27 | 27 | PHP CLI, summarize · MATCH |
| F-PT-04 | รวมจำหน่าย นับออกห้าทาง (D) | insert_data.php 53,194, edit_data.php 189 | H + B + S + V + X | H + B + S + V + X | H + B + S + V + X | 6 | 6 | UI1, summarize · MATCH |
| F-PT-05 | คงเหลือปลายเวร (C) | insert_data.php 196, report_day.php 202 | C = O + I + M − D | C = O + I + M − D | C = O + I + M − D | 21 | 21 | entryReview, closing_count · MATCH |
| F-PT-06 | วันนอน รวมรับและจำหน่ายวันเดียวกัน (PD) | insert_data.php 54–55, edit_data.php 53–54,190, report_day.php 204 | C + A | C + A | C + A | 23 | 23 | JS ทั้งสองหน้า, patientDays, summarize · MATCH |
| F-PT-07 | ยกไป เป็นค่าเสนอเมื่อเปิดเวรใหม่ (O ถัดไป) | insert_data.php 191,194,196 | C ต้นทาง | C ต้นทาง | C ต้นทาง | 21 | 21 | TC-SHIFT, PostgreSQL และ UI1 · MATCH |

**DERIVED** รวมรับเป็นพจน์ย่อยของ onhand ใน JavaScript ค่า D คือผลรวมแถว 04 การกรอกยอดตั้งต้นในตัวอย่างเป็นการกำหนดค่าเอง การทดสอบยอดตั้งต้นอัตโนมัติใช้แหล่งจริงใน [ตารางเวร](SHIFT_CARRY_FORWARD.md) แยกจากการกำหนดเอง ไม่มีการบวก A&D ใน SELECT ยอดยกไป

TC01 มีรับ 5+2 และออก 3+1+1+0+1 จึงเหลือ 21 วันนอน 23 เมื่อแก้เฉพาะ A&D เป็น 3 วันนอนเพิ่มเป็น 24 แต่ยอดยกไปยังคง 21 ตรวจด้วย Chromium และ GET /entry-form
