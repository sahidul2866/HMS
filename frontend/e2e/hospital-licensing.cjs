/* Real built Angular navigation against deterministic entitlement responses.
 * API signature checks and real receipts are covered by PostgreSQL tests. */
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const path = require('node:path');
const {chromium} = require('playwright');
const root = path.resolve(__dirname, '../dist/mediprofit-frontend/browser');
const output = process.env.HMS_E2E_ARTIFACTS || '/tmp/hms-hospital-licensing';
(async () => {
  const mime = {'.js':'application/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png'};
  const server = http.createServer(async (req,res) => {
    try {
      let file = path.join(root, decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
      if (!file.startsWith(root + '/') && file !== root) {res.writeHead(403).end(); return;}
      if (file === root || file.endsWith('/')) file = path.join(root, 'index.html');
      res.setHeader('Content-Type', mime[path.extname(file)] || 'text/html');
      res.end(await fs.readFile(file));
    } catch {res.writeHead(404).end();}
  });
  await new Promise(resolve => server.listen(0,'127.0.0.1',resolve));
  const base = 'http://127.0.0.1:' + server.address().port;
  const browser = await chromium.launch({headless:true,executablePath:process.env.HMS_CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  try {
    await fs.mkdir(output,{recursive:true});
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    let modules=['M01','M02','M03','M04','M05','M06','M07','M08','M09','M10','M11','M13','M14'];
    let unavailable=false;
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    const user={id:'licensing-admin',username:'admin',full_name:'Hospital Administrator',email:'admin@example.test',is_active:true,roles:[],
      effective_permissions:['settings.configuration.manage','billing.view','billing.invoice.create','opd.view','patient.view','pharmacy.view','ipd.view'],must_reset_password:false};
    await page.addInitScript(() => localStorage.setItem('hms.accessToken','test-token'));
    await page.route('**/api/v1/**',async route => {
      const suffix=new URL(route.request().url()).pathname.split('/api/v1')[1];
      let data=[];
      if (suffix==='/auth/me') data=user;
      else if (suffix==='/licensing/access') {
        if(unavailable) return route.fulfill({status:503,json:{}});
        data={modules};
      } else if(suffix==='/licensing/status'||suffix==='/licensing/activate') data={enforced:true,hospital_id:'11111111-1111-4111-8111-111111111111',hospital_name:'Licensed Test Hospital',status:modules.length?'active':'expired',purchased_modules:['M10','M08'],included_modules:modules,expires_at:'2027-12-31T23:59:59Z'};
      else if(suffix==='/licensing/catalog') data=[{code:'M10',name:'Billing'},{code:'M08',name:'OPD'}];
      else if(suffix==='/configuration/modules/availability') data=[...modules,'M19','M29'].map(code=>({module_code:code,module_name:code,enabled:modules.includes(code)}));
      else if(suffix==='/notifications/summary') data={unread_count:0,action_required_count:0,critical_count:0,latest:[]};
      else if(suffix==='/staff-bot/settings') data={enabled:false,quick_actions:[]};
      else if(suffix==='/billing/summary') data={total_invoices:0,total_amount:'0',paid_amount:'0',due_amount:'0'};
      else if(suffix==='/opd/summary') data={total_visits:0,waiting_visits:0,billed_visits:0,completed_visits:0,today_visits:0,doctor_load:[],status_breakdown:[],weekly_trend:[]};
      else if(suffix==='/billing/settings') data={};
      await route.fulfill({status:200,json:data});
    });
    await page.goto(base+'/#/subscription',{waitUntil:'networkidle'});
    await page.getByRole('heading',{name:'Hospital subscription'}).waitFor();
    assert(await page.getByText('Licensed Test Hospital',{exact:true}).count());
    assert.equal(await page.locator('app-sidebar a[href="#/pharmacy"]').count(),0,'Pharmacy hidden even when role permits it');
    await page.goto(base+'/#/pharmacy',{waitUntil:'networkidle'});
    await page.waitForURL('**/#/subscription');
    assert.equal(await page.locator('app-pharmacy-overview').count(),0);
    await page.goto(base+'/#/billing',{waitUntil:'networkidle'});
    await page.getByRole('heading',{name:'Billing Overview',exact:true}).waitFor();
    modules=[];
    await page.goto(base+'/#/profile',{waitUntil:'networkidle'});
    await page.getByRole('heading',{name:'Account Details',exact:true}).waitFor();
    await page.goto(base+'/#/billing',{waitUntil:'networkidle'});
    await page.waitForURL('**/#/subscription');
    await page.getByText('expired',{exact:true}).waitFor();
    unavailable=true;
    await page.goto(base+'/#/opd',{waitUntil:'networkidle'});
    await page.waitForURL('**/#/subscription');
    unavailable=false;modules=['M01','M02','M03','M08','M10'];
    await page.getByLabel('Vendor-issued license').fill('vendor-signed-token-for-ui-test');
    await page.getByRole('button',{name:'Activate license',exact:true}).click();
    await page.getByRole('button',{name:'Refresh application'}).waitFor();
    assert.equal(await page.getByLabel('Vendor-issued license').inputValue(),'','License cleared after activation');
    await page.screenshot({path:path.join(output,'subscription.png'),fullPage:true});
    // Layout-dependent module summaries are outside this navigation fixture.
    assert(!errors.some(e=>/LicensingService|SubscriptionComponent|licenseGuard/.test(e)), errors.join('\n'));
    console.log('Hospital licensing browser checks passed: hidden modules, direct URL denial, Billing access, expiry recovery, fail-closed network handling and activation.');
  } finally {await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1;});
