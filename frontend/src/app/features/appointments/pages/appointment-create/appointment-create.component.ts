import { DoctorLabelPipe } from '../../../../shared/pipes/doctor-label.pipe';
import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { debounceTime, distinctUntilChanged, finalize } from 'rxjs';

import { User } from '../../../../core/models/auth.models';
import { DoctorDirectoryService } from '../../../../core/services/doctor-directory.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { PatientContextPanelComponent } from '../../../../shared/components/patient-context-panel/patient-context-panel.component';
import { FormValidationUi } from '../../../../shared/utils/form-validation';
import { calculateAgeFromDob, normalizePatientAge, todayInDhaka } from '../../../../shared/utils/patient-age';
import { CreatePatientPayload, Patient, PatientLookupResult, PatientMobileLookup } from '../../../patients/models/patient.models';
import { PatientService } from '../../../patients/services/patient.service';
import { AppointmentsService } from '../../services/appointments.service';
import { DoctorSlotAvailability } from '../../models/appointment.models';

@Component({
  selector: 'app-appointment-create',
  standalone: true,
  imports: [DoctorLabelPipe, CommonModule, ReactiveFormsModule, PatientContextPanelComponent],
  templateUrl: './appointment-create.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./appointment-create.component.scss'],
})
export class AppointmentCreateComponent {
  private readonly fb = inject(FormBuilder);
  private readonly patientService = inject(PatientService);
  private readonly doctorDirectoryService = inject(DoctorDirectoryService);
  private readonly appointmentsService = inject(AppointmentsService);
  private readonly notificationService = inject(NotificationService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  readonly validation = FormValidationUi;
  readonly today = todayInDhaka();

  patientSearchResults: PatientLookupResult[] = [];
  mobileLookup: PatientMobileLookup | null = null;
  mobileLookupState: 'idle' | 'loading' | 'matches' | 'empty' | 'error' = 'idle';
  mobileLookupMessage = '';
  doctors: User[] = [];
  selectedPatient: Patient | null = null;
  loadingSlots = false;
  slots: DoctorSlotAvailability[] = [];
  selectedSlot: DoctorSlotAvailability | null = null;
  saving = false;
  submitted = false;
  private completed = false;

  readonly mobileLookupControl = this.fb.nonNullable.control('', [Validators.pattern(/^01[0-9]{9}$/)]);

  readonly form = this.fb.group({
    patient_id: [''],
    full_name: [''],
    email: ['', Validators.email],
    gender: [''],
    reported_age_value: [null as number | null],
    reported_age_unit: ['years'],
    date_of_birth: [''],
    address: [''],
    department_name: [''],
    doctor_user_id: ['', Validators.required],
    slot_date: [new Date().toISOString().slice(0, 10), Validators.required],
    visit_type: ['new' as 'new' | 'follow_up' | 'report_review', Validators.required],
    reason: [''],
    note: [''],
  });

  constructor() {
    this.loadDoctors();
    this.mobileLookupControl.valueChanges.pipe(debounceTime(350), distinctUntilChanged()).subscribe(() => this.handleMobileChange());
    this.route.queryParamMap.subscribe((params) => {
      const patientId = params.get('patientId');
      if (patientId) this.loadPatient(patientId);
    });
    this.form.controls.doctor_user_id.valueChanges.subscribe(() => this.loadSlots());
    this.form.controls.department_name.valueChanges.subscribe(() => {
      this.form.controls.doctor_user_id.setValue('');
      this.selectedSlot = null;
      this.slots = [];
    });
    this.form.controls.slot_date.valueChanges.subscribe(() => this.loadSlots());
    this.form.controls.date_of_birth.valueChanges.subscribe((value) => { if (value) this.dobChanged(); });
    this.form.controls.reported_age_value.valueChanges.subscribe((value) => {
      if (value !== null) {
        this.form.patchValue({ date_of_birth: '' }, { emitEvent: false });
        const age = normalizePatientAge(value, this.form.controls.reported_age_unit.getRawValue() as 'years' | 'months' | 'days');
        if (age) this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
      }
    });
    this.form.controls.reported_age_unit.valueChanges.subscribe(() => {
      const age = normalizePatientAge(this.form.controls.reported_age_value.getRawValue(), this.form.controls.reported_age_unit.getRawValue() as 'years' | 'months' | 'days');
      if (age) this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
    });
  }

  private handleMobileChange(): void {
    this.selectedPatient = null;
    this.form.patchValue({ patient_id: '', full_name: '', email: '', gender: '', reported_age_value: null, reported_age_unit: 'years', date_of_birth: '', address: '' }, { emitEvent: false });
    this.patientSearchResults = [];
    this.mobileLookup = null;
    this.mobileLookupMessage = '';
    const mobile = this.mobileLookupControl.getRawValue().trim();
    if (!/^01[0-9]{9}$/.test(mobile)) {
      this.mobileLookupState = 'idle';
      return;
    }
    this.lookupMobile();
  }

  lookupMobile(): void {
    const mobile = this.mobileLookupControl.getRawValue().trim();
    if (!/^01[0-9]{9}$/.test(mobile)) {
      this.mobileLookupState = 'idle';
      this.mobileLookupMessage = 'Enter a valid 11-digit mobile number.';
      return;
    }
    this.mobileLookupState = 'loading';
    this.mobileLookupMessage = 'Searching family profiles for this mobile...';
    this.patientService.lookupByMobile(mobile).subscribe({
      next: (lookup) => {
        this.mobileLookup = lookup;
        this.patientSearchResults = lookup.patients;
        this.mobileLookupState = lookup.patients.length ? 'matches' : 'empty';
        this.mobileLookupMessage = lookup.patients.length
          ? `${lookup.patients.length} existing profile${lookup.patients.length === 1 ? '' : 's'} found. Select the correct family member.`
          : 'No existing profile found. Enter the new patient details below.';
      },
      error: () => {
        this.mobileLookupState = 'error';
        this.mobileLookupMessage = 'Mobile lookup failed. Check the connection and search again.';
      },
    });
  }

  applyPatient(result: PatientLookupResult): void { this.setSelectedPatient(result as Patient); }

  private loadPatient(patientId: string): void {
    this.patientService.get(patientId).subscribe({
      next: (patient) => this.setSelectedPatient(patient),
      error: () => this.notificationService.error('The selected patient profile could not be loaded.'),
    });
  }

  private setSelectedPatient(patient: Patient): void {
    const dateOfBirth = patient.date_of_birth || '';
    const calculatedAge = dateOfBirth ? calculateAgeFromDob(dateOfBirth, this.today) : null;
    const gender = (patient.gender || '').toLowerCase();
    const normalizedGender = gender === 'others' ? 'other' : gender;
    this.selectedPatient = patient;
    this.form.patchValue({ patient_id: patient.id, full_name: patient.full_name || `${patient.first_name || ''} ${patient.last_name || ''}`.trim(), email: patient.email || '', gender: normalizedGender, reported_age_value: calculatedAge?.value ?? patient.reported_age_value ?? null, reported_age_unit: calculatedAge?.unit ?? (patient.reported_age_unit || 'years'), date_of_birth: dateOfBirth, address: patient.address || '' }, { emitEvent: false });
    this.mobileLookupControl.setValue(patient.phone || '', { emitEvent: false });
    this.patientSearchResults = [];
    this.mobileLookupState = 'matches';
    this.mobileLookupMessage = `Selected existing patient: ${patient.first_name} ${patient.last_name}`.trim();
  }

  clearPatientSelection(): void {
    this.mobileLookupControl.setValue('', { emitEvent: false });
    this.handleMobileChange();
  }

  loadDoctors(): void { this.doctorDirectoryService.listDoctors(true).subscribe((doctors) => (this.doctors = doctors)); }

  loadSlots(): void {
    const doctorId = this.form.controls.doctor_user_id.getRawValue();
    const slotDate = this.form.controls.slot_date.getRawValue();
    this.selectedSlot = null;
    this.slots = [];
    if (!doctorId || !slotDate) return;
    this.loadingSlots = true;
    this.appointmentsService.getDoctorSlots(doctorId, slotDate).pipe(finalize(() => (this.loadingSlots = false))).subscribe((response) => (this.slots = response.slots));
  }

  get departments(): string[] {
    return [...new Set(this.doctors.map((doctor) => doctor.department_name).filter((name): name is string => !!name))].sort();
  }

  get doctorsForDepartment(): User[] {
    const department = this.form.controls.department_name.getRawValue();
    return department ? this.doctors.filter((doctor) => doctor.department_name === department) : this.doctors;
  }

  selectSlot(slot: DoctorSlotAvailability): void { if (slot.status === 'available') this.selectedSlot = slot; }

  dobChanged(): void {
    const dob = this.form.controls.date_of_birth.getRawValue();
    if (!dob || dob > this.today) return;
    const age = calculateAgeFromDob(dob, this.today);
    this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
  }

  openAppointmentDesk(): void { void this.router.navigate(['/appointments']); }

  hasUnsavedChanges(): boolean { return !this.completed && !this.saving && (this.form.dirty || this.mobileLookupControl.dirty || !!this.selectedSlot); }

  private errorMessage(error: unknown): string {
    const item = error as { error?: { message?: string; detail?: string }; message?: string } | null;
    return item?.error?.message || item?.error?.detail || item?.message || 'Appointment could not be created.';
  }

  submit(): void {
    this.submitted = true;
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      this.notificationService.warning('Select a doctor, visit type and appointment date.');
      return;
    }
    if (!this.selectedSlot) { this.notificationService.warning('Select an available slot.'); return; }
    const mobile = this.mobileLookupControl.getRawValue().trim();
    if (!/^01[0-9]{9}$/.test(mobile)) { this.notificationService.warning('Enter and search a valid mobile number first.'); return; }
    if (this.mobileLookupState === 'loading') { this.notificationService.info('Wait for the mobile lookup to finish.'); return; }
    if (this.mobileLookupState === 'matches' && !this.selectedPatient) { this.notificationService.warning('Select the correct family member from the mobile results.'); return; }
    if (this.mobileLookupState !== 'matches' && this.mobileLookupState !== 'empty') { this.notificationService.warning('Search the mobile number before creating the appointment.'); return; }

    const raw = this.form.getRawValue();
    this.saving = true;
    const createAppointment = (patientId: string) => {
      this.appointmentsService.create({ patient_id: patientId, doctor_user_id: raw.doctor_user_id || '', slot_start_at: this.selectedSlot?.slot_start_at || null, visit_type: raw.visit_type || 'new', reason: raw.reason?.trim() || null, note: raw.note?.trim() || null }).subscribe({
        next: (appointment) => {
          this.saving = false;
          this.submitted = false;
          this.completed = true;
          this.form.markAsPristine();
          this.mobileLookupControl.markAsPristine();
          const emailReady = this.selectedPatient?.email || raw.email;
          this.notificationService.success(`Appointment ${appointment.appointment_number} booked successfully.${emailReady ? ' Email confirmation will be available after email configuration.' : ''}`);
          void this.router.navigate(['/appointments']);
        },
        error: (error: unknown) => { this.saving = false; this.notificationService.error(this.errorMessage(error)); },
      });
    };

    if (this.selectedPatient) { createAppointment(this.selectedPatient.id); return; }
    if (!raw.full_name?.trim() || !raw.gender) { this.saving = false; this.notificationService.warning('Enter the new patient full name and gender.'); return; }
    if (!raw.date_of_birth && raw.reported_age_value === null) { this.saving = false; this.notificationService.warning('Enter the new patient age or date of birth.'); return; }
    if (raw.date_of_birth && raw.date_of_birth > this.today) { this.saving = false; this.notificationService.warning('Date of birth cannot be in the future.'); return; }
    const payload: CreatePatientPayload = { first_name: '', last_name: '', full_name: raw.full_name.trim(), phone: mobile, email: raw.email?.trim() || null, gender: raw.gender, date_of_birth: raw.date_of_birth || null, reported_age_value: raw.date_of_birth ? null : raw.reported_age_value, reported_age_unit: raw.date_of_birth ? null : raw.reported_age_unit, address: raw.address?.trim() || null };
    this.patientService.create(payload).subscribe({
      next: (patient) => createAppointment(patient.id),
      error: (error: unknown) => { this.saving = false; this.notificationService.error(this.errorMessage(error)); },
    });
  }

  get selectedDoctor(): User | undefined {
    const doctorId = this.form.controls.doctor_user_id.value;
    return this.doctors.find((item) => item.id === doctorId);
  }

  get selectedScheduleLabel(): string { return this.selectedSlot ? `${this.formatTime(this.selectedSlot.slot_start_at)} - ${this.formatTime(this.selectedSlot.slot_end_at)}` : 'Pending'; }

  formatTime(value: string): string { return new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); }
}
