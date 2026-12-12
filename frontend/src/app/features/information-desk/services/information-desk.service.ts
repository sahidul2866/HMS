import { Injectable, inject } from '@angular/core';
import { forkJoin, Observable } from 'rxjs';

import { DoctorDirectoryService } from '../../../core/services/doctor-directory.service';
import { AppointmentsService } from '../../appointments/services/appointments.service';
import { BillingServiceApi } from '../../billing/services/billing.service';
import { BillingService } from '../../billing/models/billing.models';
import { User } from '../../../core/models/auth.models';

export interface DoctorRosterRow {
  doctor: User;
  schedules: Array<DoctorSchedule>;
}

export interface DoctorSchedule {
  id: string;
  doctor_user_id: string;
  weekday: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
  buffer_minutes: number;
}

@Injectable({ providedIn: 'root' })
export class InformationDeskService {
  private readonly doctors = inject(DoctorDirectoryService);
  private readonly appointments = inject(AppointmentsService);
  private readonly billing = inject(BillingServiceApi);

  load(): Observable<{ doctors: User[]; schedules: DoctorSchedule[]; services: BillingService[] }> {
    return forkJoin({ doctors: this.doctors.listDoctors(), schedules: this.appointments.listDoctorSchedules(), services: this.billing.listServices() });
  }
}
