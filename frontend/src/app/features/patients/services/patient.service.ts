import { Injectable, inject } from '@angular/core';
import { Observable, map, of, switchMap, tap } from 'rxjs';

import { ApiBaseService } from '../../../core/services/api-base.service';
import { LicensingService } from '../../../core/services/licensing.service';
import { ApiCacheService } from '../../../core/services/api-cache.service';
import { DataSyncService } from '../../../core/services/data-sync.service';
import { CreatePatientPayload, Patient, PatientClinicalHistory, PatientIdCard, PatientIdCardTemplate, PatientLookupResult, PatientMobileLookup, PartnerProgram } from '../models/patient.models';

@Injectable({ providedIn: 'root' })
export class PatientService extends ApiBaseService {
  private readonly cache = inject(ApiCacheService);
  private readonly licensing = inject(LicensingService);
  private readonly dataSync = inject(DataSyncService);

  list(): Observable<Patient[]> {
    return this.cache.getPersistent('patients:list', () => this.http.get<Patient[]>(this.url('/patients')));
  }

  search(q: string, limit = 10): Observable<PatientLookupResult[]> {
    const normalized = q.trim().toLowerCase();
    if (!normalized) {
      return this.list().pipe(map(() => []));
    }
    return this.list().pipe(
      map((patients) =>
        patients
          .filter((patient) =>
            [
              patient.patient_number,
              `${patient.first_name} ${patient.last_name}`,
              patient.phone,
              patient.email,
            ]
              .filter(Boolean)
              .some((value) => String(value).toLowerCase().includes(normalized))
          )
          .slice(0, limit)
          .map((patient) => ({
            ...patient,
            full_name: `${patient.first_name} ${patient.last_name}`.trim(),
          }))
      )
    );
  }

  searchByAnyField(q: string, limit = 10): Observable<PatientLookupResult[]> {
    return this.search(q, limit);
  }

  lookupByMobile(mobile: string): Observable<PatientMobileLookup> {
    const params = new URLSearchParams({ mobile });
    return this.http.get<PatientMobileLookup>(this.url(`/patients/by-mobile?${params.toString()}`));
  }

  partnerPrograms(): Observable<PartnerProgram[]> {
    return this.licensing.access().pipe(switchMap(access => access.modules.includes('M28') ? this.cache.get('partner-programs:active', () => this.http.get<PartnerProgram[]>(this.url('/partner-programs/active'))) : of([])));
  }

  get(patientId: string): Observable<Patient> {
    return this.cache.get(`patients:detail:${patientId}`, () => this.http.get<Patient>(this.url(`/patients/${patientId}`)));
  }

  getHistory(patientId: string, refresh = false): Observable<PatientClinicalHistory> {
    if (refresh) return this.http.get<PatientClinicalHistory>(this.url(`/patients/${patientId}/history`));
    return this.cache.get(`patients:history:${patientId}`, () => this.http.get<PatientClinicalHistory>(this.url(`/patients/${patientId}/history`)));
  }

  create(payload: CreatePatientPayload): Observable<Patient> {
    return this.http.post<Patient>(this.url('/patients'), payload).pipe(
      tap((patient) => {
        this.clearCache();
        this.dataSync.publish({
          name: 'patient.created',
          entityType: 'patient',
          entityId: patient.id,
          patientId: patient.id,
          modules: ['patients', 'appointments', 'opd', 'ipd', 'er', 'billing', 'pharmacy', 'laboratory', 'radiology', 'dashboard'],
          cachePrefixes: ['patients:', 'appointments:', 'opd:', 'ipd:', 'er:', 'billing:', 'pharmacy:', 'laboratory:', 'radiology:', 'dashboard:'],
          message: 'A new patient was created.',
        });
      })
    );
  }

  getIdCard(patientId: string): Observable<PatientIdCard> {
    return this.http.get<PatientIdCard>(this.url(`/patients/${patientId}/id-card`));
  }

  generateIdCard(patientId: string): Observable<PatientIdCard> {
    return this.http.post<PatientIdCard>(this.url(`/patients/${patientId}/id-card/generate`), {});
  }

  printIdCard(patientId: string, reprint = false): Observable<PatientIdCard> {
    const path = reprint ? 'reprint' : 'print';
    return this.http.post<PatientIdCard>(this.url(`/patients/${patientId}/id-card/${path}`), {});
  }

  getIdCardTemplate(): Observable<PatientIdCardTemplate> {
    return this.http.get<PatientIdCardTemplate>(this.url('/patients/id-card/template'));
  }

  updateIdCardTemplate(payload: PatientIdCardTemplate): Observable<PatientIdCardTemplate> {
    return this.http.put<PatientIdCardTemplate>(this.url('/patients/id-card/template'), payload);
  }

  clearCache(): void {
    this.cache.clearPrefix('patients:');
  }
}
