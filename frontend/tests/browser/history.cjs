const { browserOptions } = require('./browser-options.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const out=process.env.UI_TEST_OUT||path.resolve(__dirname,'../../../docs/screenshots/phase-4');fs.mkdirSync(out,{recursive:true});
// TODO: เชื่อม API — only synthetic counts/accounts. Every service request is intercepted.
const shifts=[{id:11,legacy_shift_id:1,display_order:1,display_name:'ดึก',is_active:true},{id:22,legacy_shift_id:2,display_order:2,display_name:'เช้า',is_active:true},{id:73,legacy_shift_id:3,display_order:3,display_name:'บ่าย',is_active:true}];
const wards=[{id:'example-a',name:'หอผู้ป่วยตัวอย่าง ก',code:'A',can_write:true},{id:'example-b',name:'หอผู้ป่วยตัวอย่าง ข',code:'B',can_write:true}];
const zero=Object.fromEntries(['pt','nb'].flatMap(g=>['on','in','move','home','move_b','send','dead','non_voluntary','ad'].map(k=>[g+'_'+k,0])));
const make=(id,ward,date,shift,status='unconfirmed')=>({...zero,...Object.fromEntries([1,2,3,4,5].map(i=>['patient_type'+i,i===1?18:0])),...Object.fromEntries(['hn','rn','tn','pn','aid'].map(s=>['em_'+s,1])),id,ward_id:ward,service_date:date,shift_type_id:shift,status,version:7,pt_on:17,pt_in:3,pt_home:2,nb_on:1,amount_bed:30,specialties:[],created_at:date+'T01:00:00Z',updated_at:date+'T03:00:00Z'});
const baseRows=()=>[make('example-confirmed','example-a','2026-11-19',11,'confirmed'),make('example-recent','example-b','2026-11-18',22),make('example-old','example-b','2026-10-31',73)];
let pool=baseRows(),admin=true,reader=false,listFail=false,catalogFail=false,failWrite=false,slow=false;
const reads=[],writes=[],errors=[],checks=[],sizes=[];
(async()=>{const browser=await chromium.launch({headless:true,...browserOptions});try{
 const context=await browser.newContext({viewport:{width:1440,height:1000},locale:'th-TH',timezoneId:'Asia/Bangkok',reducedMotion:'reduce'});
 await context.addInitScript(()=>{const Original=Date,fixed=Original.parse('2026-11-19T03:00:00Z');window.Date=new Proxy(Original,{construct(target,args){return Reflect.construct(target,args.length?args:[fixed]);},apply(){return new Original(fixed).toString();},get(target,name){return name==='now'?()=>fixed:Reflect.get(target,name);}});});
 await context.route('**/api/v1/**',async route=>{const req=route.request(),u=new URL(req.url()),p=u.pathname.slice(7),method=req.method();let body,status=200;
 if(method==='GET')reads.push(p+u.search);else writes.push({path:p,method,body:req.postDataJSON(),csrf:req.headers()['x-csrf-token']});
 if(/^\/entries\/[^/]+\/events$/.test(p))body=[];
  else if(p==='/auth/me')body={id:'example-user',username:'บัญชีตัวอย่าง',is_admin:admin,is_active:true};
 else if(p==='/auth/csrf')body={csrf_token:'synthetic-csrf'};
 else if(p==='/wards')body=wards.map(w=>({...w,can_write:!reader}));
 else if(p==='/shifts')body=shifts;
 else if(p==='/entries/pending-count')body={count:pool.filter(r=>r.status==='unconfirmed').length};
 else if(p==='/entries/status-counts'){
  const q=u.searchParams;
  const rows=pool.filter(r=>(!q.get('ward_id')||r.ward_id===q.get('ward_id'))&&
    (!q.get('date_from')||r.service_date>=q.get('date_from'))&&(!q.get('date_to')||r.service_date<=q.get('date_to')));
  const confirmed=rows.filter(r=>r.status==='confirmed').length;
  body={all:rows.length,confirmed,unconfirmed:rows.length-confirmed};
 }
 else if(p==='/entries'){
  if(slow)await new Promise(r=>setTimeout(r,350));
  let data=pool.filter(r=>(!u.searchParams.get('ward_id')||r.ward_id===u.searchParams.get('ward_id'))&&(!u.searchParams.get('status')||r.status===u.searchParams.get('status'))&&(!u.searchParams.get('date_from')||r.service_date>=u.searchParams.get('date_from'))&&(!u.searchParams.get('date_to')||r.service_date<=u.searchParams.get('date_to')));
  body=data.slice(Number(u.searchParams.get('offset')||0),Number(u.searchParams.get('offset')||0)+Number(u.searchParams.get('limit')||51));
  if(listFail){status=503;body={detail:'synthetic_failure'};}
 }else if(p==='/entry-form'){
  const row=pool.find(r=>r.ward_id===u.searchParams.get('ward_id')&&r.service_date===u.searchParams.get('service_date')&&String(r.shift_type_id)===u.searchParams.get('shift_type_id'));
  body={entry:row||null,pt_on:99,nb_on:0,amount_bed:40,source_date:null,source_shift_id:null,pressure:null,readmission:{readmit_count:1,discharge_count:30}};
 }else if(/^\/entries\/[^/]+\/(confirm|return)$/.test(p)){
  const id=p.split('/')[2],row=pool.find(r=>r.id===id);
  if(failWrite){row.version++;status=409;body={detail:'entry_state_or_version_conflict'};}
  else{row.status=p.endsWith('/confirm')?'confirmed':'unconfirmed';row.version++;body=row;}
 }else{status=404;body={detail:'synthetic_unhandled'};}
 if(catalogFail&&['/wards','/shifts'].includes(p)){status=503;body={detail:'synthetic_catalog_failure'};}
 await route.fulfill({status,contentType:'application/json',body:JSON.stringify(body)});
 });
 const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
 const load=async url=>{await page.goto('http://localhost:3000'+url);await page.locator('.history-filters').waitFor();await page.waitForTimeout(80);};
 const ready=()=>page.locator('.history-results .ui-data-table').first().waitFor();
 await load('/history');await ready();assert.match(await page.getByRole('button',{name:/^เลือกช่วงวันที่:/}).innerText(),/1 พ.ย. 2569/);
 let query=new URLSearchParams(reads.filter(r=>r.startsWith('/entries?')).at(-1).split('?')[1]);assert.equal(query.get('date_from'),'2026-11-01');assert.equal(query.get('limit'),'51');assert.equal(query.get('date_to'),'2026-11-30');checks.push('automatic calendar month');
 for(const width of [360,768,1024,1280,1440]){await page.setViewportSize({width,height:1000});await page.evaluate(()=>scrollTo(0,0));await page.waitForTimeout(100);const m=await page.evaluate(()=>({page:'history',width:innerWidth,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));assert.equal(m.client,m.scroll);sizes.push(m);
 assert.equal(await page.locator('.history-filters .ui-chips').isVisible(), width < 768, 'show applied filters only when fields are collapsed');
 if(width >= 1280){
  const fields = await page.locator('.history-filters .ui-filter-fields > .ui-field').evaluateAll(nodes =>
   nodes.map(node => node.getBoundingClientRect().top));
  assert.equal(fields.length,4);
  assert.equal(new Set(fields).size,1,'all four filters share one row on desktop');
  const range = await page.locator('.history-filters .ui-range-summary span').first().evaluate(node =>
   node.getBoundingClientRect().height / parseFloat(getComputedStyle(node).lineHeight));
  assert.ok(range <= 1.1,'calendar month fits on one line');
 }
 await page.screenshot({path:path.join(out,'history-'+width+'.png')});}
 await page.getByText("ค้างยืนยันก่อนเดือนนี้ 1 รายการ",{exact:true}).waitFor();
 const backlogResponse = page.waitForResponse(r => r.url().includes("/api/v1/entries?") && r.url().includes("date_to=2026-10-31"));
 await page.getByRole("button",{name:"ดูรายการค้างก่อนเดือนนี้"}).click();
 await page.waitForURL(/date_to=2026-10-31/);await backlogResponse;await ready();
 await page.locator(".history-date-group").first().waitFor();assert.equal(await page.locator(".history-date-group").count(),1);checks.push("backlog opens only prior months");
 await load('/history?status=unconfirmed');await ready();query=new URLSearchParams(reads.filter(r=>r.startsWith('/entries?')).at(-1).split('?')[1]);assert.equal(query.has('date_from'),false);assert.equal(query.has('date_to'),false);assert.equal(query.get('status'),'unconfirmed');assert.equal(await page.locator('.history-date-group').count(),2);checks.push('pending auto-load remains all dates and grouped without reordering');
 for(const width of [360,768,1024,1280,1440]){await page.setViewportSize({width,height:1000});await page.evaluate(()=>scrollTo(0,0));await page.waitForTimeout(100);const m=await page.evaluate(()=>({page:'pending',width:innerWidth,client:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));assert.equal(m.client,m.scroll);sizes.push(m);await page.screenshot({path:path.join(out,'pending-'+width+'.png')});}
 const edit=page.locator('.history-row-actions a[href*="date=2026-10-31"]');const href=await edit.getAttribute('href');assert.deepEqual(Object.fromEntries(new URL(href,'http://localhost').searchParams),{ward:'example-b',date:'2026-10-31',shift:'73'});
 await edit.click();await page.waitForURL('**/entries?*');await page.locator('input[name=amount_bed]').waitFor({state:'attached'});assert.equal(await page.locator('input[name=pt_on]').inputValue(),'17');assert.equal(await page.locator('.daily-entry-form input[inputmode=numeric][name]').count(),59);await page.locator('.entry-context-form select').locator('option[value="example-b"]').waitFor({state:'attached'});assert.equal(await page.locator('.entry-context-form select').inputValue(),'example-b');assert.match(await page.locator('.entry-heading-label').innerText(),/หอผู้ป่วยตัวอย่าง ข · เวรบ่าย/);assert.match(reads.filter(r=>r.startsWith('/entry-form?')).at(-1),/service_date=2026-10-31&shift_type_id=73/);await page.screenshot({path:path.join(out,'edit-form-1440.png')});checks.push('edit opens actual phase-3 form with non-default ward/old date/primary shift 73 and existing values');
 await load('/history?status=unconfirmed');await ready();await page.setViewportSize({width:360,height:1000});await page.getByRole('button',{name:'ตาราง',exact:true}).click();assert.equal(await page.locator('.history-results .ui-record-card').count(),0);assert.equal(await page.locator('.history-results table').count(),2);await page.getByRole('button',{name:'การ์ด',exact:true}).click();assert.equal(await page.locator('.history-results .ui-record-card').count(),2);checks.push('one mobile view toggle controls all date groups');
 await page.getByRole('button',{name:/^ตัวกรอง/}).click();const sheet=page.getByRole('dialog',{name:'ตัวกรองข้อมูล',exact:true});await sheet.waitFor();assert.equal(await page.evaluate(()=>document.body.style.overflow),'hidden');await page.keyboard.press('Escape');await sheet.waitFor({state:'hidden'});assert.equal(await page.evaluate(()=>document.body.style.overflow),'');
 await page.getByRole('button',{name:/^ตัวกรอง/}).click();await page.setViewportSize({width:768,height:1000});await sheet.waitFor({state:'hidden'});await page.setViewportSize({width:360,height:1000});assert.equal(await sheet.isVisible(),false);checks.push('filter bottom sheet Escape/scroll-lock/resize close');
 await page.getByRole('button',{name:/^ตัวกรอง/}).click();await sheet.getByRole('button',{name:/^เลือกช่วงวันที่:/}).click();const range=page.getByRole('dialog',{name:'เลือกช่วงวันที่',exact:true});const readsBeforeInvalid=reads.filter(r=>r.startsWith('/entries?')).length;await range.getByRole('textbox',{name:'ตั้งแต่วันที่',exact:true}).fill('ผิดรูปแบบ');await range.getByRole('textbox',{name:'ตั้งแต่วันที่',exact:true}).press('Tab');await range.getByRole('button',{name:'เสร็จสิ้น',exact:true}).click();assert.equal(await range.isVisible(),true);assert.equal(reads.filter(r=>r.startsWith('/entries?')).length,readsBeforeInvalid);await page.keyboard.press('Escape');await range.waitFor({state:'hidden'});await Promise.all([
   page.waitForResponse(r=>r.url().includes('/api/v1/entries?')),
   sheet.getByRole('button',{name:'ค้นหารายการ',exact:true}).click()
 ]);await ready();await page.getByRole('button',{name:/^ตัวกรอง/}).click();await sheet.getByRole('button',{name:/^เลือกช่วงวันที่:/}).click();checks.push('invalid range text stays in picker; cancel does not block valid search');await range.getByRole('button',{name:'7 วันล่าสุด',exact:true}).click();await range.getByRole('button',{name:'เสร็จสิ้น',exact:true}).click();await sheet.getByLabel('สถานะข้อมูล',{exact:true}).selectOption('confirmed');await Promise.all([
   page.waitForResponse(r=>r.url().includes('/api/v1/entries?')),
   sheet.getByRole('button',{name:'ค้นหารายการ',exact:true}).click()
 ]);await ready();query=new URLSearchParams(reads.filter(r=>r.startsWith('/entries?')).at(-1).split('?')[1]);assert.equal(query.get('date_from'),'2026-11-13');assert.equal(query.get('date_to'),'2026-11-19');assert.equal(query.get('status'),'confirmed');assert.equal(new URL(page.url()).searchParams.get('status'),'confirmed');assert.equal(await page.locator('.shell-sidebar a[aria-current=page]').getAttribute('href'),'/history');checks.push('Buddhist range preset sends ISO, filters sync query and active menu');
 await page.setViewportSize({width:1440,height:1000});await page.getByRole('button',{name:'ตรวจสอบ',exact:true}).click();const detail=page.getByRole('dialog',{name:'ตรวจสอบข้อมูลประจำวัน',exact:true});await detail.waitFor();await page.screenshot({path:path.join(out,'detail-1440.png')});await detail.getByRole('button',{name:'ส่งกลับแก้ไข',exact:true}).click();const ret=page.getByRole('dialog',{name:'ส่งกลับแก้ไข',exact:true});await ret.getByRole('textbox',{name:/เหตุผล/}).fill('   ');await ret.getByRole('button',{name:'ส่งกลับให้แก้ไข',exact:true}).click();assert.equal(writes.length,0);await ret.getByText('กรุณาระบุเหตุผลที่ส่งกลับแก้ไข',{exact:true}).waitFor();await ret.getByRole('textbox',{name:/เหตุผล/}).fill('  เหตุผลทดสอบสมมติ  ');failWrite=true;await ret.getByRole('button',{name:'ส่งกลับให้แก้ไข',exact:true}).click();await ret.getByRole('alert').waitFor();assert.equal(await ret.getByRole('textbox',{name:/เหตุผล/}).inputValue(),'  เหตุผลทดสอบสมมติ  ');assert.deepEqual(writes.at(-1).body,{expected_version:7,reason:'เหตุผลทดสอบสมมติ'});failWrite=false;await ret.getByRole('button',{name:'โหลดรายการล่าสุด',exact:true}).click();await ready();checks.push('return requires trimmed reason, conflict retains it, manual refresh sends no retry write');
 await page.getByRole('button',{name:'ตรวจสอบ',exact:true}).click();await detail.getByRole('button',{name:'ส่งกลับแก้ไข',exact:true}).click();await ret.getByRole('textbox',{name:/เหตุผล/}).fill('  ส่งกลับตัวอย่าง  ');await ret.getByRole('button',{name:'ส่งกลับให้แก้ไข',exact:true}).click();await page.getByText('ส่งกลับให้หอผู้ป่วยแก้ไขแล้ว',{exact:true}).waitFor();await ret.waitFor({state:'hidden'});assert.deepEqual(writes.at(-1).body,{expected_version:8,reason:'ส่งกลับตัวอย่าง'});assert.equal(writes.at(-1).csrf,'synthetic-csrf');checks.push('admin return keeps POST/version/reason/CSRF contract');
 admin=false;reader=true;pool=baseRows();await load('/history?status=unconfirmed');await ready();assert.equal(await page.locator('.history-row-actions a').filter({hasText:'แก้ไข'}).count(),0);await page.getByRole('button',{name:'ตรวจสอบ',exact:true}).first().click();assert.equal(await detail.getByRole('button',{name:'ยืนยันข้อมูล',exact:true}).count(),0);assert.equal(await detail.getByRole('button',{name:'ส่งกลับแก้ไข',exact:true}).count(),0);await detail.getByRole('button',{name:'ปิดหน้าต่าง',exact:true}).click();checks.push('reader only views; no edit/confirm/return controls');
 reader=false;await load('/history?status=unconfirmed');await ready();await page.getByRole('button',{name:'ตรวจสอบ',exact:true}).first().click();await detail.getByRole('button',{name:'ยืนยันข้อมูล',exact:true}).click();const confirm=page.getByRole('dialog',{name:'ยืนยันข้อมูลรายการนี้',exact:true});await confirm.getByRole('button',{name:'ยกเลิก',exact:true}).click();await confirm.waitFor({state:'hidden'});assert.equal(await detail.isVisible(),true);await detail.getByRole('button',{name:'ยืนยันข้อมูล',exact:true}).click();await confirm.getByRole('button',{name:'ยืนยันและล็อกข้อมูล',exact:true}).click();await page.getByText('ยืนยันการส่งข้อมูลแล้ว',{exact:true}).waitFor();await ready();assert.equal(await page.locator('.history-row-actions a').count(),1);assert.equal(await page.locator('.shell-sidebar .shell-count').innerText(),'1');checks.push('ward writer can confirm, cancel preserves detail, badge refreshes');
 pool=Array.from({length:51},(_,i)=>make('page-'+i,wards[i%2].id,'2026-11-'+String(19-Math.floor(i/6)).padStart(2,'0'),shifts[i%3].id));await load('/history?status=unconfirmed');await ready();// The status counter covers both pages. The table below must still show only 50.
 await page.getByRole('button',{name:'ทั้งหมด ('+pool.length+')',exact:true}).waitFor();
 assert.equal(await page.locator('.history-row-actions a').count(),50);await page.getByRole('button',{name:'ถัดไป',exact:true}).click();await ready();assert.equal(await page.locator('.history-row-actions a').count(),1);query=new URLSearchParams(reads.filter(r=>r.startsWith('/entries?')).at(-1).split('?')[1]);assert.equal(query.get('offset'),'50');assert.equal(query.get('limit'),'51');await page.getByRole('button',{name:'ตรวจสอบ',exact:true}).click();await detail.getByRole('button',{name:'ยืนยันข้อมูล',exact:true}).click();await confirm.getByRole('button',{name:'ยืนยันและล็อกข้อมูล',exact:true}).click();await page.getByText('ยืนยันการส่งข้อมูลแล้ว',{exact:true}).waitFor();await ready();query=new URLSearchParams(reads.filter(r=>r.startsWith('/entries?')).at(-1).split('?')[1]);assert.equal(query.get('offset'),'0');assert.equal(await page.locator('.history-row-actions a').count(),50);checks.push('51 lookahead/50 visible, offset paging and last-row fallback retained');
 listFail=true;await load('/history?status=unconfirmed');await page.getByRole('heading',{name:'ค้นหาหรือปรับสถานะข้อมูลไม่สำเร็จ',exact:true}).waitFor();listFail=false;await page.locator('.history-results-section').getByRole('button',{name:'ลองใหม่',exact:true}).click();await ready();checks.push('read error has retry and retains pending filter');
 pool=[];await load('/history?status=unconfirmed');await page.getByRole('heading',{name:'ไม่มีรายการรอยืนยัน',exact:true}).waitFor();assert.equal(await page.locator('.shell-sidebar .shell-count').count(),0);checks.push('positive empty state and zero badge hidden');
 slow=true;pool=baseRows();await load('/history?status=unconfirmed');await page.getByRole('status',{name:'กำลังโหลดรายการข้อมูล',exact:true}).waitFor();await ready();slow=false;checks.push('loading skeleton before results');
 catalogFail=true;await load('/history?status=unconfirmed');await page.getByRole('heading',{name:'โหลดรายชื่อหอผู้ป่วยหรือเวรไม่สำเร็จ',exact:true}).waitFor();assert.equal(await page.locator('.history-row-actions').count(),0);catalogFail=false;await page.getByRole('alert').filter({hasText:'โหลดรายชื่อหอผู้ป่วยหรือเวรไม่สำเร็จ'}).getByRole('button',{name:'ลองใหม่',exact:true}).click();await ready();checks.push('catalog failure hides actions until successful retry');
 assert.equal(reads.some(r=>new URLSearchParams(r.split('?')[1]).get('status')==='unrecorded'),false);assert.equal(errors.length,0,errors.join('\n'));
 fs.writeFileSync(path.join(out,'browser-qa.json'),JSON.stringify({passed:true,checks,sizes,reads:[...new Set(reads)],writes,errors},null,2));console.log(JSON.stringify({passed:true,checks,sizes,errors}));await context.close();
 }finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
