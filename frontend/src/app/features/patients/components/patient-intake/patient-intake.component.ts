import { CommonModule } from '@angular/common';
import { AfterViewInit, Component, ElementRef, EventEmitter, Input, OnDestroy, OnInit, Output, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Subscription } from 'rxjs';
import { Patient, PatientLookupResult, PartnerProgram } from '../../models/patient.models';
import { PatientService } from '../../services/patient.service';
import { calculateAgeFromDob, normalizePatientAge } from '../../../../shared/utils/patient-age';

@Component({
  selector: 'app-patient-intake', standalone: true, imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './patient-intake.component.html', changeDetection: ChangeDetectionStrategy.Eager,
 styleUrls: ['./patient-intake.component.scss'],
})
export class PatientIntakeComponent implements AfterViewInit, OnDestroy, OnInit {
  private readonly api = inject(PatientService);
  private readonly el = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly fb = inject(FormBuilder);
  @Input() continueLabel = 'Continue to items';
  @Input() set existingPatient(patient: Patient | null) {
    if (patient) this.selected = patient;
    else if (this.selected) {
      this.selected = null;
      this.form.reset({phone: '', full_name: '', age: null, unit: 'years', gender: '', dob: '', address: ''});
      this.state = 'idle'; this.matches = []; this.error = ''; this.attempted = false;
      this.requestId = crypto.randomUUID();
      setTimeout(() => this.focus('phone'));
    }
  }
  @Output() patientReady = new EventEmitter<PatientLookupResult>();
  @Output() selectionCleared = new EventEmitter<void>();
  selected: Patient | null = null;
  matches: PatientLookupResult[] = [];
  state: 'idle' | 'loading' | 'matches' | 'empty' | 'error' = 'idle';
  choosing = false;
  active = -1;
  genderOpen = false;
  genderIndex = 0;
  readonly genders = ['Male', 'Female', 'Other'];
  busy = false;
  error = '';
  partnerPrograms: PartnerProgram[] = [];
  attempted = false;
  private waitForLookup = false;
  private request?: Subscription;
  private saveRequest?: Subscription;
  private timer?: ReturnType<typeof setTimeout>;
  private requestId = crypto.randomUUID();
  readonly today = new Intl.DateTimeFormat('en-CA', {timeZone: 'Asia/Dhaka'}).format(new Date());
  readonly form = this.fb.nonNullable.group({
    phone: ['', [Validators.required, Validators.pattern(/^01[0-9]{9}$/)]],
    full_name: ['', [Validators.required, Validators.maxLength(200)]],
    age: this.fb.control<number | null>(null, Validators.required), unit: ['years', Validators.required], gender: ['', Validators.required], dob: '', address: '',
    corporate: false, partner_program_id: '', partner_member_identifier: '', partner_relationship_type: 'self', partner_evidence_type: '', partner_evidence_reference: '', partner_issuer_or_committee: '',
  });
  ngOnInit(): void {
    this.api.partnerPrograms().subscribe({next: programs => this.partnerPrograms = programs});
    this.form.controls.age.valueChanges.subscribe(value => {
      if (value !== null) {
        this.form.controls.dob.setValue('', {emitEvent: false});
        const age = normalizePatientAge(value, this.form.controls.unit.value as 'years' | 'months' | 'days');
        if (age) this.form.patchValue({age: age.value, unit: age.unit}, {emitEvent: false});
      }
    });
    this.form.controls.unit.valueChanges.subscribe(unit => {
      const age = normalizePatientAge(this.form.controls.age.value, unit as 'years' | 'months' | 'days');
      if (age) this.form.patchValue({age: age.value, unit: age.unit}, {emitEvent: false});
    });
  }
  ngAfterViewInit(): void { if (!this.selected) setTimeout(() => this.focus('phone')); }
  ngOnDestroy(): void { clearTimeout(this.timer); this.request?.unsubscribe(); this.saveRequest?.unsubscribe(); }
  focus(name: string): void { this.el.nativeElement.querySelector<HTMLElement>(`[data-field="${name}"]`)?.focus(); }
  phoneChanged(): void {
    clearTimeout(this.timer); this.request?.unsubscribe(); this.waitForLookup = false;
    this.matches = []; this.active = -1; this.choosing = false; this.error = ''; this.selected = null;
    this.selectionCleared.emit(); this.requestId = crypto.randomUUID();
    this.state = this.form.controls.phone.valid ? 'loading' : 'idle';
    if (this.state === 'loading') this.timer = setTimeout(() => this.lookup(), 250);
  }
  lookup(): void {
    this.request?.unsubscribe(); this.state = 'loading'; this.error = '';
    const mobile = this.form.getRawValue().phone;
    this.request = this.api.lookupByMobile(mobile).subscribe({next: result => {
      if (mobile !== this.form.getRawValue().phone) return;
      this.matches = result.patients; this.state = this.matches.length ? 'matches' : 'empty';
      this.choosing = !!this.matches.length; this.active = -1;
      if (this.waitForLookup && !this.matches.length) this.focus('full_name');
      this.waitForLookup = false;
    }, error: () => { this.state = 'error'; this.waitForLookup = false; }});
  }
  newFamily(): void {
    const phone = this.form.getRawValue().phone || (this.selected?.phone || '').replace(/^\+?880/, '0');
    this.selected = null; this.selectionCleared.emit();
    this.form.reset({phone, full_name: '', age: null, unit: 'years', gender: '', dob: '', address: ''});
    this.requestId = crypto.randomUUID(); this.choosing = false; this.error = ''; this.attempted = false;
    if (!/^01[0-9]{9}$/.test(phone)) { this.state = 'idle'; this.focus('phone'); }
    else { this.state = 'empty'; setTimeout(() => this.focus('full_name')); }
  }
  choose(patient: PatientLookupResult): void {
    if (this.busy) return;
    this.busy = true; this.error = ''; this.request?.unsubscribe();
    this.request = this.api.get(patient.id).subscribe({next: detail => {
      this.selected = detail; this.busy = false; this.choosing = false;
      setTimeout(() => this.focus('continue'));
    }, error: () => { this.busy = false; this.error = 'Could not load this patient. Select the profile again to retry.'; }});
  }
  ageText(patient: Patient): string {
    if (patient.date_of_birth) { const age = calculateAgeFromDob(patient.date_of_birth, this.today); return `${age.value} ${age.unit}`; }
    return patient.reported_age_value != null ? `${patient.reported_age_value} ${patient.reported_age_unit} (reported${patient.age_reference_date ? " " + patient.age_reference_date : ""})` : 'Age not recorded';
  }
  dobChanged(): void {
    const dob = this.form.getRawValue().dob;
    if (dob && dob <= this.today) { const age = calculateAgeFromDob(dob, this.today); this.form.patchValue({age: age.value, unit: age.unit}, {emitEvent: false}); }
  }
  genderFocusOut(event: FocusEvent): void {
    if (!(event.currentTarget as HTMLElement).contains(event.relatedTarget as Node | null)) this.genderOpen = false;
  }
  selectGender(index: number): void { this.genderIndex = index; this.form.controls.gender.setValue(this.genders[index]); this.genderOpen = false; this.focus('dob'); }
  key(event: KeyboardEvent): void {
    if (event.isComposing) return;
    const field = (event.target as HTMLElement).getAttribute('data-field');
    if (event.key === 'Escape') { this.genderOpen = false; this.choosing = false; event.stopPropagation(); event.preventDefault(); return; }
    if (field === 'phone' && ['ArrowDown', 'ArrowUp'].includes(event.key) && this.matches.length) {
      event.preventDefault(); this.choosing = true; this.active = (this.active + (event.key === 'ArrowDown' ? 1 : -1) + this.matches.length + 1) % (this.matches.length + 1);
      setTimeout(() => this.el.nativeElement.querySelector('.suggestion.active')?.scrollIntoView({block: 'nearest'})); return;
    }
    if (field === 'gender' && ['ArrowDown', 'ArrowUp'].includes(event.key)) {
      event.preventDefault(); this.genderOpen = true; this.genderIndex = (this.genderIndex + (event.key === 'ArrowDown' ? 1 : -1) + 3) % 3; return;
    }
    if (event.key === 'Tab') { this.genderOpen = false; return; }
    if (event.key !== 'Enter' || event.shiftKey) return;
    if (!field) return; // Native buttons (retry, suggestions, new-family) retain Enter.
    event.preventDefault(); event.stopPropagation();
    if (this.busy) return;
    if (field === 'continue') { this.proceed(); return; }
    if (field === 'phone') {
      this.form.controls.phone.markAsTouched();
      if (this.form.controls.phone.invalid) return;
      if (this.state === 'loading') { this.waitForLookup = true; return; }
      if (this.state === 'error' || this.state === 'idle') return;
      if (this.matches.length && this.state === 'matches') {
        this.choosing = true;
        if (this.active === this.matches.length) this.newFamily();
        else if (this.active >= 0) this.choose(this.matches[this.active]);
        return;
      }
      this.focus('full_name'); return;
    }
    if (field === 'gender') { this.selectGender(this.genderIndex); return; }
    const order = ['full_name', 'age', 'gender', 'dob', 'address', 'continue'];
    if (field === 'unit') { this.focus('gender'); return; }
    if (field === 'full_name' && !this.form.getRawValue().full_name.trim()) { this.form.controls.full_name.markAsTouched(); return; }
    this.focus(order[order.indexOf(field || '') + 1]);
  }
  proceed(): void {
    if (this.busy) return;
    if (this.selected) { this.patientReady.emit({...this.selected, full_name: `${this.selected.first_name} ${this.selected.last_name}`.trim()}); return; }
    this.attempted = true; this.error = ''; this.form.markAllAsTouched();
    if (this.state !== 'empty') { this.error = this.state === 'matches' ? 'Select a patient or choose Register New Patient with This Number.' : 'Complete the mobile lookup before continuing.'; this.choosing = this.matches.length > 0; this.focus('phone'); return; }
    const value = this.form.getRawValue();
    if (value.age !== null && (!Number.isInteger(value.age) || value.age < 0 || value.age > ({years: 130, months: 1560, days: 47483}[value.unit] || 0))) { this.error = 'Enter a whole age between 0 and 130 years, using the selected unit.'; this.focus('age'); return; }
    if (value.dob && (value.dob > this.today || calculateAgeFromDob(value.dob, this.today).value > 130 && calculateAgeFromDob(value.dob, this.today).unit === 'years')) { this.error = 'Date of birth must be within the past 130 years.'; this.focus('dob'); return; }
    if (this.form.invalid || !value.full_name.trim()) { this.error = 'Enter a valid mobile number, full name and gender.'; return; }
    this.busy = true;
    this.saveRequest = this.api.create({first_name: '', last_name: '', full_name: value.full_name.trim(), phone: value.phone,
      gender: value.gender, date_of_birth: value.dob || null, address: value.address.trim() || null,
      reported_age_value: value.dob ? null : value.age, reported_age_unit: !value.dob && value.age !== null ? value.unit : null,
      partner_program_id: value.corporate && value.partner_program_id ? value.partner_program_id : null,
      partner_member_identifier: value.corporate ? value.partner_member_identifier.trim() || null : null,
      partner_relationship_type: value.corporate ? value.partner_relationship_type : null,
      partner_evidence_type: value.corporate ? value.partner_evidence_type || null : null,
      partner_evidence_reference: value.corporate ? value.partner_evidence_reference.trim() || null : null,
      partner_issuer_or_committee: value.corporate ? value.partner_issuer_or_committee.trim() || null : null,
      registration_request_id: this.requestId,
    }).subscribe({next: patient => { this.busy = false; this.selected = patient; this.form.markAsPristine(); this.patientReady.emit({...patient, full_name: `${patient.first_name} ${patient.last_name}`.trim()}); },
      error: () => { this.busy = false; this.error = 'Registration could not be confirmed. Retry with the same details; a retry will not create a duplicate.'; }});
  }
}
