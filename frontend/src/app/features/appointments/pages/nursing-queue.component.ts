import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { AppointmentJourneyService, AppointmentConfirmation } from '../services/appointment-journey.service';
import { AppointmentConfirmationComponent } from '../components/appointment-confirmation/appointment-confirmation.component';
@Component({standalone: true, imports: [CommonModule, AppointmentConfirmationComponent],
 template: `<section class="panel"><h2>Nursing assessment / নার্সিং মূল্যায়ন</h2><p>Patients with completed consultation payment and physical check-in. Record vital signs to make the patient ready for the doctor.</p><button class="secondary-btn" (click)="load()" [disabled]="loading">Refresh / রিফ্রেশ</button><p role="status">{{message}}</p>
 <ul><li *ngFor="let row of rows"><button class="secondary-btn" (click)="selected = row.appointment_id">Serial {{row.serial_number}} · {{row.patient_name}} · {{row.patient_number}} · {{row.doctor_name}}</button></li></ul></section>
 <app-appointment-confirmation *ngIf="selected" [appointmentId]="selected" [serialMode]="true" (closed)="selected = ''; load()"></app-appointment-confirmation>`,
 styles: [`.panel{background:white;border:1px solid #cbdde3;border-radius:14px;padding:24px}ul{list-style:none;padding:0}li{margin:12px 0}button{white-space:normal;text-align:left}`]})
export class NursingQueueComponent {
 private readonly api = inject(AppointmentJourneyService);
 rows: AppointmentConfirmation[] = []; selected = ''; loading = false; message = '';
 constructor(){this.load();}
 load(): void {this.loading = true; this.api.nursingQueue().subscribe({next: rows => {this.rows = rows; this.loading = false; this.message = rows.length ? '' : 'No patients awaiting assessment / মূল্যায়নের অপেক্ষায় কোনো রোগী নেই';}, error: () => {this.loading = false; this.message = 'Could not load patients. Please retry.';}});}
}
