import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { AppointmentJourneyService, AppointmentHandoverMatch } from '../services/appointment-journey.service';
import { AppointmentConfirmationComponent } from './appointment-confirmation/appointment-confirmation.component';

@Component({selector: 'app-appointment-handover', standalone: true, imports: [CommonModule, FormsModule, AppointmentConfirmationComponent],
 template: `<section class="panel"><h3>Appointment billing handover / অ্যাপয়েন্টমেন্ট বিলিং</h3>
 <form data-native-enter (ngSubmit)="search()"><label for="handover-search">Appointment reference, barcode, MRN or mobile / রেফারেন্স, বারকোড, রোগীর আইডি বা মোবাইল</label>
 <div class="search"><input id="handover-search" class="no-smart-input" name="query" [(ngModel)]="query" autocomplete="off"><button type="submit" class="primary-btn" [disabled]="busy || !query.trim()">Find appointment / খুঁজুন</button></div></form>
 <p role="status">{{message}}</p><ul><li *ngFor="let row of matches"><button type="button" class="secondary-btn" (click)="selected = row.id">{{row.appointment_number}} · {{row.patient_name}} · {{row.patient_number}} · {{row.doctor_name}} · {{row.appointment_at | date:'medium'}} · {{row.status}}</button></li></ul>
 </section><app-appointment-confirmation *ngIf="selected" [appointmentId]="selected" (closed)="selected = ''"></app-appointment-confirmation>`,
 changeDetection: ChangeDetectionStrategy.Eager,
 styles: [`.panel{padding:20px;background:white;border:1px solid #cbdde3;border-radius:14px;margin:16px 0}.search{display:flex;gap:12px;flex-wrap:wrap;margin-top:8px}input{flex:1;min-width:200px}ul{list-style:none;padding:0}li{margin:8px 0}li button{text-align:left;white-space:normal}`]})
export class AppointmentHandoverComponent {
 private readonly api = inject(AppointmentJourneyService);
 query = ''; busy = false; message = ''; selected = ''; matches: AppointmentHandoverMatch[] = [];
 search(): void {
  if (this.busy || !this.query.trim()) return;
  this.busy = true; this.message = ''; this.matches = [];
  this.api.lookup(this.query.trim()).subscribe({next: rows => {this.matches = rows; this.busy = false; this.message = rows.length ? `${rows.length} appointment(s)` : 'No matching appointments / অ্যাপয়েন্টমেন্ট পাওয়া যায়নি';}, error: () => {this.busy = false; this.message = 'Search failed. Please retry / আবার চেষ্টা করুন';}});
 }
}
