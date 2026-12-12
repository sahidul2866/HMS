import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { NotificationService } from '../../../../core/services/notification.service';
import { AdminUserService } from '../../services/admin-user.service';
import { DoctorCategoryOption } from '../../models/admin.models';

@Component({
  selector: 'app-doctor-category-settings',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './doctor-category-settings.component.html',
  styleUrls: ['./doctor-category-settings.component.scss'],
})
export class DoctorCategorySettingsComponent {
  private readonly fb = inject(FormBuilder);
  private readonly adminUserService = inject(AdminUserService);
  private readonly notificationService = inject(NotificationService);

  categories: DoctorCategoryOption[] = [];
  saving = false;

  readonly form = this.fb.group({
    name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(150)]],
    description: ['', [Validators.maxLength(255)]],
  });

  constructor() {
    this.loadCategories();
  }

  loadCategories(): void {
    this.adminUserService.listDoctorCategories().subscribe({
      next: (categories) => (this.categories = categories),
      error: () => this.notificationService.error('Doctor category list could not be loaded.'),
    });
  }

  createCategory(): void {
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      if (!this.saving) {
        this.notificationService.warning('Enter a category name before creating the doctor category.');
      }
      return;
    }
    this.saving = true;
    const value = this.form.getRawValue();
    this.adminUserService.createDoctorCategory({ name: value.name?.trim() || '', description: value.description?.trim() || null }).subscribe({
      next: (category) => {
        this.saving = false;
        this.categories = [...this.categories, category].sort((a, b) => a.name.localeCompare(b.name));
        this.form.reset({ name: '', description: '' });
        this.notificationService.success(`${category.name} category created.`);
      },
      error: () => {
        this.saving = false;
        this.notificationService.error('Doctor category could not be created.');
      },
    });
  }
}
