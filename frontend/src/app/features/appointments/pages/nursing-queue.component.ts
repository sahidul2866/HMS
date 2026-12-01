import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Component, inject } from '@angular/core';
import { AppointmentJourneyService, AppointmentHandoverMatch } from '../services/appointment-journey.service';
import { AppointmentConfirmationComponent } from '../components/appointment-confirmation/appointment-confirmation.component';
@Component({standalone: true, imports: [CommonModule, FormsModule, AppointmentConfirmationComponent],
 template: `<section class="panel"><h2>Nurse Assessment / নার্স অ্যাসেসমেন্ট</h2><p>Search the paid OPD visit first, then record vitals. Scan the receipt or appointment barcode, enter it manually, or search by mobile number.</p>
 <form class="search" (ngSubmit)="search()"><input name="query" [(ngModel)]="query" autofocus autocomplete="off" placeholder="Scan barcode, receipt/appointment number, or mobile number" aria-label="Search paid OPD visit" /><button class="primary-btn" type="submit" [disabled]="loading || !query.trim()">Search / খুঁজুন</button></form>
 <p role="status">{{message}}</p>
 <ul *ngIf="matches.length"><li *ngFor="let row of matches"><button class="secondary-btn" type="button" (click)="selected = row.id">{{row.appointment_number}} · {{row.patient_name}} · {{row.patient_number}} · {{row.doctor_name}} · {{row.status}}</button></li></ul></section>
 <app-appointment-confirmation *ngIf="selected" [appointmentId]="selected" [serialMode]="true" (closed)="selected = ''; matches = []"></app-appointment-confirmation>`,
 styles: [`.panel{background:white;border:1px solid #cbdde3;border-radius:14px;padding:24px}.search{display:flex;gap:12px;flex-wrap:wrap;margin:18px 0}.search input{flex:1;min-width:280px}ul{list-style:none;padding:0}li{margin:12px 0}button{white-space:normal;text-align:left}`]})
export class NursingQueueComponent {
 private readonly api = inject(AppointmentJourneyService);
 query = ''; matches: AppointmentHandoverMatch[] = []; selected = ''; loading = false; message = '';
 search(): void { const query = this.query.trim(); if (!query || this.loading) return; this.loading = true; this.matches = []; this.selected = ''; this.message = ''; this.api.lookup(query).subscribe({next: rows => {this.matches = rows; this.loading = false; this.message = rows.length ? 'Select the matching paid OPD visit.' : 'No matching appointment, receipt, barcode, or mobile number found.';}, error: () => {this.loading = false; this.message = 'Search failed. Please retry.';}}); }
}
