import { barcodeSvg } from '../../../shared/utils/barcode';
import { escapePrintHtml as esc } from '../../../shared/utils/print-layout.utils';
import type { LabelPatient, SampleLabel } from '../models/diagnostic-workflow.models';

export function labelAge(patient: LabelPatient, at: Date): string {
  if (patient.date_of_birth) {
    const [year, month, day] = patient.date_of_birth.slice(0, 10).split('-').map(Number);
    const months = (at.getFullYear() - year) * 12 + at.getMonth() + 1 - month - Number(at.getDate() < day);
    if (months >= 0) {
      if (!months) {
        const days = (Date.UTC(at.getFullYear(), at.getMonth(), at.getDate()) - Date.UTC(year, month - 1, day)) / 86400000;
        return days >= 0 ? days + 'D' : '';
      }
      return [months >= 12 ? Math.floor(months / 12) + 'Y' : '', months % 12 ? months % 12 + 'M' : ''].filter(Boolean).join(' ');
    }
  }
  return patient.reported_age_value == null ? '' :
    String(patient.reported_age_value) + (patient.reported_age_unit || '').slice(0, 1).toUpperCase();
}

export function buildSampleLabels(patient: LabelPatient, labels: SampleLabel[], at = new Date()): string {
  const age = labelAge(patient, at);
  const sex = patient.gender?.trim().slice(0, 1).toUpperCase();
  const stamp = new Intl.DateTimeFormat('en-GB', {
    day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true,
  }).format(at).replace(',', '').toUpperCase();
  const sheets = labels.map(({barcode, tests}) => {
    const names = tests.map(t => t.code && t.name.toUpperCase() !== t.code.toUpperCase()
      ? t.code + ' ' + t.name : t.name).join('  /  ');
    const codes = tests.map(t => t.code || t.name).join(' / ');
    return `<section class="label">
      ${barcodeSvg(barcode, barcode, 'CODE128', true)}
      <div class="identifier">${esc(barcode)}</div>
      <div class="tests" data-codes="${esc(codes)}">${esc(names)}</div>
      <div class="patient">${esc(patient.patient_number)}</div>
      <footer>${esc([sex, age].filter(Boolean).join('-'))} &nbsp; ${esc(stamp)}</footer>
    </section>`;
  });
  return `<!doctype html><html><head><meta charset="utf-8"><title>Sample stickers</title>
    <style>
      @page { size:40mm 25mm; margin:0 }
      * { box-sizing:border-box }
      body { margin:0; color:#000; background:white; font:700 7pt/1.08 Arial,sans-serif; text-align:center }
      .label { width:40mm; height:24.9mm; padding:1.2mm 1.3mm .8mm;
        display:grid; grid-template-rows:8.3mm 2.8mm minmax(0,1fr) 2.7mm 2.55mm; break-inside:avoid }
      .label + .label { break-before:page }
      svg { display:block; width:100%; height:100% }
      .identifier { font-size:7.1pt; letter-spacing:.12mm }
      .tests { font-size:8pt; overflow-wrap:anywhere; line-height:1.05 }
      .patient,footer { font-size:6.4pt }
      .patient,.identifier,footer { white-space:nowrap }
      @media screen {
        body { background:#e8eef2; display:flex; flex-wrap:wrap; justify-content:center; gap:12px; padding:14px }
        .label { background:white; border-radius:5px; box-shadow:0 1px 4px #16263a33 }
      }
      @media screen and (min-width:350px) { .label { zoom:2 } }
    </style></head><body data-preprinted-letterhead>${sheets.join('')}</body></html>`;
}

/** Use the rendered font metrics so no barcode, identifier or test code is clipped. */
export function fitSampleLabels(doc: Document): boolean {
  const fits = (node: HTMLElement) => node.scrollHeight <= node.clientHeight && node.scrollWidth <= node.clientWidth;
  for (const node of Array.from(doc.querySelectorAll<HTMLElement>('.tests,.identifier,.patient,footer'))) {
    for (let size = 7.5; size >= 5.5 && !fits(node); size -= .5) node.style.fontSize = size + 'pt';
    if (!fits(node) && node.dataset['codes']) {
      node.textContent = node.dataset['codes'];
      for (let size = 8; size >= 5.5; size -= .5) {
        node.style.fontSize = size + 'pt';
        if (fits(node)) break;
      }
    }
    if (!fits(node)) return false;
  }
  return true;
}
