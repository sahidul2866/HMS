import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { ApiBaseService } from '../../../core/services/api-base.service';
import { ApiCacheService } from '../../../core/services/api-cache.service';
import { DataSyncService } from '../../../core/services/data-sync.service';
import { DeliveryLookup, ReportDelivery, SampleCollectionItem, SampleCollectionLookup, SampleCollectionStats, SampleLabel, SamplePatient } from '../models/diagnostic-workflow.models';

@Injectable({ providedIn: 'root' })
export class DiagnosticWorkflowService extends ApiBaseService {
  private readonly cache = inject(ApiCacheService);
  private readonly dataSync = inject(DataSyncService);

  listSamples(): Observable<SampleCollectionItem[]> {
    return this.cache.get('diagnostic-workflow:samples', () => this.http.get<SampleCollectionItem[]>(this.url('/diagnostic-workflow/samples')));
  }

  suggestPatients(query: string): Observable<SamplePatient[]> {
    return this.http.get<SamplePatient[]>(this.url('/diagnostic-workflow/samples/patients'), { params: { query } });
  }

  prepareLabels(patient_id: string, invoice_id: string, groups: string[][]): Observable<SampleLabel[]> {
    return this.http.post<SampleLabel[]>(this.url('/diagnostic-workflow/samples/labels'), {patient_id, invoice_id, groups});
  }

  specimenLabel(id: string): Observable<SampleLabel> {
    return this.http.post<SampleLabel>(this.url('/diagnostic-workflow/samples/' + id + '/label'), {});
  }

  lookupSamples(query: string): Observable<SampleCollectionLookup> {
    return this.http.get<SampleCollectionLookup>(this.url(`/diagnostic-workflow/samples/lookup?query=${encodeURIComponent(query.trim())}`));
  }

  collectSample(payload: { lab_order_item_id: string; specimen_type: string; destination?: string; container_type?: string; collection_site?: string; fasting_status?: string; patient_origin?: string; ward_cabin?: string; collection_phase?: string; phase_interval_minutes?: number; scheduled_collection_at?: string; repeat_reason?: string; note?: string }): Observable<SampleCollectionItem> {
    return this.http.post<SampleCollectionItem>(this.url('/diagnostic-workflow/samples'), payload).pipe(
      tap(() => {
        this.cache.clearPrefix('diagnostic-workflow:');
        this.cache.clearPrefix('laboratory:');
        this.cache.clearPrefix('billing:');
        this.dataSync.publish({
          name: 'data.updated',
          entityType: 'diagnostic_sample',
          entityId: payload.lab_order_item_id,
          modules: ['diagnostic-workflow', 'laboratory', 'billing', 'opd'],
          cachePrefixes: ['diagnostic-workflow:', 'laboratory:', 'billing:', 'opd:'],
          message: 'Diagnostic sample collected.',
        });
      })
    );
  }

  sampleStats(): Observable<SampleCollectionStats> {
    return this.http.get<SampleCollectionStats>(this.url('/diagnostic-workflow/samples/stats'));
  }

  updateSample(sampleId: string, payload: { action: 'handover' | 'receive' | 'reject'; reason?: string }): Observable<SampleCollectionItem> {
    return this.http.post<SampleCollectionItem>(this.url(`/diagnostic-workflow/samples/${sampleId}/action`), payload).pipe(
      tap(() => this.cache.clearPrefix('diagnostic-workflow:'))
    );
  }

  deliverReport(payload: {
    invoice_id: string | null;
    patient_id: string;
    report_number: string;
    report_type: 'laboratory' | 'radiology';
    lab_order_id?: string;
    radiology_order_id?: string;
    delivered_to: string;
    receiver_relation?: string;
    note?: string;
  }): Observable<ReportDelivery> {
    return this.http.post<ReportDelivery>(this.url('/diagnostic-workflow/deliveries'), payload).pipe(
      tap(() => {
        this.cache.clearPrefix('diagnostic-workflow:');
        this.cache.clearPrefix('billing:');
        this.dataSync.publish({
          name: 'data.updated',
          entityType: 'report_delivery',
          entityId: payload.report_number,
          modules: ['diagnostic-workflow', 'billing', 'patients'],
          cachePrefixes: ['diagnostic-workflow:', 'billing:', 'patients:'],
          message: 'Diagnostic report delivered.',
        });
      })
    );
  }

  lookupDelivery(query: string): Observable<DeliveryLookup> {
    return this.http.get<DeliveryLookup>(this.url(`/diagnostic-workflow/deliveries/lookup?query=${encodeURIComponent(query.trim())}`));
  }

  reportDeliveryStats(): Observable<import('../models/diagnostic-workflow.models').ReportDeliveryStats> {
    return this.http.get<import('../models/diagnostic-workflow.models').ReportDeliveryStats>(this.url('/diagnostic-workflow/deliveries/stats'));
  }
}
