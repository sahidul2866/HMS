import { printHospitalDocument } from '../../../shared/utils/hospital-branding';
import { HospitalDirectoryComponent } from '../../../shared/components/hospital-directory/hospital-directory.component';
import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';

import { NotificationService } from '../../../core/services/notification.service';
import { InformationDeskService } from '../services/information-desk.service';
import { BillingService } from '../../billing/models/billing.models';
import { User } from '../../../core/models/auth.models';

type DoctorSchedule = { doctor_user_id: string; weekday: number; start_time: string; end_time: string; slot_duration_minutes: number };

@Component({
  selector: 'app-information-desk',
  standalone: true,
  imports: [CommonModule, HospitalDirectoryComponent],
  template: `
    <section class="workspace-shell information-desk">
      <section class="page-card module-hero"><div class="hero-row"><div><div class="hero-kicker">Read-only information cabinet</div><h1 class="page-title">Information Desk</h1><p class="page-subtitle">View and print physician roster, availability and diagnostic service prices. This desk does not create or edit records.</p></div><button class="primary-btn" type="button" (click)="print()" [disabled]="loading">Print information</button></div></section>
      <app-hospital-directory [expanded]="true" />
      @if (error) { <section class="page-card"><p class="error-note" role="alert">{{ error }}</p></section> }
      @if (loading) { <section class="page-card soft-panel"><p role="status" aria-busy="true">Loading information cabinet...</p></section> }
      @else {
        <section class="page-card soft-panel"><div class="panel-head"><div><h2 class="section-title">Physician roster and availability</h2><div class="section-copy">Doctor status, specialty and configured OPD days.</div></div><button class="secondary-btn" type="button" (click)="load()">Refresh</button></div><div class="table-wrap"><table><thead><tr><th>Physician</th><th>Specialty / workplace</th><th>Status</th><th>Roster</th></tr></thead><tbody>@for (doctor of doctors; track doctor.id) { <tr><td><strong>{{ doctor.full_name }}</strong><small>{{ doctor.email }}</small></td><td>{{ doctor.opd_prescription_header_specialty || 'Physician' }}<small>{{ doctor.opd_prescription_header_workplace || '' }}</small></td><td><span class="pill">{{ doctor.is_active ? 'Available in system' : 'Inactive' }}</span></td><td>{{ rosterFor(doctor.id) }}</td></tr> }</tbody></table></div></section>
        <section class="page-card soft-panel"><div class="panel-head"><div><h2 class="section-title">Test and service information</h2><div class="section-copy">Active service names, departments, rooms and published prices.</div></div></div><div class="table-wrap"><table><thead><tr><th>Service code</th><th>Test / service</th><th>Department</th><th>Room</th><th>Price</th></tr></thead><tbody>@for (service of services; track service.id) { <tr><td>{{ service.service_code }}</td><td><strong>{{ service.name }}</strong><small>{{ service.description || '' }}</small></td><td>{{ service.source_module || 'General' }}</td><td>{{ service.room_number || '—' }}</td><td>৳ {{ service.unit_price }}</td></tr> }</tbody></table></div></section>
      }
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.Eager,
  styles: [`:host{display:block}.hero-row{display:flex;justify-content:space-between;gap:16px;align-items:center}.table-wrap{overflow:auto}.table-wrap table{width:100%;border-collapse:collapse;min-width:820px}.table-wrap th,.table-wrap td{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.table-wrap small{display:block;color:var(--muted);margin-top:3px}.error-note{color:#b91c1c;font-weight:600}@media(max-width:800px){.hero-row{align-items:flex-start;flex-direction:column}}`],
})
export class InformationDeskComponent {
  private readonly service = inject(InformationDeskService);
  private readonly notifications = inject(NotificationService);
  doctors: User[] = [];
  schedules: DoctorSchedule[] = [];
  services: BillingService[] = [];
  loading = false;
  error = '';

  constructor() { this.load(); }

  load(): void { this.loading = true; this.error = ''; this.service.load().subscribe({ next: data => { this.doctors = data.doctors; this.schedules = data.schedules; this.services = data.services.filter(item => item.is_active); this.loading = false; }, error: error => { this.loading = false; this.error = error?.error?.error?.message || 'Information could not be loaded.'; this.notifications.error(this.error); } }); }
  rosterFor(doctorId: string): string { const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']; return this.schedules.filter(item => item.doctor_user_id === doctorId).map(item => `${days[item.weekday] || item.weekday} ${item.start_time}-${item.end_time}`).join(', ') || 'No roster configured'; }
  print(): void { void printHospitalDocument(window); }
}
