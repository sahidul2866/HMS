import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { ApiBaseService } from '../../../core/services/api-base.service';
import { PartnerProgram } from '../../patients/models/patient.models';

export interface PartnerEnrollment {
  id: string; patient_id: string; partner_program_id: string; partner_title: string; member_identifier?: string | null;
  evidence_type?: string | null; evidence_reference?: string | null; issuer_or_committee?: string | null; status: string; rejection_reason?: string | null;
}

@Injectable({providedIn: 'root'})
export class PartnerProgramService extends ApiBaseService {
  list(): Observable<PartnerProgram[]> { return this.http.get<PartnerProgram[]>(this.url('/partner-programs')); }
  enrollments(status = 'pending'): Observable<PartnerEnrollment[]> { return this.http.get<PartnerEnrollment[]>(this.url(`/partner-programs/enrollments?status=${status}`)); }
  create(payload: Record<string, unknown>): Observable<PartnerProgram> { return this.http.post<PartnerProgram>(this.url('/partner-programs'), payload); }
  decide(id: string, status: 'verified' | 'rejected', rejection_reason?: string): Observable<PartnerEnrollment> { return this.http.post<PartnerEnrollment>(this.url(`/partner-programs/enrollments/${id}/decision`), {status, rejection_reason}); }
}
