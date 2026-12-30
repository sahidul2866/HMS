import { Pipe, PipeTransform } from '@angular/core';

import type { User } from '../../core/models/auth.models';

type DoctorDetails = Pick<User, 'full_name' | 'opd_prescription_header_degrees' | 'opd_prescription_header_specialty'>;

export function doctorLabel(doctor: DoctorDetails): string {
  const detail = doctor.opd_prescription_header_degrees?.trim() || doctor.opd_prescription_header_specialty?.trim();
  return detail ? `${doctor.full_name} — ${detail.replace(/\s+/g, ' ')}` : doctor.full_name;
}

@Pipe({ name: 'doctorLabel', standalone: true })
export class DoctorLabelPipe implements PipeTransform {
  transform(doctor: DoctorDetails): string {
    return doctorLabel(doctor);
  }
}
