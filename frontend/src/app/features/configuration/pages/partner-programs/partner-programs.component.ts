import { CommonModule } from '@angular/common';
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { PartnerEnrollment, PartnerProgramService } from '../../services/partner-program.service';
import { PartnerProgram } from '../../../patients/models/patient.models';
import { BillingServiceApi } from '../../../billing/services/billing.service';
import { BillingService } from '../../../billing/models/billing.models';
import { AdminUserService } from '../../../admin/services/admin-user.service';
import { AdminUser } from '../../../admin/models/admin.models';

@Component({standalone: true, imports: [CommonModule, FormsModule], templateUrl: './partner-programs.component.html'})
export class PartnerProgramsComponent {
  private readonly api = inject(PartnerProgramService);
  private readonly billing = inject(BillingServiceApi);
  private readonly users = inject(AdminUserService);
  programs: PartnerProgram[] = [];
  enrollments: PartnerEnrollment[] = [];
  services: BillingService[] = [];
  staff: AdminUser[] = [];
  selected: Record<string, {discount_type: string; discount_value: number}> = {};
  form: Record<string, unknown> = {code: '', title: '', partner_type: 'corporate', organization_name: '', discount_type: 'percentage', discount_value: 10, service_scope: ['opd_consultation'], evidence_types: ['member_id'], approval_required: true, contract_attachment_reference: '', valid_from: '', valid_until: ''};
  busy = false; message = '';
  constructor() { this.refresh(); this.billing.listServices().subscribe({next: items => this.services = items.filter(item => item.is_active)}); this.users.list().subscribe({next: items => this.staff = items.filter(item => item.is_active)}); }
  group(module: string | null | undefined): string { const value = (module || 'other').toLowerCase(); if (value.includes('lab') || value.includes('blood') || value.includes('urine')) return 'Laboratory & Tests'; if (value.includes('radio') || value.includes('image') || value.includes('pacs')) return 'Radiology & Imaging'; if (value.includes('opd')) return 'OPD & Doctor Consultation'; if (value.includes('pharmacy') || value.includes('medicine')) return 'Pharmacy'; if (value.includes('ipd')) return 'IPD'; if (value.includes('cater')) return 'Catering & Hospitality'; if (value.includes('inventory')) return 'Inventory'; return 'Other Services'; }
  groups(): string[] { return [...new Set(this.services.map(item => this.group(item.source_module)))]; }
  inGroup(name: string): BillingService[] { return this.services.filter(item => this.group(item.source_module) === name); }
  toggle(service: BillingService): void { if (this.selected[service.id]) delete this.selected[service.id]; else this.selected[service.id] = {discount_type: 'percentage', discount_value: Number(this.form['discount_value'] || 0)}; }
  isSelected(service: BillingService): boolean { return !!this.selected[service.id]; }
  refresh(): void { this.api.list().subscribe({next: items => this.programs = items}); this.api.enrollments().subscribe({next: items => this.enrollments = items}); }
  save(): void { this.busy = true; this.message = ''; const service_policies = this.services.filter(item => this.isSelected(item)).map(item => ({service_id: item.id, service_code: item.service_code, service_name: item.name, source_module: item.source_module || 'other', ...this.selected[item.id]})); const payload = {...this.form, service_policies, service_scope: service_policies.map(item => item.source_module)}; this.api.create(payload).subscribe({next: () => { this.busy = false; this.message = 'Partner program saved.'; this.form = {...this.form, code: '', title: '', organization_name: ''}; this.selected = {}; this.refresh(); }, error: () => { this.busy = false; this.message = 'Could not save partner program.'; }}); }
  decide(item: PartnerEnrollment, status: 'verified' | 'rejected'): void { this.api.decide(item.id, status).subscribe({next: () => this.refresh()}); }
}
