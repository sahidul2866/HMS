import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { ApiCacheService } from '../../../core/services/api-cache.service';
import { ApiBaseService } from '../../../core/services/api-base.service';
import { DataSyncService } from '../../../core/services/data-sync.service';
import {
  CompanyPayload,
  CustomerPayload,
  DispensePayload,
  InvestigationPayload,
  InvestigationSettingPayload,
  MasterPayload,
  MedicinePayload,
  PaginatedResponse,
  PharmacyCompany,
  PharmacyCustomer,
  PharmacyDashboardSummary,
  PharmacyDispense,
  PharmacyGeneric,
  PharmacyInvestigation,
  PharmacyInvestigationDraft,
  PharmacyInvestigationSetting,
  PharmacyMedicineAvailability,
  PharmacyMedicine,
  PharmacyMedicineType,
  PharmacyPendingPrescription,
  PharmacyPurchase,
  PharmacyReturn,
  PharmacyReturnPayload,
  PharmacySale,
  PharmacySalesDraft,
  PharmacyStockMovement,
  PharmacySummary,
  PurchasePayload,
  ReturnPayload,
  SalePayload,
} from '../models/pharmacy.models';

@Injectable({ providedIn: 'root' })
export class PharmacyService extends ApiBaseService {
  private readonly cache = inject(ApiCacheService);
  private readonly dataSync = inject(DataSyncService);

  stockWorkspace<T>(): Observable<T> { return this.http.get<T>(this.url('/pharmacy/stock-reviews/workspace')); }
  submitStockReview<T>(kind:string, payload:object): Observable<T> { return this.http.post<T>(this.url('/pharmacy/stock-reviews/'+kind),payload).pipe(tap(()=>this.clearCache())); }
  decideStockReview<T>(id:string, payload:object): Observable<T> { return this.http.post<T>(this.url('/pharmacy/stock-reviews/'+id+'/decision'),payload).pipe(tap(()=>this.clearCache())); }

  getSummary(): Observable<PharmacySummary> {
    return this.cache.get('pharmacy:summary', () => this.http.get<PharmacySummary>(this.url('/pharmacy/summary')));
  }

  getDashboardSummary(): Observable<PharmacyDashboardSummary> {
    return this.cache.get('pharmacy:dashboard-summary', () => this.http.get<PharmacyDashboardSummary>(this.url('/pharmacy/dashboard-summary')));
  }

  list(): Observable<PharmacyDispense[]> {
    return this.cache.get('pharmacy:dispenses', () => this.http.get<PharmacyDispense[]>(this.url('/pharmacy/dispenses')));
  }

  listPendingPrescriptions(params: Record<string, string | number | undefined> = {}): Observable<PharmacyPendingPrescription[]> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:pending-prescriptions:${query}`, () => this.http.get<PharmacyPendingPrescription[]>(this.url(`/pharmacy/opd-prescriptions${query}`)));
  }

  getMedicineAvailability(medicineName: string): Observable<PharmacyMedicineAvailability> {
    const query = this.toQuery({ medicine_name: medicineName });
    return this.cache.get(`pharmacy:medicine-availability:${medicineName}`, () => this.http.get<PharmacyMedicineAvailability>(this.url(`/pharmacy/medicine-availability${query}`)));
  }

  dispense(payload: DispensePayload): Observable<PharmacyDispense> {
    return this.http.post<PharmacyDispense>(this.url('/pharmacy/dispense'), payload).pipe(
      tap((dispense) => {
        this.clearCache();
        this.publishPharmacyEvent('pharmacy.dispense.completed', 'pharmacy_dispense', dispense.id, 'Pharmacy dispense status updated.', dispense.patient_id, dispense.source_visit_id);
      })
    );
  }

  returnSources(id: string): Observable<Array<{id:string;batch_no:string|null;store:string|null;expiry_date:string|null;returnable:string}>> {
    return this.http.get<Array<{id:string;batch_no:string|null;store:string|null;expiry_date:string|null;returnable:string}>>(this.url(`/pharmacy/dispenses/${id}/return-sources`));
  }

  returnDispense(dispenseId: string, payload: PharmacyReturnPayload): Observable<PharmacyDispense> {
    return this.http.post<PharmacyDispense>(this.url(`/pharmacy/dispenses/${dispenseId}/return`), payload).pipe(
      tap((dispense) => {
        this.clearCache();
        this.publishPharmacyEvent('pharmacy.dispense.completed', 'pharmacy_dispense', dispense.id, 'Pharmacy dispense status updated.', dispense.patient_id, dispense.source_visit_id);
      })
    );
  }

  listMedicineTypes(params: { page?: number; page_size?: number; q?: string } = {}): Observable<PaginatedResponse<PharmacyMedicineType>> {
    const query = this.toQuery(params);
    return this.cache.getPersistent(`pharmacy:medicine-types:${query}`, () => this.http.get<PaginatedResponse<PharmacyMedicineType>>(this.url(`/pharmacy/medicine-types${query}`)));
  }

  createMedicineType(payload: MasterPayload): Observable<PharmacyMedicineType> {
    return this.http.post<PharmacyMedicineType>(this.url('/pharmacy/medicine-types'), payload).pipe(tap(() => this.clearCache()));
  }

  updateMedicineType(id: string, payload: MasterPayload): Observable<PharmacyMedicineType> {
    return this.http.put<PharmacyMedicineType>(this.url(`/pharmacy/medicine-types/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteMedicineType(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/medicine-types/${id}`)).pipe(tap(() => this.clearCache()));
  }

  listGenerics(params: { page?: number; page_size?: number; q?: string } = {}): Observable<PaginatedResponse<PharmacyGeneric>> {
    const query = this.toQuery(params);
    return this.cache.getPersistent(`pharmacy:generics:${query}`, () => this.http.get<PaginatedResponse<PharmacyGeneric>>(this.url(`/pharmacy/generics${query}`)));
  }

  createGeneric(payload: MasterPayload): Observable<PharmacyGeneric> {
    return this.http.post<PharmacyGeneric>(this.url('/pharmacy/generics'), payload).pipe(tap(() => this.clearCache()));
  }

  updateGeneric(id: string, payload: MasterPayload): Observable<PharmacyGeneric> {
    return this.http.put<PharmacyGeneric>(this.url(`/pharmacy/generics/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteGeneric(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/generics/${id}`)).pipe(tap(() => this.clearCache()));
  }

  listCompanies(params: { page?: number; page_size?: number; q?: string } = {}): Observable<PaginatedResponse<PharmacyCompany>> {
    const query = this.toQuery(params);
    return this.cache.getPersistent(`pharmacy:companies:${query}`, () => this.http.get<PaginatedResponse<PharmacyCompany>>(this.url(`/pharmacy/companies${query}`)));
  }

  createCompany(payload: CompanyPayload): Observable<PharmacyCompany> {
    return this.http.post<PharmacyCompany>(this.url('/pharmacy/companies'), payload).pipe(tap(() => this.clearCache()));
  }

  updateCompany(id: string, payload: CompanyPayload): Observable<PharmacyCompany> {
    return this.http.put<PharmacyCompany>(this.url(`/pharmacy/companies/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteCompany(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/companies/${id}`)).pipe(tap(() => this.clearCache()));
  }

  listCustomers(params: { page?: number; page_size?: number; q?: string } = {}): Observable<PaginatedResponse<PharmacyCustomer>> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:customers:${query}`, () => this.http.get<PaginatedResponse<PharmacyCustomer>>(this.url(`/pharmacy/customers${query}`)));
  }

  createCustomer(payload: CustomerPayload): Observable<PharmacyCustomer> {
    return this.http.post<PharmacyCustomer>(this.url('/pharmacy/customers'), payload).pipe(tap(() => this.clearCache()));
  }

  updateCustomer(id: string, payload: CustomerPayload): Observable<PharmacyCustomer> {
    return this.http.put<PharmacyCustomer>(this.url(`/pharmacy/customers/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteCustomer(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/customers/${id}`)).pipe(tap(() => this.clearCache()));
  }

  prescribingInvestigations(params:{page_size?:number;q?:string;is_active?:string}={}):Observable<PaginatedResponse<PharmacyInvestigationSetting>> {
    const query=new URLSearchParams({page_size:String(params.page_size||20)});if(params.q)query.set('q',params.q);
    return this.http.get<PaginatedResponse<PharmacyInvestigationSetting>>(this.url('/pharmacy/prescribing-investigations?'+query));
  }

  prescribingMedicines(params: {page_size?: number;q?:string;is_active?:boolean} = {}): Observable<PaginatedResponse<PharmacyMedicine>> {
    const query=new URLSearchParams({page_size:String(params.page_size||30)});if(params.q)query.set('q',params.q);
    return this.http.get<PaginatedResponse<PharmacyMedicine>>(this.url('/pharmacy/prescribing-catalog?'+query));
  }

  listMedicines(params: Record<string, string | number | boolean | undefined> = {}): Observable<PaginatedResponse<PharmacyMedicine>> {
    const query = this.toQuery(params);
    return this.cache.getPersistent(`pharmacy:medicines:${query}`, () => this.http.get<PaginatedResponse<PharmacyMedicine>>(this.url(`/pharmacy/medicines${query}`)));
  }

  getMedicine(id: string): Observable<PharmacyMedicine> {
    return this.cache.get(`pharmacy:medicine:${id}`, () => this.http.get<PharmacyMedicine>(this.url(`/pharmacy/medicines/${id}`)));
  }

  createMedicine(payload: MedicinePayload): Observable<PharmacyMedicine> {
    return this.http.post<PharmacyMedicine>(this.url('/pharmacy/medicines'), payload).pipe(
      tap((medicine) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'medicine', medicine.id, 'Medicine catalog or stock updated.');
      })
    );
  }

  updateMedicine(id: string, payload: MedicinePayload): Observable<PharmacyMedicine> {
    return this.http.put<PharmacyMedicine>(this.url(`/pharmacy/medicines/${id}`), payload).pipe(
      tap((medicine) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'medicine', medicine.id, 'Medicine catalog or stock updated.');
      })
    );
  }

  deleteMedicine(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/medicines/${id}`)).pipe(
      tap(() => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'medicine', id, 'Medicine catalog or stock updated.');
      })
    );
  }

  listPurchases(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacyPurchase>> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:purchases:${query}`, () => this.http.get<PaginatedResponse<PharmacyPurchase>>(this.url(`/pharmacy/purchases${query}`)));
  }

  getPurchase(id: string): Observable<PharmacyPurchase> {
    return this.cache.get(`pharmacy:purchase:${id}`, () => this.http.get<PharmacyPurchase>(this.url(`/pharmacy/purchases/${id}`)));
  }

  createPurchase(payload: PurchasePayload): Observable<PharmacyPurchase> {
    return this.http.post<PharmacyPurchase>(this.url('/pharmacy/purchases'), payload).pipe(
      tap((purchase) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_purchase', purchase.id, 'Stock quantity changed.');
      })
    );
  }

  updatePurchase(id: string, payload: PurchasePayload): Observable<PharmacyPurchase> {
    return this.http.put<PharmacyPurchase>(this.url(`/pharmacy/purchases/${id}`), payload).pipe(
      tap((purchase) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_purchase', purchase.id, 'Stock quantity changed.');
      })
    );
  }

  deletePurchase(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/purchases/${id}`)).pipe(
      tap(() => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_purchase', id, 'Stock quantity changed.');
      })
    );
  }

  listSales(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacySale>> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:sales:${query}`, () => this.http.get<PaginatedResponse<PharmacySale>>(this.url(`/pharmacy/sales${query}`)));
  }

  getSale(id: string): Observable<PharmacySale> {
    return this.cache.get(`pharmacy:sale:${id}`, () => this.http.get<PharmacySale>(this.url(`/pharmacy/sales/${id}`)));
  }

  getSaleDraftFromVisit(visitId: string): Observable<PharmacySalesDraft> {
    return this.cache.get(`pharmacy:sale-draft:${visitId}`, () => this.http.get<PharmacySalesDraft>(this.url(`/pharmacy/sales-drafts/opd-visit/${visitId}`)));
  }

  createSale(payload: SalePayload): Observable<PharmacySale> {
    return this.http.post<PharmacySale>(this.url('/pharmacy/sales'), payload).pipe(
      tap((sale) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_sale', sale.id, 'Stock quantity changed.', sale.patient_id, sale.source_visit_id);
      })
    );
  }

  updateSale(id: string, payload: SalePayload): Observable<PharmacySale> {
    return this.http.put<PharmacySale>(this.url(`/pharmacy/sales/${id}`), payload).pipe(
      tap((sale) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_sale', sale.id, 'Stock quantity changed.', sale.patient_id, sale.source_visit_id);
      })
    );
  }

  deleteSale(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/sales/${id}`)).pipe(
      tap(() => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_sale', id, 'Stock quantity changed.');
      })
    );
  }

  listReturns(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacyReturn>> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:returns:${query}`, () => this.http.get<PaginatedResponse<PharmacyReturn>>(this.url(`/pharmacy/returns${query}`)));
  }

  getReturn(id: string): Observable<PharmacyReturn> {
    return this.cache.get(`pharmacy:return:${id}`, () => this.http.get<PharmacyReturn>(this.url(`/pharmacy/returns/${id}`)));
  }

  createReturn(payload: ReturnPayload): Observable<PharmacyReturn> {
    return this.http.post<PharmacyReturn>(this.url('/pharmacy/returns'), payload).pipe(
      tap((itemReturn) => {
        this.clearCache();
        this.publishPharmacyEvent('inventory.stock.updated', 'pharmacy_return', itemReturn.id, 'Stock quantity changed.');
      })
    );
  }

  updateReturn(id: string, payload: ReturnPayload): Observable<PharmacyReturn> {
    return this.http.put<PharmacyReturn>(this.url(`/pharmacy/returns/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteReturn(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/pharmacy/returns/${id}`)).pipe(tap(() => this.clearCache()));
  }

  listStockMovements(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacyStockMovement>> {
    const query = this.toQuery(params);
    return this.cache.get(`pharmacy:stock-movements:${query}`, () => this.http.get<PaginatedResponse<PharmacyStockMovement>>(this.url(`/pharmacy/stock-movements${query}`)));
  }

  listInvestigationSettings(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacyInvestigationSetting>> {
    const query = this.toQuery(params);
    return this.cache.getPersistent(`diagnostics:settings:${query}`, () => this.http.get<PaginatedResponse<PharmacyInvestigationSetting>>(this.url(`/diagnostics/settings${query}`)));
  }

  createInvestigationSetting(payload: InvestigationSettingPayload): Observable<PharmacyInvestigationSetting> {
    return this.http.post<PharmacyInvestigationSetting>(this.url('/diagnostics/settings'), payload).pipe(tap(() => this.clearCache()));
  }

  updateInvestigationSetting(id: string, payload: InvestigationSettingPayload): Observable<PharmacyInvestigationSetting> {
    return this.http.put<PharmacyInvestigationSetting>(this.url(`/diagnostics/settings/${id}`), payload).pipe(tap(() => this.clearCache()));
  }

  deleteInvestigationSetting(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/diagnostics/settings/${id}`)).pipe(tap(() => this.clearCache()));
  }

  listInvestigations(params: Record<string, string | number | undefined> = {}): Observable<PaginatedResponse<PharmacyInvestigation>> {
    const query = this.toQuery(params);
    return this.cache.get(`diagnostics:orders:${query}`, () => this.http.get<PaginatedResponse<PharmacyInvestigation>>(this.url(`/diagnostics/orders${query}`)));
  }

  getInvestigation(id: string): Observable<PharmacyInvestigation> {
    return this.cache.get(`diagnostics:order:${id}`, () => this.http.get<PharmacyInvestigation>(this.url(`/diagnostics/orders/${id}`)));
  }

  getInvestigationDraftFromVisit(visitId: string): Observable<PharmacyInvestigationDraft> {
    return this.cache.get(`diagnostics:draft:${visitId}`, () => this.http.get<PharmacyInvestigationDraft>(this.url(`/diagnostics/drafts/opd-visit/${visitId}`)));
  }

  invoiceInvestigation(id: string): Observable<{invoice_id: string; invoice_number: string}> {
    return this.http.post<{invoice_id: string; invoice_number: string}>(this.url(`/diagnostics/orders/${id}/invoice`), {}).pipe(tap(() => this.clearCache()));
  }

  createInvestigation(payload: InvestigationPayload): Observable<PharmacyInvestigation> {
    return this.http.post<PharmacyInvestigation>(this.url('/diagnostics/orders'), payload).pipe(
      tap((investigation) => {
        this.clearCache();
        this.publishPharmacyEvent('lab.order.created', 'diagnostics_order', investigation.id, 'Investigation order updated.', investigation.patient_id, investigation.source_visit_id);
      })
    );
  }

  updateInvestigation(id: string, payload: InvestigationPayload): Observable<PharmacyInvestigation> {
    return this.http.put<PharmacyInvestigation>(this.url(`/diagnostics/orders/${id}`), payload).pipe(
      tap((investigation) => {
        this.clearCache();
        this.publishPharmacyEvent('lab.order.created', 'diagnostics_order', investigation.id, 'Investigation order updated.', investigation.patient_id, investigation.source_visit_id);
      })
    );
  }

  deleteInvestigation(id: string): Observable<{ success: boolean }> {
    return this.http.delete<{ success: boolean }>(this.url(`/diagnostics/orders/${id}`)).pipe(tap(() => this.clearCache()));
  }

  private toQuery(params: Record<string, string | number | boolean | undefined>): string {
    const searchParams = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null && value !== '') {
        searchParams.set(key, String(value));
      }
    }
    const query = searchParams.toString();
    return query ? `?${query}` : '';
  }

  clearCache(): void {
    this.cache.clearPrefix('pharmacy:');
    this.cache.clearPrefix('diagnostics:');
    this.cache.clearPrefix('billing:');
    this.cache.clearPrefix('laboratory:');
    this.cache.clearPrefix('radiology:');
  }

  private publishPharmacyEvent(
    name: 'inventory.stock.updated' | 'pharmacy.dispense.completed' | 'lab.order.created',
    entityType: string,
    entityId: string | null,
    message: string,
    patientId?: string | null,
    visitId?: string | null
  ): void {
    this.dataSync.publish({
      name,
      entityType,
      entityId,
      patientId,
      visitId,
      modules: ['pharmacy', 'inventory', 'billing', 'opd', 'patients', 'laboratory', 'radiology', 'dashboard'],
      cachePrefixes: ['pharmacy:', 'inventory:', 'billing:', 'opd:', 'patients:', 'laboratory:', 'radiology:', 'diagnostics:', 'dashboard:'],
      message,
    });
  }
}
