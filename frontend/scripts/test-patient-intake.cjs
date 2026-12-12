const {chromium,request}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const API='http://127.0.0.1:8011/api/v1';
const UI='http://127.0.0.1:4211/';
(async()=>{
 const loginApi=await request.newContext();
 const login=await loginApi.post(API+'/auth/login',{data:{username_or_email:'intake_test',password:'IntakeTest123!'}});
 assert(login.ok()); const auth=await login.json();
 const api=await request.newContext({extraHTTPHeaders:{Authorization:'Bearer '+auth.tokens.access_token}});
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const errors=[]; const checks=[]; let current;
 const check=s=>{checks.push(s);console.log('PASS '+s)};
 const data=async path=>{const r=await api.get(API+path);assert(r.ok(),path+': '+await r.text());return r.json()};
 const lookup=phone=>data('/patients/by-mobile?mobile='+phone);
 const freshPhone=()=> '019'+String(Date.now()).slice(-8);
 const f=(p,name)=>p.locator('[data-field="'+name+'"]');
 async function pageAt(path,viewport={width:1440,height:1000}) {
  const p=await browser.newPage({viewport});current=p;
  p.on('pageerror',e=>errors.push(e.message));
  await p.route('**/assets/app-config.json',r=>r.fulfill({json:{apiBaseUrl:API}}));
  await p.addInitScript(t=>{localStorage.setItem('hms.accessToken',t.access_token);localStorage.setItem('hms.refreshToken',t.refresh_token)},auth.tokens);
  await p.goto(UI+'#/'+path);await f(p,'phone').waitFor();return p;
 }
 async function empty(p,phone){await f(p,'phone').fill(phone);await p.locator('.intake .hint').filter({hasText:'Ready to register'}).waitFor()}
 async function details(p,name,age,unit='years') {await f(p,'full_name').fill(name);await f(p,'age').fill(String(age));await f(p,'unit').selectOption(unit);await f(p,'gender').focus();await p.locator('#gender-options button').first().click()}
 try {
  let p=await pageAt('billing/create');
  assert.equal(await p.evaluate(()=>document.activeElement?.getAttribute('data-field')),'phone');
  const phone=freshPhone(); await f(p,'phone').fill(phone);await p.keyboard.press('Enter');
  await f(p,'full_name').waitFor(); await p.waitForFunction(()=>document.activeElement?.getAttribute('data-field')==='full_name');
  await p.keyboard.type('Keyboard Single');await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('data-field')),'age');
  await p.keyboard.type('46');await p.keyboard.press('Enter');
  await p.waitForFunction(()=>document.querySelector('[data-field=gender]')?.getAttribute('aria-expanded')==='true');
  await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('data-field')),'dob');
  await p.keyboard.press('Enter');await p.keyboard.press('Enter');
  const save=p.waitForResponse(r=>r.url()===API+'/patients'&&r.request().method()==='POST');
  await p.keyboard.press('Enter');await p.keyboard.press('Enter');await p.keyboard.press('Enter');
  const saved=await save;assert(saved.ok(),await saved.text());const patient=await saved.json();
  assert.equal(patient.date_of_birth,null);assert.equal(patient.reported_age_value,46);assert(patient.age_reference_date);assert.equal(patient.last_name,'');assert.equal(patient.address,null);
  await p.getByRole('heading',{name:'Services and items'}).waitFor();
  assert.equal((await lookup(phone)).patients.length,1);
  check('Keyboard-only billing intake; automatic gender dropdown; optional DOB/address; age reference; repeated Enter creates one patient');
  await p.close();
  const families=(await lookup('01712345678')).patients;
  const before=(await data('/patients')).length;
  for(const person of families.filter(x=>x.patient_number.startsWith('INTAKE-FAMILY-'))){
   p=await pageAt('opd/register');await f(p,'phone').fill('01712345678');await p.locator('.suggestion').filter({hasText:person.patient_number}).waitFor();
   await p.locator('.suggestion').filter({hasText:person.patient_number}).click();await p.locator('.intake .selected').waitFor();
   assert((await p.locator('.intake .selected').innerText()).includes(person.full_name));await f(p,'continue').click();
   assert((await p.locator('.selection-badge').innerText()).includes(person.patient_number));await p.close();
  }
  assert.equal((await data('/patients')).length,before);check('Every family profile selects its own ID; no duplicate patient on existing selection');
  p=await pageAt('billing/create');await f(p,'phone').fill('01712345678');await p.locator('.suggestion').last().waitFor();
  await p.keyboard.press('Enter');assert.equal(await p.locator('.intake .selected').count(),0);
  const n=await p.locator('.suggestion').count();for(let i=0;i<n;i++)await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');
  assert.equal(await f(p,'full_name').inputValue(),'');assert.equal(await f(p,'phone').inputValue(),'01712345678');
  const bangla='\u09b0\u09b9\u09bf\u09ae';await details(p,bangla,6,'months');
  let save2=p.waitForResponse(r=>r.url()===API+'/patients'&&r.request().method()==='POST');await f(p,'continue').click();let family=await (await save2).json();
  assert.equal(family.first_name,bangla);assert.equal(family.reported_age_unit,'months');assert.equal((await lookup('01712345678')).patients.length,families.length+1);await p.close();
  check('Keyboard family action; Bangla single-word name; pediatric months; shared mobile allowed');
  p=await pageAt('patients/new');await empty(p,freshPhone());await details(p,'Newborn',0,'days');save2=p.waitForResponse(r=>r.url()===API+'/patients'&&r.request().method()==='POST');await f(p,'continue').click();let born=await (await save2).json();assert.equal(born.reported_age_value,0);assert.equal(born.reported_age_unit,'days');await p.close();check('Newborn age zero days');
  p=await pageAt('patients/new');await empty(p,freshPhone());await details(p,'DOB Patient',20);await f(p,'dob').fill('2000-01-01');await f(p,'dob').press('Tab');assert.equal(await f(p,'age').getAttribute('readonly'),'');save2=p.waitForResponse(r=>r.url()===API+'/patients'&&r.request().method()==='POST');await f(p,'continue').click();let dob=await (await save2).json();assert.equal(dob.date_of_birth,'2000-01-01');assert.equal(dob.reported_age_value,null);await p.close();check('DOB derives age and saves exact date without conflicting reported age');
  p=await pageAt('patients/new');
  for(const invalid of ['0171234567','017123456789','02712345678','01712abc678']){await f(p,'phone').fill(invalid);await p.keyboard.press('Enter');assert.equal(await f(p,'phone').inputValue(),invalid);assert(await p.locator('.intake .error').first().isVisible())}
  check('Invalid mobile lengths, prefix and letters rejected without truncation');
  let fail=true;await p.route('**/patients/by-mobile?*',async route=>{if(fail){fail=false;await route.fulfill({status:503,json:{error:{message:'Test failure'}}})}else await route.continue()});
  await f(p,'phone').fill(freshPhone());await p.getByRole('button',{name:'Retry lookup'}).waitFor();await p.keyboard.press('Enter');assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('data-field')),'phone');await p.getByRole('button',{name:'Retry lookup'}).click();await p.locator('.intake .hint').waitFor();await p.unroute('**/patients/by-mobile?*');check('Failed lookup blocks progression; explicit retry succeeds');
  let release;let started;const began=new Promise(r=>started=r);const gate=new Promise(r=>release=r);
  await p.route('**/patients/by-mobile?mobile=01712345678',async route=>{started();await gate;try{await route.continue()}catch{}});
  await f(p,'phone').fill('01712345678');await began;await p.keyboard.press('Enter');assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('data-field')),'phone');
  await f(p,'phone').fill(freshPhone());await p.locator('.intake .hint').waitFor();release();await p.waitForTimeout(500);assert.equal(await p.locator('.suggestion').count(),0);check('Pending Enter blocked and superseded lookup cannot display stale family results');
  await details(p,'Invalid age',-1);await f(p,'continue').click();assert((await p.locator('.intake .error').innerText()).includes('whole age'));await f(p,'age').fill('131');await f(p,'continue').click();assert((await p.locator('.intake .error').innerText()).includes('whole age'));
  await f(p,'age').fill('20');await f(p,'dob').fill('2099-01-01');await f(p,'continue').click();assert((await p.locator('.intake .error').innerText()).includes('Date of birth'));check('Negative/excessive age and future DOB blocked');
  await f(p,'gender').focus();await p.keyboard.press('Escape');await p.waitForFunction(()=>document.querySelector('[data-field=gender]')?.getAttribute('aria-expanded')==='false');await p.keyboard.press('Tab');assert.equal(await p.evaluate(()=>document.activeElement.getAttribute('data-field')),'dob');await p.keyboard.press('Shift+Tab');await p.waitForFunction(()=>document.querySelector('[data-field=gender]')?.getAttribute('aria-expanded')==='true');check('Escape, Tab and Shift+Tab retain expected focus behavior');
  fs.mkdirSync('test-results/intake',{recursive:true});await p.screenshot({path:'test-results/intake/desktop.png',fullPage:true});await p.close();
  p=await pageAt('patients/new',{width:390,height:844});assert(await p.locator('app-patient-intake').evaluate(el=>el.scrollWidth<=el.clientWidth+1));await p.screenshot({path:'test-results/intake/mobile.png',fullPage:true});await p.close();
  p=await pageAt('patients/new',{width:768,height:1024});assert(await p.locator('app-patient-intake').evaluate(el=>el.scrollWidth<=el.clientWidth+1));await p.close();check('Mobile and tablet intake have no horizontal overflow');
  p=await pageAt('opd/register');await f(p,'phone').fill(phone);await p.locator('.suggestion').first().waitFor();await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.locator('.intake .selected').waitFor();await f(p,'continue').click();
  const tomorrow=new Date(Date.now()+86400000).toISOString().slice(0,10);await p.locator('[formControlName="slot_date"]').fill(tomorrow);await p.locator('[formControlName="slot_date"]').press('Tab');await p.locator('.doctor-card').filter({hasText:'Test Doctor'}).click();await p.locator('.slot-chip:not([disabled])').first().waitFor();await p.locator('.slot-chip:not([disabled])').first().click();
  const visitSave=p.waitForResponse(r=>r.url()===API+'/opd/visits'&&r.request().method()==='POST');await p.getByRole('button',{name:'Save Visit',exact:true}).first().click();const vr=await visitSave;assert(vr.ok(),await vr.text());const visit=await vr.json();assert.equal(visit.patient_id,patient.id);assert((await data('/patients/'+patient.id+'/history')).opd_visits.some(x=>x.id===visit.id));check('Selected patient continues through doctor/slot selection, saves OPD visit and appears in linked history');
  assert.deepEqual(errors,[]);check('No browser JavaScript errors');
  fs.writeFileSync('test-results/intake/results.json',JSON.stringify({checks},null,2));
 }catch(e){if(current&&!current.isClosed()){console.error((await current.locator('body').innerText()).slice(-4000));await current.screenshot({path:'intake-failure.png',fullPage:true})}throw e}
 finally{await browser.close();await api.dispose();await loginApi.dispose()}
})().catch(e=>{console.error(e);process.exitCode=1});
