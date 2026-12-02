import { Injectable } from '@angular/core';
import { ApiBaseService } from '../../../core/services/api-base.service';

export interface AppointmentConfirmation {
  appointment_id: string; appointment_number: string; patient_id: string;
  patient_name: string; patient_number: string; doctor_name: string;
  department: string; specialization: string | null; appointment_at: string;
  slot_end_at: string | null; branch_name: string | null; location: string | null;
  hospital_phone: string | null; consultation_fee: string | number;
  appointment_status: string; billing_status: string; payment_status: string;
  serial_number: string | null; serial_confirmed: boolean; queue_status: string;
  attendance_status: string; nursing_assessed: boolean; invoice_id: string | null;
  vital_signs: string | null;
  invoice_number: string | null; total_amount: string | number | null;
  paid_amount: string | number; due_amount: string | number | null;
  receipt_references: string[]; visit_id: string | null;
}
export interface VitalReportPayload {
  bp: string | null; pulse: number | null; spo2: number | null;
  triage_level: 'routine' | 'urgent' | 'emergency' | null;
  temperature: number | null; temperature_unit: 'C' | 'F';
  respiratory_rate: number | null; weight: number | null; height: number | null; pain_score: number | null;
}
export interface AppointmentHandoverMatch {
  id: string; appointment_number: string; patient_name: string; patient_number: string;
  doctor_name: string; appointment_at: string; status: string;
}

@Injectable({providedIn: 'root'})
export class AppointmentJourneyService extends ApiBaseService {
  confirmation(id: string, portal = false) {
    return this.http.get<AppointmentConfirmation>(this.url(`${portal ? '/portal' : ''}/appointments/${id}/confirmation`));
  }
  invoiceConfirmation(id: string) {
    return this.http.get<AppointmentConfirmation | null>(this.url(`/billing/invoices/${id}/appointment-confirmation`));
  }
  handover(id: string) {
    return this.http.post<{visit_id: string; patient_id: string; invoice_id: string | null}>(this.url(`/appointments/${id}/billing-handover`), {});
  }
  lookup(query: string) {
    return this.http.get<AppointmentHandoverMatch[]>(this.url('/appointments/handover-search'), {params: {q: query}});
  }
  nursingQueue() { return this.http.get<AppointmentConfirmation[]>(this.url('/appointments/nursing-queue')); }
  assess(id: string, vital_report: VitalReportPayload, current_problem: string, history: string, allergy: string) {
    return this.http.post<AppointmentConfirmation>(this.url(`/appointments/${id}/nursing-assessment`), {vital_report, current_problem, history, allergy});
  }
}
