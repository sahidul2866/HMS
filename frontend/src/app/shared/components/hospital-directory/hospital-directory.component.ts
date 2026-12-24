import { HttpClient } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, Input, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { runtimeConfig } from '../../../core/config/runtime-config';

interface VisitingPhysician {
  name: string;
  name_bn?: string;
  specialty: string;
  room?: string;
  hours?: string;
  fees?: string;
  qualifications?: string;
  workplace?: string;
  phone?: string;
}

interface HospitalDirectory {
  doctors: VisitingPhysician[];
  services: string[];
  notices?: string[];
}

@Component({
  selector: 'app-hospital-directory',
  standalone: true,
  changeDetection: ChangeDetectionStrategy.Eager,
  imports: [FormsModule],
  templateUrl: './hospital-directory.component.html',
  styleUrls: ['./hospital-directory.component.scss'],
})
export class HospitalDirectoryComponent {
  @Input() expanded = false;
  readonly branding = runtimeConfig.hospitalBranding;
  directory: HospitalDirectory | null = null;
  results: VisitingPhysician[] = [];
  query = '';
  failed = false;

  constructor() {
    inject(HttpClient).get<HospitalDirectory | null>(runtimeConfig.apiBaseUrl + '/configuration/hospital-directory')
      .subscribe({
        next: data => {
          this.directory = data;
          this.results = data?.doctors ?? [];
        },
        error: () => this.failed = true,
      });
  }

  search(query: string): void {
    this.query = query;
    const terms = this.normalize(query).trim().split(/\s+/);
    this.results = (this.directory?.doctors ?? []).filter(doctor => {
      const text = this.normalize([doctor.name, doctor.name_bn, doctor.specialty, doctor.room,
        doctor.workplace, doctor.phone, doctor.qualifications].join(' '));
      return terms.every(term => text.includes(term));
    });
  }

  private normalize(value: string): string {
    return value.normalize('NFC').toLowerCase().replace(/[০-৯]/g, digit => String(digit.charCodeAt(0) - 0x09e6))
      .replace(/[.\-]/g, '');
  }
}
