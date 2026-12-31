// Run with node scripts/test-sample-labels.cjs from frontend. Uses synthetic identifiers only.
const {build} = require('esbuild');
const {chromium} = require('playwright');
const {BitArray, Code128Reader} = require('@zxing/library');
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs/promises');

(async () => {
  const root = path.resolve(__dirname, '..');
  const out = path.resolve(root, '../.runtime/sample-stickers');
  await fs.mkdir(out, {recursive:true});
  const bundle = await build({
    entryPoints:[path.join(root,'src/app/features/diagnostic-workflow/services/sample-label-printer.ts')],
    bundle:true, write:false, format:'iife', globalName:'Labels',
  });
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage({timezoneId:'Asia/Dhaka'});
    const patient = {patient_number:'PAT-20261231090000-DEMO', gender:'Male', date_of_birth:'2025-04-21'};
    const cbc = {code:'0617',name:'CBC'}, esr = {code:'0123',name:'ESR'};
    const cases = {
      sample: [
        {barcode:'V26123100000001',tests:[cbc]},
        {barcode:'V26123100000002',tests:[esr]},
        {barcode:'V26123100000003',tests:[cbc,esr]},
      ],
      long: [
        {barcode:'V26123100000004',tests:[{code:'0027',name:'A very long test name with <sample> & more words'}]},
        {barcode:'S26123100000005',tests:[{name:'Blood count'}]},
      ],
    };
    for (const [name,labels] of Object.entries(cases)) {
      await page.goto('about:blank');
      await page.addScriptTag({content:bundle.outputFiles[0].text});
      const html = await page.evaluate(({patient,labels}) =>
        Labels.buildSampleLabels(patient,labels,new Date('2026-12-31T03:05:00Z')), {patient,labels});
      await page.setContent(html);
      assert(await page.evaluate(() => Labels.fitSampleLabels(document)));
      assert.equal(await page.locator('.label').count(), labels.length);
      assert.equal(await page.locator('header,img,sample').count(), 0);
      assert.match(await page.locator('footer').first().innerText(), /M-1Y 8M.*31\/12\/2026 09:05 AM/);
      assert.equal(await page.locator('.patient').first().innerText(), patient.patient_number);
      if (name === 'sample') assert.match(await page.locator('.tests').last().innerText(), /0617 CBC.*0123 ESR/);
      await page.emulateMedia({media:'print'});
      for (const [i,svg] of (await page.locator('svg').all()).entries()) {
        for (const dpi of [203,300]) {
          const scan = await svg.evaluate(async (el,dpi) => {
            const img = new Image();
            img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(new XMLSerializer().serializeToString(el));
            await img.decode();
            const canvas=document.createElement('canvas');
            canvas.width=Math.round(el.getBoundingClientRect().width*dpi/96);
            canvas.height=100;
            const ctx=canvas.getContext('2d');
            ctx.drawImage(img,0,0,canvas.width,canvas.height);
            const row=ctx.getImageData(0,50,canvas.width,1);
            return Array.from({length:canvas.width},(_,x)=>row.data[x*4]<128);
          },dpi);
          const bits=new BitArray(scan.length);
          scan.forEach((black,x)=>{if(black)bits.set(x)});
          assert.equal(new Code128Reader().decodeRow(0,bits,null).getText(),labels[i].barcode);
        }
      }
      await page.pdf({path:path.join(out,name+'.pdf'),preferCSSPageSize:true,displayHeaderFooter:false});
      console.log(name,labels.length,'stickers, Code 128 read at 203 and 300 dpi');
    }
  } finally { await browser.close(); }
})().catch(err=>{console.error(err);process.exitCode=1});
