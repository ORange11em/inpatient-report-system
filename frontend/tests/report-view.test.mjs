import test from "node:test";
import assert from "node:assert/strict";
import { dailyReportSummary, defaultReportFilters, displayedReportCell, estimateThaiTextWidth, occupancyDelta, occupancyTable, pressureDrilldownTarget, printColumnGroups, reportCatalog, reportCellValue, reportColumnLabel, reportFilename, reportForChannel, reportHasData, reportPeriod, spreadsheetXML, wardDisplayMeta } from "../lib/report-view.mjs";

test("รายงานที่มีแต่ชื่อหอกับ null ยังไม่มีข้อมูล แต่ศูนย์และจำนวนเวรที่ขาดเป็นข้อมูลจริง", () => {
  assert.equal(reportHasData({kind:"los",rows:[["หอตัวอย่าง",null,null]]}),false);
  assert.equal(reportHasData({kind:"los",rows:[["หอตัวอย่าง",0,null]]}),true);
  assert.equal(reportHasData({kind:"occupancy",occupancy:{wards:[{}]}}),true);
  assert.equal(reportHasData({kind:"occupancy",occupancy:{wards:[]}}),false);
});

test("คงรายงาน 17 ประเภท และแปลงชื่อไฟล์ทั้งวัน/เดือน/ช่วง/ปีงบประมาณเป็น พ.ศ.", () => {
  assert.equal(Object.keys(reportCatalog).length,17);
  for (const kind of Object.keys(reportCatalog)) {
    const filters=defaultReportFilters(kind,"2026-11-19"),result={kind,title:reportCatalog[kind][0],filters};
    const filename=reportFilename(result);
    assert.match(filename,/\.xml$/);assert.doesNotMatch(filename,/2026|2027/);
    assert.match(filename,reportCatalog[kind][1]==="year"?/2570/:/2569/);
    assert.doesNotMatch(reportPeriod(filters),/2026|2027/);
  }
});
test("แปลงเฉพาะตำแหน่งวันที่ ไม่แก้ชื่อหอ ข้อความอื่น หรือค่าตัวเลข", () => {
  assert.equal(reportCellValue("2026-11-19","วันที่"),"19 พ.ย. 2569");
  assert.equal(reportCellValue("2026-11-01 – 2026-11-30","วันที่ / ช่วง"),"1 พ.ย. 2569 - 30 พ.ย. 2569");
  assert.equal(reportCellValue("2026-11-19","เวร"),"2026-11-19");
  assert.equal(reportCellValue(83.123,"ครองเตียง (%)"),83.123);
  assert.equal(reportColumnLabel("10/2569"),"ต.ค. 69");
  assert.equal(reportColumnLabel("2027-09"),"ก.ย. 70");
  assert.equal(displayedReportCell(null,"ครองเตียง (%)","daily"),"—");
  assert.equal(displayedReportCell(0,"ครองเตียง (%)","daily"),"0.00");
});
test("ใช้ผลพิมพ์/ส่งออกของช่องทางนั้นและคงบริบท ห้ามดึงผลหน้าจอมาแทน", () => {
  const screen={kind:"productivity",title:"ทดสอบ",filters:{month:"2026-11"},columns:["หอผู้ป่วย","1"],rows:[["สมมติ",46.43]],channels:{print:{columns:["หอผู้ป่วย","1"],rows:[["สมมติ",35.71]]},excel:{columns:["หอผู้ป่วย","1"],rows:[["สมมติ",35.71]]}}};
  assert.equal(reportForChannel(screen,"print").rows[0][1],35.71);assert.equal(reportForChannel(screen,"print").title,"ทดสอบ");
  assert.match(spreadsheetXML({...reportForChannel(screen,"excel"),period:"พ.ย. 2569"}),/>35.71</);
  assert.equal(screen.rows[0][1],46.43);assert.equal(reportForChannel(screen,"screen"),screen);
  assert.equal(displayedReportCell(11.5,"เฉลี่ยนอน PT","monthly"),"11.500");assert.equal(displayedReportCell(50,"อัตราต่อ 1,000 วันนอน","pressure-detail"),"50.00");
});
test("ปฏิทินแผลกดทับที่ยังไม่บันทึกแสดงวันได้โดยไม่สร้างศูนย์", () => {
  assert.equal(reportHasData({kind:"pressure-detail",rows:[["สมมติ","2026-11-01",null,null,null,"ยังไม่บันทึก"]]}),true);
  assert.equal(reportHasData({kind:"pressure-detail",rows:[]}),false);
});
test("XML คงตัวเลขจริงและ null ไม่แปลงเป็นศูนย์ พร้อม escape ข้อความ", () => {
  const result={title:"รายงาน & ทดสอบ",period:"พฤศจิกายน 2569",columns:["หอผู้ป่วย","วันที่","จำนวน","ร้อยละ","ไม่มีข้อมูล"],rows:[["  หอ ก  ","2026-11-19",1234,83.123,null],["<ตัวอย่าง>","2026-11-20",0,0,null]]};
  const xml=spreadsheetXML(result);
  assert.match(xml,/รายงาน &amp; ทดสอบ/);assert.match(xml,/&lt;ตัวอย่าง&gt;/);
  assert.match(xml,/ss:Type="Number">1234</);assert.match(xml,/ss:Type="Number">83\.123</);assert.match(xml,/ss:Type="Number">0</);
  assert.match(xml,/ss:Type="String"><\/Data>/);assert.doesNotMatch(xml,/2026-11/);
  assert.equal(result.rows[0][0],"  หอ ก  ");assert.equal(result.rows[0][3],83.123);
});
test("adapter ครองเตียงใช้ complete/null/ตัวหารและยอดรวมเดิม", () => {
  const ward={name:"หอตัวอย่าง",months:[{complete:true,bed_rate:0},{complete:true,bed_rate:null},{complete:false,num_record:45,num_all_record:93,bed_rate:999}],fiscal_year:{complete:false,sum_record:45,sum_all_record:1095},previous_fiscal_year:{complete:true,average:87.123}};
  const report={months:["2026-10","2026-11","2026-12"],wards:[ward],total:ward};
  const table=occupancyTable(report);
  assert.deepEqual(table.rows[0],["หอตัวอย่าง",0,null,"45/93 เวร","45/1095 เวร",87.123]);
  assert.equal(table.rows[1][0],"รวมทุกหอที่มีสิทธิ์");
  assert.equal(occupancyDelta({complete:true,average:90},{complete:true,average:85}),5);
  assert.equal(occupancyDelta({complete:false,average:90},{complete:true,average:85}),null);
  assert.equal(occupancyDelta({complete:true,average:null},{complete:true,average:85}),null);
});
test("แบ่งคอลัมน์พิมพ์ไม่ทำข้อมูลหาย และทวนบริบทเดิมทุกชุด", () => {
  const result={kind:"daily",columns:Array.from({length:49},(_,i)=>String(i))},groups=printColumnGroups(result);
  assert.ok(groups.length>1);for(const group of groups){assert.deepEqual(group.slice(0,3),[0,1,2]);assert.ok(group.length<=12);}
  assert.deepEqual([...new Set(groups.flat())].sort((a,b)=>a-b),Array.from({length:49},(_,i)=>i));
  assert.equal(printColumnGroups({kind:"occupancy",columns:Array(15)}).length,1);
});
test("ใบพิมพ์แยกสาขาทวนหอ ช่วงข้อมูล และประเภทห้องในทุกส่วน", () => {
  const columns = ["หอผู้ป่วย", "ช่วงข้อมูล", "ห้อง", "คงเหลือ PT", "คงเหลือ NB",
    "OBS", "NB", "GYN", "SURG", "MED", "PSYCH", "SKIN", "PED", "ORTHO",
    "EYE", "ENT", "DENT", "NEURO_SURG", "รวมสาขา"];
  const groups = printColumnGroups({ kind: "specialty", columns });
  assert.equal(groups.length, 2);
  for (const group of groups) assert.deepEqual(group.slice(0, 3), [0, 1, 2]);
  assert.deepEqual(groups.flatMap(group => group.slice(3)), columns.map((_, i) => i).slice(3));
});
test("สรุปรายวันใช้คงเหลือเวรล่าสุดต่อหอ ไม่รวมยอดตั้งต้นหลายเวร", () => {
  const wards=[{id:"a"},{id:"b"}],shifts=[{id:73,legacy_shift_id:3,is_active:true},{id:11,legacy_shift_id:1,is_active:true}];
  const entries=[{ward_id:"a",shift_type_id:11,pt_on:10,pt_in:2,amount_bed:20,status:"confirmed"},{ward_id:"a",shift_type_id:73,pt_on:12,pt_in:3,pt_home:1,amount_bed:20,status:"unconfirmed"}];
  const summary=dailyReportSummary(entries,wards,shifts,defaultReportFilters("daily","2026-11-19"));
  assert.equal(summary.closing,14);assert.equal(summary.received,5);assert.equal(summary.discharged,1);assert.equal(summary.vacant,6);assert.equal(summary.occupancy,70);assert.equal(summary.complete.length,1);assert.equal(summary.missing.length,1);
  const filtered=dailyReportSummary(entries,wards,shifts,{...defaultReportFilters(),status:"confirmed"});assert.equal(filtered.closing,12);assert.equal(filtered.complete.length,0);
  entries[1].amount_bed=null;assert.equal(dailyReportSummary(entries,wards,shifts,defaultReportFilters()).vacant,null);
  entries.push({...entries[0],shift_type_id:999});assert.equal(dailyReportSummary(entries,wards,shifts,defaultReportFilters()).available,false);
});
test("ลิงก์รายละเอียดแผลกดทับใช้รหัสหอและสถานะบันทึกของเดือน", () => {
  const ward = { id: "ward-10", name: "อายุรกรรมชาย", short_name: "อช" };
  const otherWard = { ...ward, id: "ward-20", short_name: null };
  const counts = { numerator: 0, denominator: 0 };
  const valid = pressureDrilldownTarget("11/2569", ward.name, otherWard.id, counts);
  assert.deepEqual(valid, {
    wardId: "ward-20",
    wardName: "อายุรกรรมชาย",
    month: "2026-11",
    href: "/reports?kind=pressure-detail&ward=ward-20&month=2026-11",
  });
  assert.equal(pressureDrilldownTarget("02/2571", ward.name, ward.id, { numerator: 0, denominator: 5 })?.month, "2028-02");
  assert.equal(pressureDrilldownTarget("11/2569", ward.name, ward.id, null), null);
  assert.equal(pressureDrilldownTarget("รวมปี", ward.name, ward.id, counts), null);
  assert.equal(pressureDrilldownTarget("13/2569", ward.name, ward.id, counts), null);
  assert.equal(pressureDrilldownTarget("11/2569", "รวมทุกหอที่เลือก", null, counts), null);
  assert.deepEqual(wardDisplayMeta(ward.name, [ward]), { fullName: ward.name, shortName: ward.short_name });
  assert.deepEqual(wardDisplayMeta("รวมทุกหอที่เลือก", [ward]), { fullName: "รวมทุกหอที่เลือก", shortName: null });
});

test("ตัวชี้วัดฐานศูนย์ยังแสดงรายงานและส่งออกค่าว่างได้", () => {
  for (const kind of ["pressure", "readmission"]) {
    const [title] = reportCatalog[kind];
    const result = { kind, title, period: "ปีงบประมาณ 2571",
      columns: ["หอผู้ป่วย", "10/2570", "11/2570"], rows: [["หอสมมติ", null, null]],
      indicator_rows: [{ ward_id: "ward-10", counts: [{ numerator: 0, denominator: 0 }, null] }] };
    assert.equal(reportHasData(result), true);
    assert.equal(reportHasData({ ...result, indicator_rows: [{ ward_id: "ward-10", counts: [null, null] }] }), false);
    assert.equal(displayedReportCell(null, "10/2570", kind), "—");
    assert.match(spreadsheetXML(result), /<Data ss:Type="String">หอสมมติ<\/Data><\/Cell>(<Cell[^>]*><Data ss:Type="String"><\/Data><\/Cell>){2}/);
  }
});

test("Excel ส่งออกรายงานกลับมารักษาซ้ำด้วยร้อยละชนิดตัวเลข", () => {
  const kind = "readmission";
  const result = { kind, title: reportCatalog[kind][0], filters: { year: 2571 }, period: "ปีงบประมาณ 2571",
    columns: ["หอผู้ป่วย", "10/2570", "11/2570", "รวมปี"], rows: [["หอสมมติ", null, 12.5, 5]] };
  const xml = spreadsheetXML(result);
  assert.match(reportFilename(result), /กลับมารักษาซ้ำ.*2571\.xml$/);
  assert.match(xml, /กลับมารักษาซ้ำภายใน 28 วัน/);
  assert.doesNotMatch(xml, /อัตราการครองเตียง/);
  assert.deepEqual([...xml.matchAll(/ss:Type="Number">([^<]+)</g)].map(match => Number(match[1])), [12.5, 5]);
});

test("รายงานประจำวันรวมทุกตึก (daily-all) มีช่องลงนามและหมายเหตุท้ายตารางใน XML ส่วนรายงานอื่นไม่มี", () => {
  const dailyAllXml = spreadsheetXML({
    kind: "daily-all",
    title: "รายงานประจำวันรวมทุกตึก",
    period: "19 พฤศจิกายน 2569",
    columns: ["หอผู้ป่วย", "เวร"],
    rows: [["หอ ก", "ดึก"]],
  });
  assert.match(dailyAllXml, /<Row ss:Height="20"><Cell ss:StyleID="SignLabel"><Data ss:Type="String">แพทย์เวร<\/Data><\/Cell><Cell ss:StyleID="SignLine"[^>]*><Data ss:Type="String"><\/Data><\/Cell><\/Row>/);
  assert.match(dailyAllXml, /<Row ss:Height="20"><Cell ss:StyleID="SignLabel"><Data ss:Type="String">พยาบาลเวรตรวจการ<\/Data><\/Cell><Cell ss:StyleID="SignLine"[^>]*><Data ss:Type="String"><\/Data><\/Cell><\/Row>/);
  assert.match(dailyAllXml, /<Row ss:Height="19"><Cell ss:StyleID="Note"[^>]*><Data ss:Type="String">หากไม่มีรายชื่อตึก แสดงว่าในวันดังกล่าว ตึกยังไม่มีการบันทึกข้อมูล<\/Data><\/Cell><\/Row>/);

  const dailyXml = spreadsheetXML({
    kind: "daily",
    title: "รายงานประจำวัน",
    period: "19 พฤศจิกายน 2569",
    columns: ["หอผู้ป่วย", "เวร"],
    rows: [["หอ ก", "ดึก"]],
  });
  assert.doesNotMatch(dailyXml, /แพทย์เวร/);
  assert.doesNotMatch(dailyXml, /พยาบาลเวรตรวจการ/);
  assert.doesNotMatch(dailyXml, /หากไม่มีรายชื่อตึก แสดงว่าในวันดังกล่าว ตึกยังไม่มีการบันทึกข้อมูล/);
});

test("รายงานทุกตึกเปิดทุกเวรได้และไม่นับเวรนอกแค็ตตาล็อกในความครบถ้วน", () => {
  const wards = [{ id: "a" }];
  const shifts = [{ id: 20, legacy_shift_id: 1, is_active: true },
    { id: 10, legacy_shift_id: 3, is_active: true }, { id: 5, legacy_shift_id: 8, is_active: true }];
  const entries = [{ ward_id: "a", shift_type_id: 20, amount_bed: 20, pt_on: 12, pt_in: 4 },
    { ward_id: "a", shift_type_id: 10, amount_bed: 30, pt_on: 16, pt_in: 1 }];
  const result = dailyReportSummary(entries, wards, shifts, { kind: "daily-all", shift: "all", status: "all" });
  assert.equal(result.received, 5);
  assert.equal(result.closing, 17);
  assert.equal(result.complete.length, 1);
});

test("รายงานใช้จำนวนทศนิยมของคอลัมน์และแยกศูนย์ออกจากช่องว่างใน Excel", () => {
  assert.equal(displayedReportCell(1.125, "เฉลี่ยนอน PT", "monthly"), "1.125");
  assert.equal(displayedReportCell(.5, "เฉลี่ยนอน NB", "monthly"), "0.50");
  assert.equal(displayedReportCell(100, "ครองเตียง (%)", "census-day"), "100.00");
  const data = { kind: "daily", title: "ตัวอย่าง", period: "29 กุมภาพันธ์ 2571",
    columns: ["เตียง", "Patient Day PT"], rows: [[null, 0], [15, 9000000000]] };
  const xml = spreadsheetXML(data);
  assert.match(xml, /<Data ss:Type="String"><\/Data><\/Cell><Cell[^>]*><Data ss:Type="Number">0<\/Data>/);
  assert.match(xml, /<Data ss:Type="Number">9000000000<\/Data>/);
});

test("Excel คงชื่อโรงพยาบาล ช่วง ขอบเขต สถานะ และทศนิยมตามคอลัมน์", () => {
  const result = {
    kind: "monthly", title: "รายงานประจำเดือน", period: "พฤศจิกายน 2569",
    scope: "หอ ก & ข", statusText: "ยืนยันแล้ว",
    columns: ["หอผู้ป่วย", "เฉลี่ยนอน PT", "เฉลี่ยนอน NB", "ครองเตียง (%)", "เตียง"],
    rows: [["หอ ก", 1, 0, 25.5, null]],
  };
  const xml = spreadsheetXML(result);
  const firstRows = [...xml.matchAll(/<Row[^>]*><Cell[^>]*><Data ss:Type="String">([^<]*)<\/Data>/g)]
    .map(match => match[1]);
  assert.deepEqual(firstRows.slice(0, 5), [result.title, "โรงพยาบาลอากาศอำนวย", result.period, "หอ ก &amp; ข", result.statusText]);
  assert.equal(firstRows[5], "");
  assert.equal(firstRows[6], "หอผู้ป่วย");
  assert.match(xml, /<Style ss:ID="EvenNum2">[\s\S]*?<NumberFormat ss:Format="#,##0\.00"\/><\/Style>/);
  assert.match(xml, /<Style ss:ID="EvenNum3">[\s\S]*?<NumberFormat ss:Format="#,##0\.000"\/><\/Style>/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum3"><Data ss:Type="Number">1<\/Data>/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum2"><Data ss:Type="Number">0<\/Data>/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum2"><Data ss:Type="Number">25\.5<\/Data>/);
  assert.match(xml, /<Cell[^>]*><Data ss:Type="String"><\/Data><\/Cell><\/Row>/);
  assert.equal(displayedReportCell(0, "เฉลี่ยนอน NB", "monthly"), "0.00");
  assert.equal(displayedReportCell(1, "เฉลี่ยนอน PT", "census-month"), "1.00");
});

test("ใบพิมพ์ R02 ระบุหอและเวรในทุกส่วนของตาราง", () => {
  const columns = ["หอผู้ป่วย", "เวร", ...Array.from({ length: 20 }, (v, i) => String(i + 1))];
  const groups = printColumnGroups({ kind: "daily-all", columns });
  assert.equal(groups.length, 3);
  for (const group of groups) assert.deepEqual(group.slice(0, 2), [0, 1]);
  assert.deepEqual(groups.flatMap(group => group.slice(2)), columns.map((_, i) => i).slice(2));
});

test("R06 แยกยอดศูนย์จากกรณีไม่มีหอและส่งออกขอบเขตพร้อมสถานะ", () => {
  const result = {kind: "turnover", title: "อัตราหมุนเวียนเตียง", period: "ปีงบประมาณ 2570",
    scope: "หอ ก & ข", statusText: "ยืนยันแล้ว", columns: ["หอผู้ป่วย","11/2569","รวมปี"],
    rows: [["รวมทุกหอที่เลือก", null, 0]]};
  assert.equal(reportHasData(result), false);
  result.rows.unshift(["หอ ก", 0, 0]);
  assert.equal(reportHasData(result), true);
  const xml = spreadsheetXML(result);
  assert.match(xml, /หอ ก &amp; ข/);
  assert.match(xml, /ยืนยันแล้ว/);
  assert.match(xml, /เตียงเวรสุดท้าย/);
  assert.match(xml, /ss:Type="Number">0</);
});

test("R07 คงค่า LOS ศูนย์ แยกเดือนที่ไม่มีรับ และบอกตัวหารใน Excel", () => {
  const rows = [["ก", 0, null, 1.4]];
  const columns = ["หอผู้ป่วย","10/2569","11/2569","เฉลี่ยปี"];
  assert.equal(displayedReportCell(0, columns[1], "los"), "0.00");
  assert.equal(displayedReportCell(null, columns[2], "los"), "—");
  const xml = spreadsheetXML({kind:"los", rows, columns, title:"LOS", period:"2570", scope:"ก", statusText:"ทั้งหมด"});
  assert.match(xml, /เวรดึกวันที่ 1/);
  assert.match(xml, /ss:Type="Number">0<.*ss:Type="String"><\/Data>.*ss:Type="Number">1\.4</);
});

test("R08 ร้อยละไม่คูณซ้ำและ XML คงชนิดจำนวนเวรที่ขาด", () => {
  const ward = {name:"ก", months:[
    {complete:true,bed_rate:75}, {complete:true,bed_rate:110},
    {complete:false,num_record:89,num_all_record:90,bed_rate:99.99}],
    fiscal_year:{complete:true,average:0}, previous_fiscal_year:{complete:true,average:null}};
  const result = occupancyTable({months:["2026-10","2026-11","2026-12"],wards:[ward],total:ward});
  assert.equal(displayedReportCell(result.rows[0][1], "10/2569", "occupancy"), "75.00");
  const xml = spreadsheetXML({...result,kind:"occupancy",title:"ครองเตียง",period:"2570",scope:"ก",statusText:"ทั้งหมด"});
  assert.match(xml, /ss:Type="Number">110</);
  assert.match(xml, /ss:Type="String">89\/90 เวร</);
  assert.doesNotMatch(xml, /99\.99|7500/);
  assert.match(xml, /จำนวนวันปฏิทิน/);
  assert.doesNotMatch(xml, /สูตรชั่วคราว|รายงานเดิม/);
  assert.equal(occupancyDelta(ward.fiscal_year, ward.previous_fiscal_year), null);
});

test("reportHasData ยึดฟิลด์ has_data จาก API ก่อน fallback เพื่อกันตารางเลขศูนย์หรือหอว่าง", () => {
  assert.equal(reportHasData({ kind: "skill-mix", has_data: false, rows: [["หอ ก", 0, 0], ["รวมทุกหอที่เลือก", 0, 0]] }), false);
  assert.equal(reportHasData({ kind: "nursing-hours", has_data: false, rows: [["หอ ก", 0, 0]] }), false);
  assert.equal(reportHasData({ kind: "turnover", has_data: false, rows: [["หอ ก", null, 0, 0, 0], ["รวมทุกหอที่เลือก", null, 0, 0, 0]] }), false);
  assert.equal(reportHasData({ kind: "productivity", has_data: false, rows: [["หอ ก", 0, 0]] }), false);
  assert.equal(reportHasData({ kind: "pressure-detail", has_data: false, rows: [["หอ ก", "2026-11-01", null, null, null, "ยังไม่บันทึก"]] }), false);
  assert.equal(reportHasData({ kind: "occupancy", occupancy: { has_data: false, wards: [{}] } }), false);
  assert.equal(reportHasData({ kind: "occupancy", has_data: false, occupancy: { has_data: false, wards: [{}] } }), false);
  assert.equal(reportHasData({ kind: "occupancy", has_data: true, occupancy: { has_data: true, wards: [{}] } }), true);
  assert.equal(reportHasData({ kind: "skill-mix", has_data: true, rows: [["หอ ก", 0, 0]] }), true);
});

test("productivity-fiscal แปลงคอลัมน์ปีงบ แยกช่องทาง และส่งออก Excel XML ทศนิยม 2 ตำแหน่ง", () => {
  assert.deepEqual(reportCatalog["productivity-fiscal"], ["ผลผลิตทางการพยาบาลรายปีงบประมาณ (Productivity รอบปี)", "year"]);
  const columns = ["หอผู้ป่วย", "10/2568", "11/2568", "รวมปี (%)"];
  const result = {
    kind: "productivity-fiscal",
    title: reportCatalog["productivity-fiscal"][0],
    period: "ปีงบประมาณ 2569",
    scope: "ทุกหอที่มีสิทธิ์",
    statusText: "สถานะข้อมูล: ทั้งหมด",
    filters: { kind: "productivity-fiscal", year: 2569 },
    columns,
    rows: [["หอพิเศษ 28", 171.43, 0, 112.5]],
    channels: {
      print: { columns, rows: [["หอพิเศษ 28", 107.14, 0, 80.36]] },
      excel: { columns, rows: [["หอพิเศษ 28", 107.14, 0, 80.36]] },
    },
    has_data: true,
  };
  assert.equal(reportColumnLabel("10/2568"), "ต.ค. 68");
  assert.equal(displayedReportCell(112.5, "รวมปี (%)", "productivity-fiscal"), "112.50");
  assert.equal(reportFilename(result), "ผลผลิตทางการพยาบาลรายปีงบประมาณ (Productivity รอบปี)_ปีงบ2569.xml");
  assert.equal(reportForChannel(result, "print").rows[0][3], 80.36);
  const xml = spreadsheetXML(reportForChannel(result, "excel"));
  assert.match(xml, /ผลผลิตทางการพยาบาลรายปีงบประมาณ \(Productivity รอบปี\)/);
  assert.match(xml, /ต\.ค\. 68/);
  assert.match(xml, /ss:StyleID="EvenNum2"><Data ss:Type="Number">80\.36<\/Data>/);
  assert.doesNotMatch(xml, /112\.5/);
});

test("รายงาน refer จัดรูปแบบชม. ภาระงานส่งต่อเพิ่มทศนิยม 2 ตำแหน่งและส่งออก Excel XML ถูกต้อง", () => {
  assert.deepEqual(reportCatalog.refer, ["สรุปการส่งต่อผู้ป่วยแยกประเภทและภาระงาน (Refer)", "range"]);
  const columns = [
    "หอผู้ป่วย", "ช่วงข้อมูล",
    "ไปเอง PT", "รถ รพ. PT", "ใส่ท่อ (วิกฤต) PT", "ยังไม่จำแนก PT", "รวมส่งต่อ PT",
    "ไปเอง NB", "รถ รพ. NB", "ใส่ท่อ (วิกฤต) NB", "ยังไม่จำแนก NB", "รวมส่งต่อ NB",
    "ชม. ภาระงานส่งต่อเพิ่ม",
  ];
  const result = {
    kind: "refer",
    title: reportCatalog.refer[0],
    period: "ตุลาคม 2569 - พฤศจิกายน 2569",
    scope: "ทุกหอที่มีสิทธิ์",
    statusText: "สถานะข้อมูล: ทั้งหมด",
    filters: { kind: "refer", month: "2026-10", through: "2026-11" },
    columns,
    rows: [
      ["หอสมมติ ก", "2026-10", 1, 2, 0, 3, 6, 0, 1, 0, 0, 1, 3],
      ["หอสมมติ ก", "2026-11", 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 7.5],
      ["หอสมมติ ก", "รวม", 1, 2, 1, 3, 7, 0, 1, 0, 0, 1, 10.5],
    ],
    has_data: true,
  };
  assert.equal(reportHasData(result), true);
  assert.equal(displayedReportCell(6, "รวมส่งต่อ PT", "refer"), "6");
  assert.equal(displayedReportCell(3, "ชม. ภาระงานส่งต่อเพิ่ม", "refer"), "3.00");
  assert.equal(displayedReportCell(0, "ชม. ภาระงานส่งต่อเพิ่ม", "refer"), "0.00");
  assert.equal(displayedReportCell(7.5, "ชม. ภาระงานส่งต่อเพิ่ม", "refer"), "7.50");
  assert.equal(displayedReportCell("2026-10", "ช่วงข้อมูล", "refer"), "ตุลาคม 2569");
  assert.equal(displayedReportCell("2026-11-02", "ช่วงข้อมูล", "refer"), "2 พ.ย. 2569");
  assert.equal(reportFilename(result), "สรุปการส่งต่อผู้ป่วยแยกประเภทและภาระงาน (Refer)_10-2569_ถึง_11-2569.xml");

  const xml = spreadsheetXML(result);
  assert.match(xml, /สรุปการส่งต่อผู้ป่วยแยกประเภทและภาระงาน \(Refer\)/);
  assert.match(xml, /ตุลาคม 2569/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum0"><Data ss:Type="Number">6<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum2"><Data ss:Type="Number">3<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="OddNum2"><Data ss:Type="Number">7\.5<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="SubtotalNum2"><Data ss:Type="Number">10\.5<\/Data><\/Cell>/);
});

test("Excel XML กำหนดความกว้างคอลัมน์ครบถ้วนและรองรับข้อมูลเวรไม่ครบใน occupancy", () => {
  const columns = ["หอผู้ป่วย", "2026-10", "2026-11", "เฉลี่ยปี (%)", "เฉลี่ยปีก่อน (%)"];
  const rows = [
    ["หอผู้ป่วยอายุรกรรมชาย 1", 82.5, "320/19710 เวร", 81.25, 79.1],
    ["รวมทุกหอที่มีสิทธิ์", 82.5, "320/19710 เวร", 81.25, 79.1],
  ];
  const xml = spreadsheetXML({
    kind: "occupancy",
    title: "อัตราการครองเตียง",
    period: "ปีงบประมาณ 2570",
    scope: "ทุกหอที่มีสิทธิ์",
    statusText: "สถานะข้อมูล: ทั้งหมด",
    columns,
    rows,
  });
  const colWidths = [...xml.matchAll(/<Column ss:AutoFitWidth="0" ss:Width="(\d+)"\/>/g)].map(m => Number(m[1]));
  assert.equal(colWidths.length, columns.length);
  assert.ok(colWidths[0] >= 135 && colWidths[0] <= 220, `ward width ${colWidths[0]}`);
  assert.ok(colWidths[2] >= Math.ceil(estimateThaiTextWidth("320/19710 เวร")) + 12, `incomplete shift width ${colWidths[2]}`);
  assert.match(xml, /<Cell ss:StyleID="EvenIncomplete"><Data ss:Type="String">320\/19710 เวร<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="TotalIncomplete"><Data ss:Type="String">320\/19710 เวร<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="TotalNum2"><Data ss:Type="Number">82\.5<\/Data><\/Cell>/);
});

test("Excel XML มีโครงสร้างหัวรายงาน แถวคั่น หัวตาราง สลับสี สรุป และหมายเหตุท้ายตาราง", () => {
  const result = {
    kind: "monthly",
    title: "รายงานประจำเดือน",
    period: "พฤศจิกายน 2569",
    scope: "ทุกหอที่มีสิทธิ์",
    statusText: "สถานะข้อมูล: ทั้งหมด",
    columns: ["หอผู้ป่วย", "เฉลี่ยนอน PT", "เตียง"],
    rows: [
      ["หอ ก", 12.345, 20],
      ["หอ ข", 8.5, 15],
      ["รวมหอกลุ่มอายุรกรรม", 10.423, 35],
      ["รวมทุกหอที่มีสิทธิ์", 10.423, 35],
    ],
  };
  const xml = spreadsheetXML(result);
  assert.match(xml, /xmlns:o="urn:schemas-microsoft-com:office:office"/);
  assert.match(xml, /xmlns:x="urn:schemas-microsoft-com:office:excel"/);
  assert.match(xml, /<Row ss:Height="26"><Cell ss:StyleID="ReportTitle" ss:MergeAcross="2"><Data ss:Type="String">รายงานประจำเดือน<\/Data><\/Cell><\/Row>/);
  assert.match(xml, /<Row ss:Height="20"><Cell ss:StyleID="ReportOrg" ss:MergeAcross="2"><Data ss:Type="String">โรงพยาบาลอากาศอำนวย<\/Data><\/Cell><\/Row>/);
  assert.match(xml, /<Row ss:Height="8"><Cell ss:StyleID="Spacer"><Data ss:Type="String"><\/Data><\/Cell><\/Row>/);
  assert.match(xml, /<Cell ss:StyleID="HeaderLeft"><Data ss:Type="String">หอผู้ป่วย<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="HeaderCenter"><Data ss:Type="String">เตียง<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="EvenNum3"><Data ss:Type="Number">12\.345<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="OddNum3"><Data ss:Type="Number">8\.5<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="SubtotalNum3"><Data ss:Type="Number">10\.423<\/Data><\/Cell>/);
  assert.match(xml, /<Cell ss:StyleID="TotalNum0"><Data ss:Type="Number">35<\/Data><\/Cell>/);
  assert.match(xml, /ss:LineStyle="Double" ss:Weight="3" ss:Color="#126D69"/);
  assert.doesNotMatch(xml, /ss:ExpandedColumnCount|ss:ExpandedRowCount/);
  assert.doesNotMatch(xml, /<Cell\/>/);
});

test("estimateThaiTextWidth ไม่นับสระและวรรณยุกต์บน-ล่างเกินความกว้างจริง", () => {
  const plain = estimateThaiTextWidth("กขค");
  const combined = estimateThaiTextWidth("ก่ข้คีุ๊");
  assert.equal(combined, plain);
  assert.ok(estimateThaiTextWidth("หอผู้ป่วยอายุรกรรมหญิง") > estimateThaiTextWidth("หอ ก"));
});

test("Excel XML ตั้งค่า Print_Titles, Landscape A4, FitWidth, FreezePanes และเรียงลำดับแท็กใน Style ถูกต้อง", () => {
  const dailyAllXml = spreadsheetXML({
    kind: "daily-all",
    title: "รายงานประจำวันรวมทุกตึก",
    period: "19 พฤศจิกายน 2569",
    scope: "ทุกหอที่มีสิทธิ์",
    statusText: "สถานะข้อมูล: ทั้งหมด",
    columns: ["หอผู้ป่วย", "เวร", "คงเหลือ PT", "คงเหลือ NB", "รับใหม่", "จำหน่าย"],
    rows: [["หอ ก", "ดึก", 10, 2, 1, 0]],
  });
  assert.match(dailyAllXml, /<Names><NamedRange ss:Name="Print_Titles" ss:RefersTo="='รายงาน'!R1:R9"\/><\/Names>/);
  assert.match(dailyAllXml, /<Layout x:Orientation="Landscape"\/>/);
  assert.match(dailyAllXml, /<PaperSizeIndex>9<\/PaperSizeIndex>/);
  assert.match(dailyAllXml, /<FitWidth>1<\/FitWidth>/);
  assert.match(dailyAllXml, /<FitHeight>0<\/FitHeight>/);
  assert.match(dailyAllXml, /<FreezePanes\/><FrozenNoSplit\/><SplitHorizontal>9<\/SplitHorizontal><TopRowBottomPane>9<\/TopRowBottomPane><SplitVertical>1<\/SplitVertical><LeftColumnRightPane>1<\/LeftColumnRightPane><ActivePane>0<\/ActivePane>/);
  assert.match(dailyAllXml, /<Cell ss:StyleID="SignLine" ss:MergeAcross="4"><Data ss:Type="String"><\/Data><\/Cell>/);

  const order = ["Alignment", "Borders", "Font", "Interior", "NumberFormat", "Protection"];
  const styleBlocks = [...dailyAllXml.matchAll(/<Style ss:ID="[^"]+">([\s\S]*?)<\/Style>/g)];
  assert.ok(styleBlocks.length > 0);
  for (const [, body] of styleBlocks) {
    const tags = [...body.matchAll(/<(Alignment|Borders|Font|Interior|NumberFormat|Protection)\b/g)].map(m => m[1]);
    for (let i = 1; i < tags.length; i++) {
      assert.ok(order.indexOf(tags[i]) > order.indexOf(tags[i - 1]), `out-of-order style tags: ${tags.join(",")}`);
    }
  }
});
