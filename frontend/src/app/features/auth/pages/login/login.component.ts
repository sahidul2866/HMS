import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../../../core/services/auth.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './login.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './login.component.scss',
})
export class LoginComponent {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly notificationService = inject(NotificationService);
  private readonly sessionService = inject(SessionService);
  private readonly router = inject(Router);

  errorMessage = '';
  loading = false;
  showPassword = false;
  resetRequired = !!this.sessionService.snapshot.user?.must_reset_password;

  readonly form = this.fb.nonNullable.group({
    username_or_email: ['', [Validators.required]],
    password: ['', [Validators.required, Validators.minLength(8)]],
  });

  readonly resetForm = this.fb.nonNullable.group({
    current_password: ['', [Validators.required, Validators.minLength(8)]],
    new_password: ['', [Validators.required, Validators.minLength(8)]],
  });

  togglePasswordVisibility(): void {
    this.showPassword = !this.showPassword;
  }

  submit(): void {
    if (this.form.invalid || this.loading) {
      return;
    }

    this.errorMessage = '';
    this.loading = true;
    const { username_or_email, password } = this.form.getRawValue();
    this.authService.login(username_or_email.trim(), password).subscribe({
      next: (user) => {
        if (user.must_reset_password) {
          this.loading = false;
          this.resetRequired = true;
          this.resetForm.patchValue({ current_password: password });
          this.notificationService.warning('Reset your temporary password before continuing.');
          return;
        }
        void this.openWorkspace('Login successful.');
      },
      error: (error) => {
        this.loading = false;
        this.errorMessage = error.message ?? 'Unable to login';
      },
    });
  }

  submitReset(): void {
    if (this.resetForm.invalid || this.loading) {
      return;
    }
    this.loading = true;
    this.errorMessage = '';
    this.authService.resetPassword(this.resetForm.getRawValue()).subscribe({
      next: () => {
        this.resetRequired = false;
        void this.openWorkspace('Password updated.');
      },
      error: (error) => {
        this.loading = false;
        this.errorMessage = error.message ?? 'Unable to update password';
      },
    });
  }

  private async openWorkspace(successMessage: string): Promise<void> {
    const opened = await this.router.navigateByUrl(this.sessionService.getLandingRoute(), { replaceUrl: true })
      .catch(() => false);
    this.loading = false;
    if (opened) {
      this.notificationService.success(successMessage);
    } else {
      this.errorMessage = 'Your workspace could not open. Reload this page to try again.';
    }
  }
}
