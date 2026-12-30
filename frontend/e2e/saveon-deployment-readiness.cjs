/* Real production-container authentication and clinical workflows. Only disposable ports are allowed. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const path=require('node:path');
const http=require('node:http');
(async()=>{
 const api='http://127.0.0.1:18080',base='http://127.0.0.1:18100';
 const output=path.resolve(__dirname,'../../.runtime/saveon-readiness');
 const credentials=JSON.parse(await fs.readFile(output+'/credentials.json','utf8'));
 const root=path.resolve(__dirname,'../dist/mediprofit-frontend/browser');
 const mime={'.js':'application/javascript','.json':'application/json','.css':'text/css','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml'};
 const server=http.createServer(async(req,res)=>{try{const file=path.resolve(root,'.'+new URL(req.url,base).pathname);if(!file.startsWith(root+'/')&&file!==root){res.writeHead(403).end();return;}const target=file===root?file+'/index.html':file;res.setHeader('Content-Type',mime[path.extname(target)]||'text/html');res.end(await fs.readFile(target));}catch{res.writeHead(404).end();}});
 await new Promise(resolve=>server.listen(18100,'127.0.0.1',resolve));
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const evidence={pages:[],checks:[],errors:[],pageErrors:[],print:{}};
 let page,allowFailure=false;
 try{
  page=await browser.newPage({viewport:{width:1440,height:1100},timezoneId:'Asia/Dhaka'});page.setDefaultTimeout(20000);page.on('dialog',dialog=>dialog.type()==='confirm'?dialog.accept():dialog.dismiss());
  await page.route(/http:\/\/(localhost|127\.0\.0\.1):8000\//,r=>r.continue({url:r.request().url().replace(/http:\/\/(localhost|127\.0\.0\.1):8000/,api)}));
  page.on('pageerror',e=>evidence.pageErrors.push(e.message));
  page.on('response',r=>{if(r.url().includes('/api/v1/')&&r.status()>=400&&!allowFailure)evidence.errors.push({path:new URL(r.url()).pathname,status:r.status()});});
  function observeResponse(predicate){const pending=page.waitForResponse(predicate);pending.catch(()=>{});return pending;}
  async function go(route,title){await page.goto(base+'/?readinessNavigation='+Date.now()+'/#'+route,{waitUntil:'networkidle'});if(title)await page.getByRole('heading',{name:title,exact:true}).first().waitFor();else await page.locator('.page-title').first().waitFor();evidence.pages.push(route);}
  async function request(route,method='GET',body,expected=200){const result=await page.evaluate(async({route,method,body})=>{const response=await fetch('http://localhost:8000/api/v1'+route,{method,headers:{'Authorization':'Bearer '+localStorage.getItem('hms.accessToken'),'Content-Type':'application/json'},...(body===undefined?{}:{body:JSON.stringify(body)})});return {status:response.status,data:await response.json()};},{route,method,body});assert.equal(result.status,expected,method+' '+route+': '+JSON.stringify(result.data));return result.data;}
  await page.addInitScript(()=>{if(!sessionStorage.getItem('readiness-initialized')){sessionStorage.setItem('readiness-initialized','1');localStorage.setItem('hms.accessToken','readiness-stale-token');localStorage.setItem('hms.refreshToken','readiness-stale-refresh');}});
  allowFailure=true;
  await page.goto(base+'/#/auth/login',{waitUntil:'networkidle'});
  assert.equal(await page.locator('#login-identity').inputValue(),'');
  await page.locator('#login-identity').fill(credentials.username);await page.locator('#login-password').fill('Intentionally-Wrong-Readiness-Password');
  let response=observeResponse(r=>r.url().endsWith('/auth/login')&&r.request().method()==='POST');await page.getByRole('button',{name:'Sign In',exact:true}).click();assert.equal((await response).status(),401);
  await page.locator('#login-password').fill(credentials.password);response=observeResponse(r=>r.url().endsWith('/auth/login')&&r.request().method()==='POST');await page.getByRole('button',{name:'Sign In',exact:true}).click();assert.equal((await response).status(),200);
  await page.getByRole('heading',{name:'Reset temporary password',exact:true}).waitFor();
  await page.locator('input[formControlName="new_password"]').fill(credentials.new_password);
  response=observeResponse(r=>r.url().endsWith('/auth/reset-password')&&r.request().method()==='POST');await page.getByRole('button',{name:'Update Password',exact:true}).click();assert.equal((await response).status(),200);await page.waitForURL(url=>!url.hash.includes('/auth/login'));
  allowFailure=false;
  evidence.checks.push('Real production login, invalid-password rejection, forced password reset and authenticated navigation');
  allowFailure=true;await request('/lis/machines','GET',undefined,503);await request('/radiology/simulator/machines','GET',undefined,503);allowFailure=false;
  evidence.checks.push('LIS machine and PACS endpoints disabled; manual diagnostics remain available');
  const me=await request('/auth/me');assert.equal(me.must_reset_password,false);
  const license=await request('/licensing/status');assert.equal(license.enforced,true);assert.equal(license.status,'active');assert.deepEqual(license.purchased_modules.sort(),['M08','M10','M16','M18']);
  allowFailure=true;await request('/pharmacy/summary','GET',undefined,403);await request('/accounting/dashboard','GET',undefined,403);allowFailure=false;
  evidence.checks.push('Production licensing and unpurchased API denial');
  for(const [route,title] of [
   ['/billing','Billing Overview'],['/billing/operations','Billing Operations'],['/billing/list',null],['/billing/due-payments',null],['/billing/create','Create Invoice'],['/billing/services','Billing Services'],['/billing/settings','Billing Configuration Desk'],
   ['/patients','Patients'],['/patients/new','Create Patient Profile'],['/appointments','Appointments'],['/appointments/create','Book Appointment'],['/opd','Outpatient Overview'],['/opd/register','Register Outpatient Visit'],['/opd/visits','Visit List'],['/opd/queue','OPD Queue'],['/opd/nursing','Vitals & Triage / ভাইটালস ও ট্রায়াজ'],['/opd/settings','Doctor Configuration Desk'],['/opd/configuration',null],
   ['/diagnostics/settings',null],['/diagnostics/orders',null],['/sample-collection',null],['/laboratory',null],['/radiology',null],['/report-delivery',null],['/information-desk',null],['/configuration',null],['/admin/users','User Management'],['/admin/roles',null],['/subscription','Hospital subscription']
  ])await go(route,title);
  assert.equal(await page.getByRole('link',{name:'LIS Simulator',exact:true}).count(),0);
  assert.equal((await request('/radiology/summary')).pacs_enabled,false);
  evidence.checks.push('Droplet UI hides LIS simulator and reports PACS disabled');
  await go('/patients/new','Create Patient Profile');
  await page.locator('input[formControlName="phone"]').fill('01800009991');
  await page.locator('input[formControlName="full_name"]').fill('Synthetic Readiness Patient');
  await page.locator('input[formControlName="reported_age_value"]').fill('30');await page.locator('select[formControlName="gender"]').selectOption('male');
  response=observeResponse(r=>r.url().endsWith('/patients')&&r.request().method()==='POST');await page.getByRole('button',{name:'Create Patient',exact:true}).click();const patientResponse=await response;assert.equal(patientResponse.status(),200);const patient=await patientResponse.json();
  evidence.checks.push('Patient registration through the real browser form');
  const directory = await request('/configuration/hospital-directory');
  assert.equal(directory.doctors.length,17);
  assert.equal(directory.doctors.filter(doctor=>doctor.room==='306').length,3);
  const activeTests = await request('/diagnostics/settings?is_active=true&page_size=100');
  const pendingTests = await request('/diagnostics/settings?is_active=false&page_size=1');
  assert.equal(activeTests.total,44);
  assert.equal(pendingTests.total,292);
  const charges = (await request('/billing/services')).filter(item=>item.service_code.startsWith('SO-'));
  assert.equal(charges.length,44);
  for (const test of activeTests.items) {
    assert(Number(test.fee)>0 && charges.some(charge=>charge.source_entity_id===test.id && Number(charge.unit_price)===Number(test.fee)));
  }
  const opdDoctors = await request('/users/doctors');
  const referralDoctors = await request('/users/doctors?referral_only=true');
  for (const physician of directory.doctors) {
    const doctor = opdDoctors.find(doctor=>doctor.full_name===physician.name);
    assert(doctor);
    if (physician.room) assert.equal(doctor.opd_prescription_header_chamber,'Room '+physician.room);
    assert.equal(Number(doctor.opd_consultation_fee),Number(physician.consultation_fee || 0));
    assert(referralDoctors.some(doctor=>doctor.full_name===physician.name));
  }
  const allCharges = await request('/billing/services');
  for (const physician of directory.doctors.filter(doctor=>doctor.room)) {
    const doctor=opdDoctors.find(doctor=>doctor.full_name===physician.name);
    const ownCharge=allCharges.find(item=>item.service_code==='OPD-CONS-'+doctor.username.toUpperCase());
    assert.equal(ownCharge.room_number,physician.room);
  }
  const consultationCharges = allCharges.filter(item=>item.service_code.startsWith('OPD-CONS-SAVEON_DR_'));
  assert.equal(consultationCharges.length,17);
  assert.deepEqual(consultationCharges.map(item=>Number(item.unit_price)).filter(price=>price>0).sort((a,b)=>a-b),[600,700]);
  evidence.checks.push('OPD and referral doctor accounts, room assignments, confirmed consultation and diagnostic prices and pending tests');
  const settingIds=[];
  for(const area of ['laboratory','radiology']){
   await go('/diagnostics/settings',null);await page.getByRole('button',{name:'Add Setting',exact:true}).click();const form=page.locator('.modal-card');
   await form.getByLabel('Category',{exact:true}).fill('Synthetic readiness');await form.getByLabel('Test Name',{exact:true}).fill('Readiness '+area);await form.getByLabel('Code',{exact:true}).fill('READY-'+area.toUpperCase());await form.locator('select[formControlName="service_area"]').selectOption(area);await form.getByLabel('Fee',{exact:true}).fill(area==='laboratory'?'150':'250');
   response=observeResponse(r=>r.url().endsWith('/diagnostics/settings')&&r.request().method()==='POST');await form.getByRole('button',{name:'Save Setting',exact:true}).click();const saved=await response;assert.equal(saved.status(),200);settingIds.push((await saved.json()).id);
  }
  await go('/diagnostics/orders',null);await page.getByRole('button',{name:'New Order',exact:true}).click();let form=page.locator('.modal-card');await form.locator('select[formControlName="patient_id"]').selectOption(patient.id);await form.locator('select[formControlName="setting_id"]').selectOption(settingIds[0]);await form.getByRole('button',{name:'Add Test',exact:true}).click();await form.locator('select[formControlName="setting_id"]').nth(1).selectOption(settingIds[1]);
  response=observeResponse(r=>r.url().endsWith('/diagnostics/orders')&&r.request().method()==='POST');await form.getByRole('button',{name:'Save Investigation Order',exact:true}).click();const savedIntake=await response;assert.equal(savedIntake.status(),200);const intake=await savedIntake.json();
  response=observeResponse(r=>r.url().endsWith('/diagnostics/orders/'+intake.id+'/invoice'));await page.getByRole('row').filter({hasText:intake.investigation_number}).getByRole('button',{name:'Bill / collect',exact:true}).click();const savedInvoice=await response;assert.equal(savedInvoice.status(),200);const invoice=await savedInvoice.json();await page.waitForURL(url=>url.hash.includes(invoice.invoice_id));
  evidence.checks.push('Lab/radiology catalog, combined diagnostic intake and linked invoice through browser forms');
  const bill=await request('/billing/invoices/'+invoice.invoice_id);assert.equal(Number(bill.total_amount),400);
  await request('/billing/invoices/'+invoice.invoice_id+'/payments','POST',{amount:400,payment_method:'cash'});
  const samples=await request('/diagnostic-workflow/samples');const sample=samples.find(s=>s.patient_id===patient.id);assert(sample&&sample.can_collect);await request('/diagnostic-workflow/samples','POST',{lab_order_item_id:sample.lab_order_item_id,specimen_type:'Blood',container_type:'Synthetic test tube'});
  evidence.checks.push('Authenticated browser API: cash receipt and sample collection');
  for(const area of ['laboratory','radiology']){
   const work=await request('/'+area+'/worklist');const item=work.find(w=>w.patient_id===patient.id);assert(item);
   await go('/'+area+'/workbench/'+item.order_id,area==='laboratory'?'Bench Workspace':'Reporting Workspace');await page.locator('select[formControlName="status"]').selectOption('verified');await page.locator('textarea[formControlName="result_text"]').fill('Synthetic readiness findings: verified end-to-end.');
   await page.locator('textarea[formControlName="result_text"]').press('Tab');
   assert.equal(await page.locator('select[formControlName="status"]').inputValue(),'verified');
   response=observeResponse(r=>r.url().includes('/'+area+'/worklist/'+item.order_id)&&r.request().method()==='PUT');await page.getByRole('button',{name:area==='laboratory'?'Save Laboratory Update':'Save Radiology Update',exact:true}).click();const updated=await response;assert.equal(updated.status(),200);assert.equal(updated.request().postDataJSON().status,'verified',area+' submitted status');const savedResult=await updated.json();assert.equal(savedResult.status,'verified');assert(savedResult.result_text.includes('Synthetic readiness'));
  }
  const lookup=await request('/diagnostic-workflow/deliveries/lookup?query='+patient.id);assert.equal(lookup.reports.length,2);
  for(const report of lookup.reports){assert.equal(report.report_release_status,'ready');await request('/diagnostic-workflow/deliveries','POST',{invoice_id:invoice.invoice_id,patient_id:patient.id,report_number:report.report_number,report_type:report.report_type,lab_order_id:report.lab_order_id,radiology_order_id:report.radiology_order_id,delivered_to:'Synthetic receiver'});}
  evidence.checks.push('Lab and radiology result verification through browser forms; authenticated report delivery');
  await go('/billing/operations','Billing Operations');response=observeResponse(r=>r.url().includes('/billing/reports/operations')&&r.request().method()==='GET');await page.getByRole('button',{name:'Generate saved report',exact:true}).click();const report=await (await response).json();assert.equal(Number(report.totals.collected),400);assert.equal(Number(report.totals.due),0);await page.screenshot({path:output+'/production-billing-reports.png',fullPage:true});
  evidence.checks.push('Saved billing report reconciles to 400 settled collection and zero due');
  const adminTokens=await page.evaluate(()=>({access_token:localStorage.getItem('hms.accessToken'),refresh_token:localStorage.getItem('hms.refreshToken')}));
  const doctorPassword='Synthetic-Doctor-Readiness-2026';
  const doctor=await request('/users','POST',{username:'readiness_doctor',email:'readiness-doctor@example.com',full_name:'Synthetic Readiness Doctor',password:doctorPassword,branch_id:me.branch_id,role_codes:['DOCTOR'],opd_consultation_fee:500});
  const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Dhaka',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  const tomorrow=new Date(new Date(today+'T00:00:00Z').getTime()+86400000).toISOString().slice(0,10);
  await request('/appointments/doctor-schedules','POST',{doctor_user_id:doctor.id,weekday:(new Date(tomorrow+'T00:00:00Z').getUTCDay()+6)%7,start_time:'09:00',end_time:'17:00',slot_duration_minutes:15,buffer_minutes:0});
  const offered=await request('/appointments/doctor-slots?doctor_user_id='+doctor.id+'&slot_date='+tomorrow);
  const available=offered.slots.find(slot=>slot.status==='available');assert(available,'Doctor must expose an available slot');
  evidence.scheduling={stored_schedule_timezone:'UTC',selected_offered_slot:available.slot_start_at,local_roster_confirmation_required:true};
  const appointment=await request('/appointments','POST',{patient_id:patient.id,doctor_user_id:doctor.id,slot_start_at:available.slot_start_at});
  const visit=await request('/appointments/'+appointment.id+'/check-in','POST',{department_name:'OPD'});
  const draft=await request('/billing/drafts/opd-visit/'+visit.id);
  const consultation=await request('/billing/invoices','POST',{patient_id:patient.id,source_opd_visit_id:visit.id,source_module:'opd',billing_stage:'opd',items:draft.items.map(i=>({billing_service_id:i.billing_service_id,quantity:i.quantity||1}))});
  await request('/billing/invoices/'+consultation.id+'/payments','POST',{amount:consultation.total_amount,payment_method:'cash'});
  await request('/appointments/'+appointment.id+'/nursing-assessment','POST',{vital_signs:'Synthetic readiness: BP 120/80, pulse 72'});
  const doctorLogin=await request('/auth/login','POST',{username_or_email:'readiness_doctor',password:doctorPassword});
  await page.evaluate(tokens=>{localStorage.setItem('hms.accessToken',tokens.access_token);localStorage.setItem('hms.refreshToken',tokens.refresh_token)},doctorLogin.tokens);
  if(doctorLogin.user.must_reset_password)await request('/auth/reset-password','POST',{current_password:doctorPassword,new_password:'Synthetic-Doctor-Changed-2026'});
  await go('/opd/visits?openVisit='+visit.id,'Visit List');
  response=observeResponse(r=>r.url().includes('/opd/visits/'+visit.id+'/status')&&r.request().method()==='PUT');await page.getByRole('button',{name:'Start Visit',exact:true}).last().click();assert.equal((await response).status(),200);
  await page.getByPlaceholder('Final diagnosis',{exact:true}).fill('Synthetic readiness consultation');
  response=observeResponse(r=>r.url().endsWith('/opd/visits/'+visit.id+'/finalize')&&r.request().method()==='POST');await page.getByRole('button',{name:'Finalize Prescription',exact:true}).click();const signed=await response;assert.equal(signed.status(),200);const signedData=await signed.json();assert.equal(signedData.prescription_status,'finalized');
  await page.screenshot({path:output+'/production-opd-prescription.png',fullPage:true});
  evidence.checks.push('Real authenticated appointment, consultation invoice, nursing and assigned-doctor browser prescription signing');
  await page.evaluate(tokens=>{localStorage.setItem('hms.accessToken',tokens.access_token);localStorage.setItem('hms.refreshToken',tokens.refresh_token)},adminTokens);
  await go('/billing/list?invoiceId='+invoice.invoice_id,null);await page.getByRole('button',{name:'Print Invoice',exact:true}).click();await page.locator('.paper-controls select').first().selectOption('plain');const frame=page.locator('.invoice-preview-frame');await frame.waitFor();await page.frameLocator('.invoice-preview-frame').locator('body.plain').waitFor();const html=await frame.evaluate(el=>el.contentDocument.documentElement.outerHTML);assert(html.includes('প্লট #১১'));assert(html.includes('Save On Health Care'));evidence.print={address:true,branding:true,official_logo_present:await fs.access(path.resolve(__dirname,'../src/assets/hospital/saveon-logo.jpg')).then(()=>true).catch(()=>false)};
  await page.screenshot({path:output+'/production-invoice-preview.png',fullPage:true});
  assert.deepEqual(evidence.errors,[]);assert.deepEqual(evidence.pageErrors,[]);
  evidence.passed=true;console.log('PASS: real production-container authentication, '+evidence.pages.length+' screen visits, clinical/financial workflows and print-header preview.');
 }catch(error){evidence.passed=false;evidence.failure=error.message;evidence.failure_url=page?.url();if(page)await page.screenshot({path:output+'/production-browser-failure.png',fullPage:true}).catch(()=>{});throw error;}
 finally{await fs.writeFile(output+'/production-browser.json',JSON.stringify(evidence,null,2));await browser.close();await new Promise(resolve=>server.close(resolve));}
})().catch(error=>{console.error(error);process.exitCode=1});
