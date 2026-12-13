/* Regression: Billing + OPD staff sign-in must never fall through to an
 * unpurchased patient portal after an expired session or invalid password. */
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
(async()=>{
 const base=process.env.HMS_E2E_BASE_URL||'http://127.0.0.1:4200';
 assert(['localhost','127.0.0.1'].includes(new URL(base).hostname));
 const credentials=JSON.parse(await fs.readFile(path.resolve(__dirname,'../../.runtime/saveon-login.json'),'utf8'));
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
  const page=await browser.newPage();
  const patientCalls=[];
  page.on('request',r=>{if(r.url().includes('/patient-auth/'))patientCalls.push(r.url());});
  await page.addInitScript(()=>{localStorage.setItem('hms.accessToken','stale-session-token');localStorage.setItem('hms.refreshToken','stale-refresh-token');});
  await page.goto(base+'/#/auth/login',{waitUntil:'networkidle'});
  await page.locator('#login-identity').waitFor();
  assert.equal(await page.locator('#login-identity').inputValue(),'');
  assert.equal(await page.locator('#login-password').inputValue(),'');
  assert.equal(patientCalls.length,0,'Expired staff session must not try patient authentication');
  await page.locator('#login-identity').fill(credentials.username);
  await page.locator('#login-password').fill('Wrong-local-test-password');
  const failure=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/auth/login')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Sign In',exact:true}).click();
  assert.equal((await failure).status(),401);
  await page.waitForLoadState('networkidle');
  await page.getByText('Invalid username/email or password',{exact:true}).first().waitFor();
  assert.equal(patientCalls.length,0,'Wrong staff password must not try unlicensed portal');
  assert(!(await page.locator('body').innerText()).includes('This module is not included in an active hospital subscription'));
  await page.locator('#login-password').fill(credentials.password);
  const success=page.waitForResponse(r=>new URL(r.url()).pathname.endsWith('/auth/login')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Sign In',exact:true}).click();
  assert.equal((await success).status(),200);
  await page.getByRole('heading',{name:'Reset temporary password',exact:true}).waitFor();
  await page.waitForLoadState('networkidle');
  assert.equal(patientCalls.length,0);
  console.log('PASS: stale staff session and invalid password stay in staff authentication; SAVEON administrator sign-in succeeds.');
 } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
