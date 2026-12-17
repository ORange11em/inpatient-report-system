# คอลัมน์ในตาราง

| กลุ่ม | PHP | API | ใช้ใน |
|---|---|---|---|
| คีย์แถว | shortname, idate, wage_type_names | หอผู้ป่วย, วันที่ / ช่วง, เวร | ทุกแบบ โดย R02 ใช้วันที่ในหัวรายงาน |
| ตัวนับ | on/in/move/home/move_b/send/dead/non_voluntary/ad แยก PT/NB | คงพยาบาล รับใหม่ รับย้าย และจำหน่ายห้าทาง A&D | R01,03,04,05; R02 แสดงรวมรับและจำหน่าย |
| ยอดคำนวณ | sum_paid, result, patient_day, sum_for_nurse | รวมจำหน่าย คงเหลือ Patient Day รวมให้การพยาบาล PT | R02 ไม่มี Patient Day, R04–05 ไม่มีรวมให้การพยาบาล |
| ประเภทและบุคลากร | patient_type5–1, em_hn/rn/tn/pn/aid | ประเภท 5–1, HN/RN/TN/PN/AID | R04–05 ใช้ประเภท 4–1 ตามหัวตาราง |
| เตียงและอัตรา | amount_bed, avg, bed_rate, bed_paid_avg, bed_free | เตียง เฉลี่ยนอน PT/NB ครองเตียง จำหน่ายต่อเตียง ช่วงเตียงว่าง | R01,03,04,05 โดย R04 มีบางคอลัมน์ PHP ซ่อนใต้ kk |
| คอลัมน์เพิ่มเติม | begin/end_patient, hw_rn, hw_em, amount_sr, los | ยกมา/ยกไป PT ชั่วโมง RN/บุคลากร ผู้ให้บริการ LOS | R04–05; PHP R04 ปกติซ่อนไว้ |
| Productivity | หัวตารางมีและเว้นว่าง | null | R02 เท่านั้น |

XML ใช้ชื่อคอลัมน์จาก API แปลง Patient Day และ A&D เป็นป้ายภาษาไทย กลุ่มหัวคอลัมน์ซ้อนของ PHP ถูกทำให้เป็นหัวเดี่ยวในระบบใหม่ [ผลรายเซลล์](CELL_COMPARISON.md)
