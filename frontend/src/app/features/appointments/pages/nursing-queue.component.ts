import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';

import {
  AppointmentConfirmation,
  AppointmentJourneyService,
  VitalReportPayload,
} from '../services/appointment-journey.service';

type VitalDraft = {
  bp: string;
  pulse: string;
  spo2: string;
  triage_level: VitalReportPayload['triage_level'];
  temperature: string;
  temperature_unit: 'C' | 'F';
  respiratory_rate: string;
  weight: string;
  height: string;
  pain_score: string;
};

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <section class="panel">
      <div class="heading">
        <div>
          <p class="eyebrow">M07 · OPD Nursing</p>
          <h2>Vitals &amp; Triage / ভাইটালস ও ট্রায়াজ</h2>
          <p>Payment ও check-in হওয়া রোগীর vital signs, triage, nursing assessment এবং queue এখানে দেখা ও আপডেট করা হয়। Disease/diagnosis list এখানে নয়; diagnosis doctor consultation-এর অংশ।</p>
        </div>
        <button class="secondary-btn refresh" type="button" (click)="loadQueue()" [disabled]="loading">Refresh / রিফ্রেশ</button>
      </div>

      <div class="guide">
        <strong>Vital entry:</strong>
        <span>BP</span><span>Pulse</span><span>SpO₂</span><span>Temperature</span><span>Respiratory rate</span><span>Weight</span><span>Height</span><span>Pain score</span><span>Triage</span>
        <em>সব field optional</em>
      </div>

      <form class="search" (ngSubmit)="search()">
        <input name="query" [(ngModel)]="query" autofocus autocomplete="off" placeholder="Scan barcode, receipt/appointment number, or mobile number" aria-label="Search paid OPD visit" />
        <button class="primary-btn" type="submit" [disabled]="loading || !query.trim()">Search / খুঁজুন</button>
      </form>
      <p role="status">{{ message }}</p>

      <div class="queue">
        <div class="queue-heading"><h3>Visit Queue · Vitals pending / ভাইটাল বাকি থাকা Visit Queue</h3><span class="table-meta">{{ queue.length }} pending</span></div>
        <div class="table-wrap">
          <table class="queue-table">
            <thead>
              <tr>
                <th>Visit / serial</th>
                <th>Patient</th>
                <th>Doctor</th>
                <th>Payment</th>
                <th>Status</th>
                <th>Vital entry / ভাইটাল এন্ট্রি</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr *ngIf="!queue.length"><td class="table-empty-cell" colspan="7">No OPD visits match the current pending-vitals queue. Payment এবং physical check-in সম্পন্ন হলে visit এখানে আসবে।</td></tr>
              <tr *ngFor="let row of queue">
                <td><strong>{{ row.appointment_number }}</strong><small>{{ row.invoice_number || 'No invoice number' }}</small></td>
                <td><strong>{{ row.patient_name }}</strong><small>{{ row.patient_number }}</small></td>
                <td>{{ row.doctor_name }}<small>{{ row.department }}</small></td>
                <td>{{ row.payment_status }}<small>Paid {{ row.paid_amount }}</small></td>
                <td>{{ row.queue_status.replace('_', ' ') }}<small>Serial {{ row.serial_number || '—' }}</small></td>
                <td class="vital-entry-cell">
                  <div class="vital-input-grid">
                    <label>BP<input [attr.name]="'bp-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].bp" [ngModelOptions]="{standalone: true}" placeholder="120/80" /></label>
                    <label>Pulse<input type="number" min="20" max="250" [attr.name]="'pulse-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].pulse" [ngModelOptions]="{standalone: true}" placeholder="bpm" /></label>
                    <label>SpO₂<input type="number" min="50" max="100" [attr.name]="'spo2-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].spo2" [ngModelOptions]="{standalone: true}" placeholder="%" /></label>
                    <label>Temp<input type="number" step="0.1" [min]="drafts[row.appointment_id].temperature_unit === 'C' ? 25 : 77" [max]="drafts[row.appointment_id].temperature_unit === 'C' ? 45 : 113" [attr.name]="'temperature-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].temperature" [ngModelOptions]="{standalone: true}" placeholder="value" /></label>
                    <label>Unit<select [attr.name]="'temperature-unit-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].temperature_unit" [ngModelOptions]="{standalone: true}"><option value="C">°C</option><option value="F">°F</option></select></label>
                    <label>RR<input type="number" min="5" max="80" [attr.name]="'rr-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].respiratory_rate" [ngModelOptions]="{standalone: true}" placeholder="/min" /></label>
                    <label>Weight<input type="number" min="0.01" max="500" step="0.1" [attr.name]="'weight-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].weight" [ngModelOptions]="{standalone: true}" placeholder="kg" /></label>
                    <label>Height<input type="number" min="0.01" max="250" step="0.1" [attr.name]="'height-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].height" [ngModelOptions]="{standalone: true}" placeholder="cm" /></label>
                    <label>Pain<input type="number" min="0" max="10" [attr.name]="'pain-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].pain_score" [ngModelOptions]="{standalone: true}" placeholder="0–10" /></label>
                    <label>Triage<select [attr.name]="'triage-' + row.appointment_id" [(ngModel)]="drafts[row.appointment_id].triage_level" [ngModelOptions]="{standalone: true}"><option [ngValue]="null">Not selected</option><option value="routine">Routine</option><option value="urgent">Urgent</option><option value="emergency">Emergency</option></select></label>
                  </div>
                </td>
                <td><button class="primary-btn compact" type="button" (click)="apply(row)" [disabled]="savingAppointmentId === row.appointment_id">{{ savingAppointmentId === row.appointment_id ? 'Saving…' : 'Apply / সংরক্ষণ' }}</button></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

    </section>
  `,
  changeDetection: ChangeDetectionStrategy.Eager,
  styles: [
    `.panel{background:white;border:1px solid #cbdde3;border-radius:14px;padding:24px}.heading{display:flex;justify-content:space-between;gap:20px;align-items:flex-start}.eyebrow{margin:0;color:#39727f;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}.search{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}.search input{flex:1;min-width:280px}.guide{display:flex;gap:8px;flex-wrap:wrap;align-items:center;padding:12px 14px;margin:18px 0;background:#f1f8f9;border-radius:10px;color:#285663}.guide span,.guide em{padding:4px 8px;background:white;border:1px solid #d4e7ea;border-radius:999px;font-size:12px;font-style:normal}.guide em{color:#8a4b19;background:#fff7ed;border-color:#f3d5b2}.queue{margin-top:20px}.queue-heading{display:flex;justify-content:space-between;gap:12px;align-items:center}.queue h3{font-size:16px;margin-bottom:10px}.table-meta{color:#667b82;font-size:12px}.table-wrap{overflow-x:auto}.queue-table{width:100%;min-width:1180px;border-collapse:collapse;background:#fff}.queue-table th,.queue-table td{padding:12px 10px;border-bottom:1px solid #e2ecee;text-align:left;vertical-align:top;white-space:nowrap}.queue-table th{background:#f5fafb;color:#3d5d65;font-size:12px;text-transform:uppercase;letter-spacing:.04em}.queue-table td strong,.queue-table td small{display:block}.queue-table td small{margin-top:3px;color:#667b82;font-size:12px}.queue-table tbody tr:hover{background:#f8fcfc}.table-empty-cell{text-align:center!important;color:#667b82;background:#f7fafb}.vital-entry-cell{min-width:520px;white-space:normal!important}.vital-input-grid{display:grid;grid-template-columns:repeat(5,minmax(74px,1fr));gap:7px}.vital-input-grid label{display:grid;gap:3px;color:#52666c;font-size:11px;font-weight:600}.vital-input-grid input,.vital-input-grid select{width:100%;min-width:0;padding:6px 7px;border:1px solid #cbdde3;border-radius:6px;background:#fff;font-size:12px}.compact{padding:7px 10px;font-size:12px;white-space:nowrap}.refresh{white-space:nowrap}@media(max-width:700px){.heading{display:block}.refresh{margin-top:10px}.vital-input-grid{grid-template-columns:repeat(3,minmax(74px,1fr))}}`,
  ],
})
export class NursingQueueComponent implements OnInit {
  private readonly api = inject(AppointmentJourneyService);
  private readonly route = inject(ActivatedRoute);

  query = '';
  queue: AppointmentConfirmation[] = [];
  drafts: Record<string, VitalDraft> = {};
  loading = false;
  message = '';
  savingAppointmentId = '';

  ngOnInit(): void {
    this.loadQueue();
    this.route.queryParamMap.subscribe((params) => {
      const appointment = params.get('appointment');
      if (appointment) this.query = appointment;
    });
  }

  loadQueue(): void {
    this.loading = true;
    this.api.nursingQueue().subscribe({
      next: (rows) => {
        this.queue = rows;
        rows.forEach((row) => this.ensureDraft(row.appointment_id));
        this.loading = false;
        this.message = rows.length ? `${rows.length} patient(s) waiting for vital entry.` : '';
      },
      error: () => {
        this.loading = false;
        this.message = 'Pending queue could not be loaded. Please refresh and retry.';
      },
    });
  }

  search(): void {
    const query = this.query.trim();
    if (!query || this.loading) return;
    this.loading = true;
    this.api.lookup(query).subscribe({
      next: (matches) => {
        const ids = new Set(matches.map((row) => row.id));
        this.api.nursingQueue().subscribe({
          next: (rows) => {
            this.queue = rows.filter((row) => ids.has(row.appointment_id));
            this.queue.forEach((row) => this.ensureDraft(row.appointment_id));
            this.loading = false;
            this.message = this.queue.length ? 'Matching pending OPD visit found.' : 'No matching pending vitals visit found.';
          },
          error: () => {
            this.loading = false;
            this.message = 'Search failed. Please retry.';
          },
        });
      },
      error: () => {
        this.loading = false;
        this.message = 'Search failed. Please retry.';
      },
    });
  }

  apply(row: AppointmentConfirmation): void {
    const draft = this.drafts[row.appointment_id];
    if (!draft || this.savingAppointmentId) return;
    const validation = this.validate(draft);
    if (validation) {
      this.message = `${row.patient_name}: ${validation}`;
      return;
    }
    this.savingAppointmentId = row.appointment_id;
    this.api.assess(row.appointment_id, this.toPayload(draft), '', '', '').subscribe({
      next: () => {
        this.savingAppointmentId = '';
        this.message = `${row.patient_name}: vital report saved. The patient moved to the doctor queue.`;
        this.loadQueue();
      },
      error: (error) => {
        this.savingAppointmentId = '';
        this.message = error?.error?.detail || error?.error?.message || 'Vital report could not be saved. Please retry.';
      },
    });
  }

  private ensureDraft(appointmentId: string): void {
    if (!this.drafts[appointmentId]) {
      this.drafts[appointmentId] = {
        bp: '', pulse: '', spo2: '', triage_level: null, temperature: '', temperature_unit: 'C',
        respiratory_rate: '', weight: '', height: '', pain_score: '',
      };
    }
  }

  private toPayload(draft: VitalDraft): VitalReportPayload {
    const numberValue = (value: string): number | null => value.trim() ? Number(value) : null;
    return {
      bp: draft.bp.trim() || null,
      pulse: numberValue(draft.pulse),
      spo2: numberValue(draft.spo2),
      triage_level: draft.triage_level,
      temperature: numberValue(draft.temperature),
      temperature_unit: draft.temperature_unit,
      respiratory_rate: numberValue(draft.respiratory_rate),
      weight: numberValue(draft.weight),
      height: numberValue(draft.height),
      pain_score: numberValue(draft.pain_score),
    };
  }

  private validate(draft: VitalDraft): string {
    const bp = draft.bp.trim();
    if (bp) {
      const match = bp.match(/^(\d{1,3})\s*\/\s*(\d{1,3})$/);
      if (!match || Number(match[1]) < 30 || Number(match[1]) > 300 || Number(match[2]) < 20 || Number(match[2]) > 200) return 'BP must be systolic/diastolic between 30–300/20–200.';
    }
    const ranges: Array<[string, string, number, number]> = [
      ['Pulse', draft.pulse, 20, 250], ['SpO₂', draft.spo2, 50, 100], ['Respiratory rate', draft.respiratory_rate, 5, 80],
      ['Weight', draft.weight, 0.01, 500], ['Height', draft.height, 0.01, 250], ['Pain score', draft.pain_score, 0, 10],
    ];
    for (const [label, value, min, max] of ranges) if (value.trim() && (!Number.isFinite(Number(value)) || Number(value) < min || Number(value) > max)) return `${label} must be between ${min} and ${max}.`;
    if (draft.temperature.trim()) {
      const min = draft.temperature_unit === 'C' ? 25 : 77;
      const max = draft.temperature_unit === 'C' ? 45 : 113;
      if (!Number.isFinite(Number(draft.temperature)) || Number(draft.temperature) < min || Number(draft.temperature) > max) return `Temperature must be between ${min} and ${max}°${draft.temperature_unit}.`;
    }
    return '';
  }
}
