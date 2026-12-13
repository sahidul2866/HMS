const {build}=require('esbuild');
const {chromium}=require('playwright');
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
  const out='/tmp/hms-saveon-print'; await fs.mkdir(out,{recursive:true});
  const app=path.resolve('src/app');
  const profile=JSON.parse(await fs.readFile('../deployment/hospitals/saveon.json','utf8'));
  await build({stdin:{contents:`export {runtimeConfig} from '${app}/core/config/runtime-config';export * from '${app}/shared/utils/hospital-branding';export * from '${app}/shared/utils/opd-prescription-printer';`,resolveDir:process.cwd(),loader:'ts'},bundle:true,format:'iife',globalName:'SaveonPrint',outfile:out+'/printer.js'});
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1100,height:1400}});
    await page.route('http://127.0.0.1:4199/**',route=>route.request().url().endsWith('.png')
      ? route.fulfill({contentType:'image/png',body:Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jA1sAAAAASUVORK5CYII=','base64')})
      : route.fulfill({contentType:'text/html',body:'<!doctype html><html><head></head><body></body></html>'}));
    await page.goto('http://127.0.0.1:4199/'); await page.addScriptTag({path:out+'/printer.js'});
    await page.evaluate(branding=>SaveonPrint.runtimeConfig.hospitalBranding=branding,profile.branding);
    const visit={id:'test',visit_number:'OPD-TEST',visit_date:'2026-12-12',department_name:'OPD',consulting_doctor_name:'Test doctor',patient:{first_name:'Test',last_name:'Patient',patient_number:'PAT-TEST'},chief_complaint:'Print verification',orders:Array.from({length:30},(_,i)=>({id:String(i),order_type:'prescription',item_name:'TEST-MEDICINE-'+i,quantity:1,status:'pending',instructions:'Test instructions'}))};
    const html=await page.evaluate(visit=>SaveonPrint.buildOPDPrescriptionHtml({visit}),visit);
    assert(html.includes(profile.branding.address));assert(html.includes(profile.branding.name));assert(!html.includes('Firmgate'));assert(!html.includes('Firmview'));
    await page.setContent(html); await page.addScriptTag({path:out+'/printer.js'});
    await page.evaluate(async branding=>{SaveonPrint.runtimeConfig.hospitalBranding=branding;await document.fonts.ready;SaveonPrint.paginateOPDPrescription(document);},profile.branding);
    const pages=await page.locator('.sheet').count();assert(pages>1);
    assert.equal(await page.locator('[data-hospital-letterhead]').count(),pages,'Every prescription page has branding');
    assert.equal(await page.locator('[data-hospital-letterhead] img').count(),pages,'Every prescription page uses supplied-logo path');
    for(let i=0;i<30;i++)assert((await page.locator('body').innerText()).includes('TEST-MEDICINE-'+i));
    const overflow=await page.evaluate(()=>[...document.querySelectorAll('.clinical-column,.rx-column')].some(c=>[...c.children].some(b=>b.getBoundingClientRect().bottom>c.getBoundingClientRect().bottom+1)));
    assert(!overflow,'Long prescriptions keep their clinical content inside each page');
    await page.screenshot({path:out+'/prescription-layout.png',fullPage:true});
    await page.goto('http://127.0.0.1:4199/');await page.addScriptTag({path:out+'/printer.js'});
    const count=await page.evaluate(branding=>{SaveonPrint.runtimeConfig.hospitalBranding=branding;document.body.innerHTML='<section class="invoice-copy">Patient copy</section><section class="invoice-copy">Office copy</section>';SaveonPrint.applyHospitalPrintBranding(document);SaveonPrint.applyHospitalPrintBranding(document);return document.querySelectorAll('[data-hospital-letterhead]').length;},profile.branding);
    assert.equal(count,2,'Each invoice copy has one header, without duplicates');
    console.log('PASS SAVEON headers, exact Bangla address, configured logo references, invoice copies and multipage prescription content. Test logo bytes are a placeholder; official asset still required.');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
