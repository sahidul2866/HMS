import { DoctorLabelPipe } from '../../../../shared/pipes/doctor-label.pipe';
import { AppointmentConfirmationComponent } from '../../components/appointment-confirmation/appointment-confirmation.component';
import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';

import { ActionConfirmationService } from '../../../../core/services/action-confirmation.service';
import { User } from '../../../../core/models/auth.models';
import { DoctorDirectoryService } from '../../../../core/services/doctor-directory.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';
import { Appointment } from '../../models/appointment.models';
import { AppointmentsService } from '../../services/appointments.service';
import { AppointmentJourneyService } from '../../services/appointment-journey.service';

@Component({
  selector: 'app-appointments-overview',
  standalone: true,
  imports: [DoctorLabelPipe, AppointmentConfirmationComponent, CommonModule, FormsModule, ReactiveFormsModule],
  templateUrl: './appointments-overview.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./appointments-overview.component.scss'],
})
export class AppointmentsOverviewComponent {
  journeyAppointmentId = "";

  private readonly appointmentsService = inject(AppointmentsService);
  private readonly appointmentJourneyService = inject(AppointmentJourneyService);
  private readonly doctorDirectoryService = inject(DoctorDirectoryService);
  private readonly notificationService = inject(NotificationService);
  private readonly confirmationService = inject(ActionConfirmationService);
  private readonly fb = inject(FormBuilder);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private requestedAppointmentId = '';
  readonly sessionService = inject(SessionService);

  appointments: Appointment[] = [];
  doctors: User[] = [];
  selectedDoctorUserId = '';
  selectedStatus = '';
  selectedDate = '';
  searchText = '';
  selectedAppointment: Appointment | null = null;
  billingAppointmentId = '';
  page = 1;
  pageSize = 12;
  sortField: 'number' | 'patient' | 'doctor' | 'time' | 'status' | 'reason' = 'time';
  sortDirection: 'asc' | 'desc' = 'desc';

  readonly checkInForm = this.fb.group({
    department_name: ['General OPD', Validators.required],
    consultation_fee: [0, Validators.required],
    chief_complaint: [''],
    note: [''],
  });

  constructor() {
    this.doctorDirectoryService.listDoctors().subscribe((doctors) => (this.doctors = doctors));
    this.route.queryParamMap.subscribe(params => {
      this.journeyAppointmentId = params.get('confirmation') || '';
      this.requestedAppointmentId = params.get('appointmentId') || '';
      const selected = this.appointments.find(item => item.id === this.requestedAppointmentId);
      if (selected) this.selectAppointment(selected);
    });
    this.loadAppointments();
  }

  loadAppointments(): void {
    this.appointmentsService.list().subscribe((appointments) => {
      this.appointments = appointments;
      const requested = appointments.find(item => item.id === this.requestedAppointmentId);
      if (requested) this.selectAppointment(requested);
      if (this.selectedAppointment) {
        this.selectedAppointment = appointments.find((item) => item.id === this.selectedAppointment?.id) ?? null;
      }
    });
  }

  selectAppointment(appointment: Appointment): void {
    this.selectedAppointment = appointment;
    this.checkInForm.patchValue({
      department_name: 'General OPD',
      consultation_fee: 0,
      chief_complaint: appointment.reason || '',
      note: appointment.note || '',
    });
  }

  updateStatus(appointment: Appointment, status: string): void {
    if (status === 'cancelled' && !this.confirmationService.confirmImportant(`Cancel appointment ${appointment.appointment_number}?\n\nThis will remove it from the active appointment queue.`)) {
      return;
    }
    this.appointmentsService.updateStatus(appointment.id, { status }).subscribe((updated) => {
      this.notificationService.success(`Appointment ${updated.appointment_number} moved to ${status.replace('_', ' ')}.`);
      this.loadAppointments();
    });
  }

  checkIn(): void {
    if (!this.selectedAppointment || this.checkInForm.invalid) {
      return;
    }
    this.appointmentsService.checkIn(this.selectedAppointment.id, this.checkInForm.getRawValue() as never).subscribe((visit) => {
      this.notificationService.success(`Checked in to OPD visit ${visit.visit_number}.`);
      this.loadAppointments();
    });
  }

  proceedToBilling(appointment: Appointment): void {
    if (this.billingAppointmentId) return;
    this.billingAppointmentId = appointment.id;
    this.appointmentJourneyService.handover(appointment.id).subscribe({
      next: target => {
        this.billingAppointmentId = '';
        void this.router.navigate([target.invoice_id ? '/billing/list' : '/billing/create'], {
          queryParams: target.invoice_id
            ? { invoiceId: target.invoice_id }
            : { patientId: target.patient_id, opdVisitId: target.visit_id, appointmentId: appointment.id },
        });
      },
      error: error => {
        this.billingAppointmentId = '';
        this.notificationService.error(error.error?.error?.message || 'Could not open billing for this appointment.');
      },
    });
  }

  get todayCount(): number {
    const today = new Date().toISOString().slice(0, 10);
    return this.appointments.filter((item) => item.appointment_at.slice(0, 10) === today).length;
  }

  get scheduledCount(): number {
    return this.appointments.filter((item) => item.status === 'scheduled').length;
  }

  get confirmedCount(): number {
    return this.appointments.filter((item) => item.status === 'confirmed').length;
  }

  get checkedInCount(): number {
    return this.appointments.filter((item) => item.status === 'checked_in').length;
  }

  navigateToCreateAppointment(): void {
    void this.router.navigate(['/appointments/create']);
  }

  get filteredAppointments(): Appointment[] {
    const search = this.searchText.trim().toLowerCase();
    return this.appointments.filter((appointment) => {
      const doctorMatch = !this.selectedDoctorUserId || appointment.doctor_user_id === this.selectedDoctorUserId;
      const statusMatch = !this.selectedStatus || appointment.status === this.selectedStatus;
      const dateMatch = !this.selectedDate || appointment.appointment_at.slice(0, 10) === this.selectedDate;
      const searchMatch =
        !search ||
        appointment.appointment_number.toLowerCase().includes(search) ||
        appointment.patient_name.toLowerCase().includes(search) ||
        appointment.doctor_name.toLowerCase().includes(search) ||
        (appointment.reason || '').toLowerCase().includes(search);
      return doctorMatch && statusMatch && dateMatch && searchMatch;
    });
  }

  get sortedAppointments(): Appointment[] {
    const dir = this.sortDirection === 'asc' ? 1 : -1;
    return [...this.filteredAppointments].sort((a, b) => {
      switch (this.sortField) {
        case 'number':
          return dir * a.appointment_number.localeCompare(b.appointment_number);
        case 'patient':
          return dir * a.patient_name.localeCompare(b.patient_name);
        case 'doctor':
          return dir * a.doctor_name.localeCompare(b.doctor_name);
        case 'status':
          return dir * a.status.localeCompare(b.status);
        case 'reason':
          return dir * (a.reason || '').localeCompare(b.reason || '');
        case 'time':
        default:
          return dir * (new Date(a.appointment_at).getTime() - new Date(b.appointment_at).getTime());
      }
    });
  }

  get displayedAppointments(): Appointment[] {
    const start = (this.page - 1) * this.pageSize;
    return this.sortedAppointments.slice(start, start + this.pageSize);
  }

  get totalPages(): number {
    return Math.max(Math.ceil(this.filteredAppointments.length / this.pageSize), 1);
  }

  get rangeStart(): number {
    return this.filteredAppointments.length ? (this.page - 1) * this.pageSize + 1 : 0;
  }

  get rangeEnd(): number {
    return Math.min(this.page * this.pageSize, this.filteredAppointments.length);
  }

  onFiltersChanged(): void {
    this.page = 1;
  }

  toggleSort(field: AppointmentsOverviewComponent['sortField']): void {
    if (this.sortField === field) {
      this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
      this.page = 1;
      return;
    }
    this.sortField = field;
    this.sortDirection = field === 'time' ? 'desc' : 'asc';
    this.page = 1;
  }

  sortClass(field: AppointmentsOverviewComponent['sortField']): string {
    return this.sortField === field ? `sorted-${this.sortDirection}` : '';
  }

  previousPage(): void {
    this.page = Math.max(this.page - 1, 1);
  }

  nextPage(): void {
    this.page = Math.min(this.page + 1, this.totalPages);
  }
}
