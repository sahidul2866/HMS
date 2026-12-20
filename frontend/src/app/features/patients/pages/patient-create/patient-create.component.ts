import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { debounceTime, distinctUntilChanged } from 'rxjs';

import { NotificationService } from '../../../../core/services/notification.service';
import { FormValidationUi } from '../../../../shared/utils/form-validation';
import { calculateAgeFromDob, normalizePatientAge, todayInDhaka } from '../../../../shared/utils/patient-age';
import { CreatePatientPayload, PatientLookupResult, PatientMobileLookup } from '../../models/patient.models';
import { PatientService } from '../../services/patient.service';

@Component({
  selector: 'app-patient-create',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './patient-create.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./patient-create.component.scss'],
})
export class PatientCreateComponent {
  private readonly fb = inject(FormBuilder);
  private readonly patientService = inject(PatientService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  private readonly notificationService = inject(NotificationService);
  readonly validation = FormValidationUi;

  saving = false;
  submitted = false;
  private completed = false;
  lookupModalOpen = false;
  mobileLookup: PatientMobileLookup | null = null;
  mobileSearchResults: PatientLookupResult[] = [];
  mobileLookupMessage = '';
  readonly today = todayInDhaka();

  readonly form = this.fb.group({
    full_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(200)]],
    phone: ['', [Validators.required, Validators.pattern(/^01[0-9]{9}$/)]],
    email: ['', Validators.email],
    gender: ['', Validators.required],
    reported_age_value: this.fb.control<number | null>(null, [Validators.required, Validators.min(0)]),
    reported_age_unit: ['years', Validators.required],
    date_of_birth: [''],
    address: [''],
    emergency_contact_name: [''],
    emergency_contact_phone: [''],
  });

  constructor() {
    this.form.controls.phone.valueChanges
      .pipe(debounceTime(350), distinctUntilChanged())
      .subscribe(() => this.searchMobile(false));
    this.form.controls.date_of_birth.valueChanges.subscribe((dob) => {
      if (!dob) {
        return;
      }
      const age = calculateAgeFromDob(dob, this.today);
      if (dob <= this.today) {
        this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
      }
    });
    this.form.controls.reported_age_value.valueChanges.subscribe((value) => {
      if (value === null || value === undefined) {
        return;
      }
      this.form.controls.date_of_birth.setValue('', { emitEvent: false });
      const age = normalizePatientAge(value, this.form.controls.reported_age_unit.value as 'years' | 'months' | 'days');
      if (age) {
        this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
      }
    });
    this.form.controls.reported_age_unit.valueChanges.subscribe((unit) => {
      const age = normalizePatientAge(this.form.controls.reported_age_value.value, unit as 'years' | 'months' | 'days');
      if (age) {
        this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
      }
    });
  }

  searchMobile(openMatches = true): void {
    const mobile = (this.form.getRawValue().phone || '').trim();
    if (mobile.length < 11) {
      this.mobileLookup = null;
      this.mobileSearchResults = [];
      this.mobileLookupMessage = '';
      this.lookupModalOpen = false;
      return;
    }
    this.patientService.lookupByMobile(mobile).subscribe({
      next: (lookup) => {
        this.mobileLookup = lookup;
        this.mobileSearchResults = lookup.patients;
        this.mobileLookupMessage = lookup.patients.length
          ? `${lookup.current_patient_count} of ${lookup.max_patients_allowed} patient slots already used for this mobile.`
          : `No existing patient found for this mobile. It is ready for a new patient entry.`;
        this.lookupModalOpen = openMatches && lookup.patients.length > 0;
      },
      error: () => {
        this.mobileLookup = null;
        this.mobileSearchResults = [];
        this.mobileLookupMessage = '';
        this.lookupModalOpen = false;
      },
    });
  }

  applyFamilyAutoFill(patient: PatientLookupResult): void {
    this.form.patchValue({
      phone: patient.phone || this.form.getRawValue().phone || '',
      address: patient.address || '',
      emergency_contact_name: patient.emergency_contact_name || '',
      emergency_contact_phone: patient.emergency_contact_phone || '',
    });
    this.mobileLookupMessage = `Loaded shared contact details from ${patient.full_name}.`;
    this.lookupModalOpen = false;
  }

  openLookupModal(): void {
    if (!this.mobileSearchResults.length) {
      return;
    }
    this.lookupModalOpen = true;
  }

  closeLookupModal(): void {
    this.lookupModalOpen = false;
  }

  cancel(): void {
    void this.router.navigate(['/patients']);
  }

  hasUnsavedChanges(): boolean {
    return !this.completed && !this.saving && this.form.dirty;
  }

  private resetForNextPatient(): void {
    this.form.reset({
      full_name: '',
      phone: '',
      email: '',
      gender: '',
      reported_age_value: null,
      reported_age_unit: 'years',
      date_of_birth: '',
      address: '',
      emergency_contact_name: '',
      emergency_contact_phone: '',
    });
    this.form.markAsPristine();
    this.mobileLookup = null;
    this.mobileSearchResults = [];
    this.mobileLookupMessage = '';
    this.lookupModalOpen = false;
    this.submitted = false;
    this.completed = false;
  }

  get patientDisplayName(): string {
    return this.form.getRawValue().full_name?.trim() || 'New patient';
  }

  get mobileUsageTone(): 'ok' | 'warn' | 'full' {
    if (!this.mobileLookup) {
      return 'ok';
    }
    if (!this.mobileLookup.can_add_more) {
      return 'full';
    }
    return this.mobileLookup.current_patient_count > 0 ? 'warn' : 'ok';
  }

  private errorMessage(error: unknown): string {
    const item = error as { error?: { message?: string; detail?: string }; message?: string } | null;
    return item?.error?.message || item?.error?.detail || item?.message || 'Patient could not be created. Review the form and try again.';
  }

  submit(): void {
    this.submitted = true;
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      const missing = Object.entries(this.form.controls)
        .filter(([, control]) => control.invalid)
        .map(([name]) => ({full_name: 'Full name', phone: 'Mobile number', gender: 'Gender', reported_age_value: 'Age', reported_age_unit: 'Age unit', email: 'Email'} as Record<string, string>)[name] || name)
        .filter((value, index, values) => values.indexOf(value) === index);
      this.notificationService.error(`Complete the required fields: ${missing.join(', ')}.`);
      return;
    }

    this.saving = true;
    const value = this.form.getRawValue();
    const ageLimits = { years: 130, months: 1560, days: 47483 } as const;
    if (value.date_of_birth && value.date_of_birth > this.today) {
      this.saving = false;
      this.notificationService.error('Date of birth cannot be in the future.');
      return;
    }
    if (!value.date_of_birth && (value.reported_age_value === null || value.reported_age_value > ageLimits[value.reported_age_unit as keyof typeof ageLimits])) {
      this.saving = false;
      this.notificationService.error('Enter a valid age for the selected unit.');
      return;
    }
    const payload: CreatePatientPayload = {
      first_name: '',
      last_name: '',
      full_name: value.full_name?.trim() || '',
      phone: value.phone?.trim() || '',
      email: value.email?.trim() || null,
      gender: value.gender || null,
      date_of_birth: value.date_of_birth || null,
      reported_age_value: value.date_of_birth ? null : value.reported_age_value,
      reported_age_unit: value.date_of_birth ? null : value.reported_age_unit,
      address: value.address?.trim() || null,
      emergency_contact_name: value.emergency_contact_name?.trim() || null,
      emergency_contact_phone: value.emergency_contact_phone?.trim() || null,
    };
    this.patientService.create(payload).subscribe({
      next: (patient) => {
        this.saving = false;
        this.submitted = false;
        this.completed = true;
        this.form.markAsPristine();
        this.notificationService.success(`Patient ${patient.patient_number} created successfully.`);
        const returnTo = this.route.snapshot.queryParamMap.get('returnTo');
        if (returnTo) {
          void this.router.navigateByUrl(`${returnTo}?patientId=${patient.id}`);
          return;
        }
        this.resetForNextPatient();
      },
      error: (error: unknown) => {
        this.saving = false;
        this.notificationService.error(this.errorMessage(error));
      },
    });
  }
}
