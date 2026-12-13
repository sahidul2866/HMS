import { printHospitalDocument } from './hospital-branding';
import { buildBarcodeSvg, escapePrintHtml } from './print-layout.utils';

export function printRadiologyEnvelopeLabel(payload: { patientNumber: string; patientName: string; visitNumber: string; studyName: string; reportNumber: string }): boolean {
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>Film Envelope Label</title><style>@page{size:100mm 70mm;margin:4mm}*{box-sizing:border-box}body{margin:0;font-family:Arial,sans-serif;color:#0f172a}.label{border:1px solid #1e3a8a;padding:4mm;width:92mm;height:62mm}.head{display:flex;justify-content:space-between;color:#1e3a8a;font-weight:700;font-size:12px}.patient{font-size:16px;font-weight:700;margin-top:3mm}.meta{font-size:11px;line-height:1.5;margin-top:2mm}.barcode{margin-top:3mm}.barcode svg{width:100%;height:15mm}.foot{margin-top:3mm;font-size:10px;color:#475569}</style></head><body><section class="label"><div class="head"><span>RADIOLOGY FILM</span><span>ENVELOPE</span></div><div class="patient">${escapePrintHtml(payload.patientName)}</div><div class="meta">Patient: ${escapePrintHtml(payload.patientNumber)}<br>Visit: ${escapePrintHtml(payload.visitNumber)}<br>Study: ${escapePrintHtml(payload.studyName)}<br>Report: ${escapePrintHtml(payload.reportNumber)}</div><div class="barcode">${buildBarcodeSvg(payload.reportNumber, payload.reportNumber)}</div><div class="foot">Keep this envelope with the original film/document.</div></section></body></html>`;
  const iframe = document.createElement('iframe');
  iframe.style.position = 'fixed'; iframe.style.right = '0'; iframe.style.bottom = '0'; iframe.style.width = '0'; iframe.style.height = '0'; iframe.style.border = '0';
  document.body.appendChild(iframe);
  const doc = iframe.contentDocument || iframe.contentWindow?.document;
  if (!doc) { document.body.removeChild(iframe); return false; }
  doc.open(); doc.write(html); doc.close();
  const win = iframe.contentWindow;
  if (!win) { document.body.removeChild(iframe); return false; }
  win.focus(); void printHospitalDocument(win); setTimeout(() => iframe.remove(), 300000); return true;
}
