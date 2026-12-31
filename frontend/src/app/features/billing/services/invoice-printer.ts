import type { BillingInvoice } from '../models/billing.models';
import { hospitalLetterheadHtml } from '../../../shared/utils/hospital-branding';
import { escapePrintHtml as esc } from '../../../shared/utils/print-layout.utils';
import { barcodeSvg } from '../../../shared/utils/barcode';

// The stationery already includes the 27 mm letterhead and the 7 mm title.
export const PREPRINTED_TOP_MM = 34;

const copyRecipients = {
  all: ['Office', 'Lab', 'Patient'],
  both: ['Office', 'Patient'],
  office: ['Office'],
  lab: ['Lab'],
  patient: ['Patient'],
} as const;

export const INVOICE_COPY_CHOICES = Object.entries(copyRecipients).map(([value, recipients]) => ({
  value,
  label: recipients.length === 1 ? `${recipients[0]} only` : recipients.join(' + '),
}));

export interface InvoicePrintOptions {
  paper: 'preprinted' | 'plain';
  copies: keyof typeof copyRecipients;
  delivery?: string;
  remarks?: string;
}

export const DEFAULT_INVOICE_PRINT_OPTIONS: Readonly<InvoicePrintOptions> = {
  paper: 'preprinted', copies: 'all',
};

/** Prefill the local pickup field only when every test has a known estimate. */
export function reportDeliveryTime(items: BillingInvoice['items']): string | undefined {
  const tests = items.filter(item => item.priority);
  if (!tests.length) return undefined;
  const times = tests.map(test => Date.parse(test.report_due_at || ''));
  if (!times.every(Number.isFinite)) return undefined;
  const last = new Date(Math.max(...times));
  return new Date(last.getTime() - last.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

const money = new Intl.NumberFormat('en-BD', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const amount = (value: number | string | undefined) => money.format(Number(value ?? 0));
const dateTime = (value?: string) => {
  if (!value || !Number.isFinite(Date.parse(value))) return '';
  return new Date(value).toLocaleString('en-GB', {
    day: '2-digit', month: '2-digit', year: '2-digit', hour: '2-digit', minute: '2-digit', hour12: true,
  }).replace(',', '');
};

/** One physical A5 sheet per copy for a typical bill. Repeating the complete
 * thead keeps the identity and first line aligned on continuation sheets. */
export function buildA5Invoice(invoice: BillingInvoice, age: string, words: string,
                               options: InvoicePrintOptions = DEFAULT_INVOICE_PRINT_OPTIONS): string {
  const patient = invoice.patient;
  const name = patient.full_name || [patient.first_name, patient.last_name].filter(Boolean).join(' ');
  const code = esc(invoice.invoice_number);
  const referrals = [
    invoice.referred_doctor_name,
    ...(invoice.additional_referrals ?? []).map(row => row.position + '. ' + row.name),
  ].filter(Boolean).join(' · ');
  const barcode = barcodeSvg(invoice.invoice_number, invoice.invoice_number, 'CODE128', true);
  const plain = options.paper === 'plain';
  const topMargin = plain ? '5mm' : `${PREPRINTED_TOP_MM}mm`;
  const discount = Number(invoice.item_discount_amount ?? 0);
  const extra = Number(invoice.invoice_discount_amount ?? 0);
  const gross = Number(invoice.sub_total) + discount;
  const net = invoice.net_payable_amount ?? invoice.total_amount;
  const due = Number(invoice.due_amount);
  const voided = invoice.status === 'void';
  const mark = voided ? 'VOID' : invoice.status === 'consolidated' ? 'CONSOLIDATED' :
    due > 0 ? 'DUE' : Number(invoice.overpaid_amount) > 0 ? 'CREDIT' :
    Number(invoice.refunded_amount) > 0 && Number(net) === 0 ? 'REFUNDED' : 'PAID';
  const summary = (label: string, value: number | string | undefined, strong = false) =>
    `<div class="sum${strong ? ' strong' : ''}"><span>${label}</span><span>${amount(value)}</span></div>`;
  const rows = invoice.items.map(item => {
    const qty = Number(item.quantity || 1);
    const show = item.financial_snapshot?.rules?.show_item_discounts !== false;
    const priority = item.priority === 'stat' ? 'STAT' : item.priority === 'urgent' ? 'URGENT' : '';
    const itemName = (priority ? `<b>[${priority}]</b> ` : '') + esc(item.service_name) + (qty !== 1 ? ` × ${qty}` : '');
    const details = [
      item.report_due_at ? `Est. ${esc(dateTime(item.report_due_at))}` : priority ? 'Confirm report time' : '',
      qty !== 1 ? `${amount(item.unit_price)} each` : '',
      show && Number(item.discount_percentage) ? `${esc(item.discount_percentage)}% off` : '',
      item.room_number ? `Room ${esc(item.room_number)}` : '',
    ].filter(Boolean);
    // Gross prices add to Item Total. The summary deducts discounts exactly once.
    const price = Number(item.line_total) + Number(item.discount_amount ?? 0);
    return `<tr class="item"><td>${esc(item.service_code || '')}</td><td>${itemName}${details.length ? ` <small>${details.join(' · ')}</small>` : ''}</td><td>${amount(price)}</td></tr>`;
  }).join('');
  const receipts = (invoice.payments || []).map(p => {
    const detail = [p.receipt_number, p.payment_method, p.payment_provider, p.reference_number, p.status, amount(p.amount)]
      .filter(Boolean).map(v => esc(v)).join(' · ');
    return `<div class="proof">${detail}</div>`;
  }).join('');
  const rules = invoice.items.find(i => i.financial_snapshot?.rules)?.financial_snapshot?.rules;
  const heading = !plain ? '' : rules?.hospital_name
    ? `<header data-hospital-letterhead><strong>${esc(rules.hospital_name)}</strong><div>${esc(rules.hospital_address)} ${esc(rules.hospital_contact)}</div></header>`
    : hospitalLetterheadHtml();
  const copy = (label: string) => `
    <section class="invoice-copy">
      <table>
        <colgroup><col class="code"><col><col class="price"></colgroup>
        <thead>
          <tr><td colspan="3" class="patient-block">
            ${plain ? `<div class="stationery">${heading}</div><div class="receipt-title">MONEY RECEIPT</div>` : ''}
            <div class="identity">
              <div class="personal">
                <div><b>Bill No.</b> ${code} &nbsp; <b>Date</b> ${esc(dateTime(invoice.created_at))}</div>
                <div><b>Name</b> ${esc(name)} &nbsp; <span class="mrn">${esc(patient.patient_number)}</span></div>
                <div><b>Age</b> ${esc(age)} &nbsp; <b>Gender</b> ${esc(patient.gender || '-')} &nbsp; <b>Contact</b> ${esc(patient.phone || '-')}</div>
                <div><b>Ref. by</b> ${esc(referrals || '-')}</div>
              </div>
              <div class="barcode">${barcode}<b>${label}</b></div>
            </div>
          </td></tr>
          <tr class="columns"><th>Code</th><th>Test Name / Service</th><th>Price (Tk.)</th></tr>
        </thead>
        <tbody>${rows}</tbody>
        <tbody class="closing"><tr><td colspan="3">
          <div class="balance">
            <div>
              ${options.remarks ? `<div class="note"><b>Remarks</b> ${esc(options.remarks)}</div>` : ''}
              ${options.delivery ? `<div><b>Delivery date</b> ${esc(dateTime(options.delivery))}</div>` : ''}
              <div class="stamp">${mark}</div>
            </div>
            <div>
              ${summary('Item Total Tk.', gross)}
              ${discount ? summary('(-) Item Discount', discount) : ''}
              ${extra ? summary('(-) Extra Discount', extra) : ''}
              ${Number(invoice.credited_amount) ? summary('(-) Return credit', invoice.credited_amount) : ''}
              ${summary(Number(invoice.credited_amount) || Number(net) !== Number(invoice.total_amount) ? 'Net payable after credits' : 'Net Payable Tk.', net, true)}
              ${Number(invoice.refunded_amount) ? summary('Refunded', invoice.refunded_amount) : ''}
              ${summary('Paid Tk.', invoice.paid_amount)}
              ${Number(invoice.overpaid_amount) ? summary('Credit Tk.', invoice.overpaid_amount) : ''}
              ${summary('Due Tk.', voided ? 0 : due, true)}
            </div>
          </div>
          <div class="words"><b>${Number(net) !== Number(invoice.total_amount) ? 'Original total in words' : 'In words'}</b> ${esc(words)}${!voided && due > 0 && invoice.due_in_words ? `<br><b>Due in words</b> ${esc(invoice.due_in_words)}` : ''}</div>
          <div class="payments">${receipts}</div>
          <footer><span>Prepared by &nbsp; ${esc(invoice.billed_by_name || 'Billing Desk')}</span><span>${code} &nbsp; ${label}</span></footer>
        </td></tr></tbody>
      </table>
    </section>`;

  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${code}</title>
    <style>
      @page { size: A5 portrait; margin: ${topMargin} 6mm 12mm; }
      * { box-sizing:border-box }
      body { margin:0; font:9pt/1.2 Arial,'Nirmala UI',sans-serif; color:#111; overflow-wrap:anywhere; font-variant-numeric:tabular-nums }
      table { width:100%; border-spacing:0; table-layout:fixed }
      td, th { text-align:left; vertical-align:top; padding:0; font-weight:normal }
      thead { display:table-header-group }
      tr,.closing,.proof,footer { break-inside:avoid }
      .item:last-child { break-after:avoid }
      .invoice-copy + .invoice-copy { break-before:page }
      .stationery { min-height:22mm; text-align:center; font-size:8pt; display:flex; flex-direction:column; justify-content:center; align-items:center }
      .stationery [data-hospital-letterhead] { width:100%; margin:0!important; padding:0!important; border:0!important; line-height:1.12 }
      .stationery header img { width:21mm!important; height:16mm!important }
      .stationery header strong { font-size:13pt!important }
      .stationery header div div { font-size:7.2pt!important; line-height:1.2!important }
      .stationery header div div:nth-of-type(2),.stationery header div div:nth-of-type(4) {display:none}
      .receipt-title { height:7mm; line-height:4mm; text-align:center; font-size:9pt; font-weight:700; letter-spacing:.35mm }
      .identity { display:grid; grid-template-columns:minmax(0,1fr) 45mm; gap:1.5mm; min-height:12.8mm; font-size:8pt; line-height:3.2mm }
      .personal b { margin-right:.7mm }
      .mrn { font-size:7.2pt }
      .barcode { text-align:center; font-size:8.5pt; letter-spacing:.1mm }
      .id-barcode-svg { display:block; width:100%; height:9.5mm }
      .columns th { height:4mm; vertical-align:middle; border-block:.22mm solid #222; font-weight:bold; font-size:8.4pt }
      col.code { width:27mm } col.price { width:26mm }
      .item td { padding:.4mm 1mm .4mm 0; line-height:1.15 }
      .item td:first-child { font-size:7.5pt; padding-top:.7mm }
      .item td:last-child,.columns th:last-child { text-align:right; padding-right:0; white-space:nowrap }
      .item small { font-size:7.4pt }
      .closing td { padding-top:1.2mm; border-top:.22mm solid #222; font-size:8.4pt }
      .balance { display:grid; grid-template-columns:minmax(0,1fr) 59mm; gap:3mm }
      .sum,footer { display:flex; justify-content:space-between; gap:2mm }
      .sum { padding:.35mm 0 } .sum span:last-child {white-space:nowrap}
      .strong { font-weight:700 }
      .stamp { font-weight:800; font-size:15pt; letter-spacing:.35mm; text-align:center; margin-top:2mm }
      .words,.payments { margin-top:1mm }
      .proof { font-size:7.3pt; padding:.3mm 0 }
      footer { border-top:.2mm solid #aaa; margin-top:2mm; padding-top:1.2mm; font-size:7.8pt }
      @media screen {
        body { background:#e4e9ee; padding:3mm 0 }
        .invoice-copy { width:148mm; min-height:210mm; background:white; padding:${topMargin} 6mm 12mm; margin:0 auto 4mm; box-shadow:0 1px 6px #0002 }
      }
      @media print {
        .invoice-copy { width:100% }
      }
    </style></head><body class="${plain ? 'plain' : 'preprinted'}"${plain ? '' : ' data-preprinted-letterhead'}>
    ${copyRecipients[options.copies].map(recipient => copy(`${recipient} Copy`)).join('')}
    </body></html>`;
}
