import type { User } from '../../core/models/auth.models';
import type { ConfigurationProfile } from '../../features/configuration/services/configuration.service';
import type { OPDVisit } from '../../features/opd/models/opd.models';
import { escapePrintHtml as esc, renderPrintLines } from './print-layout.utils';
import { barcodeSvg } from './barcode';

export type PrescriptionPayload = { visit: OPDVisit; doctor?: User | null; layoutProfile?: ConfigurationProfile | null };
// Same identity and contact information used by the project's billing letterhead.
const HOSPITAL = { name: 'MediProfit', mark: 'MP', address: '461, Firmview Super Market, Firmgate, Dhaka-1205', phone: '+8801720981682' };

function age(visit: OPDVisit): string {
  const p = visit.patient;
  if (p.date_of_birth) {
    const birth = new Date(p.date_of_birth + 'T00:00:00Z');
    const at = new Date(visit.visit_date.slice(0,10) + 'T00:00:00Z');
    if (Number.isFinite(+birth) && Number.isFinite(+at) && at >= birth) {
      let years = at.getUTCFullYear()-birth.getUTCFullYear();
      let months = at.getUTCMonth()-birth.getUTCMonth();
      let days = at.getUTCDate()-birth.getUTCDate();
      if(days<0){months--;days+=new Date(Date.UTC(at.getUTCFullYear(),at.getUTCMonth(),0)).getUTCDate();}
      if(months<0){years--;months+=12;}
      return `${years}Y ${months}M ${days}D`;
    }
  }
  return p.reported_age_value != null ? `${p.reported_age_value} ${p.reported_age_unit || 'years'} (reported)` : '—';
}
function date(value?: string | null): string {
  if(!value)return '—';
  const parsed=new Date(value.length===10?value+'T00:00:00+06:00':value);
  return Number.isFinite(+parsed) ? new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Dhaka',day:'2-digit',month:'2-digit',year:'numeric',...(value.length>10?{hour:'2-digit',minute:'2-digit'}:{})}).format(parsed) : value;
}
function clinical(title:string,value?:string|null):string {
  const lines=String(value||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
  return lines.length ? `<section class="clinical block"><h3>${esc(title)}</h3>${lines.map(line=>`<p>• ${esc(line.replace(/^[•\-]\s*/,''))}</p>`).join('')}</section>` : '';
}

/** Reference layout: hospital letterhead, patient band, clinical left / Rx right, doctor at bottom. */
export function buildOPDPrescriptionHtml({visit,doctor,layoutProfile}:PrescriptionPayload):string {
  const orders=visit.orders.filter(o=>o.status!=='cancelled');
  const medicines=orders.filter(o=>o.order_type==='prescription');
  const investigations=orders.filter(o=>o.order_type==='investigation');
  const footer=String(layoutProfile?.payload?.['footer_note'] || 'Please bring this prescription on follow-up.');
  // full_name / allergy are optional: not every backend branch sends them; fall back silently.
  const extra=visit as OPDVisit & {allergy?:string|null;patient:{full_name?:string|null}};
  const patientName=extra.patient.full_name || `${visit.patient.first_name} ${visit.patient.last_name}`.trim();
  const doctorName=doctor?.opd_prescription_header_name || visit.consulting_doctor_name;
  const left=[clinical('Vital',visit.vital_signs),clinical('Chief Complaint',visit.chief_complaint),clinical('Clinical History',visit.history_of_present_illness),clinical('Past Illness',visit.past_history),clinical('Allergy',extra.allergy),clinical('Examination',visit.examination_note),clinical('Diagnosis',[visit.provisional_diagnosis,visit.final_diagnosis].filter(Boolean).join('\n')),clinical('Investigations / Reports',investigations.map(o=>[o.item_name,o.result_text ? `Report: ${o.result_text}` : '',o.instructions].filter(Boolean).join('\n')).join('\n')),clinical('Advice',visit.follow_up_note),clinical('Follow Up',visit.follow_up_date ? date(visit.follow_up_date) : '')].join('');
  const rx=medicines.map((o,i)=>`<section class="medicine block"><div class="medicine-name"><span class="number">${i+1}.</span><strong>${esc(o.item_name)}</strong></div><div class="directions">${String(o.instructions || '-').split(/\r?\n/).map((line,index,lines)=>`<div class="print-line">${esc(line)}${index===lines.length-1?` <span class="quantity">(Qty: ${esc(o.quantity)})</span>`:''}</div>`).join('')}</div></section>`).join('');
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Prescription - ${esc(visit.visit_number)}</title><style>
@page{size:A4 portrait;margin:8mm}*{box-sizing:border-box}html,body{margin:0;padding:0;background:white;color:#202020;font:10pt Arial,'Nirmala UI',sans-serif}body{-webkit-print-color-adjust:exact;print-color-adjust:exact}.sheet{width:194mm;height:280mm;margin:0 auto;display:flex;flex-direction:column;break-after:page;page-break-after:always}.sheet:last-child{break-after:auto;page-break-after:auto}.letterhead{background:#147d80;color:white;min-height:25mm;display:flex;align-items:center;justify-content:space-between;gap:5mm;padding:4mm}.brand{display:flex;align-items:center;gap:3mm}.mark{width:15mm;height:15mm;border:1px solid white;border-radius:4mm;display:grid;place-items:center;font-size:20pt;font-weight:800}.brand-name{font-size:21pt;font-weight:800}.brand-sub{font-size:8pt;margin-top:1mm}.address{max-width:61mm;font-size:9pt;line-height:1.45}.contact{min-width:31mm;font-size:9pt;line-height:1.5}.contact strong{font-size:11pt;display:block}.identity{position:relative;display:grid;grid-template-columns:55% 45%;gap:4mm;padding:10mm 3mm 3mm;border-bottom:1px solid #707070;font-size:9pt;line-height:1.4}.title{position:absolute;top:2mm;left:50%;transform:translateX(-50%);border:1px solid #404040;text-align:center;padding:1mm 7mm;margin:0;font-size:11pt;white-space:nowrap}.patient-barcode svg,.visit-barcode svg{display:block;width:55mm;height:9mm}.identity dl{margin:0;display:grid;grid-template-columns:30mm 1fr}.identity dt{font-weight:bold}.identity dd{margin:0;overflow-wrap:anywhere}.identity-right{padding-left:4mm}.body-grid{flex:1;min-height:0;display:grid;grid-template-columns:43% 57%;grid-template-rows:minmax(0,1fr);padding:3mm 3mm 0}.clinical-column{padding-right:5mm;min-width:0;min-height:0}.rx-column{border-left:1px solid #555;padding-left:4mm;min-width:0;min-height:0}.rx-mark{font:22pt Georgia,serif;margin:0 0 3mm}.clinical{margin-bottom:3mm}.clinical h3{font-size:9pt;margin:0 0 1mm;font-weight:bold}.clinical p{font-size:9pt;line-height:1.35;margin:0 0 .6mm;overflow-wrap:anywhere}.medicine{margin-bottom:3mm;font-size:10.5pt;line-height:1.3;overflow-wrap:anywhere}.medicine-name{display:flex;gap:2mm}.number{min-width:5mm}.medicine-name strong{font-weight:500}.directions{padding-left:7mm}.quantity{font-size:8pt;color:#555;white-space:nowrap}.print-line{white-space:pre-wrap;overflow-wrap:anywhere}.doctor{padding:3mm 3mm 2mm;font-size:9pt;line-height:1.35;min-height:24mm;flex-shrink:0}.signature-space{height:8mm}.doctor strong{font-size:10pt}.doctor .print-line{margin-top:.3mm}.page-footer{flex-shrink:0}.print-meta{border-top:1px solid #777;display:flex;justify-content:space-between;gap:3mm;padding:1mm 3mm;font-size:7pt}.footer-band{background:#147d80;color:#fff;display:flex;justify-content:space-between;align-items:center;gap:5mm;padding:2.5mm 3mm;font-size:8pt}.muted{color:#666}.continuation{font-size:8pt;color:#666;margin-bottom:2mm}@media screen{body{background:#e8eef0;padding:12px}.sheet{background:#fff;box-shadow:0 2px 12px #0002;margin-bottom:16px}}@media print{.sheet{margin:0}.block{break-inside:avoid}}
</style></head><body><main class="sheet">
<header class="letterhead"><div class="brand"><div class="mark" aria-label="MediProfit logo">${HOSPITAL.mark}</div><div><div class="brand-name">${HOSPITAL.name}</div><div class="brand-sub">Hospital Growth Platform</div></div></div><div class="address">${esc(HOSPITAL.address)}</div><div class="contact">Contact<strong>${esc(HOSPITAL.phone)}</strong></div></header>
<section class="identity"><h1 class="title">OPD Prescription</h1><div><div class="patient-barcode">${barcodeSvg(visit.patient.patient_number,'')}</div><dl><dt>MRN</dt><dd>${esc(visit.patient.patient_number)}</dd><dt>Name</dt><dd>${esc(patientName)}</dd><dt>Age / Gender</dt><dd>${esc(age(visit))} / ${esc(visit.patient.gender || '—')}</dd><dt>Department</dt><dd>${esc(visit.department_name)}</dd></dl></div><div class="identity-right"><div class="visit-barcode">${barcodeSvg(visit.visit_number,'')}</div><dl><dt>Prescription ID</dt><dd>${esc(visit.visit_number)}</dd><dt>Visit Date &amp; Time</dt><dd>${esc(date(visit.slot_start_at || visit.visit_date))}</dd><dt>Mobile</dt><dd>${esc(visit.patient.phone || '—')}</dd></dl></div></section>
<section class="body-grid"><div class="clinical-column">${left || '<p class="muted block">No clinical notes recorded.</p>'}</div><div class="rx-column"><div class="rx-mark">℞</div>${rx || '<p class="muted block">No medicines prescribed.</p>'}</div></section>
<section class="doctor"><div class="signature-space"></div><strong>${esc(doctorName)}</strong>${renderPrintLines(doctor?.opd_prescription_header_degrees,'')}${renderPrintLines(doctor?.opd_prescription_header_specialty || visit.department_name,'')}${renderPrintLines(doctor?.opd_prescription_header_workplace || HOSPITAL.name,'')}${doctor?.opd_prescription_header_chamber ? renderPrintLines(doctor.opd_prescription_header_chamber,'') : ''}</section>
<footer class="page-footer"><div class="print-meta"><span>Printing Date &amp; Time: ${esc(date(new Date().toISOString()))}</span><span class="page-number">Page 1 of 1</span><span>Software by: MediProfit</span></div><div class="footer-band"><span>${esc(footer)}</span><strong>${HOSPITAL.name}</strong></div></footer>
</main></body></html>`;
}

/** Paginate both columns independently. Never shrink text or clip clinical content. */
export function paginateOPDPrescription(doc:Document):void {
  const first=doc.querySelector<HTMLElement>('.sheet');if(!first)return;
  const template=first.cloneNode(true) as HTMLElement;
  const pending=(selector:string)=>Array.from(first.querySelector(selector)!.children).filter(el=>!el.classList.contains('rx-mark')).map(el=>el as HTMLElement);
  const queues=[pending('.clinical-column'),pending('.rx-column')];
  let sheet=first;let page=0;
  do {
    if(page){sheet=template.cloneNode(true) as HTMLElement;doc.body.appendChild(sheet);}
    const columns=[sheet.querySelector<HTMLElement>('.clinical-column')!,sheet.querySelector<HTMLElement>('.rx-column')!];
    columns.forEach((column,index)=>{
      column.innerHTML=index?'<div class="rx-mark">℞'+(page?' <small class="continuation">continued</small>':'')+'</div>':'';
      const bottom=()=>column.getBoundingClientRect().bottom;
      while(queues[index].length){
        const block=queues[index][0];column.appendChild(block);
        if(block.getBoundingClientRect().bottom<=bottom()+.5){queues[index].shift();continue;}
        block.remove();
        if(column.querySelector('.block'))break;
        // A single very long note/instruction needs safe word-level continuation.
        const words=(block.textContent||'').trim().split(/\s+/);let lo=1,hi=words.length,best=0;
        const part=doc.createElement('section');part.className=block.className;column.appendChild(part);
        while(lo<=hi){const mid=Math.floor((lo+hi)/2);part.textContent=words.slice(0,mid).join(' ');if(part.getBoundingClientRect().bottom<=bottom()+.5){best=mid;lo=mid+1;}else hi=mid-1;}
        if(!best)throw new Error('Prescription header/footer leaves insufficient writing space');
        part.textContent=words.slice(0,best).join(' ');queues[index].shift();
        if(best<words.length){const rest=doc.createElement('section');rest.className=block.className;rest.textContent=words.slice(best).join(' ');queues[index].unshift(rest);}
        break;
      }
    });page++;
  }while(queues.some(q=>q.length));
  doc.querySelectorAll('.page-number').forEach((el,i)=>el.textContent=`Page ${i+1} of ${page}`);
}

export function printOPDPrescription(payload:PrescriptionPayload):boolean {
  const frame=document.createElement('iframe');frame.title='Prescription print';frame.style.cssText='position:fixed;left:-10000px;top:0;width:210mm;height:297mm;border:0';
  document.body.appendChild(frame);const doc=frame.contentDocument;const win=frame.contentWindow;
  if(!doc||!win){frame.remove();return false;}
  doc.open();doc.write(buildOPDPrescriptionHtml(payload));doc.close();
  void doc.fonts.ready.then(()=>{
    paginateOPDPrescription(doc);
    win.addEventListener('afterprint',()=>frame.remove(),{once:true});
    win.focus();win.print();
    // Keep the document alive while the system print dialog is in use.
    setTimeout(()=>frame.remove(),300000);
  });
  return true;
}
