# การถดถอยและข้อจำกัดเดิม

| ชุด | ก่อนแก้หรือค่าอ้างอิง | หลังแก้ |
|---|---|---|
| Backend / UI | 47 / 68 | 62 / 71 ผ่าน |
| Phase 2 run_phase2_database_mapping | upgrade, import, reconcile, downgrade | ผ่าน รวม 28 ตัวนับ 26 สาขาและข้อกำหนดฐาน |
| Phase 3 run_phase3_entries | 123 HTTP | 123 ผ่าน รวมงานชนกัน |
| Phase 4 run_phase4_workflow | 166 HTTP | 166 ผ่าน |
| Phase 5 run_phase5_reports | 64 HTTP | 64 ผ่าน |
| run_daily_workflow | 683 | 683 ผ่าน |
| run_report_parity | 278 HTTP ค่าตรง 92/96 | 278 HTTP ค่าตรง 92/96 มี 4 ผลต่างเดิม exit 1 |
| Next 16 build ปกติ | ดึง Sarabun ไม่ได้ | ยังติด next/font |
| Webpack กับ Sarabun จำลองจากเครื่อง | เคยผ่าน Phase 5 | ผ่าน 12/12 ขั้นสร้างหน้า รวม build หลังแก้ความกว้างคอลัมน์พิมพ์ |

เทียบ JSON 34 ตารางก่อนและหลัง พบ 32 ตารางที่ไม่ใช่ occupancy ตรงทุกค่า อีกสองตาราง R08 เปลี่ยนเฉพาะข้อความสูตรและ ward_id ที่สุ่มขึ้นใหม่ต่อฐาน ทดสอบ workflow และรายงานเดิมผ่านตัวเรียก Linux ที่จัด PostgreSQL แยกและเก็บรายการต่างจนครบ ชุดรายงานยังล้มเหลวตามเดิม R09 หน้าจอหอ 10,12,13,28 ค่าวันแรกคาด 46.43 ได้ 35.71,57.14,57.14,35.71 ตามลำดับ ไม่แก้ expected หรือสูตร R09

ไม่มี migration หรือการเปลี่ยนสัญญา API ฟังก์ชัน summarize, closing_count, rate, php_round และ fiscal_year_months เดิมไม่เปลี่ยน การแก้ fiscal_value จำกัดแขนง turnover การเปลี่ยน UI จำกัดคำอธิบายและการส่งออกของ R06–R08
