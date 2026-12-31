// Run after a production build. All requests stay inside the test browser.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

async function run() {
  const root = path.resolve(process.argv[2] || path.join(__dirname, '../dist/mediprofit-frontend/browser'));
  const index = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  const entry = index.match(/src="(main-[\w-]+\.js)"/)?.[1];
  assert(entry, 'Build with --output-hashing=all');
  const main = fs.readFileSync(path.join(root, entry), 'utf8');
  const login = main.match(/import\(.{1}\.\/(chunk-[\w-]+\.js).{1}\)\.then\(.{1,24}\.LoginComponent\)/)?.[1];
  assert(login, 'Missing login bundle');
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    for (const missing of [404, 200]) {
      const page = await browser.newPage();
      page.setDefaultTimeout(10000);
      let documents = 0;
      await page.route('**/*', async route => {
        const url = new URL(route.request().url());
        if (url.origin !== 'https://hms.test') return route.abort();
        const name = url.pathname.slice(1) || 'index.html';
        if (name === 'index.html') documents++;
        if (name === 'assets/app-config.json') return route.fulfill({json: {apiBaseUrl:'/api/v1'}});
        if (name === login && documents === 1) {
          return route.fulfill({status:missing, contentType:'text/html', body:index});
        }
        const file = path.resolve(root, name);
        if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) return route.abort();
        return route.fulfill({path:file});
      });
      await page.goto('https://hms.test/#/auth/login');
      const reload = page.getByRole('button', {name:'Reload page'});
      await reload.waitFor();
      assert.equal(documents, 1, 'Must not discard work automatically');
      await reload.click();
      await page.locator('input[type="password"]').first().waitFor();
      assert.equal(documents, 2);
      assert.equal(await reload.count(), 0);
      assert.equal(new URL(page.url()).hash, '#/auth/login');
      console.log('Recovered requested route after stale chunk response', missing);
      await page.close();
    }
  } finally {
    await browser.close();
  }
}
run().catch(error => {console.error(error); process.exitCode = 1;});
