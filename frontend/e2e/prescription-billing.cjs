// Run through the disposable PostgreSQL fixture in backend/tests/test_prescription_billing.py.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

(async () => {
  const { HMS_TEST_UI: base, HMS_TEST_MRN: mrn, HMS_TEST_OUTPUT: output } = process.env;
  assert(/^http:\/\/127\.0\.0\.1:\d+$/.test(base) && mrn && output, 'Requires the isolated billing fixture');
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
  page.setDefaultTimeout(12000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('response', r => {
    if (r.status() >= 400 && r.url().includes('/api/v1/')) errors.push(`${r.status()} ${new URL(r.url()).pathname}`);
  });
  await page.route('**/assets/app-config.json', route => route.fulfill({ json: { apiBaseUrl: base + '/api/v1' } }));
  await page.addInitScript(() => localStorage.setItem('hms.accessToken', 'isolated-billing-test'));
  const search = page.getByRole('searchbox', { name: /Phone number, patient ID/ });
  const button = name => page.getByRole('button', { name, exact: true });
  const rows = page.locator('.invoice-row');
  const names = () => rows.getByLabel('Billing item', { exact: true }).evaluateAll(inputs => inputs.map(i => i.value));
  const go = async () => {
    await page.goto(base + '/index.html#/billing/create');
    await search.waitFor();
  };
  const lookup = async code => {
    await search.fill(code);
    await search.press('Enter');
    await button('Tests only').waitFor();
  };
  const apply = async choice => {
    await button(choice).click();
    await rows.first().waitFor();
    assert((await page.locator('.top-patient-bar').innerText()).includes(mrn));
  };
  try {
    await go();
    assert((await search.boundingBox()).width > 220);
    await search.fill('+880 1712-345678');
    await button('Find').click();
    await page.getByRole('button', { name: /Family Member/ }).waitFor();
    await page.getByRole('button', { name: /Test Patient/ }).click();
    await button('Both').waitFor();
    await page.screenshot({ path: path.join(output, 'choices.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForFunction(() => document.querySelector('app-sidebar .sidebar')?.getBoundingClientRect().right <= 1);
    assert(await page.locator('.rx-scan-panel').evaluate(panel => panel.scrollWidth <= panel.clientWidth + 1));
    assert((await search.boundingBox()).width > 220);
    await page.screenshot({ path: path.join(output, 'mobile.png'), fullPage: true });
    await page.setViewportSize({ width: 1440, height: 950 });
    await apply('Both');
    assert.deepEqual((await names()).sort(), ['Blood count', 'Chest X-ray', 'Sample 20 mg']);
    const lab = rows.nth((await names()).indexOf('Blood count'));
    await lab.getByLabel('Billing item', { exact: true }).fill('No match in catalog');
    await lab.getByText(/Select a catalog match/).waitFor();
    assert(await button('Review payment').isDisabled());
    await lab.getByLabel('Billing item', { exact: true }).fill('Another lab');
    await lab.getByRole('option').filter({ hasText: 'Another lab test' }).click();
    await lab.getByText(/original stays unbilled/).waitFor();
    assert(await button('Review payment').isEnabled());
    await button('Change patient').click();
    await lookup(mrn);
    await apply('Medicines only');
    assert.deepEqual(await names(), ['Sample 20 mg']);
    assert.equal(await page.getByLabel('Item quantity').inputValue(), '5');
    await button('Review payment').click();
    assert.match(await page.locator('.payment-total').innerText(), /120/);
    await button('Edit items').click();
    await button('Change patient').click();
    await lookup(mrn);
    await apply('Tests only');
    assert.deepEqual((await names()).sort(), ['Blood count', 'Chest X-ray']);
    const xray = (await names()).indexOf('Chest X-ray');
    await rows.nth(xray).getByRole('button', { name: 'Remove item' }).click();
    await rows.nth(1).waitFor({state: 'detached'});
    assert.deepEqual(await names(), ['Blood count']);
    await page.getByLabel('Item quantity').fill('2');
    await page.reload();
    await rows.first().waitFor();
    assert.deepEqual(await names(), ['Blood count']);
    assert.equal(await page.getByLabel('Item quantity').inputValue(), '2');
    await page.screenshot({ path: path.join(output, 'edited.png') });
    await button('Review payment').click();
    assert.match(await page.locator('.payment-total').innerText(), /500/);
    await button('Cash').click();
    await button('Pay remaining amount').click();
    const post = page.waitForResponse(r => r.url().endsWith('/billing/invoices') && r.request().method() === 'POST');
    await button('Post Invoice').click();
    const result = await post;
    assert(result.ok(), await result.text());
    const invoice = await result.json();
    assert.equal(invoice.payment_status, 'paid');
    assert.equal(invoice.billing_stage, 'opd_orders');
    assert.equal(invoice.items.length, 1);
    assert.equal(invoice.items[0].service_name, 'Blood count');
    assert.equal(Number(invoice.total_amount), 500);
    await page.waitForURL(/billing\/list/);
    await go();
    await lookup(mrn);
    const remaining = await page.locator('.rx-scan-lists').innerText();
    assert(remaining.includes('Chest X-ray') && remaining.includes('Sample 20 mg') && !remaining.includes('Blood count'));
    assert.deepEqual(errors, []);
  } catch (error) {
    await page.screenshot({ path: path.join(output, 'failure.png'), fullPage: true });
    console.error(errors, page.url(), (await page.locator('body').innerText()).slice(-1300));
    throw error;
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
