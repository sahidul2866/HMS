import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';

import { NotificationService } from '../../../../core/services/notification.service';
import { AdminUserService } from '../../services/admin-user.service';
import { DoctorRoomOption } from '../../models/admin.models';

@Component({
  selector: 'app-doctor-room-settings',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './doctor-room-settings.component.html',
  styleUrls: ['./doctor-room-settings.component.scss'],
})
export class DoctorRoomSettingsComponent {
  private readonly fb = inject(FormBuilder);
  private readonly adminUserService = inject(AdminUserService);
  private readonly notificationService = inject(NotificationService);

  rooms: DoctorRoomOption[] = [];
  saving = false;

  readonly form = this.fb.group({
    room_number: ['', [Validators.required, Validators.minLength(1), Validators.maxLength(80)]],
    description: ['', [Validators.maxLength(255)]],
  });

  constructor() {
    this.loadRooms();
  }

  loadRooms(): void {
    this.adminUserService.listDoctorRooms().subscribe({
      next: (rooms) => (this.rooms = rooms),
      error: () => this.notificationService.error('Room number list could not be loaded.'),
    });
  }

  createRoom(): void {
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      if (!this.saving) this.notificationService.warning('Enter a room or door number before creating the room.');
      return;
    }
    this.saving = true;
    const value = this.form.getRawValue();
    this.adminUserService.createDoctorRoom({
      room_number: value.room_number?.trim() || '',
      description: value.description?.trim() || null,
    }).subscribe({
      next: (room) => {
        this.saving = false;
        this.rooms = [...this.rooms, room].sort((a, b) => a.room_number.localeCompare(b.room_number));
        this.form.reset({ room_number: '', description: '' });
        this.notificationService.success(`${room.room_number} room created.`);
      },
      error: () => {
        this.saving = false;
        this.notificationService.error('Room or door number could not be created.');
      },
    });
  }
}
