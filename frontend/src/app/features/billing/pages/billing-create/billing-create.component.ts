import { DoctorLabelPipe } from '../../../../shared/pipes/doctor-label.pipe';
import { SplitPaymentComponent } from '../../components/split-payment.component';
import { PatientIntakeComponent } from '../../../patients/components/patient-intake/patient-intake.component';
import { CommonModule } from '@angular/common';
import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, Injector, ViewChild, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AbstractControl, FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Subscription, catchError, debounceTime, distinctUntilChanged, of, startWith, switchMap, timer } from 'rxjs';

import { User } from '../../../../core/models/auth.models';
import { PERMISSIONS } from '../../../../core/constants/permissions';
import { DoctorDirectoryService } from '../../../../core/services/doctor-directory.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';
import { UiStateService } from '../../../../core/services/ui-state.service';
import { PatientContextPanelComponent } from '../../../../shared/components/patient-context-panel/patient-context-panel.component';
import { FormValidationUi } from '../../../../shared/utils/form-validation';
import { IPDAdmission } from '../../../ipd/models/ipd.models';
import { IPDService } from '../../../ipd/services/ipd.service';
import { OPDVisit } from '../../../opd/models/opd.models';
import { OPDService } from '../../../opd/services/opd.service';
import { CreatePatientPayload, Patient, PatientLookupResult } from '../../../patients/models/patient.models';
import { PatientService } from '../../../patients/services/patient.service';
import { PharmacyMedicine } from '../../../pharmacy/models/pharmacy.models';
import { PharmacyService } from '../../../pharmacy/services/pharmacy.service';
import {
  BillingDraft,
  BillingDraftItem,
  PrescriptionPatientMatch,
  BillingInvoice,
  BillingInvoiceItemPayload,
  BillingInvoicePreview,
  BillingSettings,
  BillingService,
  CreateBillingInvoicePayload,
  ReferredDoctor,
  TestPriority,
} from '../../models/billing.models';
import { BillingServiceApi } from '../../services/billing.service';

type PatientSearchContext = 'lookup' | 'phone' | 'email' | null;
type BillingCatalogType = 'billing_service' | 'medicine' | 'investigation_setting';

interface TestRate {
  priority: TestPriority;
  label: string;
  price: string;
  hours?: number | null;
}

interface BillingCatalogOption {
  rates?: TestRate[];
  selectedRate?: TestRate;
  key: string;
  type: BillingCatalogType;
  id: string;
  name: string;
  code: string;
  group: string;
  module: string;
  customService?: boolean;
  unitPrice: string;
  doctorSharePercentage: string;
  discountAllowed?: boolean;
  maxDiscountPercentage?: string | null;
  maxDiscountAmount?: string | null;
  roomNumber?: string | null;
  meta: string;
}

@Component({
  selector: 'app-billing-create',
  standalone: true,
  imports: [DoctorLabelPipe, SplitPaymentComponent, PatientIntakeComponent, CommonModule, ReactiveFormsModule, PatientContextPanelComponent],
  templateUrl: './billing-create.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./billing-create.component.scss'],
})
export class BillingCreateComponent {
  @ViewChild(SplitPaymentComponent) splitPayment?: SplitPaymentComponent;
  private invoiceRequestId = sessionStorage.getItem("billing.invoice.request") || crypto.randomUUID();
  catalogActive = 0;
  eligibleSubtotal = 0;
  fixedSubtotal = 0;
  private discountModes = new WeakMap<object, "percentage" | "amount">();
  private static readonly STATE_KEY = 'ui-state:billing:create';
  @ViewChild(PatientIntakeComponent) intake?: PatientIntakeComponent;
  private readonly fb = inject(FormBuilder);
  private readonly patientService = inject(PatientService);
  private readonly billingService = inject(BillingServiceApi);
  private readonly injector = inject(Injector);
  private readonly pharmacyService = inject(PharmacyService);
  private readonly opdService = inject(OPDService);
  private readonly ipdService = inject(IPDService);
  private readonly doctorDirectoryService = inject(DoctorDirectoryService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly notificationService = inject(NotificationService);
  private readonly sessionService = inject(SessionService);
  private readonly uiStateService = inject(UiStateService);
  readonly validation = FormValidationUi;

  patients: Patient[] = [];
  patientSearchResults: PatientLookupResult[] = [];
  billingServices: BillingService[] = [];
  medicines: PharmacyMedicine[] = [];
  internalReferralDoctors: User[] = [];
  billingStep:'patient'|'items'|'payment'='patient';
  changeBillingStep(step:'patient'|'items'|'payment'):void {
    const patient=this.form.getRawValue();
    if(step!=='patient'&&!patient.patient_id){this.notificationService.warning('Select or register a patient using Continue to items.');return;}
    if(step==='payment' && this.prescriptionReviewError){this.notificationService.warning(this.prescriptionReviewError);return;}
    if(step==='payment'&&!this.selectedItemCount){this.notificationService.warning('Select at least one billable item before reviewing payment.');return;}
    if (this.rxDraft || this.rxPatients.length || this.rxLoading) this.clearPrescriptionLookup();
    if(step==='payment'){this.activeItemSearchIndex=null;this.recalculatePreview();}
    this.billingStep=step;
    requestAnimationFrame(()=>{document.querySelector('.billing-flow-heading')?.scrollIntoView({block:'start',behavior:'smooth'});});
  }
  onBillingSubmit():void {if(this.billingStep==='payment')this.submit();else this.changeBillingStep(this.billingStep==='patient'?'items':'payment');}

  billingTypes: {id:string;name:string;department:string}[] = [];
  billingSettings: BillingSettings | null = null;
  preview: BillingInvoicePreview | null = null;
  draft: BillingDraft | null = null;
  rxCode = '';
  rxLoading = false;
  rxError = '';
  rxDraft: BillingDraft | null = null;
  rxPatients: PrescriptionPatientMatch[] = [];
  private rxRequest?: Subscription;
  private readonly destroyRef = inject(DestroyRef);
  previewMessage = '';
  prefillMessage = '';
  selectedPatient: Patient | null = null;
  sourceVisit: OPDVisit | null = null;
  sourceAdmission: IPDAdmission | null = null;
  activePatientSearchContext: PatientSearchContext = null;
  activeItemSearchIndex: number | null = null;
  saving = false;
  submitted = false;
  private completed = false;

  readonly patientLookupControl = this.fb.nonNullable.control('');

  readonly form = this.fb.group({
    patient_id: [''],
    first_name: ['', Validators.required],
    last_name: [''],
    phone: [''],
    email: ['', Validators.email],
    gender: [''],
    date_of_birth: [''],
    address: [''],
    billing_type_id: [''],
    discount_reason: [''],
    internal_referral_user_id: [''],
    referred_doctor_id: [''],
    second_directory_id: [''],
    second_staff_id: [''],
    third_directory_id: [''],
    third_staff_id: [''],
    discount_percentage: [0, [Validators.min(0), Validators.max(100)]],
    discount_amount: [0, [Validators.min(0)]],
    payment_amount: [0, [Validators.min(0)]],
    payment_method: ['cash'],
    payment_provider: ['bkash'],
    payment_reference: [''],
    payment_note: [''],
    note: [''],
    items: this.fb.array([]),
  });

  readonly referrals = ([
    { position: 1, title: 'First referral', directory: this.form.controls.referred_doctor_id, staff: this.form.controls.internal_referral_user_id },
    { position: 2, title: 'Second referral', directory: this.form.controls.second_directory_id, staff: this.form.controls.second_staff_id },
    { position: 3, title: 'Third referral', directory: this.form.controls.third_directory_id, staff: this.form.controls.third_staff_id },
  ] as const).map(row => ({
    ...row, search: this.fb.nonNullable.control(''), selected: null as ReferredDoctor | null,
    matches: [] as ReferredDoctor[], hint: '',
  }));

  constructor() {
    this.billingService.listTypes().subscribe(types => this.billingTypes = types);
    this.restoreState();
    this.referrals.forEach(row => this.bindReferralSearch(row));
    if (!this.items.length) {
      this.addItem();
    }
    this.clearDisallowedItems();
    this.loadPatients();
    this.loadServices();
    this.loadExternalCatalog();
    this.loadSettings();
    this.loadDoctors();
    this.bindPatientSearch();
    this.route.queryParamMap.subscribe((params) => {
      const patientId = params.get('patientId');
      const opdVisitId = params.get('opdVisitId');
      const ipdAdmissionId = params.get('ipdAdmissionId');
      const billingStage = (params.get('billingStage') as 'interim' | 'final' | null) ?? 'interim';
      if (patientId) {
        this.form.patchValue({ patient_id: patientId });
        this.syncSelectedPatient();
        this.persistState();
      }
      if (opdVisitId) {
        this.loadVisitPrefill(opdVisitId);
      }
      if (ipdAdmissionId) {
        this.loadAdmissionPrefill(ipdAdmissionId, billingStage);
      }
    });
    this.form.valueChanges.subscribe(() => this.persistState());
    this.form.controls.patient_id.valueChanges.subscribe(() => this.syncSelectedPatient());
  }

  get items(): FormArray {
    return this.form.controls.items as FormArray;
  }

  get hasExistingPatientSelection(): boolean {
    return !!this.form.getRawValue().patient_id;
  }

  get selectedPatientName(): string {
    if (this.selectedPatient) {
      return `${this.selectedPatient.first_name} ${this.selectedPatient.last_name}`.trim();
    }
    const value = this.form.getRawValue();
    return `${value.first_name ?? ''} ${value.last_name ?? ''}`.trim() || 'Pending';
  }

  get sourceContextLabel(): string {
    if (this.isPrescriptionBill) return `Prescription ${this.draft?.source_reference || ''}`.trim();
    if (this.sourceVisit) {
      return `OPD ${this.sourceVisit.visit_number}`;
    }
    if (this.sourceAdmission) {
      return `IPD ${this.sourceAdmission.admission_number}`;
    }
    if (this.draft?.source_opd_visit_id) return 'Linked OPD bill';
    if (this.draft?.source_ipd_admission_id) return 'Linked IPD bill';
    return 'Direct bill';
  }

  get selectedItemCount(): number {
    return this.getInvoiceItemsPayload().length;
  }

  get referralPending(): boolean {
    return this.referrals.some(row => !!row.search.value.trim() || (!!row.directory.value && !row.selected));
  }

  get duplicateReferral(): boolean {
    const ids = this.referrals.map(row => row.directory.value || row.staff.value).filter(Boolean);
    return new Set(ids).size !== ids.length;
  }

  get readyToPost(): boolean {
    if (this.referralPending || this.duplicateReferral) return false;
    return !this.prescriptionReviewError && !!this.selectedPatientName && this.selectedPatientName !== 'Pending' && this.selectedItemCount > 0 && !this.getDiscountLimitViolation() && !this.getPaymentLimitViolation();
  }

  get postReadinessMessage(): string {
    const hasPatient = this.hasExistingPatientSelection || !!(this.form.getRawValue().first_name && this.form.getRawValue().last_name);
    if (!hasPatient) {
      return 'Select or enter patient details.';
    }
    if (!this.selectedItemCount) {
      return 'Add at least one billable item.';
    }
    return this.getDiscountLimitViolation() || this.getPaymentLimitViolation() || 'Ready to post.';
  }

  get paymentDuePreview(): number {
    const carriedPayment = this.draft?.billing_stage === 'ipd_final' ? Number(this.draft.prior_paid_amount || 0) : 0;
    return Math.max(0, Number(this.preview?.total_amount ?? 0) - carriedPayment);
  }

  get invoiceOverviewItems(): Array<{ label: string; value: string; tone: string }> {
    const due = this.preview ? Math.max(0, Number(this.preview.total_amount || 0) - Number(this.form.getRawValue().payment_amount || 0)) : 0;
    return [
      { label: 'Patient', value: this.selectedPatientName, tone: this.selectedPatientName === 'Pending' ? 'warn' : 'good' },
      { label: 'Source', value: this.sourceContextLabel, tone: this.sourceVisit || this.sourceAdmission ? 'info' : 'neutral' },
      { label: 'Items', value: String(this.selectedItemCount), tone: this.selectedItemCount ? 'good' : 'warn' },
      { label: 'Due After Pay', value: this.formatCurrency(due), tone: due > 0 ? 'warn' : 'good' },
    ];
  }

  itemCategoryLabel(index: number): string {
    const option = this.getSelectedCatalogOption(index);
    if (!option) {
      return 'Empty';
    }
    return option.group;
  }

  itemCategoryClass(index: number): string {
    const option = this.getSelectedCatalogOption(index);
    if (!option) {
      return 'invoice-row--empty';
    }
    if (option.type === 'medicine') {
      return 'invoice-row--medicine';
    }
    if (option.module === 'radiology') {
      return 'invoice-row--radiology';
    }
    if (option.module === 'laboratory') {
      return 'invoice-row--laboratory';
    }
    return 'invoice-row--service';
  }

  get billingSteps(): Array<{ label: string; state: 'done' | 'active' | 'pending' }> {
    const hasPatient = this.hasExistingPatientSelection || !!(this.form.getRawValue().first_name && this.form.getRawValue().last_name);
    const hasItems = this.selectedItemCount > 0;
    return [
      { label: 'Patient', state: hasPatient ? 'done' : 'active' },
      { label: 'Items', state: hasItems ? 'done' : hasPatient ? 'active' : 'pending' },
      { label: 'Post', state: this.readyToPost ? 'active' : 'pending' },
    ];
  }

  get quickCatalogOptions(): BillingCatalogOption[] {
    const selectedKeys = new Set(
      this.items.getRawValue().map((item: { source_item_type?: string; source_item_id?: string; billing_service_id?: string }) => {
        const type = item.source_item_type || 'billing_service';
        const id = item.source_item_id || item.billing_service_id || '';
        return `${type}:${id}`;
      })
    );
    return this.billingCatalogOptions
      .filter((option) => !selectedKeys.has(option.key))
      .slice(0, 6);
  }

  addQuickCatalogOption(option: BillingCatalogOption): void {
    const emptyIndex = this.emptyItemIndex();
    const targetIndex = emptyIndex >= 0 ? emptyIndex : this.items.length;
    if (emptyIndex < 0) {
      this.addItem();
    }
    this.selectCatalogOption(targetIndex, option);
  }

  clearBillingContext(): void {
    this.sourceVisit = null;
    this.sourceAdmission = null;
    this.draft = null;
    this.prefillMessage = '';
    this.form.patchValue({ note: '' });
    this.items.clear();
    this.addItem();
    this.recalculatePreview();
  }

  private emptyItemIndex(): number {
    return this.items.controls.findIndex(row => !row.get('billing_service_id')?.value &&
      !row.get('source_item_id')?.value && !row.get('source_opd_visit_order_id')?.value);
  }

  addItem(focus = false): void {
    const empty = this.emptyItemIndex();
    if(empty>=0){if(focus)this.focusCatalog(empty);return;}

    this.items.push(
      this.fb.group({
        billing_service_id: [''],
        catalog_search: [''],
        priority: ['normal'],
        source_item_type: ['billing_service'],
        source_item_id: [''],
        quantity: [1, [Validators.required, Validators.min(0.01)]],
        discount_percentage: [0, [Validators.min(0), Validators.max(100)]],
        discount_amount: [0, [Validators.min(0)]],
        source_opd_visit_order_id: [''],
        source_label: [''],
        source_module: [''],
        source_record_type: [''],
        source_record_id: [''],
        bed_charge_date: [''],
        carry_forward_item_id: [''],
      })
    );
    this.persistState();
    if(focus)this.focusCatalog(this.items.length-1);
  }

  removeItem(index: number): void {
    this.activeItemSearchIndex = null;
    this.items.removeAt(index);
    if (!this.items.length) this.addItem();
    this.persistState();
    this.recalculatePreview();
  }

  loadPatients(): void {
    this.patientService.list().subscribe((patients) => {
      this.patients = patients;
      this.syncSelectedPatient();
    });
  }

  private normalizeItemNames():void {
    this.items.controls.forEach((item,index)=>{const option=this.getSelectedCatalogOption(index);if(option&&this.activeItemSearchIndex!==index)item.get('catalog_search')?.setValue(option.name,{emitEvent:false});});
  }

  loadServices(): void {
    this.billingService.listServices().subscribe((services) => {
      this.setCatalog(services);
      this.normalizeItemNames();
      if (this.sourceVisit) {
        this.applyVisitServiceSuggestion(this.sourceVisit);
      }
      this.recalculatePreview();
    });
  }

  loadExternalCatalog(): void {
    if (this.canBillMedicines) {
      this.pharmacyService.prescribingMedicines({ page_size: 100, is_active: true }).subscribe({
        next: (response) => {
          this.medicines = response.items;
          this.normalizeItemNames();
          this.recalculatePreview();
        },
        error: () => {
          this.medicines = [];
        },
      });
    } else {
      this.medicines = [];
    }
  }

  get canBillServices(): boolean {
    return this.sessionService.hasPermission(PERMISSIONS.billingItemService);
  }

  get canBillMedicines(): boolean {
    return this.sessionService.hasPermission(PERMISSIONS.billingItemMedicine);
  }

  get canBillInvestigations(): boolean {
    return this.sessionService.hasPermission(PERMISSIONS.billingItemInvestigation);
  }

  get allowedBillingItemLabels(): string {
    const labels = [
      this.canBillServices ? 'services' : null,
      this.canBillMedicines ? 'medicines' : null,
      this.canBillInvestigations ? 'lab/radiology' : null,
    ].filter(Boolean);
    return labels.length ? labels.join(', ') : 'no billing item types';
  }

  get hasAnyBillingItemPermission(): boolean {
    return this.canBillServices || this.canBillMedicines || this.canBillInvestigations;
  }

  get billingItemPlaceholder(): string {
    return `Search ${this.allowedBillingItemLabels}`;
  }

  private canUseCatalogOption(option: BillingCatalogOption): boolean {
    if (option.type === 'medicine') {
      return this.canBillMedicines;
    }
    if (option.type === 'investigation_setting') {
      return this.canBillInvestigations;
    }
    return this.canBillServices;
  }

  private canUsePayloadItem(item: BillingInvoiceItemPayload): boolean {
    const sourceType = item.source_item_type;
    const sourceModule = String(item.source_module || '').toLowerCase();
    if (sourceType === 'medicine' || sourceModule === 'pharmacy') {
      return this.canBillMedicines;
    }
    if (sourceType === 'investigation_setting' || ['laboratory', 'radiology', 'opd_investigation'].includes(sourceModule)) {
      return this.canBillInvestigations;
    }
    return this.canBillServices;
  }

  private clearDisallowedItems(): void {
    for (const item of this.items.controls) {
      const sourceType = item.get('source_item_type')?.value as BillingCatalogType | null;
      const sourceModule = String(item.get('source_module')?.value || '').toLowerCase();
      const isMedicine = sourceType === 'medicine' || sourceModule === 'pharmacy';
      const isInvestigation = sourceType === 'investigation_setting' || ['laboratory', 'radiology', 'opd_investigation'].includes(sourceModule);
      const allowed = isMedicine ? this.canBillMedicines : isInvestigation ? this.canBillInvestigations : this.canBillServices;
      if (!allowed) {
        item.patchValue({
          billing_service_id: '',
          catalog_search: '',
          source_item_type: 'billing_service',
          source_item_id: '',
          source_opd_visit_order_id: '',
          source_label: '',
          source_module: '',
        });
      }
    }
    this.recalculatePreview();
    this.persistState();
  }

  loadSettings(): void {
    this.billingService.getSettings().subscribe({
      next: (settings) => {
        this.billingSettings = settings;
      },
      error: () => {
        this.billingSettings = {
          max_item_discount_percentage: '100',
          max_item_discount_amount: null,
          max_invoice_discount_percentage: '100',
          max_invoice_discount_amount: null,
          default_referral_percentage: '0',
        };
      },
    });
  }

  loadDoctors(): void {
    this.doctorDirectoryService.listDoctors(true).subscribe((doctors) => {
      this.internalReferralDoctors = doctors;
      if (!this.form.controls.referred_doctor_id.value && this.sourceVisit?.consulting_doctor_user_id) {
        const referralDoctor = doctors.find((item) => item.id === this.sourceVisit?.consulting_doctor_user_id);
        if (referralDoctor) {
          this.form.patchValue({ internal_referral_user_id: referralDoctor.id });
        }
      }
    });
  }

  searchPatients(query: string, context: PatientSearchContext): void {
    const normalized = query.trim();
    if (normalized.length < 3) {
      if (this.activePatientSearchContext === context) {
        this.closePatientSearch();
      }
      return;
    }

    this.patientService.searchByAnyField(normalized, 6).subscribe((results) => {
      this.patientSearchResults = results;
      this.activePatientSearchContext = results.length ? context : null;
    });
  }

  applyPatient(result: PatientLookupResult): void {
    if (this.isPrescriptionBill && result.id !== this.draft?.patient_id) this.resetInvoiceDraft();
    this.selectedPatient = { ...result };
    this.form.patchValue(
      {
        patient_id: result.id,
        first_name: result.first_name,
        last_name: result.last_name,
        phone: result.phone || '',
        email: result.email || '',
        gender: result.gender || '',
        date_of_birth: result.date_of_birth || '',
        address: result.address || '',
      },
      { emitEvent: false }
    );
    this.patientLookupControl.setValue(`${result.patient_number} - ${result.full_name}`, { emitEvent: false });
    this.closePatientSearch();
    this.billingStep='items';
    this.persistState();
  }

  clearPatientSelection(): void {
    if (this.isPrescriptionBill) {
      this.resetInvoiceDraft();
      return;
    }
    this.billingStep='patient';
    this.selectedPatient = null;
    this.patientLookupControl.setValue('', { emitEvent: false });
    this.form.patchValue(
      {
        patient_id: '',
        first_name: '',
        last_name: '',
        phone: '',
        email: '',
        gender: '',
        date_of_birth: '',
        address: '',
      },
      { emitEvent: false }
    );
    this.closePatientSearch();
    this.persistState();
  }

  closePatientSearch(): void {
    this.patientSearchResults = [];
    this.activePatientSearchContext = null;
  }

  showSearchContext(context: PatientSearchContext): boolean {
    return this.activePatientSearchContext === context && this.patientSearchResults.length > 0;
  }

  onBillingItemChanged(): void {
    this.recalculatePreview();
  }

  // Billing services already include all synced tests, with the source IDs
  // needed to order them. Keep one choice per code, even for large catalogues.
  private serviceOptions: BillingCatalogOption[] = [];
  private readonly serviceById = new Map<string, BillingCatalogOption>();
  private readonly testById = new Map<string, BillingCatalogOption>();

  private setCatalog(services: BillingService[]): void {
    this.billingServices = services.filter(service => service.is_active);
    this.serviceById.clear();
    this.testById.clear();
    const canBillTests = this.canBillInvestigations;
    const canBillServices = this.canBillServices;
    this.serviceOptions = [];
    for (const service of this.billingServices) {
      const area = service.source_module;
      const clinical = area === 'laboratory' || area === 'radiology';
      if (clinical ? !canBillTests : !canBillServices) continue;
      const type = clinical && service.source_entity_id ? 'investigation_setting' : 'billing_service';
      const id = type === 'investigation_setting' ? service.source_entity_id! : service.id;
      const option: BillingCatalogOption = {
        key: `${type}:${id}`, id, type,
        name: service.name,
        code: service.service_code,
        group: area === 'radiology' ? 'Radiology' : area === 'laboratory' ? 'Laboratory' : 'Billing Service',
        module: clinical ? area : 'billing',
        customService: area === 'custom',
        unitPrice: service.unit_price,
        doctorSharePercentage: service.doctor_share_percentage,
        discountAllowed: service.discount_allowed !== false,
        maxDiscountPercentage: service.max_discount_percentage ?? null,
        maxDiscountAmount: service.max_discount_amount ?? null,
        roomNumber: service.room_number ?? null,
        meta: [service.description || 'Service catalog', service.room_number ? `Room ${service.room_number}` : null,
          service.discount_allowed === false ? 'Fixed price' : null].filter(Boolean).join(' · '),
      };
      this.serviceOptions.push(option);
      if (clinical) {
        option.rates = [{priority: 'normal', label: 'Normal', price: service.unit_price, hours: service.normal_hours}];
        if (service.urgent_price && Number(service.urgent_price) > 0) {
          option.rates.push({priority: 'urgent', label: 'Urgent', price: service.urgent_price, hours: service.urgent_hours});
        }
        if (service.stat_price && Number(service.stat_price) > 0) {
          option.rates.push({priority: 'stat', label: 'STAT', price: service.stat_price, hours: service.stat_hours});
        }
        this.testById.set(id, option);
      }
      this.serviceById.set(service.id, option);
    }
  }

  get billingCatalogOptions(): BillingCatalogOption[] {
    const medicineOptions = this.canBillMedicines ? this.medicines.map((medicine) => ({
      key: `medicine:${medicine.id}`,
      type: 'medicine' as const,
      id: medicine.id,
      name: this.isPrescriptionBill && medicine.strength ? `${medicine.name} ${medicine.strength}` : medicine.name,
      code: medicine.sku || medicine.barcode || 'MED',
      group: 'Medicine',
      module: 'pharmacy',
      unitPrice: medicine.sale_price,
      doctorSharePercentage: this.billingSettings?.default_referral_percentage ?? '0',
      maxDiscountPercentage: this.billingSettings?.max_item_discount_percentage ?? '100',
      maxDiscountAmount: this.billingSettings?.max_item_discount_amount ?? null,
      roomNumber: null,
      meta: [medicine.generic_name, medicine.company_name, `Stock ${medicine.stock_quantity}`].filter(Boolean).join(' · '),
    })) : [];
    return [...this.serviceOptions, ...medicineOptions];
  }

  filteredCatalogOptions(index: number): BillingCatalogOption[] {
    const query = String(this.items.at(index).get('catalog_search')?.value ?? '').trim().toLowerCase();
    const prescribed = this.prescriptionLine(index);
    const options = this.billingCatalogOptions.filter(option => {
      if (!this.canUseCatalogOption(option)) return false;
      if (!prescribed) return true;
      if (this.rxKind(prescribed) === 'medicines') return option.type === 'medicine';
      return option.type === 'investigation_setting' || option.customService;
    });
    if (!query) {
      return options.slice(0, 20);
    }
    return options
      .filter((option) => `${option.name} ${option.code} ${option.group} ${option.meta}`.toLowerCase().includes(query))
      .slice(0, 20);
  }

  showItemSearch(index: number): boolean {
    return this.activeItemSearchIndex === index && !(this.prescriptionLine(index) && this.getSelectedCatalogOption(index))
      && this.filteredCatalogOptions(index).length > 0;
  }

  selectCatalogOption(index: number, option: BillingCatalogOption): void {
    const item = this.items.at(index);
    if (!item) {
      return;
    }
    if (!this.canUseCatalogOption(option)) {
      this.notificationService.warning(`You do not have permission to bill ${option.group.toLowerCase()} items.`);
      return;
    }
    item.patchValue({
      catalog_search: option.name,
      ...(option.discountAllowed === false ? { discount_percentage: 0, discount_amount: 0 } : {}),
      priority: 'normal',
      billing_service_id: option.type === 'billing_service' ? option.id : '',
      source_item_type: option.type,
      source_item_id: option.id,
      source_module: option.module,
      source_label: `${option.group} · ${option.name}`,
    });
    this.activeItemSearchIndex = null;
    this.recalculatePreview();
    this.persistState();
  }

  selectCatalogOptionAndAddNext(index: number, option: BillingCatalogOption): void {
    this.selectCatalogOption(index, option);
    this.addItem(true);
  }

  focusCatalog(index: number): void {
    this.activeItemSearchIndex = index;
    this.catalogActive = 0;
    afterNextRender(() => {
      if (this.activeItemSearchIndex !== index) return;
      const input = document.querySelectorAll<HTMLInputElement>('[aria-label="Billing item"]')[index];
      input?.focus({preventScroll: true});
      input?.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    }, {injector: this.injector});
  }

  private revealOption(index: number): void {
    afterNextRender(() => {
      if (this.activeItemSearchIndex !== index) return;
      document.getElementById(`option-${index}-${this.catalogActive}`)
        ?.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
    }, {injector: this.injector});
  }
  protectItemEnter(event:KeyboardEvent):void {if(event.key==="Enter" && (event.target as HTMLElement).tagName==="INPUT")event.preventDefault();}
  onCatalogInput(index: number): void {
    const original = this.prescriptionLine(index);
    this.items.at(index).patchValue({
      billing_service_id: '', source_item_id: '', source_label: original?.source_label || '',
      priority: 'normal',
    }, {emitEvent: false});
    this.activeItemSearchIndex = index;
    this.catalogActive = 0;
    this.revealOption(index);
    this.recalculatePreview();
    this.persistState();
  }
  onCatalogKey(index:number,event:KeyboardEvent):void {
    if (this.prescriptionLine(index) && this.getSelectedCatalogOption(index)) return;
    const options=this.filteredCatalogOptions(index);
    if(event.key==='Escape'){event.preventDefault();this.activeItemSearchIndex=null;return;}
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      this.activeItemSearchIndex = index;
      this.catalogActive = Math.max(0, Math.min(options.length - 1, this.catalogActive + (event.key === 'ArrowDown' ? 1 : -1)));
      this.revealOption(index);
    }
    if (event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat && this.activeItemSearchIndex === index && options.length) {
        this.selectCatalogOptionAndAddNext(index, options[Math.min(this.catalogActive, options.length - 1)]);
      }
    }
  }
  nextItem(index:number,event:KeyboardEvent):void {if(event.key!=='Enter')return;event.preventDefault();event.stopPropagation();if(!this.getSelectedCatalogOption(index)||Number(this.items.at(index).get('quantity')?.value)<=0)return;if(index+1<this.items.length)this.focusCatalog(index+1);else this.addItem(true);}
  onCatalogTab(index:number,event:KeyboardEvent):void {if(event.shiftKey || this.prescriptionLine(index))return;const options=this.filteredCatalogOptions(index);if(this.activeItemSearchIndex===index&&options.length){event.preventDefault();this.selectCatalogOptionAndAddNext(index,options[Math.min(this.catalogActive,options.length-1)]);}}

  get maxItemDiscountPercentage(): number {
    return Number(this.billingSettings?.max_item_discount_percentage ?? 100);
  }

  get maxInvoiceDiscountPercentage(): number {
    return Number(this.billingSettings?.max_invoice_discount_percentage ?? 100);
  }

  getItemMaxDiscountPercentage(index: number): number {
    const option = this.getSelectedCatalogOption(index);
    return Number(option?.maxDiscountPercentage ?? this.billingSettings?.max_item_discount_percentage ?? 100);
  }

  getItemMaxDiscountAmount(index: number): number | null {
    const option = this.getSelectedCatalogOption(index);
    const value = option?.maxDiscountAmount ?? this.billingSettings?.max_item_discount_amount ?? null;
    return value === null || value === undefined || value === '' ? null : Number(value);
  }

  private bindReferralSearch(row: BillingCreateComponent['referrals'][number]): void {
    const control = row.directory;
    control.valueChanges.pipe(
      startWith(control.value), distinctUntilChanged(),
      switchMap(id => {
        row.search.reset();
        if (id && id === row.selected?.id) return of([row.selected]);
        row.selected = null;
        return id ? this.billingService.findReferrers({ referrer_id: id }).pipe(catchError(() => of([]))) : of([]);
      }),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe(rows => {
      row.selected = rows[0] ?? null;
      if (control.value && !row.selected) {
        control.setValue('');
        this.notificationService.warning('Could not verify the referral. Please select it again.');
      }
    });
    row.search.valueChanges.pipe(
      switchMap(value => {
        const q = value.trim();
        row.matches = [];
        row.hint = q.length === 1 ? 'Type at least 2 characters.' : '';
        if (q.length < 2) return of([]);
        row.hint = 'Searching…';
        return timer(250).pipe(
          switchMap(() => this.billingService.findReferrers({ q })),
          catchError(() => of(null)),
        );
      }),
      takeUntilDestroyed(this.destroyRef),
    ).subscribe(rows => {
      row.matches = rows ?? [];
      if (row.search.value.trim().length >= 2) {
        row.hint = rows === null ? 'Search failed. Please try again.' :
          !rows.length ? 'No matching referrals.' : rows.length === 25 ? 'Showing 25 matches. Type more to narrow the list.' : '';
      }
    });
  }

  chooseReferrer(row: BillingCreateComponent['referrals'][number], doctor: ReferredDoctor | null): void {
    row.selected = doctor;
    row.staff.setValue('');
    row.directory.setValue(doctor?.id ?? '');
    row.search.reset();
  }

  onInternalReferralChanged(row: BillingCreateComponent['referrals'][number]): void {
    row.directory.setValue('');
    row.search.reset();
  }

  recalculatePreview(): void {
    this.syncDiscounts();
    const discountViolation = this.getDiscountLimitViolation();
    if (discountViolation) {
      this.preview = null;
      this.previewMessage = discountViolation;
      return;
    }

    let subTotal = 0;
    let itemDiscountAmount = 0;
    let referredDoctorAmount = 0;
    let selectedLineCount = 0;

    this.items.controls.forEach((_, index) => {
      const option = this.getSelectedCatalogOption(index);
      if (!option) {
        return;
      }
      const raw = this.items.at(index).getRawValue() as { quantity?: number; discount_percentage?: number; discount_amount?: number };
      const quantity = Number(raw.quantity || 0);
      if (quantity <= 0) {
        return;
      }
      selectedLineCount += 1;
      const lineGross = Number(option.unitPrice || 0) * quantity;
      const lineDiscount = this.discountOf(lineGross, raw.discount_percentage, raw.discount_amount);
      const lineNet = Math.max(0, lineGross - lineDiscount);
      subTotal += lineNet;
      itemDiscountAmount += lineDiscount;
      referredDoctorAmount += (lineNet * Number(option.doctorSharePercentage || 0)) / 100;
    });

    if (!selectedLineCount) {
      this.preview = null;
      this.previewMessage = '';
      return;
    }

    const rawInvoice = this.form.getRawValue();
    const invoiceDiscountAmount = Number(rawInvoice.discount_amount || 0);
    const discount = Number(rawInvoice.discount_percentage || 0);
    const totalAmount = Math.max(0, subTotal - invoiceDiscountAmount);
    this.preview = {
      sub_total: this.toMoney(subTotal + itemDiscountAmount),
      item_discount_amount: this.toMoney(itemDiscountAmount),
      discount_percentage: this.toMoney(discount),
      invoice_discount_amount: this.toMoney(invoiceDiscountAmount),
      discount_amount: this.toMoney(itemDiscountAmount + invoiceDiscountAmount),
      total_amount: this.toMoney(totalAmount),
      referred_doctor_amount: this.toMoney(referredDoctorAmount),
    };
    this.previewMessage = '';
  }

  fillFullPayment(): void {
    this.form.patchValue({ payment_amount: this.paymentDuePreview });
    this.persistState();
  }

  openBillingDesk(): void {
    void this.router.navigate(['/billing/list']);
  }

  hasUnsavedChanges(): boolean {
    return !this.completed && !this.saving && (!!this.intake?.form.dirty || this.form.dirty || this.patientLookupControl.dirty || this.items.length > 1 || this.selectedItemCount > 0);
  }

  resetInvoiceDraft(): void {
    this.clearPrescriptionLookup();
    this.activeItemSearchIndex = null;
    this.completed = false;
    this.submitted = false;
    this.discountModes.delete(this.form);
    this.invoiceRequestId=crypto.randomUUID();sessionStorage.removeItem("billing.invoice.request");this.splitPayment?.reset();
    this.billingStep='patient';
    this.sourceVisit = null;
    this.sourceAdmission = null;
    this.draft = null;
    this.prefillMessage = '';
    this.selectedPatient = null;
    this.patientLookupControl.setValue('', { emitEvent: false });
    this.referrals.forEach(row => row.search.reset());
    this.form.reset({
      patient_id: '',
      first_name: '',
      last_name: '',
      phone: '',
      email: '',
      gender: '',
      date_of_birth: '',
      address: '',
      billing_type_id: '',
      discount_reason: '',
      internal_referral_user_id: '',
      referred_doctor_id: '',
      discount_percentage: 0,
      discount_amount: 0,
      payment_amount: 0,
      payment_method: 'cash',
      payment_provider: 'bkash',
      payment_reference: '',
      payment_note: '',
      note: '',
    });
    this.items.clear();
    this.addItem();
    this.preview = null;
    this.previewMessage = '';
    this.closePatientSearch();
    this.uiStateService.clear(BillingCreateComponent.STATE_KEY);
  }

  submit(): void {
    if (this.duplicateReferral) {
      this.notificationService.warning('Choose a different doctor for each referral.');
      return;
    }
    if (this.referralPending) {
      this.notificationService.warning('Select a referral from the results or clear the search.');
      return;
    }
    this.submitted = true;
    if (this.prescriptionReviewError) {
      this.notificationService.warning(this.prescriptionReviewError);
      return;
    }
    if (this.form.invalid || this.saving) {
      this.form.markAllAsTouched();
      return;
    }

    const value = this.form.getRawValue();
    const items = this.getInvoiceItemsPayload();
    if ((Number(value.discount_percentage)>0 || Number(value.discount_amount)>0 || items.some(item=>Number(item.discount_percentage)>0 || Number(item.discount_amount)>0)) && (value.discount_reason||'').trim().length<3) {
      this.form.controls.discount_reason.setErrors({reasonRequired:true});
      this.form.controls.discount_reason.markAsTouched();
      const details=document.querySelector<HTMLDetailsElement>('.discount-settings');if(details)details.open=true;
      requestAnimationFrame(()=>document.querySelector<HTMLInputElement>('[formcontrolname=discount_reason]')?.focus());
      this.notificationService.warning('Enter the discount reason or approval reference (at least 3 characters).');
      return;
    }
    if (!items.length) {
      this.notificationService.warning('Add at least one billing item before posting the invoice.');
      return;
    }
    if (items.some((item) => !this.canUsePayloadItem(item))) {
      this.notificationService.warning('One or more billing items are not allowed for your role.');
      return;
    }
    const discountViolation = this.getDiscountLimitViolation();
    if (discountViolation) {
      this.notificationService.warning(discountViolation);
      return;
    }
    const paymentViolation = this.getPaymentLimitViolation();
    if (paymentViolation) {
      this.notificationService.warning(paymentViolation);
      return;
    }

    this.saving = true;
    const createInvoice = (patientId: string) => {
      sessionStorage.setItem("billing.invoice.request",this.invoiceRequestId);
      const payload: CreateBillingInvoicePayload = {
        request_id:this.invoiceRequestId, initial_payments:(this.splitPayment?.payments || []).map(p=>({...p,note:value.payment_note||undefined})),
        patient_id: patientId,
        billing_type_id: value.billing_type_id || null,
        discount_reason: value.discount_reason || null,
        source_opd_visit_id: this.draft?.source_opd_visit_id || this.sourceVisit?.id || null,
        source_ipd_admission_id: this.draft?.source_ipd_admission_id || this.sourceAdmission?.id || null,
        source_module: this.draft?.source_module || (this.sourceVisit ? 'opd' : this.sourceAdmission ? 'ipd' : null),
        billing_stage: this.draft?.billing_stage || (this.sourceVisit ? 'opd' : this.sourceAdmission ? 'ipd_interim' : null),
        internal_referral_user_id: value.internal_referral_user_id || null,
        referred_doctor_id: value.referred_doctor_id || null,
        additional_referrals: this.referrals.flatMap(row => {
          const id = row.directory.value || row.staff.value;
          return id && row.position !== 1 ? [{ position: row.position, id, source: row.directory.value ? 'directory' as const : 'staff' as const }] : [];
        }),
        discount_percentage: this.discountModes.get(this.form)==="amount" ? 0 : Number(value.discount_percentage ?? 0),
        discount_amount: this.discountModes.get(this.form)==="amount" ? Number(value.discount_amount||0) : null,
        note: value.note || null,
        items,
      };

      this.billingService.createInvoice(payload).subscribe({
        next: (invoice) => {
          const finalizeNavigation = (postedInvoice: BillingInvoice) => {
            this.saving = false;
            this.submitted = false;
            this.completed = true;
            sessionStorage.removeItem("billing.invoice.request");
            this.form.markAsPristine();
            this.patientLookupControl.markAsPristine();
            const appointmentBilling = !this.isPrescriptionBill && !!this.route.snapshot.queryParamMap.get("appointmentId");
            if (this.isPrescriptionBill) {
              this.resetInvoiceDraft();
              this.completed = true;
            } else {
              this.clearDraftKeepContext();
            }
            this.notificationService.success(`Invoice ${postedInvoice.invoice_number} created successfully.`);
            const hasDue = Number(postedInvoice.due_amount || 0) > 0;
            void this.router.navigate([hasDue ? '/billing/due-payments' : '/billing/list'], {
              queryParams: {
                invoiceId: postedInvoice.id,
                confirmSerial: appointmentBilling || postedInvoice.billing_stage === 'opd' ? '1' : null,
                printInvoice: '1',
              },
            });
          };

          finalizeNavigation(invoice);
        },
        error: () => {
          this.saving = false;
        },
      });
    };

    if (value.patient_id) {
      createInvoice(value.patient_id);
      return;
    }

    if (!value.phone?.trim() || value.phone.trim().replace(/\D/g, '').length < 6) {
      this.saving = false;
      this.notificationService.warning('A valid mobile number is required for a new patient.');
      return;
    }

    const patientPayload: CreatePatientPayload = {
      first_name: value.first_name ?? '',
      last_name: value.last_name ?? '',
      phone: value.phone.trim(),
      email: value.email || null,
      gender: value.gender || null,
      date_of_birth: value.date_of_birth || null,
      address: value.address || null,
    };

    this.patientService.create(patientPayload).subscribe({
      next: (patient) => {
        this.selectedPatient = patient;
        this.form.patchValue({ patient_id: patient.id }, { emitEvent: false });
        this.patientLookupControl.setValue(`${patient.patient_number} - ${patient.first_name} ${patient.last_name}`, {
          emitEvent: false,
        });
        createInvoice(patient.id);
      },
      error: () => {
        this.saving = false;
      },
    });
  }

  formatPatient(patient: Patient): string {
    return `${patient.patient_number} - ${patient.first_name} ${patient.last_name}`;
  }

  formatPatientLookupMeta(patient: PatientLookupResult): string {
    return [patient.phone || 'No phone', patient.email || 'No email', patient.gender || 'No gender'].join(' · ');
  }

  getServiceName(serviceId: string): string {
    return this.billingServices.find((service) => service.id === serviceId)?.name ?? 'Select service';
  }

  getServiceCode(serviceId: string): string {
    return this.billingServices.find((service) => service.id === serviceId)?.service_code ?? '--';
  }

  getServiceUnitPrice(serviceId: string): string {
    return this.formatCurrency(this.billingServices.find((service) => service.id === serviceId)?.unit_price ?? 0);
  }

  getCatalogCode(index: number): string {
    return this.getSelectedCatalogOption(index)?.code ?? '--';
  }

  getCatalogUnitPrice(index: number): string {
    return this.formatCurrency(this.getSelectedCatalogOption(index)?.unitPrice ?? 0);
  }

  /** Discount in Taka from either a flat amount or a percentage of the gross; a flat amount wins and never exceeds the gross. */
  private discountOf(gross: number, percentage: unknown, amount: unknown): number {
    const flat = Number(amount || 0);
    return flat > 0 ? flat : Math.round(gross * Number(percentage || 0) + 1e-8) / 100;
  }

  /** Entering one kind of discount clears the other so the two are never combined on one line. */
  chooseDiscount(group:any,kind:'percentage'|'amount'):void {this.discountModes.set(group,kind);this.syncDiscounts();this.persistState();}
  private syncDiscounts():void {
    const sync = (group: AbstractControl, gross: number) => {
      const byAmount = this.discountModes.get(group) === 'amount';
      const percent = Number(group.get('discount_percentage')?.value || 0);
      const amount = Number(group.get('discount_amount')?.value || 0);
      const value = byAmount ? (gross > 0 ? Math.round(amount * 100000000 / gross) / 1000000 : 0)
        : Math.round(gross * percent + 1e-8) / 100;
      group.get(byAmount ? 'discount_percentage' : 'discount_amount')?.setValue(value, {emitEvent: false});
    };
    let eligibleCents = 0;
    let fixedCents = 0;
    this.items.controls.forEach((row, index) => {
      const option = this.getSelectedCatalogOption(index);
      if (!option) return;
      const gross = Number(option.unitPrice) * Number(row.get('quantity')?.value || 0);
      if (option.discountAllowed === false) {
        row.patchValue({discount_percentage: 0, discount_amount: 0}, {emitEvent: false});
        fixedCents += Math.round(gross * 100 + 1e-8);
      } else {
        sync(row, gross);
        eligibleCents += Math.round((gross - Number(row.get('discount_amount')?.value || 0)) * 100 + 1e-8);
      }
    });
    this.eligibleSubtotal = eligibleCents / 100;
    this.fixedSubtotal = fixedCents / 100;
    sync(this.form, this.eligibleSubtotal);
  }

  get showPaymentReference(): boolean {
    return this.form.controls.payment_method.value !== 'cash';
  }

  getItemDiscountAmount(serviceId: string, quantity: number, discountPercentage: number): string {
    const unitPrice = this.billingServices.find((item) => item.id === serviceId)?.unit_price;
    if (!unitPrice) {
      return this.formatCurrency(0);
    }
    const gross = Number(unitPrice) * Number(quantity || 0);
    return this.formatCurrency((gross * Number(discountPercentage || 0)) / 100);
  }

  getServiceAmount(serviceId: string, quantity: number, discountPercentage = 0): string {
    const unitPrice = this.billingServices.find((item) => item.id === serviceId)?.unit_price;
    if (!unitPrice) {
      return this.formatCurrency(0);
    }
    const gross = Number(unitPrice) * Number(quantity || 0);
    const discount = (gross * Number(discountPercentage || 0)) / 100;
    return this.formatCurrency(gross - discount);
  }

  getCatalogDiscountAmount(index: number, quantity: number, discountPercentage: number): string {
    const gross = Number(this.getSelectedCatalogOption(index)?.unitPrice ?? 0) * Number(quantity || 0);
    return this.formatCurrency(this.discountOf(gross, discountPercentage, this.items.at(index)?.get('discount_amount')?.value));
  }

  getCatalogAmount(index: number, quantity: number, discountPercentage = 0): string {
    const gross = Number(this.getSelectedCatalogOption(index)?.unitPrice ?? 0) * Number(quantity || 0);
    const discount = this.discountOf(gross, discountPercentage, this.items.at(index)?.get('discount_amount')?.value);
    return this.formatCurrency(gross - discount);
  }

  formatCurrency(value: string | number): string {
    return new Intl.NumberFormat('en-BD', {
      style: 'currency',
      currency: 'BDT',
      minimumFractionDigits: 2,
    }).format(Number(value));
  }

  private toMoney(value: number): string {
    return Number(value || 0).toFixed(2);
  }

  private bindPatientSearch(): void {
    this.patientLookupControl.valueChanges.pipe(debounceTime(400), distinctUntilChanged()).subscribe((value) => {
      this.searchPatients(value, 'lookup');
    });

    this.form.controls.phone.valueChanges.pipe(debounceTime(400), distinctUntilChanged()).subscribe((value) => {
      if (!this.hasExistingPatientSelection) {
        this.searchPatients(value ?? '', 'phone');
      }
    });

    this.form.controls.email.valueChanges.pipe(debounceTime(400), distinctUntilChanged()).subscribe((value) => {
      if (!this.hasExistingPatientSelection) {
        this.searchPatients(value ?? '', 'email');
      }
    });
  }

  private getInvoiceItemsPayload(keepUnmatched = false): BillingInvoiceItemPayload[] {
    const rawItems = this.items.getRawValue() as {
      priority?: TestPriority;
      billing_service_id?: string;
      source_item_type?: BillingCatalogType;
      source_item_id?: string;
      quantity?: number;
      discount_percentage?: number;
      discount_amount?: number;
      source_opd_visit_order_id?: string;
      source_label?: string;
      source_module?: string;
      source_record_type?: string;
      source_record_id?: string;
      bed_charge_date?: string;
      carry_forward_item_id?: string;
    }[];
    return rawItems.map((item,index)=>({
      ...item,
      // A replacement is a new charge. Keep the original order available for a later bill.
      source_opd_visit_order_id: !keepUnmatched && this.isPrescriptionReplacement(index) ? null : item.source_opd_visit_order_id,
      discountMode:this.discountModes.get(this.items.at(index))||"percentage",
    }))
      .filter((item) => (keepUnmatched && item.source_opd_visit_order_id) || ((item.billing_service_id || item.source_item_id) && Number(item.quantity) > 0))
      .map((item) => ({
        billing_service_id: item.billing_service_id || null,
        priority: item.priority ?? 'normal',
        quantity: Number(item.quantity),
        discount_percentage: item.discountMode==="amount" ? 0 : Number(item.discount_percentage ?? 0),
        discount_amount: item.discountMode==="amount" ? Number(item.discount_amount||0) : null,
        source_opd_visit_order_id: item.source_opd_visit_order_id || null,
        source_label: item.source_label || null,
        source_module: item.source_module || null,
        source_item_type: item.source_item_type || (item.billing_service_id ? 'billing_service' : null),
        source_item_id: item.source_item_id || item.billing_service_id || null,
        source_record_type: item.source_record_type || null,
        source_record_id: item.source_record_id || null,
        bed_charge_date: item.bed_charge_date || null,
        carry_forward_item_id: item.carry_forward_item_id || null,
      }));
  }

  getSelectedCatalogOption(index: number): BillingCatalogOption | null {
    const item = this.items.at(index);
    const sourceType = item.get('source_item_type')?.value as BillingCatalogType | null;
    const sourceId = item.get('source_item_id')?.value || item.get('billing_service_id')?.value;
    if (!sourceId || !sourceType) return null;
    const linked = sourceType === 'billing_service' ? this.serviceById.get(sourceId) :
      sourceType === 'investigation_setting' ? this.testById.get(sourceId) : undefined;
    if (linked?.rates && !item.get('carry_forward_item_id')?.value) {
      const priority = item.get('priority')?.value || 'normal';
      const rate = linked.rates.find(r => r.priority === priority);
      if (rate) return { ...linked, unitPrice: rate.price, selectedRate: rate };
    }
    // A prescribed item can be outside the first page of the searchable catalog.
    const original = this.prescriptionLine(index);
    if (original && (original.source_item_id || original.billing_service_id) === sourceId &&
        original.unit_price != null && original.billing_service_name) {
      const module = original.source_module;
      return {
        key: `${sourceType}:${sourceId}`, id: sourceId, type: sourceType, module,
        name: original.billing_service_name, code: original.catalog_code || '—',
        discountAllowed: linked?.discountAllowed,
        group: module === 'pharmacy' ? 'Medicine' : module === 'radiology' ? 'Radiology' : 'Laboratory',
        unitPrice: original.unit_price, doctorSharePercentage: this.billingSettings?.default_referral_percentage ?? '0',
        meta: original.source_label,
      };
    }
    if (sourceType === 'billing_service') return this.serviceById.get(sourceId) ?? null;
    return this.billingCatalogOptions.find((option) => option.type === sourceType && option.id === sourceId) ?? null;
  }

  private getDiscountLimitViolation(): string | null {
    const rawInvoice = this.form.getRawValue();
    if(Number(rawInvoice.discount_percentage)<0||Number(rawInvoice.discount_percentage)>100||Number(rawInvoice.discount_amount)<0)return "Invalid invoice discount.";
    const invoiceDiscountAmount = Number(rawInvoice.discount_amount || 0);
    if (!this.eligibleSubtotal && (rawInvoice.discount_percentage || invoiceDiscountAmount)) return 'No balance is eligible for an invoice discount.';
    if (invoiceDiscountAmount > this.eligibleSubtotal) return 'Invoice discount exceeds the eligible subtotal.';
    if (Number(rawInvoice.discount_percentage) > this.maxInvoiceDiscountPercentage) {
      return `Invoice discount cannot exceed ${this.maxInvoiceDiscountPercentage}%.`;
    }
    const invoiceAmountCap = this.billingSettings?.max_invoice_discount_amount;
    if (invoiceAmountCap !== null && invoiceAmountCap !== undefined && invoiceAmountCap !== '' && invoiceDiscountAmount > Number(invoiceAmountCap)) {
      return `Invoice discount amount cannot exceed ${this.formatCurrency(invoiceAmountCap)}.`;
    }

    const itemOverLimitIndex = this.items.controls.findIndex((item, index) => {
      const option = this.getSelectedCatalogOption(index);
      const gross = Number(option?.unitPrice || 0) * Number(item.get('quantity')?.value ?? 0);
      const effective = gross > 0 ? (this.discountOf(gross, item.get('discount_percentage')?.value, item.get('discount_amount')?.value) * 100) / gross : Number(item.get('discount_percentage')?.value ?? 0);
      return effective > this.getItemMaxDiscountPercentage(index);
    });
    if (itemOverLimitIndex >= 0) {
      return `Item discount cannot exceed ${this.getItemMaxDiscountPercentage(itemOverLimitIndex)}%.`;
    }
    const itemAmountOverLimitIndex = this.items.controls.findIndex((item, index) => {
      const cap = this.getItemMaxDiscountAmount(index);
      const option = this.getSelectedCatalogOption(index);
      if (cap === null || !option) {
        return false;
      }
      const gross = Number(option.unitPrice || 0) * Number(item.get('quantity')?.value ?? 0);
      const discountAmount = this.discountOf(gross, item.get('discount_percentage')?.value, item.get('discount_amount')?.value);
      return discountAmount > cap;
    });
    if (itemAmountOverLimitIndex >= 0) {
      return `Item discount amount cannot exceed ${this.formatCurrency(this.getItemMaxDiscountAmount(itemAmountOverLimitIndex) ?? 0)}.`;
    }
    return null;
  }

  private getPaymentLimitViolation(): string | null {
    return this.splitPayment?.validation() || null;
  }

  private restoreState(): void {
    const state = this.uiStateService.load<{
      patient_id?: string;
      first_name?: string;
      last_name?: string;
      phone?: string;
      email?: string;
      gender?: string;
      date_of_birth?: string;
      address?: string;
      billing_type_id?: string;
      discount_reason?: string;
      internal_referral_user_id?: string;
      referred_doctor_id?: string;
      second_directory_id?: string;
      second_staff_id?: string;
      third_directory_id?: string;
      third_staff_id?: string;
      discount_percentage?: number;
      discount_amount?: number;
      payment_amount?: number;
      payment_method?: string;
      payment_note?: string;
      note?: string;
      discount_mode?: "percentage"|"amount";
      prescription?: BillingDraft;
      items?: BillingInvoiceItemPayload[];
    }>(BillingCreateComponent.STATE_KEY);

    if (!state) {
      return;
    }

    if (state.prescription && state.prescription.patient_id === state.patient_id && state.prescription.billing_stage === 'opd_orders') {
      this.draft = state.prescription;
    }
    this.discountModes.set(this.form,state.discount_mode || (state.discount_amount && !state.discount_percentage ? "amount" : "percentage"));
    this.form.patchValue({
      patient_id: state.patient_id ?? '',
      first_name: state.first_name ?? '',
      last_name: state.last_name ?? '',
      phone: state.phone ?? '',
      email: state.email ?? '',
      gender: state.gender ?? '',
      date_of_birth: state.date_of_birth ?? '',
      address: state.address ?? '',
      billing_type_id: state.billing_type_id ?? '',
      discount_reason: state.discount_reason ?? '',
      internal_referral_user_id: state.referred_doctor_id ? '' : state.internal_referral_user_id ?? '',
      referred_doctor_id: state.referred_doctor_id ?? '',
      second_directory_id: state.second_directory_id ?? '',
      second_staff_id: state.second_staff_id ?? '',
      third_directory_id: state.third_directory_id ?? '',
      third_staff_id: state.third_staff_id ?? '',
      discount_percentage: state.discount_percentage ?? 0,
      discount_amount: state.discount_amount ?? 0,
      payment_amount: state.payment_amount ?? 0,
      payment_method: state.payment_method ?? 'cash',
      payment_note: state.payment_note ?? '',
      note: state.note ?? '',
    });

    this.items.clear();
    for (const item of state.items ?? []) {
        this.items.push(
          this.fb.group({
            billing_service_id: [item.billing_service_id || ''],
            catalog_search: [item.source_label || ''],
            priority: [item.priority ?? 'normal'],
            source_item_type: [item.source_item_type || 'billing_service'],
            source_item_id: [item.source_item_id || item.billing_service_id || ''],
            quantity: [item.quantity, [Validators.required, Validators.min(0.01)]],
            discount_percentage: [item.discount_percentage ?? 0, [Validators.min(0), Validators.max(100)]],
            discount_amount: [item.discount_amount ?? 0, [Validators.min(0)]],
            source_opd_visit_order_id: [item.source_opd_visit_order_id || ''],
            source_label: [item.source_label || ''],
            source_module: [item.source_module || ''],
            source_record_type: [item.source_record_type || ''],
            source_record_id: [item.source_record_id || ''],
            bed_charge_date: [item.bed_charge_date || ''],
            carry_forward_item_id: [item.carry_forward_item_id || ''],
          })
        );
        this.discountModes.set(this.items.at(this.items.length-1),item.discount_amount && !item.discount_percentage ? "amount" : "percentage");
    }
  }

  private persistState(): void {
    const value = this.form.getRawValue();
    this.uiStateService.save(BillingCreateComponent.STATE_KEY, {
      discount_mode: this.discountModes.get(this.form)||"percentage",
      patient_id: value.patient_id ?? '',
      first_name: value.first_name ?? '',
      last_name: value.last_name ?? '',
      phone: value.phone ?? '',
      email: value.email ?? '',
      gender: value.gender ?? '',
      date_of_birth: value.date_of_birth ?? '',
      address: value.address ?? '',
      billing_type_id: value.billing_type_id ?? '',
      discount_reason: value.discount_reason ?? '',
      internal_referral_user_id: value.internal_referral_user_id ?? '',
      referred_doctor_id: value.referred_doctor_id ?? '',
      second_directory_id: value.second_directory_id ?? '',
      second_staff_id: value.second_staff_id ?? '',
      third_directory_id: value.third_directory_id ?? '',
      third_staff_id: value.third_staff_id ?? '',
      discount_percentage: Number(value.discount_percentage ?? 0),
      discount_amount: Number(value.discount_amount ?? 0),
      payment_amount: Number(value.payment_amount ?? 0),
      payment_method: value.payment_method ?? 'cash',
      payment_note: value.payment_note ?? '',
      note: value.note ?? '',
      prescription: this.isPrescriptionBill ? this.draft : undefined,
      items: this.getInvoiceItemsPayload(this.isPrescriptionBill),
    });
  }

  private clearDraftKeepContext(): void {
    const value = this.form.getRawValue();
    this.referrals.forEach(row => row.search.reset());
    this.form.reset({
      patient_id: value.patient_id ?? '',
      first_name: value.first_name ?? '',
      last_name: value.last_name ?? '',
      phone: value.phone ?? '',
      email: value.email ?? '',
      gender: value.gender ?? '',
      date_of_birth: value.date_of_birth ?? '',
      address: value.address ?? '',
      internal_referral_user_id: '',
      referred_doctor_id: '',
      discount_percentage: 0,
      payment_amount: 0,
      payment_method: 'cash',
      payment_note: '',
      note: '',
    });
    this.items.clear();
    this.addItem();
    this.preview = null;
    this.uiStateService.clear(BillingCreateComponent.STATE_KEY);
    this.syncSelectedPatient();
  }

  private syncSelectedPatient(): void {
    const patientId = this.form.getRawValue().patient_id;
    const matchedPatient = this.patients.find((item) => item.id === patientId) ?? null;
    if (!matchedPatient) {
      this.selectedPatient = patientId ? this.selectedPatient : null;
      return;
    }
    this.patchPatientDetails(matchedPatient);
  }

  private patchPatientDetails(patient: Patient): void {
    this.form.patchValue(
      {
        patient_id: patient.id,
        first_name: patient.first_name,
        last_name: patient.last_name,
        phone: patient.phone || '',
        email: patient.email || '',
        gender: patient.gender || '',
        date_of_birth: patient.date_of_birth || '',
        address: patient.address || '',
      },
      { emitEvent: false }
    );
    if(!this.selectedPatient&&this.billingStep==='patient')this.billingStep='items';
    this.selectedPatient = patient;
    this.patientLookupControl.setValue(`${patient.patient_number} - ${patient.first_name} ${patient.last_name}`, {
      emitEvent: false,
    });
  }

  private loadVisitPrefill(visitId: string): void {
    this.sourceVisit = null;
    this.sourceAdmission = null;
    this.billingService.getOpdDraft(visitId).subscribe({
      next: draft => this.loadFinancialDraft(draft),
      error: () => this.notificationService.error('Could not load the OPD billing draft. Refresh and retry before posting.'),
    });
  }

  get isPrescriptionBill(): boolean {
    return this.draft?.billing_stage === 'opd_orders';
  }

  prescriptionLine(index: number): BillingDraftItem | undefined {
    if (!this.isPrescriptionBill) return undefined;
    const orderId = this.items.at(index).get('source_opd_visit_order_id')?.value;
    return orderId ? this.draft?.items.find(line => line.source_opd_visit_order_id === orderId) : undefined;
  }

  isPrescriptionReplacement(index: number): boolean {
    const original = this.prescriptionLine(index);
    if (!original) return false;
    const originalId = original?.source_item_id || original?.billing_service_id;
    const selection = this.items.at(index).get('source_item_id')?.value;
    return !!originalId && !!selection && originalId !== selection;
  }

  get prescriptionReviewError(): string {
    if (!this.isPrescriptionBill) return '';
    if (this.draft?.patient_id !== this.form.controls.patient_id.value) return 'Select the patient on the prescription.';
    for (const [index, row] of this.items.controls.entries()) {
      if (!row.get('source_opd_visit_order_id')?.value) continue;
      if (!this.getSelectedCatalogOption(index)) return 'Choose a catalog match for each highlighted item or remove it.';
      if (row.get('quantity')?.invalid) return 'Enter a valid quantity for each prescription item.';
    }
    return '';
  }

  setPrescriptionCode(code: string): void {
    this.rxRequest?.unsubscribe();
    this.rxLoading = false;
    this.rxCode = code;
    this.rxPatients = [];
    this.rxDraft = null;
    this.rxError = '';
  }

  lookupPrescription(patientNumber?: string): void {
    const code = patientNumber ?? this.rxCode.trim();
    if (code.length < 3 || this.rxLoading || this.saving) return;
    this.rxLoading = true;
    this.rxError = '';
    this.rxDraft = null;
    this.rxRequest = this.billingService.getPrescriptionDraft(code).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: result => {
        this.rxLoading = false;
        if ('patients' in result) {
          this.rxPatients = result.patients;
        } else {
          this.rxDraft = result;
        }
      },
      error: error => {
        this.rxLoading = false;
        this.rxError = error?.message || 'Could not load this prescription. Check the phone number or ID.';
      },
    });
  }

  rxItems(kind: 'tests' | 'medicines'): BillingDraftItem[] {
    return (this.rxDraft?.items || []).filter(item => this.rxKind(item) === kind);
  }

  canImport(kind: 'tests' | 'medicines' | 'both'): boolean {
    if (!this.rxDraft || this.rxLoading || this.saving) return false;
    const tests = this.canBillInvestigations && this.rxItems('tests').length > 0;
    const medicines = this.canBillMedicines && this.rxItems('medicines').length > 0;
    return kind === 'tests' ? tests : kind === 'medicines' ? medicines : tests && medicines;
  }

  applyPrescription(kind: 'tests' | 'medicines' | 'both'): void {
    const draft = this.rxDraft;
    if (!draft || !this.canImport(kind)) return;
    if (this.hasUnsavedChanges() && !window.confirm('Replace the current bill with the selected prescription items?')) return;
    const chosen = draft.items.filter(item => this.rxKind(item) && (kind === 'both' || this.rxKind(item) === kind));
    this.rxLoading = true;
    this.rxRequest = this.patientService.get(draft.patient_id).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
      next: patient => {
        this.resetInvoiceDraft();
        this.patchPatientDetails(patient);
        this.applyDraft({ ...draft, billing_stage: 'opd_orders', items: chosen });
        this.changeBillingStep('items');
      },
      error: () => {
        this.rxLoading = false;
        this.rxError = 'Could not load the patient for this prescription. Please try again.';
      },
    });
  }

  clearPrescriptionLookup(): void {
    this.setPrescriptionCode('');
  }

  private rxKind(item: BillingDraftItem): 'tests' | 'medicines' | null {
    if (item.source_item_type === 'medicine' || item.source_module === 'pharmacy') return 'medicines';
    return ['laboratory', 'lab', 'radiology', 'opd_investigation'].includes(item.source_module) ? 'tests' : null;
  }

  private loadAdmissionPrefill(admissionId: string, stage: 'interim' | 'final'): void {
    this.sourceVisit = null;
    this.sourceAdmission = null;
    this.billingService.getIpdDraft(admissionId, stage).subscribe({
      next: draft => this.loadFinancialDraft(draft),
      error: () => this.notificationService.error('Could not load the IPD billing draft. Refresh and retry before posting.'),
    });
  }

  private loadFinancialDraft(draft: BillingDraft): void {
    this.patientService.get(draft.patient_id).subscribe({
      next: patient => {
        this.patchPatientDetails(patient);
        this.applyDraft(draft);
      },
      error: () => this.notificationService.error('Could not load the patient for this bill. Refresh and retry.'),
    });
  }

  private buildVisitNote(visit: OPDVisit): string {
    const noteParts = [
      `From OPD visit ${visit.visit_number}`,
      `Doctor: ${visit.consulting_doctor_name}`,
      visit.chief_complaint ? `Complaint: ${visit.chief_complaint}` : '',
      visit.orders.length ? `Orders: ${visit.orders.map((order) => order.item_name).join(', ')}` : '',
    ].filter(Boolean);
    return noteParts.join(' · ');
  }

  private buildAdmissionNote(admission: IPDAdmission): string {
    const noteParts = [
      `From IPD admission ${admission.admission_number}`,
      `Ward/Bed: ${admission.ward_name} / ${admission.bed_number}`,
      `Doctor: ${admission.attending_doctor_name}`,
      admission.diagnosis ? `Admission diagnosis: ${admission.diagnosis}` : '',
      admission.discharge_diagnosis ? `Discharge diagnosis: ${admission.discharge_diagnosis}` : '',
      admission.discharge_condition ? `Condition: ${admission.discharge_condition}` : '',
    ].filter(Boolean);
    return noteParts.join(' · ');
  }

  private findConsultationService(visit: OPDVisit): BillingService | null {
    const consultationFee = Number(visit.consultation_fee ?? 0);
    const rankedMatches = this.billingServices
      .filter((service) => service.is_active)
      .map((service) => {
        const haystack = `${service.service_code} ${service.name}`.toLowerCase();
        let score = 0;
        if (haystack.includes('consult')) {
          score += 4;
        }
        if (haystack.includes('opd') || haystack.includes('outpatient')) {
          score += 3;
        }
        if (Number(service.unit_price) === consultationFee) {
          score += 5;
        }
        return { service, score };
      })
      .filter((item) => item.score > 0)
      .sort((left, right) => right.score - left.score);

    return rankedMatches[0]?.service ?? null;
  }

  private applyVisitServiceSuggestion(visit: OPDVisit): void {
    const matchedService = this.findConsultationService(visit);
    if (matchedService) {
      this.items.clear();
      this.items.push(
        this.fb.group({
          billing_service_id: [matchedService.id],
          catalog_search: [`Billing Service - ${matchedService.name}`],
          source_item_type: ['billing_service'],
          priority: ['normal'],
          source_item_id: [matchedService.id],
          quantity: [1, [Validators.required, Validators.min(0.01)]],
          discount_percentage: [0, [Validators.min(0), Validators.max(100)]],
          discount_amount: [0, [Validators.min(0)]],
          source_opd_visit_order_id: [''],
          source_label: [`Billing Service · ${matchedService.name}`],
          source_module: ['billing'],
        })
      );
      this.prefillMessage = `Loaded ${visit.visit_number} and matched consultation billing service ${matchedService.service_code}.`;
      return;
    }

    this.prefillMessage = `Loaded ${visit.visit_number}. No consultation billing service matched ${this.formatCurrency(visit.consultation_fee)} automatically.`;
  }

  private applyDraft(draft: BillingDraft): void {
    this.draft = draft;
    this.items.clear();
    for (const item of draft.items) {
      this.items.push(
        this.fb.group({
          billing_service_id: [item.billing_service_id || ''],
          catalog_search: [item.billing_service_name || item.source_label || ''],
          priority: ['normal'],
          source_item_type: [item.source_item_type || 'billing_service'],
          source_item_id: [item.source_item_id || item.billing_service_id || ''],
          quantity: [Number(item.quantity), [Validators.required, Validators.min(0.01)]],
          discount_percentage: [Number(item.discount_percentage || 0), [Validators.min(0), Validators.max(100)]],
          discount_amount: [0, [Validators.min(0)]],
          source_opd_visit_order_id: [item.source_opd_visit_order_id || ''],
          source_label: [item.source_label || ''],
          source_module: [item.source_module || ''],
          source_record_type: [item.source_record_type || ''],
          source_record_id: [item.source_record_id || ''],
            bed_charge_date: [item.bed_charge_date || ''],
            carry_forward_item_id: [item.carry_forward_item_id || ''],
        })
      );
    }
    if (!draft.items.length) {
      this.addItem();
    }
    this.form.patchValue({
      patient_id: draft.patient_id,
      internal_referral_user_id: draft.referred_doctor_id ? '' : draft.internal_referral_user_id || this.form.getRawValue().internal_referral_user_id,
      referred_doctor_id: draft.referred_doctor_id ?? '',
      second_directory_id: '', second_staff_id: '', third_directory_id: '', third_staff_id: '',
      note: draft.note || this.form.getRawValue().note,
    });
    if (!this.isPrescriptionBill) {
      this.billingService.refreshServices().subscribe(services=>{this.setCatalog(services);this.recalculatePreview();});
    }
    this.prefillMessage = draft.message || 'Draft applied.';
    this.recalculatePreview();
    if (draft.billing_stage === 'ipd_final') {
      this.form.patchValue({ payment_amount: this.paymentDuePreview });
    }
    this.persistState();
  }
}
