import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../../../core/services/auth.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';
import { calculateAgeFromDob, normalizePatientAge, todayInDhaka } from '../../../../shared/utils/patient-age';

@Component({
  selector: 'app-patient-register',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './patient-register.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './patient-register.component.scss',
})
export class PatientRegisterComponent {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly notificationService = inject(NotificationService);
  private readonly sessionService = inject(SessionService);
  private readonly router = inject(Router);

  loading = false;
  errorMessage = '';
  showPassword = false;
  readonly today = todayInDhaka();

  readonly form = this.fb.group({
    full_name: ['', Validators.required],
    username: ['', Validators.required],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
    phone: ['', Validators.required],
    gender: [''],
    reported_age_value: [null as number | null, Validators.required],
    reported_age_unit: ['years', Validators.required],
    date_of_birth: [''],
    address: [''],
    emergency_contact_name: [''],
    emergency_contact_phone: [''],
  });

  togglePasswordVisibility(): void {
    this.showPassword = !this.showPassword;
  }

  onAgeChanged(): void {
    const value = this.form.controls.reported_age_value.value;
    if (value !== null) {
      this.form.patchValue({ date_of_birth: '' }, { emitEvent: false });
      const age = normalizePatientAge(value, this.form.controls.reported_age_unit.value as 'years' | 'months' | 'days');
      if (age) this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
    }
  }

  onDobChanged(): void {
    const dob = this.form.controls.date_of_birth.value;
    if (dob && dob <= this.today) {
      const age = calculateAgeFromDob(dob, this.today);
      this.form.patchValue({ reported_age_value: age.value, reported_age_unit: age.unit }, { emitEvent: false });
    }
  }

  onAgeUnitChanged(): void { this.onAgeChanged(); }

  submit(): void {
    if (this.form.invalid || this.loading) {
      return;
    }
    this.loading = true;
    this.errorMessage = '';
    const raw = this.form.getRawValue();
    this.authService.registerPatient({
      ...raw,
      reported_age_value: raw.date_of_birth ? null : raw.reported_age_value,
      reported_age_unit: raw.date_of_birth ? null : raw.reported_age_unit,
    } as never).subscribe({
      next: () => {
        this.loading = false;
        this.notificationService.success('Patient account created.');
        void this.router.navigateByUrl(this.sessionService.getLandingRoute(), { replaceUrl: true });
      },
      error: (error) => {
        this.loading = false;
        this.errorMessage = error.message ?? 'Unable to register';
      },
    });
  }
}
