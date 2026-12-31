// Run from frontend with node scripts/test-a5-invoice.cjs. No API or database required.
const {build}=require('esbuild');
const {chromium}=require('playwright');
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const {BitArray, Code128Reader}=require('@zxing/library');

(async()=>{
  const root=path.resolve(__dirname,'..');
  const out=path.resolve(root,'../.runtime/a5-print');
  await fs.mkdir(out,{recursive:true});
  const {branding}=JSON.parse(await fs.readFile(path.join(root,'../deployment/hospitals/saveon.json'),'utf8'));
  const bundle=await build({stdin:{contents:`export {runtimeConfig} from './src/app/core/config/runtime-config';
    export {printHospitalDocument} from './src/app/shared/utils/hospital-branding';
    export {buildA5Invoice} from './src/app/features/billing/services/invoice-printer';`,
    resolveDir:root,loader:'ts'},format:'iife',globalName:'Receipt',bundle:true,write:false});
  const names=['Complete Blood Count','Serum Creatinine','Random Blood Sugar','Lipid Profile','Urine R/E','Thyroid Stimulating Hormone','Chest X-ray PA View','Whole Abdomen Ultrasound','ECG','ALT (SGPT)','ESR','Blood Group & Rh','Serum Uric Acid','Calcium','Electrolytes'];
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const page=await browser.newPage({viewport:{width:820,height:950},timezoneId:'Asia/Dhaka'});
    await page.route('http://127.0.0.1:4199/**',r=>r.request().url().endsWith('.jpg')
      ?r.fulfill({path:path.join(root,'src/assets/hospital/saveon-logo.jpg')})
      :r.fulfill({contentType:'text/html',body:'<!doctype html><html><body></body></html>'}));
    const labels = {
      all: ['Office Copy', 'Lab Copy', 'Patient Copy'], both: ['Office Copy', 'Patient Copy'],
      office: ['Office Copy'], lab: ['Lab Copy'], patient: ['Patient Copy'],
    };
    for(const [paper,copies,n] of [['preprinted','all',15],['preprinted','all',1],['plain','patient',15],
      ['preprinted','office',1],['preprinted','lab',1],['preprinted','patient',1],['preprinted','both',15],
      ['preprinted','all',24],['preprinted','all',26],['preprinted','all',63],['plain','all',63]]){
      const key=paper+'-'+copies+'-'+n;
      const count=labels[copies].length;
      await page.emulateMedia({media:'screen'});
      await page.goto('http://127.0.0.1:4199/');
      await page.addScriptTag({content:bundle.outputFiles[0].text});
      const items=Array.from({length:n},(_,i)=>({service_code:'TEST-'+String(i+1).padStart(3,'0'),
        service_name:n===63&&i%4===1?'A long investigation name for testing line breaks with a special character <sample> & more words':names[i%names.length],
        quantity:'1',unit_price:'200.00',line_total:'200.00',discount_amount:'0',discount_percentage:'0'}));
      const invoice={invoice_number:'INV-20261228041500-A1BC70FE',patient:{patient_number:'DEMO-043',first_name:'Sample',last_name:'Patient',phone:'01XXX-XXXXXX',gender:'Female'},
        created_at:'2026-12-28T04:15:00Z',referred_doctor_name:'Dr. Demo Physician',billed_by_name:'Training Desk',items,sub_total:n*200,
        invoice_discount_amount:100,total_amount:n*200-100,paid_amount:n===1?50:n*200-100,due_amount:n===1?50:0,
        payments:[{payment_method:'Cash',receipt_number:'DEMO-001',amount:n===1?50:n*200-100}],status:'posted'};
      const html=await page.evaluate(({invoice,branding,paper,copies,n})=>{
        Receipt.runtimeConfig.hospitalBranding=branding;
        const words = {1:'One Hundred',15:'Two Thousand Nine Hundred',24:'Four Thousand Seven Hundred',
          26:'Five Thousand One Hundred',63:'Twelve Thousand Five Hundred'};
        const options = paper==='preprinted' && copies==='all' && n===1
          ? undefined : {paper,copies,delivery:'2026-12-28T18:00'};
        return Receipt.buildA5Invoice(invoice,'36',`Taka ${words[n]} Only`,options);
      },{invoice,branding,paper,copies,n});
      await page.setContent(html);
      assert.equal(await page.evaluate(async()=>{
        let prints=0;
        window.print=()=>{prints++};
        await Receipt.printHospitalDocument(window);
        return prints;
      }),1,key+' should print all selected copies in one job');
      assert.equal(await page.locator('header').count(),paper==='plain'?count:0);
      assert.deepEqual(await page.locator('.barcode b').allTextContents(),labels[copies]);
      if(paper==='preprinted'){
        for(const sheet of await page.locator('.invoice-copy').all()){
          assert.match((await sheet.innerText()).trimStart(),/^Bill No\./);
          assert.equal(await sheet.locator('.stationery, .receipt-title, img').count(),0);
          const gap=await sheet.evaluate(el=>(el.querySelector('.identity').getBoundingClientRect().top-el.getBoundingClientRect().top)*25.4/96);
          assert(Math.abs(gap-34)<0.2,key+' preview starts at '+gap);
        }
      }
      await page.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(img=>img.decode()))});
      await page.emulateMedia({media:'print'});
      assert.equal(await page.locator('.invoice-copy').count(),count);
      assert.equal(await page.locator('.item').count(),n*count);
      assert.equal(await page.locator('.stationery:visible').count(),paper==='plain'?count:0);
      assert.equal(await page.locator('.receipt-title:visible').count(),paper==='plain'?count:0);
      assert.equal(await page.locator('.barcode svg').count(),count);
      // Rasterize at 300 dpi and read the full production-length identifier.
      const scan=await page.locator('.barcode svg').first().evaluate(async svg=>{
        const img=new Image();
        img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(svg));
        await img.decode();
        const canvas=document.createElement('canvas');
        canvas.width=Math.round(svg.getBoundingClientRect().width*300/96);
        canvas.height=100;
        const ctx=canvas.getContext('2d');
        ctx.drawImage(img,0,0,canvas.width,canvas.height);
        const row=ctx.getImageData(0,50,canvas.width,1);
        return Array.from({length:canvas.width},(_,i)=>row.data[i*4]<128);
      });
      const bits=new BitArray(scan.length);
      scan.forEach((black,i)=>{if(black)bits.set(i)});
      assert.equal(new Code128Reader().decodeRow(0,bits,null).getText(),invoice.invoice_number);
      assert.equal(await page.locator('.stamp').first().textContent(),n===1?'DUE':'PAID');
      const first=await page.locator('tr.item').first().evaluate(row=>row.getBoundingClientRect().top*25.4/96);
      const mm=first+(paper==='plain'?5:34);
      assert(Math.abs(mm-50.8)<1.5,key+' first row at '+mm);
      await page.pdf({path:path.join(out,key+'.pdf'),preferCSSPageSize:true,printBackground:true});
      await page.emulateMedia({media:'screen'});
      if(n===15)await page.locator('.invoice-copy').first().screenshot({path:path.join(out,key+'.png')});
      console.log(key,'first test at',mm.toFixed(2),'mm');
    }
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
