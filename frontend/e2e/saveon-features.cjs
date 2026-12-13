const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
(async()=>{
 const base=process.env.HMS_TEST_UI,api=process.env.HMS_TEST_API;
 assert(base&&api,'Use the isolated backend browser fixture');
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const output='/tmp/saveon-features';await fs.mkdir(output,{recursive:true});
 const results=[],errors=[],pageErrors=[];let page;
 try {
  page=await browser.newPage({viewport:{width:1440,height:1100},timezoneId:'Asia/Dhaka'});page.setDefaultTimeout(20000);
  await page.addInitScript(()=>localStorage.setItem('hms.accessToken','isolated-saveon-browser'));
  await page.route(/http:\/\/(localhost|127\.0\.0\.1):8000\//,r=>r.continue({url:r.request().url().replace(/http:\/\/(localhost|127\.0\.0\.1):8000/,api)}));
  page.on('pageerror',e=>pageErrors.push(e.message));
  page.on('response',r=>{if(r.url().includes('/api/v1/')&&r.status()>=400)errors.push({path:new URL(r.url()).pathname,status:r.status()});});
  async function go(route,heading){await page.goto(base+'/?readinessNavigation='+Date.now()+'/#'+route,{waitUntil:'networkidle'});if(heading)await page.getByRole('heading',{name:heading,exact:true}).first().waitFor();else await page.locator('.page-title').first().waitFor();results.push(route);}
  const selected=(process.env.HMS_TEST_MODULES||'M08,M10,M16,M18').split(',');
  const full=['M08','M10','M16','M18'].every(m=>selected.includes(m));
  if(!full){
   const routes=[['/patients','Patients'],['/patients/new','Create Patient Profile'],['/configuration',null],['/subscription','Hospital subscription']];
   if(selected.includes('M10'))routes.push(['/billing','Billing Overview'],['/billing/operations','Billing Operations'],['/billing/list',null],['/billing/create','Create Invoice'],['/billing/settings','Billing Configuration Desk']);
   if(selected.includes('M08'))routes.push(['/opd','Outpatient Overview'],['/opd/register','Register Outpatient Visit'],['/opd/visits','Visit List'],['/appointments','Appointments'],['/opd/settings','Doctor Configuration Desk']);
   if(selected.includes('M16'))routes.push(['/laboratory',null],['/sample-collection',null]);
   if(selected.includes('M18'))routes.push(['/radiology',null]);
   if(selected.includes('M16')||selected.includes('M18'))routes.push(['/diagnostics/settings',null],['/diagnostics/orders',null],['/report-delivery',null]);
   if(selected.includes('M19'))routes.push(['/pharmacy',null]);
   for(const [route,heading] of routes)await go(route,heading);
   assert.deepEqual(errors,[],JSON.stringify({selected,errors}));assert.deepEqual(pageErrors,[]);
   await fs.writeFile(output+'/combination-'+selected.join('-')+'.json',JSON.stringify({selected,pages:results,errors,pageErrors},null,2));
   console.log('PASS: '+selected.join('+')+' combination, '+results.length+' screens without API or browser errors.');
   return;
  }
  await go('/billing/operations','Billing Operations');
  assert(await page.locator('app-sidebar a[href="#/billing/operations"]').count(),'Reports navigation is present');
  const reportResponse=page.waitForResponse(r=>r.url().includes('/billing/reports/operations')&&r.request().method()==='GET');
  await page.getByRole('button',{name:'Generate saved report',exact:true}).click();
  const response=await reportResponse;assert.equal(response.status(),200,await response.text());
  const report=await response.json();assert.equal(Number(report.totals.collected),400);assert.equal(Number(report.totals.due),600);assert.equal(Number(report.totals.net),1000);assert.equal(Number(report.payment_methods.cash),400);assert(!('cheque' in report.payment_methods));
  await page.getByText('By department',{exact:true}).click();
  await page.getByText('By invoice creator',{exact:true}).click();
  await page.getByText('Receipt methods',{exact:true}).click();
  await page.getByLabel('Previously saved report').selectOption(report.snapshot_id);
  await page.screenshot({path:output+'/billing-reports.png',fullPage:true});
  await page.getByRole('button',{name:'Cash handover',exact:true}).click();await page.getByRole('heading',{name:'My cash handover',exact:true}).waitFor();
  await page.getByRole('button',{name:'Types and departments',exact:true}).click();
  await page.getByLabel('Code',{exact:true}).fill('BROWSER-TYPE');await page.getByLabel('Type name',{exact:true}).fill('Browser type');await page.getByLabel('Department',{exact:true}).fill('OPD');
  const typeResponse=page.waitForResponse(r=>r.url().endsWith('/billing/types')&&r.request().method()==='POST');
  await page.getByRole('button',{name:'Create billing type',exact:true}).click();assert.equal((await typeResponse).status(),200);
  for(const [route,heading] of [
   ['/billing','Billing Overview'],['/billing/list',null],['/billing/due-payments',null],['/billing/create','Create Invoice'],['/billing/services','Billing Services'],['/billing/settings','Billing Configuration Desk'],
   ['/patients','Patients'],['/patients/new','Create Patient Profile'],['/patients/'+process.env.HMS_TEST_PATIENT,null],
   ['/appointments','Appointments'],['/appointments/create','Book Appointment'],['/opd','Outpatient Overview'],['/opd/register','Register Outpatient Visit'],['/opd/visits','Visit List'],['/opd/queue','OPD Queue'],['/opd/nursing','Vitals & Triage / ভাইটালস ও ট্রায়াজ'],['/opd/settings','Doctor Configuration Desk'],['/opd/configuration',null],
   ['/diagnostics/settings',null],['/diagnostics/orders',null],['/sample-collection',null],['/laboratory',null],['/radiology',null],['/report-delivery',null],['/information-desk',null],['/configuration',null],['/admin/users','User Management'],['/admin/roles',null],['/subscription','Hospital subscription']
  ])await go(route,heading);
  await go('/diagnostics/settings',null);
  await page.getByRole('button',{name:'Add Setting',exact:true}).click();
  const settingForm=page.locator('.modal-card');
  await settingForm.getByLabel('Category',{exact:true}).fill('Browser tests');
  await settingForm.getByLabel('Test Name',{exact:true}).fill('Browser diagnostic test');
  await settingForm.getByLabel('Code',{exact:true}).fill('BROWSER-LAB');
  await settingForm.locator('select[formControlName="service_area"]').selectOption('laboratory');
  await settingForm.getByLabel('Fee',{exact:true}).fill('150');
  const savedSetting=page.waitForResponse(r=>r.url().endsWith('/diagnostics/settings')&&r.request().method()==='POST');
  await settingForm.getByRole('button',{name:'Save Setting',exact:true}).click();
  const settingResponse=await savedSetting;assert.equal(settingResponse.status(),200,await settingResponse.text());const setting=await settingResponse.json();
  await go('/diagnostics/orders',null);
  await page.getByRole('button',{name:'New Order',exact:true}).click();
  const intakeForm=page.locator('.modal-card');
  await intakeForm.locator('select[formControlName="patient_id"]').selectOption(process.env.HMS_TEST_PATIENT);
  await intakeForm.locator('select[formControlName="setting_id"]').selectOption(setting.id);
  const savedIntake=page.waitForResponse(r=>r.url().endsWith('/diagnostics/orders')&&r.request().method()==='POST');
  await intakeForm.getByRole('button',{name:'Save Investigation Order',exact:true}).click();
  const intakeResponse=await savedIntake;assert.equal(intakeResponse.status(),200,await intakeResponse.text());const intake=await intakeResponse.json();
  const billingResponse=page.waitForResponse(r=>r.url().endsWith('/diagnostics/orders/'+intake.id+'/invoice')&&r.request().method()==='POST');
  await page.getByRole('row').filter({hasText:intake.investigation_number}).getByRole('button',{name:'Bill / collect',exact:true}).click();
  const invoiceResponse=await billingResponse;assert.equal(invoiceResponse.status(),200,await invoiceResponse.text());const linkedInvoice=await invoiceResponse.json();
  await page.waitForURL(url=>url.hash.includes('/billing/list')&&url.hash.includes(linkedInvoice.invoice_id));
  await page.getByRole('button',{name:'Print Invoice',exact:true}).waitFor();
  assert.deepEqual(errors,[],'All licensed feature-page requests should succeed');
  assert.deepEqual(pageErrors,[],'Feature pages should not throw browser errors');
  await fs.writeFile(output+'/results.json',JSON.stringify({pages:results,report:{collected:report.totals.collected,due:report.totals.due,methods:report.payment_methods},errors,pageErrors},null,2));
  console.log('PASS: '+results.length+' licensed screen visits, settled-receipt reports, snapshots, billing types, diagnostic catalog/intake/invoice creation, and no API or browser errors.');
 }catch(error){if(page)await page.screenshot({path:output+'/failure-'+(process.env.HMS_TEST_MODULES||'full').replaceAll(',','-')+'.png',fullPage:true}).catch(()=>{});await fs.writeFile(output+'/failure.json',JSON.stringify({pages:results,errors,pageErrors},null,2));throw error;}
 finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
