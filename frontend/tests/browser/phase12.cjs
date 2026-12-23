// Run after daily-workflow and daily-readback, on their disposable database.
const assert = require('node:assert/strict');
const { randomBytes } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const { browserOptions, widths } = require('./browser-options.cjs');

const pointer = JSON.parse(fs.readFileSync(path.join(os.tmpdir(), 'inpatient-phase3-test-pointer.json')));
const config = JSON.parse(fs.readFileSync(pointer.config));
const base = process.env.UI_BASE_URL || 'http://localhost:3000';
assert.equal(new URL(config.origin).hostname, '127.0.0.1');
assert.ok(['localhost', '127.0.0.1'].includes(new URL(base).hostname));
const ward = config.wards['10'].id;
const indicators = '/indicators?ward=' + ward + '&date=2028-02-29&month=2028-02';
const suffix = randomBytes(4).toString('hex');

async function run(browser) {
  const context = await browser.newContext({
    viewport: {width: 1440, height: 1000}, locale: 'th-TH', timezoneId: 'Asia/Bangkok', reducedMotion: 'reduce'
  });
  const errors = [];
  await context.route('**/api/v1/**', async route => {
    const u = new URL(route.request().url());
    const response = await route.fetch({url: config.origin + u.pathname + u.search});
    await route.fulfill({response});
  });
  const page = await context.newPage();
  page.on('pageerror', err => errors.push(err.name));
  const button = name => page.getByRole('button', {name, exact: true});
  const request = async (method, endpoint, status, action) => {
    const [response] = await Promise.all([
      page.waitForResponse(r => r.url().endsWith('/api/v1' + endpoint) && r.request().method() === method),
      action()
    ]);
    assert.equal(response.status(), status, endpoint);
  };
  const open = async (route, selector) => {
    await page.goto(base + route);
    await page.locator(selector).first().waitFor();
  };
  let count = 0;
  async function measure(label) {
    for (const width of widths) {
      await page.setViewportSize({width, height: 900});
      await button('ขนาดปกติ').click();
      for (const level of [100, 112.5, 125]) {
        if (level !== 100) await button('เพิ่มขนาดตัวอักษร').click();
        await page.waitForFunction(n => document.documentElement.dataset.textSize === String(n), level);
        const size = await page.evaluate(async () => {
          await document.fonts.ready;
          const thai = await document.fonts.load('400 16px Sarabun', 'ผู้ป่วย');
          return [innerWidth, document.documentElement.scrollWidth, document.documentElement.lang,
            thai.length > 0 && thai.every(font => font.status === 'loaded')];
        });
        assert.deepEqual(size, [width, width, 'th', true], label + ' ' + width + '/' + level);
        count++;
      }
    }
    await button('ขนาดปกติ').click();
    console.log('PASS', label, count);
  }
  const login = async () => {
    await open('/login', '.login-panel');
    await page.locator('[autocomplete=username]').fill(config.credentials.admin.username);
    await page.locator('[autocomplete=current-password]').fill(config.credentials.admin.password);
    await button('เข้าสู่ระบบ').click();
    await page.waitForURL(base + '/entries');
  };
  await login();
  await open('/users', '.users-page .ui-table tbody tr');
  await measure('users');
  await button('เพิ่มผู้ใช้ใหม่').click();
  const user = page.locator('#create-user-form');
  const username = 'qa_' + suffix;
  await user.getByLabel(/^ชื่อบัญชี/).fill(username);
  const password = 'Q!' + randomBytes(18).toString('hex');
  for (const input of await user.locator('[autocomplete=new-password]').all()) await input.fill(password);
  await user.getByLabel(/^บทบาทระดับระบบ/).selectOption('auditor');
  await request('POST', '/admin/users', 201, () => button('สร้างบัญชีผู้ใช้').click());
  await page.reload();
  await page.getByLabel(/^ค้นหาบัญชี/).fill(username);
  await page.locator('.users-page tbody').getByText(username, {exact: true}).waitFor();
  console.log('PASS created and reloaded user');

  await open('/admin/master', '.master-page tbody tr');
  for (const name of ['ประเภทเวร', 'ความจุเตียงมาตรฐาน', 'หอผู้ป่วย']) {
    await page.getByRole('tab', {name, exact: true}).click();
    await page.locator('.master-panel:visible').waitFor();
    await measure(name);
  }
  await button('เพิ่มหอผู้ป่วยใหม่').click();
  const form = page.locator('#master-create-ward-form');
  const code = 'QA' + suffix.toUpperCase();
  await form.getByLabel(/^รหัสหอผู้ป่วย/).fill(code);
  await form.getByLabel(/^ชื่อเต็มหอผู้ป่วย/).fill('หอทดสอบ ' + suffix);
  await request('POST', '/wards', 201, () => button('บันทึกหอผู้ป่วย').click());
  await page.reload();
  await page.getByLabel(/^ค้นหาหอผู้ป่วย/).fill(code);
  await page.locator('.master-page tbody').getByText(code, {exact: true}).waitFor();
  console.log('PASS created and reloaded ward');

  await open(indicators, '.indicator-panel .ui-number');
  const dailySave = button('บันทึกข้อมูลรายวัน');
  await page.getByText('ยังไม่พบเวรบ่ายที่บันทึกไว้', {exact: true}).waitFor();
  assert.ok(await dailySave.isDisabled());
  const status = await page.evaluate(async entry => {
    const csrf = await (await fetch('/api/v1/auth/csrf')).json();
    const response = await fetch('/api/v1/entries', {
      method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': csrf.csrf_token},
      body: JSON.stringify(entry)
    });
    return response.status;
  }, {ward_id: ward, service_date: '2028-02-29', shift_type_id: config.shifts[3], amount_bed: 10});
  assert.equal(status, 201);
  await page.reload();
  await page.getByText('เวรบ่ายรอยืนยัน', {exact: true}).waitFor();
  const cases = [
    ['daily', '/pressure/' + ward + '/2028-02-29', ['2', '47']],
    ['monthly', '/readmission/' + ward + '/2028-02-01', ['3', '80']]
  ];
  for (const [id, endpoint, values] of cases) {
    const panel = page.locator('#indicator-panel-' + id);
    for (const [i, value] of values.entries()) await panel.locator('.ui-number').nth(i).fill(value);
    await request('PUT', '/indicators' + endpoint, 204,
      () => panel.getByRole('button', {name: /^บันทึกข้อมูล/}).click());
  }
  await page.reload();
  for (const [id, , values] of cases) {
    const inputs = page.locator('#indicator-panel-' + id + ' .ui-number');
    await inputs.first().waitFor();
    assert.deepEqual(await inputs.evaluateAll(fields => fields.map(f => f.value)), values);
  }
  assert.match(await page.locator('#indicator-panel-daily').getByRole('textbox', {name: /^วันที่/}).inputValue(), /29\/02\/2571/);
  console.log('PASS indicators on leap day');
  await page.locator('.shell-user:visible summary').first().click();
  await request('POST', '/auth/logout', 204, () => button('ออกจากระบบ').click());
  await page.waitForURL(base + '/login');
  assert.equal(await page.evaluate(async () => (await fetch('/api/v1/auth/me')).status), 401);
  await open('/maintenance', '.maintenance-panel');
  await measure('maintenance');
  assert.deepEqual(errors, []);
  await context.close();
  console.log('PASS logout, session invalidated and no page errors');
}

(async () => {
  const browser = await chromium.launch({headless: true, ...browserOptions});
  try { await run(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
