# สูตร NB ต่อหนึ่งหอ หนึ่งวัน หนึ่งเวร

**OBSERVED** ตรวจ calPatientNB ทั้งหน้าเพิ่มและแก้ เทียบคำสั่งเลือกยอดเปิด, นิพจน์แก้ไข และแถวรายวันจาก PHP 40ef242 โดยตรง ตารางนี้ใช้ตัวอย่าง TC02 และค่าใน backend/tests/daily_formula_cases.json ช่องไม่ได้ระบุเป็น 0 ในตัวอย่าง

| ตัวแปร | ความหมาย | data_all → daily_entries | Input |
|---|---|---|---|
| O | ตั้งต้น | on_nb → nb_on | 8 |
| I | รับใหม่ | in_nb → nb_in | 3 |
| M | รับย้าย | move_nb → nb_move | 1 |
| H | กลับบ้าน | home_nb → nb_home | 2 |
| B | ย้ายตึก | move_b_nb → nb_move_b | 1 |
| S | ส่งต่อ | send_nb → nb_send | 0 |
| V | เสียชีวิต | dead_nb → nb_dead | 0 |
| X | ไม่สมัครใจอยู่ | non_voluntary_nb → nb_non_voluntary | 0 |
| A | A&D | ad_nb → nb_ad | 1 |

manage_data.php 8–25,81,95 เก็บตัวนับดิบ ไม่เก็บ patient_day_nb ค่าที่คำนวณเป็นจำนวนเต็ม ไม่มีตัวหาร การปัดเศษ หรือน้ำหนักเฉพาะหอ JavaScript เก่ากำหนดช่องว่างเป็น 0 เฉพาะระหว่างคำนวณ ระบบใหม่บังคับตัวนับในฟอร์มและไม่รับ NULL ที่คอลัมน์เหล่านี้

| Formula ID | ชื่อและจุดประสงค์ | PHP และบรรทัด | ต้นฉบับ | ก่อน 402c81e | หลัง 95355d8 | คาด | จริง | การทดสอบและสถานะ |
|---|---|---|---|---|---|---:|---:|---|
| F-NB-01 | ตั้งต้น ใช้ยอดเปิดที่แก้ได้ (O) | insert_data.php 191–197, edit_data.php 176 | O จาก C ต้นทางหรือแถวเดิม | O จาก C ต้นทางหรือแถวเดิม | O จาก C ต้นทางหรือแถวเดิม | 8 | 8 | UI1, TC-SHIFT · MATCH |
| F-NB-02 | รวมรับ วัดผู้ป่วยเข้า (R) | insert_data.php 95, edit_data.php 191 | I + M | I + M | I + M | 4 | 4 | UI1, summarize · MATCH |
| F-NB-03 | รวมที่ให้การพยาบาล ก่อนหักออก (T) | edit_data.php 191, insert_data.php 95 | O + I + M | O + I + M | O + I + M | 12 | 12 | PHP CLI, DERIVED จากยอดเปิดและรับบน UI1 · MATCH |
| F-NB-04 | รวมจำหน่าย นับออกห้าทาง (D) | insert_data.php 96,195, edit_data.php 192 | H + B + S + V + X | H + B + S + V + X | H + B + S + V + X | 3 | 3 | UI1, summarize · MATCH |
| F-NB-05 | คงเหลือปลายเวร (C) | insert_data.php 197, report_day.php 203 | C = O + I + M − D | C = O + I + M − D | C = O + I + M − D | 9 | 9 | entryReview, closing_count · MATCH |
| F-NB-06 | วันนอน รวมรับและจำหน่ายวันเดียวกัน (PD) | insert_data.php 97–98, edit_data.php 96–97,193, report_day.php 205 | C + A | C + A | C + A | 10 | 10 | JS ทั้งสองหน้า, patientDays, summarize · MATCH |
| F-NB-07 | ยกไป เป็นค่าเสนอเมื่อเปิดเวรใหม่ (O ถัดไป) | insert_data.php 191,195,197 | C ต้นทาง | C ต้นทาง | C ต้นทาง | 9 | 9 | TC-SHIFT, PostgreSQL และ UI1 · MATCH |

**DERIVED** รวมรับเป็นพจน์ย่อยของ onhand ใน JavaScript ค่า D คือผลรวมแถว 04 การกรอกยอดตั้งต้นในตัวอย่างเป็นการกำหนดค่าเอง การทดสอบยอดตั้งต้นอัตโนมัติใช้แหล่งจริงใน [ตารางเวร](SHIFT_CARRY_FORWARD.md) แยกจากการกำหนดเอง ไม่มีการบวก A&D ใน SELECT ยอดยกไป

TC02 รับ 3+1 และออก 2+1+0+0+0 เหลือ 9 วันนอน 10 ตรวจว่า onhand ใช้ on_nb, in_nb, move_nb และ paid ใช้ฟิลด์ลงท้าย _nb ทั้งห้าในสองหน้า ผลรวมก่อนหัก 12 เป็นค่ากลาง ไม่มีฟิลด์ nb_nursing แยกบนจอใหม่ ตรวจซ้ำด้วย 8+4 จากจอและ $sum_on_nb จาก PHP CLI กรณี TC07 แยกส่งต่อ เสียชีวิต และไม่สมัครใจอยู่ ไม่พบการดึง PT มาปนในนิพจน์บันทึก ข้อผิดพลาดยอดรวม NB ในเอกสาร R01 เป็นอีกเส้นทางหนึ่ง
