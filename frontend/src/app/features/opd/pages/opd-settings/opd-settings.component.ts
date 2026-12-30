import { DoctorLabelPipe } from '../../../../shared/pipes/doctor-label.pipe';
import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { forkJoin } from 'rxjs';

import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';
import { AppointmentsService } from '../../../appointments/services/appointments.service';
import { AdminUser, DepartmentOption, DoctorCategoryOption, DoctorRoomOption } from '../../../admin/models/admin.models';
import { AdminUserService } from '../../../admin/services/admin-user.service';

type OPDConfigType = 'fee' | 'header' | 'slot';

interface DoctorSchedule {
  id: string;
  doctor_user_id: string;
  weekday: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  buffer_minutes: number;
}

@Component({
  selector: 'app-opd-settings',
  standalone: true,
  imports: [DoctorLabelPipe, CommonModule, FormsModule, ReactiveFormsModule],
  templateUrl: './opd-settings.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./opd-settings.component.scss'],
})
export class OPDSettingsComponent {
  private readonly fb = inject(FormBuilder);
  private readonly adminUserService = inject(AdminUserService);
  private readonly appointmentsService = inject(AppointmentsService);
  private readonly notificationService = inject(NotificationService);
  private readonly session = inject(SessionService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  doctors: AdminUser[] = [];
  departments: DepartmentOption[] = [];
  categories: DoctorCategoryOption[] = [];
  rooms: DoctorRoomOption[] = [];
  loading = false;
  saving = false;
  selectedDoctorId = '';
  editorOpen = false;
  activeConfigType: OPDConfigType = 'fee';
  scheduleSaving = false;
  doctorSchedules: DoctorSchedule[] = [];
  doctorCreateOpen = false;
  doctorCreateSaving = false;
  inlineMasterType: 'department' | 'category' | 'room' | null = null;
  inlineMasterSaving = false;

  readonly settingsForm = this.fb.group({
    opd_consultation_fee: [0, [Validators.required]],
    opd_follow_up_fee: [0, [Validators.required]],
    opd_follow_up_days: [3, [Validators.required, Validators.min(1)]],
    opd_prescription_header_name: [''],
    opd_prescription_header_degrees: [''],
    opd_prescription_header_specialty: [''],
    opd_prescription_header_workplace: [''],
    opd_prescription_header_chamber: [''],
    opd_prescription_header_phone: [''],
    opd_prescription_header_address: [''],
  });

  readonly slotForm = this.fb.group({
    weekdays: this.fb.nonNullable.control<number[]>([0], [Validators.required]),
    start_time: ['09:00', [Validators.required]],
    end_time: ['17:00', [Validators.required]],
    slot_duration_minutes: [15, [Validators.required, Validators.min(5), Validators.max(180)]],
    buffer_minutes: [0, [Validators.required, Validators.min(0), Validators.max(60)]],
  });

  readonly doctorForm = this.fb.group({
    full_name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(150)]],
    email: ['', [Validators.required, Validators.email]],
    username: ['', [Validators.required, Validators.minLength(3), Validators.maxLength(80)]],
    category: ['', [Validators.required, Validators.maxLength(220)]],
    department_id: [''],
    room_number: ['', [Validators.maxLength(80)]],
    password: ['ChangeMe123!', [Validators.required, Validators.minLength(8)]],
  });

  readonly inlineMasterForm = this.fb.group({
    name: ['', [Validators.required, Validators.minLength(1), Validators.maxLength(150)]],
    description: ['', [Validators.maxLength(255)]],
  });

  constructor() {
    this.loadDoctors();
    this.loadDepartments();
    this.loadCategories();
    this.loadRooms();
    this.route.queryParamMap.subscribe((params) => {
      const doctorId = params.get('doctor');
      if (doctorId) {
        this.selectedDoctorId = doctorId;
        if (this.doctors.length) {
          this.syncSelectedDoctor();
          this.editorOpen = true;
        }
      }
    });
  }

  loadDoctors(): void {
    this.loading = true;
    this.adminUserService.listDoctors().subscribe({
      next: (doctors) => {
        this.doctors = doctors;
        if (!this.selectedDoctorId && doctors.length) {
          this.selectedDoctorId = doctors[0].id;
        }
        if (this.selectedDoctorId && this.editorOpen) {
          this.syncSelectedDoctor();
        }
        this.loading = false;
      },
      error: () => {
        this.loading = false;
        this.notificationService.error('Doctor list could not be loaded. Check your OPD settings permission and try again.');
      },
    });
  }

  loadDepartments(): void {
    this.adminUserService.listDepartments().subscribe({ next: (departments) => (this.departments = departments.filter((item) => item.is_active)) });
  }

  loadCategories(): void {
    this.adminUserService.listDoctorCategories().subscribe({ next: (categories) => (this.categories = categories.filter((item) => item.is_active)) });
  }

  loadRooms(): void {
    this.adminUserService.listDoctorRooms().subscribe({ next: (rooms) => (this.rooms = rooms.filter((item) => item.is_active)) });
  }

  get selectedDoctor(): AdminUser | null {
    return this.doctors.find((doctor) => doctor.id === this.selectedDoctorId) ?? null;
  }

  get canManageMasterData(): boolean {
    return this.session.hasPermission('settings.department.manage');
  }

  onDepartmentSelectionChanged(event: Event): void {
    const value = (event.target as HTMLSelectElement).value;
    if (value === '__add_department__' && this.canManageMasterData) {
      this.doctorForm.controls.department_id.setValue('');
      this.openInlineMaster('department');
    }
  }

  onCategorySelectionChanged(event: Event): void {
    const value = (event.target as HTMLSelectElement).value;
    if (value === '__add_category__' && this.canManageMasterData) {
      this.doctorForm.controls.category.setValue('');
      this.openInlineMaster('category');
    }
  }

  onRoomSelectionChanged(event: Event): void {
    const value = (event.target as HTMLSelectElement).value;
    if (value === '__add_room__' && this.canManageMasterData) {
      this.doctorForm.controls.room_number.setValue('');
      this.openInlineMaster('room');
    }
  }

  get inlineMasterTitle(): string {
    if (this.inlineMasterType === 'department') return 'Add new department';
    if (this.inlineMasterType === 'category') return 'Add new doctor category';
    return 'Add new room / door number';
  }

  get inlineMasterFieldLabel(): string {
    return this.inlineMasterType === 'department' ? 'Department name' : this.inlineMasterType === 'category' ? 'Category name' : 'Room / Door Number';
  }

  get inlineMasterPlaceholder(): string {
    return this.inlineMasterType === 'department' ? 'Department name' : this.inlineMasterType === 'category' ? 'Category name' : 'Room or door number';
  }

  openInlineMaster(type: 'department' | 'category' | 'room'): void {
    if (!this.canManageMasterData) return;
    this.inlineMasterType = type;
    this.inlineMasterForm.reset({ name: '', description: '' });
  }

  closeInlineMaster(): void {
    this.inlineMasterType = null;
    this.inlineMasterSaving = false;
    this.inlineMasterForm.reset({ name: '', description: '' });
  }

  createInlineMaster(): void {
    if (!this.inlineMasterType || this.inlineMasterSaving) return;
    if (this.inlineMasterForm.invalid) {
      this.inlineMasterForm.markAllAsTouched();
      this.notificationService.warning(`Enter a valid ${this.inlineMasterFieldLabel.toLowerCase()} before creating it.`);
      return;
    }
    this.inlineMasterSaving = true;
    const value = this.inlineMasterForm.getRawValue();
    const name = value.name?.trim() || '';
    const description = value.description?.trim() || null;
    if (this.inlineMasterType === 'department') {
      this.adminUserService.createDepartment({ name, description }).subscribe({
        next: (department) => {
          this.departments = [...this.departments, department].sort((a, b) => a.name.localeCompare(b.name));
          this.doctorForm.controls.department_id.setValue(department.id);
          this.notificationService.success(`${department.name} department created and selected.`);
          this.closeInlineMaster();
        },
        error: () => {
          this.inlineMasterSaving = false;
          this.notificationService.error('Department could not be created from the Add Doctor form.');
        },
      });
      return;
    }
    if (this.inlineMasterType === 'category') {
      this.adminUserService.createDoctorCategory({ name, description }).subscribe({
        next: (category) => {
          this.categories = [...this.categories, category].sort((a, b) => a.name.localeCompare(b.name));
          this.doctorForm.controls.category.setValue(category.name);
          this.notificationService.success(`${category.name} category created and selected.`);
          this.closeInlineMaster();
        },
        error: () => {
          this.inlineMasterSaving = false;
          this.notificationService.error('Doctor category could not be created from the Add Doctor form.');
        },
      });
      return;
    }
    this.adminUserService.createDoctorRoom({ room_number: name, description }).subscribe({
      next: (room) => {
        this.rooms = [...this.rooms, room].sort((a, b) => a.room_number.localeCompare(b.room_number));
        this.doctorForm.controls.room_number.setValue(room.id);
        this.notificationService.success(`${room.room_number} room created and selected.`);
        this.closeInlineMaster();
      },
      error: () => {
        this.inlineMasterSaving = false;
        this.notificationService.error('Room or door number could not be created from the Add Doctor form.');
      },
    });
  }

  openEditor(configType: OPDConfigType, doctorId: string): void {
    this.activeConfigType = configType;
    this.selectedDoctorId = doctorId;
    this.syncSelectedDoctor();
    this.editorOpen = true;
    if (configType === 'slot') {
      this.loadDoctorSchedules();
    }
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { doctor: doctorId || null },
      queryParamsHandling: 'merge',
    });
  }

  closeEditor(): void {
    this.editorOpen = false;
  }

  openAddDoctor(): void {
    this.adminUserService.listDepartments(true).subscribe({
      next: (departments) => (this.departments = departments.filter((item) => item.is_active)),
      error: () => this.notificationService.error('Department list could not be refreshed.'),
    });
    this.adminUserService.listDoctorCategories(true).subscribe({
      next: (categories) => (this.categories = categories.filter((item) => item.is_active)),
      error: () => this.notificationService.error('Doctor category list could not be refreshed.'),
    });
    this.adminUserService.listDoctorRooms(true).subscribe({
      next: (rooms) => (this.rooms = rooms.filter((item) => item.is_active)),
      error: () => this.notificationService.error('Room number list could not be refreshed.'),
    });
    this.closeInlineMaster();
    this.doctorForm.reset({ full_name: '', email: '', username: '', category: '', department_id: '', room_number: '', password: 'ChangeMe123!' });
    this.doctorCreateOpen = true;
  }

  closeAddDoctor(): void {
    this.doctorCreateOpen = false;
    this.closeInlineMaster();
    this.doctorForm.reset({ full_name: '', email: '', username: '', category: '', department_id: '', room_number: '', password: 'ChangeMe123!' });
  }

  createDoctor(): void {
    if (this.doctorForm.invalid || this.doctorCreateSaving) {
      this.doctorForm.markAllAsTouched();
      return;
    }
    this.doctorCreateSaving = true;
    const raw = this.doctorForm.getRawValue();
    this.adminUserService.create({
      username: raw.username?.trim() || '',
      email: raw.email?.trim() || '',
      full_name: raw.full_name?.trim() || '',
      password: raw.password || '',
      employee_id: null,
      role_codes: ['DOCTOR'],
      direct_permission_codes: [],
      department_id: raw.department_id || null,
      patient_id: null,
      is_active: true,
      opd_consultation_fee: 0,
      opd_prescription_header_specialty: raw.category?.trim() || null,
      opd_prescription_header_chamber: this.rooms.find((room) => room.id === raw.room_number)?.room_number || null,
    }).subscribe({
      next: (doctor) => {
        this.doctorCreateSaving = false;
        this.doctors = [...this.doctors, doctor];
        this.selectedDoctorId = doctor.id;
        this.closeAddDoctor();
        this.notificationService.success(`${doctor.full_name} added as a doctor. No HR employee record was required.`);
      },
      error: () => {
        this.doctorCreateSaving = false;
        this.notificationService.error('Doctor could not be added. Check the entered details and try again.');
      },
    });
  }

  get isFeeEditor(): boolean {
    return this.activeConfigType === 'fee';
  }

  get isHeaderEditor(): boolean {
    return this.activeConfigType === 'header';
  }

  get isSlotEditor(): boolean {
    return this.activeConfigType === 'slot';
  }

  onDoctorSelectionChanged(doctorId: string): void {
    this.selectedDoctorId = doctorId;
    this.syncSelectedDoctor();
    if (this.isSlotEditor) {
      this.loadDoctorSchedules();
    }
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { doctor: doctorId || null },
      queryParamsHandling: 'merge',
    });
  }

  saveSettings(): void {
    if (!this.selectedDoctor || this.settingsForm.invalid || this.saving) {
      if (!this.saving) {
        this.notificationService.warning('Select a doctor and complete the OPD settings before saving.');
      }
      return;
    }

    this.saving = true;
    const raw = this.settingsForm.getRawValue();
    this.adminUserService.updateOPDSettings(this.selectedDoctor.id, {
      opd_consultation_fee: Number(raw.opd_consultation_fee ?? 0),
      opd_follow_up_fee: Number(raw.opd_follow_up_fee ?? 0),
      opd_follow_up_days: Number(raw.opd_follow_up_days ?? 3),
      opd_prescription_header_name: raw.opd_prescription_header_name?.trim() || null,
      opd_prescription_header_degrees: raw.opd_prescription_header_degrees?.trim() || null,
      opd_prescription_header_specialty: raw.opd_prescription_header_specialty?.trim() || null,
      opd_prescription_header_workplace: raw.opd_prescription_header_workplace?.trim() || null,
      opd_prescription_header_chamber: raw.opd_prescription_header_chamber?.trim() || null,
      opd_prescription_header_phone: raw.opd_prescription_header_phone?.trim() || null,
      opd_prescription_header_address: raw.opd_prescription_header_address?.trim() || null,
    }).subscribe({
      next: (updatedDoctor) => {
        this.saving = false;
        this.doctors = this.doctors.map((doctor) => doctor.id === updatedDoctor.id ? updatedDoctor : doctor);
        this.selectedDoctorId = updatedDoctor.id;
        this.syncSelectedDoctor();
        this.editorOpen = false;
        this.notificationService.success(`OPD settings updated for ${updatedDoctor.full_name}.`);
      },
      error: () => {
        this.saving = false;
        this.notificationService.error('OPD settings could not be saved.');
      },
    });
  }

  saveSlotSettings(): void {
    if (!this.selectedDoctor || this.slotForm.invalid || this.scheduleSaving) {
      if (!this.scheduleSaving) {
        this.notificationService.warning('Select a doctor and complete the slot schedule before saving.');
      }
      return;
    }
    const raw = this.slotForm.getRawValue();
    const weekdays = (raw.weekdays ?? []).map((item) => Number(item)).filter((item) => item >= 0 && item <= 6);
    if (!weekdays.length) {
      this.notificationService.warning('Select at least one weekday.');
      return;
    }
    this.scheduleSaving = true;
    const requests = weekdays.map((weekday) =>
      this.appointmentsService.upsertDoctorSchedule({
        doctor_user_id: this.selectedDoctor!.id,
        weekday,
        start_time: raw.start_time || '09:00',
        end_time: raw.end_time || '17:00',
        slot_duration_minutes: Number(raw.slot_duration_minutes ?? 15),
        buffer_minutes: Number(raw.buffer_minutes ?? 0),
      })
    );
    forkJoin(requests)
      .subscribe({
        next: () => {
          this.scheduleSaving = false;
          this.notificationService.success('Doctor slot schedule saved for selected days.');
          this.loadDoctorSchedules();
        },
        error: () => {
          this.scheduleSaving = false;
          this.notificationService.error('Doctor slot schedule could not be saved.');
        },
      });
  }

  editSchedule(schedule: DoctorSchedule): void {
    this.slotForm.patchValue({
      weekdays: [schedule.weekday],
      start_time: schedule.start_time,
      end_time: schedule.end_time,
      slot_duration_minutes: schedule.slot_duration_minutes,
      buffer_minutes: schedule.buffer_minutes,
    });
  }

  isWeekdaySelected(value: number): boolean {
    return (this.slotForm.controls.weekdays.value ?? []).includes(value);
  }

  toggleWeekday(value: number): void {
    const current = this.slotForm.controls.weekdays.value ?? [];
    const next = current.includes(value) ? current.filter((item) => item !== value) : [...current, value];
    this.slotForm.controls.weekdays.setValue(next);
    this.slotForm.controls.weekdays.markAsDirty();
    this.slotForm.controls.weekdays.markAsTouched();
  }

  weekdayLabel(value: number): string {
    const labels = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
    return labels[value] ?? '-';
  }

  getDoctorFee(user: AdminUser): string {
    const consultation = Number(user.opd_consultation_fee ?? 0).toFixed(2);
    const followUp = Number(user.opd_follow_up_fee ?? 0).toFixed(2);
    const days = Number(user.opd_follow_up_days ?? 3);
    return `${consultation} / ${followUp} (${days}d)`;
  }

  getHeaderSummary(user: AdminUser): string {
    const parts = [
      user.opd_prescription_header_name?.trim() || user.full_name,
      user.opd_prescription_header_specialty?.trim(),
      user.opd_prescription_header_phone?.trim(),
    ].filter(Boolean);
    return parts.join(' • ');
  }

  getHeaderList(user: AdminUser): Array<{ label: string; value: string }> {
    return [
      { label: 'Header Name', value: user.opd_prescription_header_name?.trim() || user.full_name || '-' },
      { label: 'Degrees', value: user.opd_prescription_header_degrees?.trim() || '-' },
      { label: 'Specialty', value: user.opd_prescription_header_specialty?.trim() || '-' },
      { label: 'Workplace', value: user.opd_prescription_header_workplace?.trim() || '-' },
      { label: 'Chamber', value: user.opd_prescription_header_chamber?.trim() || '-' },
      { label: 'Phone', value: user.opd_prescription_header_phone?.trim() || '-' },
      { label: 'Address', value: user.opd_prescription_header_address?.trim() || '-' },
    ];
  }

  getConfigRows(): Array<{ key: OPDConfigType; label: string; description: string }> {
    return [
      {
        key: 'fee',
        label: 'Fee Related Settings',
        description: 'Consultation fee, follow-up fee, and follow-up days used during OPD registration and billing.',
      },
      {
        key: 'header',
        label: 'Prescription Header Settings',
        description: 'Doctor header name, credentials, specialty, workplace, chamber, phone, and address for printed prescriptions.',
      },
      {
        key: 'slot',
        label: 'Doctor Slot Schedule',
        description: 'Weekday-wise OPD slot configuration used for appointment and OPD visit booking.',
      },
    ];
  }

  private loadDoctorSchedules(): void {
    if (!this.selectedDoctor) {
      this.doctorSchedules = [];
      return;
    }
    this.appointmentsService.listDoctorSchedules(this.selectedDoctor.id).subscribe({
      next: (schedules) => {
        this.doctorSchedules = [...schedules].sort((a, b) => a.weekday - b.weekday);
      },
      error: () => {
        this.doctorSchedules = [];
      },
    });
  }

  private syncSelectedDoctor(): void {
    if (!this.selectedDoctor) {
      return;
    }
    const doctor = this.selectedDoctor;
    this.settingsForm.reset({
      opd_consultation_fee: Number(doctor.opd_consultation_fee ?? 0),
      opd_follow_up_fee: Number(doctor.opd_follow_up_fee ?? 0),
      opd_follow_up_days: Number(doctor.opd_follow_up_days ?? 3),
      opd_prescription_header_name: doctor.opd_prescription_header_name ?? doctor.full_name ?? '',
      opd_prescription_header_degrees: doctor.opd_prescription_header_degrees ?? '',
      opd_prescription_header_specialty: doctor.opd_prescription_header_specialty ?? '',
      opd_prescription_header_workplace: doctor.opd_prescription_header_workplace ?? '',
      opd_prescription_header_chamber: doctor.opd_prescription_header_chamber ?? '',
      opd_prescription_header_phone: doctor.opd_prescription_header_phone ?? '',
      opd_prescription_header_address: doctor.opd_prescription_header_address ?? '',
    });
  }
}
