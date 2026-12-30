import { runtimeConfig } from '../../core/config/runtime-config';
import { escapePrintHtml } from './print-layout.utils';

export function hospitalIdentity() {
  return runtimeConfig.hospitalBranding ?? { name: 'MediProfit', address: '', phones: [], logoUrl: '' };
}

export function hospitalLetterheadHtml(compact = false): string {
  const identity = hospitalIdentity();
  const escape = escapePrintHtml;
  let logo = '';
  if (identity.logoUrl) {
    const url = new URL(identity.logoUrl, document.baseURI);
    if (['http:', 'https:'].includes(url.protocol) && url.origin === location.origin) {
      logo = `<img src="${escape(url.href)}" alt="${escape(identity.name)} logo" style="width:${compact ? '9mm' : '28mm'};height:${compact ? '7mm' : '20mm'};object-fit:contain;flex-shrink:0" />`;
    }
  }
  if (compact) return `<header data-hospital-letterhead style="display:flex;align-items:center;gap:1mm;border-bottom:1px solid #16724b;margin-bottom:.5mm;padding:0;font-family:Arial,'Noto Sans Bengali',sans-serif;break-inside:avoid">${logo}<div><strong style="font-size:7pt">${escape(identity.name)}</strong><div style="font-size:5pt;line-height:1.25">${escape(identity.address)}</div></div></header>`;
  return `<header data-hospital-letterhead style="display:flex;align-items:center;gap:4mm;border-bottom:1px solid #16724b;padding:2mm 0;margin-bottom:3mm;color:#183b30;font-family:Arial,'Noto Sans Bengali',sans-serif;break-inside:avoid">
    ${logo}<div style="flex:1;min-width:0;text-align:center"><strong style="display:block;font-size:16pt">${escape(identity.name)}</strong>
    ${identity.nameBn ? `<div style="font-size:11pt">${escape(identity.nameBn)}</div>` : ''}
    ${identity.tagline ? `<div style="font-size:9pt">${escape(identity.tagline)}</div>` : ''}
    <div style="font-size:9pt;line-height:1.5">${escape(identity.address)}</div>
    ${identity.directions ? `<div style="font-size:8pt;line-height:1.5">${escape(identity.directions)}</div>` : ''}
    ${identity.phones?.length ? `<div style="font-size:9pt">${escape(identity.phones.join(' · '))}</div>` : ''}</div></header>`;
}

export function applyHospitalPrintBranding(doc: Document): void {
  if (!runtimeConfig.hospitalBranding) return;
  if (doc.querySelector('[data-hospital-letterhead], [data-preprinted-letterhead]')) return;
  const labels = doc.querySelectorAll<HTMLElement>('.sticker, .label, .card');
  const containers = labels.length ? labels : doc.querySelectorAll<HTMLElement>('.invoice-copy, .sheet');
  if (containers.length) {
    containers.forEach(container => container.insertAdjacentHTML('afterbegin', hospitalLetterheadHtml(!!labels.length)));
  } else {
    doc.body.insertAdjacentHTML('afterbegin', hospitalLetterheadHtml());
  }
  if (doc === document) {
    const header = doc.querySelector<HTMLElement>('[data-hospital-letterhead]');
    header?.classList.add('hospital-native-print-header');
    if (!doc.getElementById('hospital-print-styles')) {
      const style = doc.createElement('style'); style.id = 'hospital-print-styles';
      style.textContent = '@media screen{.hospital-native-print-header{display:none!important}}@media print{.hospital-native-print-header{display:flex!important}}';
      doc.head.appendChild(style);
    }
  }
}

export async function printHospitalDocument(target: Window): Promise<void> {
  const doc = target.document;
  applyHospitalPrintBranding(doc);
  await doc.fonts.ready;
  const logos = Array.from(doc.querySelectorAll<HTMLImageElement>('[data-hospital-letterhead] img'));
  try {
    await Promise.all(logos.map(image => image.decode()));
  } catch {
    target.alert('The hospital logo could not be loaded. Check the configured logo file before printing.');
    return;
  }
  target.focus(); target.print();
}
