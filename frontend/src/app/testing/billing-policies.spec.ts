import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { FinancialPoliciesComponent } from '../features/billing/pages/billing-settings/financial-policies.component';
import { BillingServiceApi } from '../features/billing/services/billing.service';
import { NotificationService } from '../core/services/notification.service';
import { BillingDeskComponent } from '../features/billing/pages/billing-desk/billing-desk.component';
import { reportDeliveryTime } from '../features/billing/services/invoice-printer';
import type { BillingInvoiceItem } from '../features/billing/models/billing.models';

describe('Financial policy administration', () => {
  let api: jasmine.SpyObj<BillingServiceApi>;
  let component: FinancialPoliciesComponent;
  beforeEach(() => {
    api = jasmine.createSpyObj('BillingServiceApi', ['operations', 'postOperation']);
    api.operations.and.returnValue(of([]));
    api.postOperation.and.returnValue(of({}));
    TestBed.configureTestingModule({providers: [
      {provide: BillingServiceApi, useValue: api},
      {provide: NotificationService, useValue: jasmine.createSpyObj('Notifications', ['success'])}
    ]});
    component = TestBed.createComponent(FinancialPoliciesComponent).componentInstance;
  });
  it('rejects invalid JSON before issuing a financial configuration request', () => {
    component.rulesText = '{invalid'; component.save();
    expect(api.postOperation).not.toHaveBeenCalled();
    expect(component.error).toBeTruthy();
  });
  it('saves effective dates and exact decimal strings as a new version', () => {
    component.effectiveFrom = '2026-11-19T10:00'; component.reason = 'Approved concession policy';
    component.rulesText = '{"discount_sharing":{"hospital":"70.25","doctor":"29.75"}}';
    component.save();
    const payload = api.postOperation.calls.mostRecent().args[1] as any;
    expect(payload.rules.discount_sharing.hospital).toBe('70.25');
    expect(payload.effective_from).toBe(new Date(component.effectiveFrom).toISOString());
    expect(component.busy).toBeFalse();
  });
  it('preserves the settlement request key and decimal amount after an error', () => {
    component.participant = 'doctor'; component.amount = '123.45'; component.settlementReason = 'Monthly earnings';
    api.postOperation.and.returnValue(throwError(() => Error('Network interrupted')));
    component.settle(); const first = api.postOperation.calls.mostRecent().args[1] as any;
    component.settle(); const retry = api.postOperation.calls.mostRecent().args[1] as any;
    expect(first.request_key).toBe(retry.request_key);
    expect(retry.amount).toBe('123.45');
  });
  it('keeps a copied historical policy intact while editing its new version', () => {
    const original = {id: 'policy', scope: 'item', selector: 'service', effective_from: '2026-11-19', reason: 'Original', rules: {max_percentage: '20'}};
    component.copy(original); component.rulesText = '{}';
    expect(original.rules.max_percentage).toBe('20');
    expect(component.reason).toBe('');
  });
});

describe('Invoice financial printing', () => {
  it('offers the latest test time for pickup only when all test estimates are known', () => {
    const tests = [
      {priority: 'normal', report_due_at: '2026-12-30T02:30:00'},
      {priority: 'urgent', report_due_at: '2026-12-29T22:30:00'},
      {priority: null},
    ] as BillingInvoiceItem[];
    expect(reportDeliveryTime(tests)).toBe('2026-12-30T02:30');
    tests[1].report_due_at = null;
    expect(reportDeliveryTime(tests)).toBeUndefined();
    expect(reportDeliveryTime([])).toBeUndefined();
  });
  function print(visible: boolean, priority?: string, due?: string): string {
    const desk = Object.create(BillingDeskComponent.prototype) as any;
    return desk.buildInvoicePrintHtml({invoice_number: 'INV-TEST', patient: {first_name: 'Test', last_name: 'Patient'},
      sub_total: '900.00', item_discount_amount: '100.00', invoice_discount_amount: '0.00', total_amount: '900.00', net_payable_amount: '450.00', paid_amount: '450.00', due_amount: '0.00', refunded_amount: '450.00', payments: [],
      items: [{service_name: 'Investigation', priority, report_due_at: due, quantity: '2', unit_price: '500.00', discount_percentage: '10.00', line_total: '900.00', financial_snapshot: {rules: {show_item_discounts: visible, hospital_name: 'Test Hospital <HQ>'}}}]});
  }
  it('prints the saved priority and report time without guessing missing times', () => {
    const html = print(true, 'urgent', '2026-12-29T14:00:00');
    expect(html).toContain('[URGENT]');
    expect(html).toContain('Est. 29/12/26');
    expect(print(true, 'stat')).toContain('[STAT]');
    expect(print(true, 'stat')).toContain('Confirm report time');
    expect(print(true)).not.toContain('Est.');
  });
  it('shows item discounts when configured and prints the current payable and refunds', () => {
    const html = print(true);
    expect(html).toContain('10.00% off');
    expect(html).toContain('Net payable after credits');
    expect(html).toContain('Refunded');
    expect(html).toContain('Investigation × 2');
    expect(html).not.toContain('Test Hospital');
  });
  it('defaults to three A5 sheets starting at Bill No. below the preprinted title', () => {
    const html = print(true);
    const doc = new DOMParser().parseFromString(html, 'text/html');
    expect(doc.body.hasAttribute('data-preprinted-letterhead')).toBeTrue();
    expect(doc.querySelector('header, .stationery, .receipt-title, img')).toBeNull();
    expect(html).toContain('margin: 34mm 6mm 12mm');
    const sheets = Array.from(doc.querySelectorAll('.invoice-copy'));
    expect(sheets.map(sheet => sheet.querySelector('.barcode b')?.textContent))
      .toEqual(['Office Copy', 'Lab Copy', 'Patient Copy']);
    for (const sheet of sheets) {
      expect(sheet.textContent?.trimStart()).toMatch(/^Bill No\. INV-TEST/);
      expect(sheet.querySelectorAll('.item').length).toBe(1);
      expect(sheet.querySelector('.closing footer')?.textContent)
        .toContain(sheet.querySelector('.barcode b')!.textContent!);
    }
  });
  it('keeps a single-copy choice for this reprint and restores preprinted copies on reopening', () => {
    const desk = Object.create(BillingDeskComponent.prototype);
    desk.latestInvoice = {id: 'demo', invoice_number: 'INV-TEST', patient: {first_name: 'Test'}, items: []};
    desk.buildPreviewUrl = () => 'preview';
    desk.router = {navigate: () => Promise.resolve(true)};
    desk.printInvoice();
    desk.updatePrintOptions({paper: 'plain', copies: 'lab', remarks: 'Reprint'});
    const preview = () => new DOMParser().parseFromString(desk.invoicePreviewHtml, 'text/html');
    expect(preview().querySelectorAll('.invoice-copy').length).toBe(1);
    expect(preview().querySelector('.barcode b')?.textContent).toBe('Lab Copy');
    expect(preview().querySelector('.receipt-title')).not.toBeNull();
    desk.closeInvoicePreview();
    desk.printInvoice();
    expect(preview().querySelectorAll('.invoice-copy').length).toBe(3);
    expect(preview().querySelector('header, .receipt-title, .note')).toBeNull();
  });
  it('hides item percentages while retaining the total discount and actual net amount', () => {
    const html = print(false);
    expect(html).not.toContain('10.00% off');
    expect(html).toContain('Item Discount');
    expect(html).toContain('450.00');
    expect(html).toContain('size: A5 portrait');
  });
});
