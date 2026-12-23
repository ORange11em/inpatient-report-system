# สาขาและประเภทห้อง

**OBSERVED** insert_data.php 441–514 และ edit_data.php 413,437–510 ใช้หัวตารางดังนี้ รหัส n ห้องสามัญ s ห้องพิเศษ ชื่อ state ใช้ code:n และ code:s แปลงเป็น specialty_code, category_code, count_value ผ่าน SpecialtyValue ถึง specialty_counts

| ป้าย PHP | รหัส | data_split_patient สามัญ / พิเศษ | S1 ก่อนแก้ค่า → อ่านกลับหลัง PATCH |
|---|---|---|---|
| OBS | obs | obs_n / obs_s | 1/2 → 1/2 |
| NB | nb | nb_n / nb_s | 3/4 → 3/4 |
| GYN | gyn | gyn_n / gyn_s | 5/6 → 0/6 |
| SURG | surg | surg_n / surg_s | 7/8 → 7/8 |
| MED | med | med_n / med_s | 9/10 → 9/10 |
| PSYCH | psych | psych_n / psych_s | 11/12 → 11/12 |
| SKIN | skin | skin_n / skin_s | 13/14 → 13/14 |
| PED | ped | ped_n / ped_s | 15/16 → 15/16 |
| ORTHO | ortho | ortho_n / ortho_s | 17/18 → 17/18 |
| EYE | eye | eye_n / eye_s | 19/20 → 19/20 |
| ENT | ent | ent_n / ent_s | 21/22 → 21/22 |
| DENT | dent | dent_n / dent_s | 23/24 → 23/24 |
| NEURO SURG | neuro_surg | neuro_surg_n / neuro_surg_s | 25/26 → 25/26 |

**ผลต่างที่ตั้งใจ** manage_data.php 41 ใช้ชื่อ gyn_ n เกินช่องว่าง บรรทัด 55 อ่าน gys_s และ 83 ใส่ skin_s ในตำแหน่งสามัญ ส่วน 97 UPDATE ใช้ skin_n ระบบใหม่ใช้ชื่อจริงและไม่สลับค่า ช่อง nb ในตารางนี้เป็นรหัสสาขา แยกจากการเคลื่อนไหวผู้ป่วย NB

**FIXED E01** ก่อนแก้ api.py save_specialties ลบทุกคู่เสมอ S1 ส่งคู่ที่สามัญ GYN เพียงคู่เดียวจึงเหลือ 1 แถว ปัจจุบันอ่านคู่ของ entry_id แล้วแก้หรือเพิ่มเฉพาะคู่ที่ส่ง คีย์ซ้ำในคำขอได้ 422 และย้อนทั้งชุด PostgreSQL มี PK สามส่วนและ FK ถึงแถวเวร

- PATCH ขาดฟิลด์คงเดิม ส่ง NULL พร้อมตัวนับอื่นข้ามการเขียน ส่ง [] อย่างชัดเจนเพื่อล้างทุกคู่ของบ่ายได้ตามสัญญาเดิม
- ล้างหนึ่งช่องโดยระบุ 0 ส่วน input ที่ว่างจริงไม่ผ่าน required หน้าเว็บเริ่มช่องที่ไม่มีด้วย 0 และส่งครบ 26 ช่อง เมื่ออ่านแถวเก่าที่มีสาขาไม่ครบ การส่งผ่าน UI จะเติมช่องขาดเป็น 0 ตามเดิม
- S1 ตรวจข้ามหอได้ 403 ทั้ง POST/PATCH การเปลี่ยนเวรและวันไม่ย้ายสาขา UI1 กรอกครบ 26 ช่องและตรวจ GYN/SKIN ซ้ำหลังเปิดหน้าใหม่ SQL ตรวจครบ 26 หลังแก้หนึ่งคู่
