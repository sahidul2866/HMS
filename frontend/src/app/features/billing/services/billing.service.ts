import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { ApiCacheService } from '../../../core/services/api-cache.service';
import { ApiBaseService } from '../../../core/services/api-base.service';
import { DataSyncService } from '../../../core/services/data-sync.service';
import {
  BillingType,
  BillingInvoice,
  BillingInvoiceFilters,
  BillingInvoiceListItem,
  BillingInvoiceSticker,
  BillingInvoicePreview,
  BillingDraft,
  PrescriptionLookup,
  BillingReferralSummary,
  BillingSummary,
  BillingInvoiceVoidPayload,
  BillingPaymentPayload,
  BillingRefundPayload,
  BillingReturnPayload,
  BillingInvoiceItemPayload,
  BillingSettings,
  BillingService,
  ReferredDoctor,
  CreateReferredDoctorPayload,
  CreateBillingInvoicePayload,
  CreateBillingServicePayload,
  UpdateBillingServiceControlsPayload,
} from '../models/billing.models';

@Injectable({ providedIn: 'root' })
export class BillingServiceApi extends ApiBaseService {
  patientAdvances(patientId:string):Observable<Array<{id:string;receipt_number:string;balance_amount:string}>>{return this.http.get<Array<{id:string;receipt_number:string;balance_amount:string}>>(this.url('/billing/patient-advances/'+patientId));}

  private readonly cache = inject(ApiCacheService);
  private readonly dataSync = inject(DataSyncService);

  listTypes(): Observable<BillingType[]> { return this.http.get<BillingType[]>(this.url('/billing/types')); }
  createType(payload: {code:string;name:string;department:string}): Observable<BillingType> { return this.http.post<BillingType>(this.url('/billing/types'),payload); }
  listDoctors(): Observable<ReferredDoctor[]> { return this.http.get<ReferredDoctor[]>(this.url('/billing/doctors')); }
  findReferrers(params: { q: string } | { referrer_id: string }): Observable<ReferredDoctor[]> {
    return this.http.get<ReferredDoctor[]>(this.url('/billing/referrers'), { params });
  }
  createDoctor(payload: CreateReferredDoctorPayload): Observable<ReferredDoctor> {
    return this.http.post<ReferredDoctor>(this.url('/billing/doctors'), payload);
  }
  operations<T>(path:string): Observable<T> { return this.http.get<T>(this.url('/billing/'+path)); }
  postOperation<T>(path:string,payload:unknown): Observable<T> { return this.http.post<T>(this.url('/billing/'+path),payload); }
  amendInvoice(id:string,payload:unknown): Observable<BillingInvoice> { return this.http.patch<BillingInvoice>(this.url('/billing/invoices/'+id),payload); }

  refreshServices():Observable<BillingService[]> {this.cache.clear('billing:services:v5');return this.listServices();}

  listServices(): Observable<BillingService[]> {
    return this.cache.getPersistent('billing:services:v5', () => this.http.get<BillingService[]>(this.url('/billing/services')));
  }

  getSettings(): Observable<BillingSettings> {
    return this.cache.getPersistent('billing:settings', () => this.http.get<BillingSettings>(this.url('/billing/settings')));
  }

  updateSettings(payload: {
    max_item_discount_percentage: number;
    max_item_discount_amount?: number | null;
    max_invoice_discount_percentage: number;
    max_invoice_discount_amount?: number | null;
    default_referral_percentage: number;
  }): Observable<BillingSettings> {
    return this.http.patch<BillingSettings>(this.url('/billing/settings'), payload).pipe(
      tap(() => {
        this.clearSettingsCache();
        this.publishBillingEvent('data.updated', 'billing_settings', null, 'Billing settings updated.');
      })
    );
  }

  createService(payload: CreateBillingServicePayload): Observable<BillingService> {
    return this.http.post<BillingService>(this.url('/billing/services'), payload).pipe(
      tap((service) => {
        this.clearServicesCache();
        this.publishBillingEvent('data.updated', 'billing_service', service.id, 'Billing service list updated.');
      })
    );
  }

  updateServiceControls(id: string, payload: UpdateBillingServiceControlsPayload): Observable<BillingService> {
    return this.http.patch<BillingService>(this.url(`/billing/services/${id}/controls`), payload).pipe(
      tap((service) => {
        this.clearServicesCache();
        this.publishBillingEvent('data.updated', 'billing_service', service.id, 'Billing service list updated.');
      })
    );
  }

  listInvoices(filters: BillingInvoiceFilters = {}): Observable<BillingInvoiceListItem[]> {
    const params = new URLSearchParams();
    if (filters.referral_name) params.set('referral_name', filters.referral_name);
    if (filters.limit != null) params.set('limit', String(filters.limit));
    if (filters.offset != null) params.set('offset', String(filters.offset));
    if (filters.q) params.set('q', filters.q);
    if (filters.internal_referral_user_id) params.set('internal_referral_user_id', filters.internal_referral_user_id);
    if (filters.status) params.set('status', filters.status);
    if (filters.payment_status) params.set('payment_status', filters.payment_status);
    if (filters.source_module) params.set('source_module', filters.source_module);
    if (filters.date_from) params.set('date_from', filters.date_from);
    if (filters.date_to) params.set('date_to', filters.date_to);
    const query = params.toString();
    return this.cache.get(`billing:invoices:${query}`, () => this.http.get<BillingInvoiceListItem[]>(this.url(`/billing/invoices${query ? `?${query}` : ''}`)));
  }

  getInvoice(invoiceId: string): Observable<BillingInvoice> {
    return this.cache.get(`billing:invoice:${invoiceId}`, () => this.http.get<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}`)));
  }

  getInvoiceStickers(invoiceId: string): Observable<BillingInvoiceSticker[]> {
    return this.http.get<BillingInvoiceSticker[]>(this.url(`/billing/invoices/${invoiceId}/stickers`));
  }

  previewInvoice(discount_percentage: number, items: BillingInvoiceItemPayload[], context: Record<string, unknown> = {}): Observable<BillingInvoicePreview> {
    return this.http.post<BillingInvoicePreview>(this.url('/billing/invoices/preview'), { discount_percentage, items, ...context });
  }

  getOpdDraft(visitId: string): Observable<BillingDraft> {
    return this.cache.get(`billing:draft:opd:${visitId}`, () => this.http.get<BillingDraft>(this.url(`/billing/drafts/opd-visit/${visitId}`)));
  }

  /** Always refresh the remaining orders, including after a partial prescription bill. */
  getPrescriptionDraft(code: string): Observable<PrescriptionLookup> {
    return this.http.get<PrescriptionLookup>(this.url('/billing/drafts/opd-prescription'), { params: { code } });
  }

  getIpdDraft(admissionId: string, stage: 'interim' | 'final'): Observable<BillingDraft> {
    return this.cache.get(`billing:draft:ipd:${admissionId}:${stage}`, () => this.http.get<BillingDraft>(this.url(`/billing/drafts/ipd-admission/${admissionId}?stage=${encodeURIComponent(stage)}`)));
  }

  createInvoice(payload: CreateBillingInvoicePayload): Observable<BillingInvoice> {
    return this.http.post<BillingInvoice>(this.url('/billing/invoices'), payload).pipe(
      tap((invoice) => {
        this.clearInvoiceCache(invoice.id);
        this.publishInvoiceEvent('billing.invoice.updated', invoice, 'Invoice list updated.');
      })
    );
  }

  voidInvoice(invoiceId: string, payload: BillingInvoiceVoidPayload): Observable<BillingInvoice> {
    return this.http.post<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/void`), payload).pipe(
      tap((invoice) => {
        this.clearInvoiceCache(invoiceId);
        this.publishInvoiceEvent('billing.invoice.updated', invoice, 'Invoice status updated.');
      })
    );
  }

  paymentOptions() { return this.http.get<{mobile_providers:string[];bank_accounts:Array<{id:string;name:string}>}>(this.url('/billing/payment-options')); }
  collectBatch(invoiceId:string,request_id:string,payments:import('../components/split-payment.component').PaymentEntry[]) {
    return this.http.post<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/payment-batches`),{request_id,payments}).pipe(tap(invoice=>{this.clearInvoiceCache(invoice.id);this.publishInvoiceEvent('billing.payment.received',invoice,'Payment status updated.');}));
  }
  resolvePayment(invoiceId:string,paymentId:string,status:string,reason:string) {
    return this.http.put<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/payments/${paymentId}/status`),{status,reason}).pipe(tap(invoice=>this.clearInvoiceCache(invoice.id)));
  }
  collectPayment(invoiceId: string, payload: BillingPaymentPayload): Observable<BillingInvoice> {
    payload = { ...payload, request_key: payload.request_key ?? crypto.randomUUID() };
    return this.http.post<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/payments`), payload).pipe(
      tap((invoice) => {
        this.clearInvoiceCache(invoiceId);
        this.publishInvoiceEvent('billing.payment.received', invoice, 'Payment status updated.');
      })
    );
  }

  createRefund(invoiceId: string, payload: BillingRefundPayload): Observable<BillingInvoice> {
    payload = { ...payload, request_key: payload.request_key ?? crypto.randomUUID() };
    return this.http.post<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/refunds`), payload).pipe(
      tap((invoice) => {
        this.clearInvoiceCache(invoiceId);
        this.publishInvoiceEvent('billing.payment.received', invoice, 'Payment status updated.');
      })
    );
  }

  createReturn(invoiceId: string, payload: BillingReturnPayload): Observable<BillingInvoice> {
    payload = { ...payload, request_key: payload.request_key ?? crypto.randomUUID() };
    return this.http.post<BillingInvoice>(this.url(`/billing/invoices/${invoiceId}/return`), payload).pipe(
      tap((invoice) => {
        this.clearInvoiceCache(invoiceId);
        this.publishInvoiceEvent('billing.payment.received', invoice, 'Return billing posted.');
      })
    );
  }

  getSummary(filters: BillingInvoiceFilters = {}): Observable<BillingSummary> {
    const params = new URLSearchParams();
    if (filters.internal_referral_user_id) params.set('internal_referral_user_id', filters.internal_referral_user_id);
    if (filters.status) params.set('status', filters.status);
    if (filters.date_from) params.set('date_from', filters.date_from);
    if (filters.date_to) params.set('date_to', filters.date_to);
    const query = params.toString();
    return this.cache.get(`billing:summary:${query}`, () => this.http.get<BillingSummary>(this.url(`/billing/reports/summary${query ? `?${query}` : ''}`)));
  }

  getReferralSummary(filters: BillingInvoiceFilters & { doctors_only?: boolean } = {}): Observable<BillingReferralSummary[]> {
    const params = new URLSearchParams();
    if (filters.q) params.set('q', filters.q);
    if (filters.limit != null) params.set('limit', String(filters.limit));
    if (filters.offset != null) params.set('offset', String(filters.offset));
    if (filters.doctors_only) params.set('doctors_only', 'true');
    if (filters.date_from) params.set('date_from', filters.date_from);
    if (filters.date_to) params.set('date_to', filters.date_to);
    const query = params.toString();
    return this.cache.get(`billing:referrals:${query}`, () => this.http.get<BillingReferralSummary[]>(this.url(`/billing/reports/referrals${query ? `?${query}` : ''}`)));
  }

  clearServicesCache(): void {
    this.cache.clear('billing:services');
    this.cache.clear('billing:services:v5');
  }

  clearSettingsCache(): void {
    this.cache.clear('billing:settings');
  }

  clearInvoiceCache(invoiceId?: string): void {
    this.cache.clearPrefix('billing:invoices:');
    this.cache.clearPrefix('billing:summary:');
    this.cache.clearPrefix('billing:referrals:');
    this.cache.clearPrefix('diagnostics:orders:');
    this.cache.clearPrefix('laboratory:');
    this.cache.clearPrefix('radiology:');
    this.cache.clearPrefix('opd:');
    if (invoiceId) {
      this.cache.clear(`billing:invoice:${invoiceId}`);
    } else {
      this.cache.clearPrefix('billing:invoice:');
    }
  }

  private publishInvoiceEvent(name: 'billing.invoice.updated' | 'billing.payment.received', invoice: BillingInvoice, message: string): void {
    this.dataSync.publish({
      name,
      entityType: 'billing_invoice',
      entityId: invoice.id,
      patientId: invoice.patient_id,
      visitId: invoice.source_opd_visit_id,
      modules: ['billing', 'patients', 'opd', 'ipd', 'pharmacy', 'laboratory', 'radiology', 'dashboard'],
      cachePrefixes: ['billing:', 'appointments:', 'patients:', 'opd:', 'ipd:', 'pharmacy:', 'laboratory:', 'radiology:', 'dashboard:'],
      message,
    });
  }

  private publishBillingEvent(name: 'data.updated', entityType: string, entityId: string | null, message: string): void {
    this.dataSync.publish({
      name,
      entityType,
      entityId,
      modules: ['billing', 'opd', 'ipd', 'dashboard'],
      cachePrefixes: ['billing:', 'opd:', 'ipd:', 'dashboard:'],
      message,
    });
  }
}
