import { Component, ViewChild, inject } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { PatientIntakeComponent } from '../../components/patient-intake/patient-intake.component';
import { PatientLookupResult } from '../../models/patient.models';

@Component({selector:'app-patient-create', standalone:true, imports:[PatientIntakeComponent],
  templateUrl: './patient-create.component.html', styleUrls: ['./patient-create.component.scss']})
export class PatientCreateComponent {
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  @ViewChild(PatientIntakeComponent) intake?: PatientIntakeComponent;
  private completed = false;
  hasUnsavedChanges(): boolean { return !this.completed && !!this.intake?.form.dirty; }
  cancel(): void { void this.router.navigate(['/patients']); }
  ready(patient: PatientLookupResult): void {
    this.completed = true;
    const returnTo = this.route.snapshot.queryParamMap.get('returnTo');
    if(returnTo) { const url = this.router.parseUrl(returnTo); url.queryParams = {...url.queryParams, patientId: patient.id}; void this.router.navigateByUrl(url); }
    else void this.router.navigate(['/patients'], {queryParams: {createdPatientId: patient.id}});
  }
}
