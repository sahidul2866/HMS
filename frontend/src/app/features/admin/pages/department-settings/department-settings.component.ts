import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { NotificationService } from '../../../../core/services/notification.service';
import { AdminUserService } from '../../services/admin-user.service';
import { DepartmentOption } from '../../models/admin.models';

@Component({
  selector: 'app-department-settings',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './department-settings.component.html',
  styleUrls: ['./department-settings.component.scss'],
})
export class DepartmentSettingsComponent {
  private readonly fb = inject(FormBuilder);
  private readonly adminUserService = inject(AdminUserService);
  private readonly notificationService = inject(NotificationService);

  departments: DepartmentOption[] = [];
  saving = false;

  readonly form = this.fb.group({
    name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(150)]],
    description: ['', [Validators.maxLength(255)]],
  });

  constructor() {
    this.loadDepartments();
  }

  loadDepartments(): void {
    this.adminUserService.listDepartments().subscribe({
      next: (departments) => (this.departments = departments),
      error: () => this.notificationService.error('Department list could not be loaded.'),
    });
  }

  createDepartment(): void {
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      if (!this.saving) {
        this.notificationService.warning('Enter a department name before creating the department.');
      }
      return;
    }
    this.saving = true;
    const value = this.form.getRawValue();
    this.adminUserService.createDepartment({
      name: value.name?.trim() || '',
      description: value.description?.trim() || null,
    }).subscribe({
      next: (department) => {
        this.saving = false;
        this.departments = [...this.departments, department].sort((a, b) => a.name.localeCompare(b.name));
        this.form.reset({ name: '', description: '' });
        this.notificationService.success(`${department.name} department created.`);
      },
      error: () => {
        this.saving = false;
        this.notificationService.error('Department could not be created.');
      },
    });
  }
}
