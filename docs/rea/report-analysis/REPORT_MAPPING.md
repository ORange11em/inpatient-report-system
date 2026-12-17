# รายงานและสิทธิ์

| ID | PHP Screen / Print และ Excel | API หลัง /reports/summary | ตัวกรอง |
|---|---|---|---|
| R01 | report_day.php / report/report_day_r.php | daily | วัน หอ สถานะใหม่ |
| R02 | report_day_all.php / report/report_day_all_r.php | daily-all | วัน เวรหรือทุกเวร หอ สถานะใหม่ |
| R03 | report_month.php / report/report_month_r.php | monthly | เดือน หอ สถานะที่ระดับวัน |
| R04 | on_pt_day.php / report/on_pt_day_r.php | census-day | วัน หอ สถานะ |
| R05 | on_pt.php / report/on_pt_r.php | census-month | เดือนหรือช่วงเดือน หอ สถานะ |

หน้า /reports?kind= ใช้ ReportViewer.jsx เลือกปลายทางทีละชนิด /reports/daily เป็นชุดดิบสำหรับกล่องภาพรวมรายวัน R01–03 จำกัดหอตาม role ส่วน R04–05 ตรวจ system_admin เพิ่มที่ API ทั้งก่อนอ่านและรวม ดู [ตารางสิทธิ์](../workflow/PERMISSION_MATRIX.md)
