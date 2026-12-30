import { DoctorLabelPipe } from '../../../../shared/pipes/doctor-label.pipe';
import { buildA5Invoice, InvoicePrintOptions, reportDeliveryTime } from '../../services/invoice-printer';
import { printHospitalDocument } from '../../../../shared/utils/hospital-branding';
import { SplitPaymentComponent } from '../../components/split-payment.component';
import { AppointmentHandoverComponent } from '../../../appointments/components/appointment-handover.component';
import { AppointmentJourneyService } from '../../../appointments/services/appointment-journey.service';
import { AppointmentConfirmationComponent } from '../../../appointments/components/appointment-confirmation/appointment-confirmation.component';
import { CommonModule } from '@angular/common';
import { Component, ElementRef, ViewChild, inject, ChangeDetectionStrategy } from '@angular/core';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { FormsModule, FormArray, FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { debounceTime } from 'rxjs';

import { ActionConfirmationService } from '../../../../core/services/action-confirmation.service';
import { DoctorDirectoryService } from '../../../../core/services/doctor-directory.service';
import { NotificationService } from '../../../../core/services/notification.service';
import { SessionService } from '../../../../core/services/session.service';
import { UiStateService } from '../../../../core/services/ui-state.service';
import { buildBarcodeSvg, escapePrintHtml } from '../../../../shared/utils/print-layout.utils';
import { printInvestigationStickers } from '../../../../shared/utils/investigation-sticker-printer';
import {
  BillingRefund,
  BillingInvoice,
  BillingInvoiceFilters,
  BillingInvoiceListItem,
  BillingInvoiceSticker,
} from '../../models/billing.models';
import { BillingServiceApi } from '../../services/billing.service';

@Component({
  selector: 'app-billing-desk',
  standalone: true,
  imports: [DoctorLabelPipe, SplitPaymentComponent, AppointmentHandoverComponent, AppointmentConfirmationComponent, CommonModule, ReactiveFormsModule, FormsModule],
  templateUrl: './billing-desk.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./billing-desk.component.scss'],
})
export class BillingDeskComponent {
  @ViewChild(SplitPaymentComponent) splitPayment?: SplitPaymentComponent;
  private paymentRequestId:string=crypto.randomUUID();
  get pendingAmount():number{return (this.latestInvoice?.payments || []).filter(p=>p.status==='pending').reduce((sum,p)=>sum+Number(p.amount),0);}
  resolvePayment(paymentId:string,status:string):void{if(!this.latestInvoice)return;const reason=window.prompt(status==='settled'?'Confirm funds received / cheque cleared. Enter verification reason:':'Enter reason for failed payment:');if(!reason||reason.trim().length<3)return;this.billingService.resolvePayment(this.latestInvoice.id,paymentId,status,reason).subscribe(invoice=>{this.latestInvoice=invoice;this.loadInvoices();this.journey.invoiceConfirmation(invoice.id).subscribe(data=>{if(data?.serial_confirmed)this.journeyAppointmentId=data.appointment_id;});});}

  journeyAppointmentId = "";
  private readonly journey = inject(AppointmentJourneyService);

  private static readonly STATE_KEY = 'ui-state:billing:desk';
  private readonly fb = inject(FormBuilder);
  private readonly billingService = inject(BillingServiceApi);
  private readonly doctorDirectoryService = inject(DoctorDirectoryService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly sanitizer = inject(DomSanitizer);
  private readonly notificationService = inject(NotificationService);
  private readonly confirmationService = inject(ActionConfirmationService);
  private readonly uiStateService = inject(UiStateService);
  readonly sessionService = inject(SessionService);

  invoicePanel:'summary'|'transactions'|'history'='summary';
  history: {id:string;kind:string;reason?:string;actor_id:string;created_at:string;snapshot:{actor_name?:string;before?:Record<string,unknown>;after:Record<string,unknown>}}[]=[];
  editReason='';editNote='';editDiscount=0;editType='';billingTypes:{id:string;name:string;department:string}[]=[];
  editBusy=false;
  openOperations():void { void this.router.navigate(['/billing/operations']); }
  loadHistory():void { if(this.latestInvoice)this.billingService.operations<typeof this.history>('invoices/'+this.latestInvoice.id+'/history').subscribe(h=>this.history=h); }
  saveAmendment():void {if(!this.latestInvoice)return;this.editBusy=true;this.billingService.amendInvoice(this.latestInvoice.id,{reason:this.editReason,note:this.editNote,billing_type_id:this.editType||null,discount_percentage:this.editDiscount}).subscribe({next:invoice=>{this.latestInvoice=invoice;this.editBusy=false;this.notificationService.success('Invoice correction recorded. History retains the previous values.');this.loadHistory();this.loadInvoices();},error:()=>this.editBusy=false});}
  internalReferralDoctors: { id: string; full_name: string }[] = [];
  recentInvoices: BillingInvoiceListItem[] = [];
  latestInvoice: BillingInvoice | null = null;
  invoicePreviewInvoice: BillingInvoice | null = null;
  isBillPreview = false;
  previewReady = false;
  printOptions: InvoicePrintOptions = { paper: 'preprinted', copies: 'both' };
  invoicePreviewHtml: string | null = null;
  invoicePreviewUrl: SafeResourceUrl | null = null;
  collectingPayment = false;
  refunding = false;
  returning = false;
  viewMode: 'all' | 'due' = 'all';
  private invoicePreviewObjectUrl: string | null = null;

  @ViewChild('invoiceFrame') invoiceFrame?: ElementRef<HTMLIFrameElement>;

  readonly invoiceFilterForm = this.fb.group({
    q: [''],
    internal_referral_user_id: [''],
    status: [''],
    payment_status: [''],
    source_module: [''],
    date_from: [''],
    date_to: [''],
  });
  sortField: 'invoice_number' | 'patient' | 'status' | 'payment_status' | 'total_amount' | 'due_amount' | 'created_at' = 'created_at';
  sortDirection: 'asc' | 'desc' = 'desc';

  readonly paymentForm = this.fb.group({
    amount: [0, [Validators.required, Validators.min(0.01)]],
    payment_method: ['cash' as 'cash' | 'card' | 'mobile_banking' | 'bank_transfer', Validators.required],
    payment_provider: ['bkash'],
    reference_number: [''],
    note: [''],
  });

  readonly refundForm = this.fb.group({
    payment_method: ['cash',Validators.required],
    amount: [0, [Validators.required, Validators.min(0.01)]],
    payment_id: [''],
    reason: ['', [Validators.required, Validators.minLength(3)]],
  });

  readonly returnForm = this.fb.group({
    payment_method: ['cash',Validators.required],
    payment_id: [''],
    reason: ['', [Validators.required, Validators.minLength(3)]],
    items: this.fb.array([]),
  });

  constructor() {
    this.restoreState();
    this.loadDoctors();
    this.route.data.subscribe((data) => {
      this.viewMode = data['billingView'] === 'due' ? 'due' : 'all';
      this.loadInvoices();
    });
    this.route.queryParamMap.subscribe((params) => {
      const invoiceId = params.get('invoiceId');
      const shouldPrint = params.get('printInvoice') === '1';
      if (invoiceId) {
        this.loadInvoiceDetail(invoiceId, shouldPrint);
        if (params.get("confirmSerial") === "1") this.journey.invoiceConfirmation(invoiceId).subscribe(data => { if (data?.serial_confirmed) this.journeyAppointmentId = data.appointment_id; });
      }
    });
    this.invoiceFilterForm.valueChanges.subscribe(() => this.persistState());
    this.invoiceFilterForm.valueChanges.pipe(debounceTime(250)).subscribe(() => this.loadInvoices());
  }

  loadDoctors(): void {
    this.doctorDirectoryService.listDoctors(true).subscribe((doctors) => (this.internalReferralDoctors = doctors));
  }

  get extraFilterCount():number {const value=this.invoiceFilterForm.getRawValue();return [value.internal_referral_user_id,value.status,value.source_module,value.date_from,value.date_to].filter(Boolean).length;}

  loadInvoices(): void {
    this.billingService.listInvoices(this.getInvoiceFilters()).subscribe((invoices) => {
      this.recentInvoices = this.viewMode === 'due' ? invoices.filter((invoice) => this.isDueInvoice(invoice)) : invoices;
      if (this.latestInvoice && !this.recentInvoices.find((invoice) => invoice.id === this.latestInvoice?.id)) {
        this.latestInvoice = null;
      }
    });
  }

  get displayedInvoices(): BillingInvoiceListItem[] {
    const rows = [...this.recentInvoices];
    const dir = this.sortDirection === 'asc' ? 1 : -1;
    return rows.sort((a, b) => {
      switch (this.sortField) {
        case 'invoice_number':
          return dir * a.invoice_number.localeCompare(b.invoice_number);
        case 'patient':
          return dir * `${a.patient.first_name} ${a.patient.last_name}`.localeCompare(`${b.patient.first_name} ${b.patient.last_name}`);
        case 'status':
          return dir * a.status.localeCompare(b.status);
        case 'payment_status':
          return dir * a.payment_status.localeCompare(b.payment_status);
        case 'total_amount':
          return dir * (Number(a.total_amount || 0) - Number(b.total_amount || 0));
        case 'due_amount':
          return dir * (Number(a.due_amount || 0) - Number(b.due_amount || 0));
        case 'created_at':
        default:
          return dir * (new Date(a.created_at).getTime() - new Date(b.created_at).getTime());
      }
    });
  }

  toggleSort(field: BillingDeskComponent['sortField']): void {
    if (this.sortField === field) {
      this.sortDirection = this.sortDirection === 'asc' ? 'desc' : 'asc';
      return;
    }
    this.sortField = field;
    this.sortDirection = field === 'created_at' ? 'desc' : 'asc';
  }

  hasSurplus(invoice: { overpaid_amount?: string } | null | undefined): boolean {
    return Number(invoice?.overpaid_amount ?? 0) > 0;
  }

  sortClass(field: BillingDeskComponent['sortField']): string {
    return this.sortField === field ? `sorted-${this.sortDirection}` : '';
  }

  navigateToNewPatient(): void {
    void this.router.navigate(['/patients/new'], { queryParams: { returnTo: '/billing/create' } });
  }

  navigateToCreateInvoice(): void {
    void this.router.navigate(['/billing/create']);
  }

  get pageTitle(): string {
    return this.viewMode === 'due' ? 'Due Payment List' : 'Billing List';
  }

  get pageSubtitle(): string {
    return this.viewMode === 'due'
      ? 'Work the unpaid and partially paid invoice queue, collect dues, and keep outstanding balances under control.'
      : 'Review posted invoices, inspect billing detail, print invoices, and trace payment activity from one searchable list.';
  }

  get queueLabel(): string {
    return this.viewMode === 'due' ? 'Due Queue' : 'Invoice Queue';
  }

  get detailTitle(): string {
    return this.viewMode === 'due' ? 'Due Payment Detail' : 'Invoice Detail';
  }

  get listTitle(): string {
    return this.viewMode === 'due' ? 'Due Payment List' : 'Billing List';
  }

  get listCopy(): string {
    return this.viewMode === 'due'
      ? 'This queue shows only posted invoices with outstanding due amount so the desk can collect balance quickly.'
      : 'Filter the billing stream, inspect older invoices, and jump back into print-ready invoice details.';
  }

  get isDueMode(): boolean {
    return this.viewMode === 'due';
  }

  get billingKpis(): Array<{ label: string; value: string; tone: string }> {
    const invoices = this.recentInvoices;
    const total = invoices.reduce((sum, invoice) => sum + Number(invoice.total_amount || 0), 0);
    const paid = invoices.reduce((sum, invoice) => sum + Number(invoice.paid_amount || 0), 0);
    const due = invoices.reduce((sum, invoice) => sum + Number(invoice.due_amount || 0), 0);
    const refunded = invoices.reduce((sum, invoice) => sum + Number(invoice.refunded_amount || 0), 0);
    const discounts = invoices.reduce((sum, invoice) => {
      const fullInvoice = invoice as BillingInvoice;
      const itemDiscount = Number(fullInvoice.item_discount_amount || 0);
      const invoiceDiscount = Number(fullInvoice.invoice_discount_amount || 0);
      return sum + itemDiscount + invoiceDiscount;
    }, 0);
    const pending = invoices.filter((invoice) => Number(invoice.due_amount || 0) > 0).length;
    return [
      { label: 'Collection', value: this.formatCurrency(paid), tone: 'good' },
      { label: 'Invoice Value', value: this.formatCurrency(total), tone: 'info' },
      { label: 'Pending Bills', value: String(pending), tone: pending ? 'warn' : 'good' },
      { label: 'Due Amount', value: this.formatCurrency(due), tone: due ? 'danger' : 'good' },
      { label: 'Refunded', value: this.formatCurrency(refunded), tone: refunded ? 'warn' : 'info' },
      { label: 'Discounts', value: this.formatCurrency(discounts), tone: discounts ? 'warn' : 'info' },
    ];
  }

  get paymentMethodSummary(): Array<{ label: string; value: string }> {
    const map = new Map<string, number>();
    for (const payment of (this.latestInvoice?.payments || []).filter(p=>!p.status || p.status==="settled")) {
      map.set(payment.payment_method, (map.get(payment.payment_method) || 0) + Number(payment.amount || 0));
    }
    return [...map.entries()].map(([label, value]) => ({ label: this.formatStatus(label), value: this.formatCurrency(value) }));
  }

  printInvoice(): void {
    if (!this.latestInvoice) {
      return;
    }
    this.openInvoicePreview(this.latestInvoice);
  }

  printStickers(): void {
    if (!this.latestInvoice) {
      return;
    }
    this.printStickersByInvoiceId(this.latestInvoice.id, this.latestInvoice.invoice_number);
  }

  private printStickersByInvoiceId(invoiceId: string, invoiceNumber?: string): void {
    this.billingService.getInvoiceStickers(invoiceId).subscribe({
      next: (stickers) => {
        if (!stickers.length) {
          this.notificationService.warning('No sticker-ready billing items found in this invoice.');
          return;
        }
        const printed = printInvestigationStickers(
          stickers.map((item: BillingInvoiceSticker) => ({
            module: String(item.source_module || 'billing').toUpperCase(),
            token: item.token,
            patientNumber: item.patient_number,
            patientName: item.patient_name,
            invoiceNumber: item.invoice_number,
            testName: item.item_name,
            roomNumber: item.room_number ?? null,
            quantity: item.quantity,
          })),
          `Item Stickers - ${invoiceNumber || 'Invoice'}`
        );
        if (!printed) this.notificationService.warning('Unable to print item stickers.');
      },
      error: () => {
        this.notificationService.error('Failed to load sticker data for this invoice.');
      },
    });
  }

  private buildInvoicePrintHtml(invoice: BillingInvoice): string {
    const patient = invoice.patient;
    const age = patient.date_of_birth ? this.getPatientAgeLabel(patient.date_of_birth)
      : patient.reported_age_value != null ? [patient.reported_age_value, patient.reported_age_unit].filter(Boolean).join(' ') : '-';
    const words = invoice.total_in_words || `Taka ${this.amountInWords(Number(invoice.total_amount ?? 0))} Only`;
    return buildA5Invoice(invoice, age, words, this.printOptions);
  }

  updatePrintOptions(changes: Partial<InvoicePrintOptions>): void {
    if (!this.isBillPreview || !this.invoicePreviewInvoice) return;
    this.printOptions = { ...this.printOptions, ...changes };
    this.openInvoicePreview(this.invoicePreviewInvoice);
  }

  loadInvoiceDetail(invoiceId: string, openPreview = false): void {
    this.billingService.getInvoice(invoiceId).subscribe((invoice) => {
      if(this.latestInvoice?.id!==invoice.id){this.splitPayment?.reset();this.paymentRequestId=sessionStorage.getItem("billing.payment.request."+invoice.id)||crypto.randomUUID();}
      this.latestInvoice = invoice;
      this.invoicePanel=this.isDueMode?'transactions':'summary';
      this.editReason='';this.editNote=invoice.note||'';this.editDiscount=Number(invoice.discount_percentage);this.editType=invoice.billing_type_id||'';
      this.billingService.listTypes().subscribe(t=>this.billingTypes=t);this.loadHistory();
      this.syncPaymentForm(invoice);
      this.syncRefundForm(invoice);
      this.syncReturnForm(invoice);
      if (openPreview) {
        this.openInvoicePreview(invoice);
      }
      this.notificationService.info(`Loaded invoice ${invoice.invoice_number}.`);
    });
  }

  closeInvoiceDetail(): void {
    this.latestInvoice = null;
  }

  collectPayment(): void {
    if(!this.latestInvoice||this.collectingPayment||!this.splitPayment?.payments.length)return;
    const violation=this.splitPayment.validation();if(violation){this.notificationService.warning(violation);return;}
    sessionStorage.setItem("billing.payment.request."+this.latestInvoice.id,this.paymentRequestId);
    this.collectingPayment=true;
    this.billingService.collectBatch(this.latestInvoice.id,this.paymentRequestId,this.splitPayment.payments)
      .subscribe({
        next: (invoice) => {
          this.collectingPayment = false;
          sessionStorage.removeItem("billing.payment.request."+invoice.id);
          this.paymentRequestId=crypto.randomUUID();this.splitPayment?.reset();
          this.journey.invoiceConfirmation(invoice.id).subscribe(data => { if (data?.serial_confirmed) this.journeyAppointmentId = data.appointment_id; });
          this.latestInvoice = invoice;
          this.syncPaymentForm(invoice);
          this.syncRefundForm(invoice);
          this.syncReturnForm(invoice);
          this.loadInvoices();
          this.notificationService.success(`Payment collected for ${invoice.invoice_number}. You can print the invoice or continue the due queue.`);
        },
        error: () => {
          this.collectingPayment = false;
        },
      });
  }

  searchInvoices(): void {
    this.persistState();
    this.loadInvoices();
  }

  clearInvoiceFilters(): void {
    this.invoiceFilterForm.reset({
      q: '',
      internal_referral_user_id: '',
      status: '',
      payment_status: '',
      source_module: '',
      date_from: '',
      date_to: '',
    });
  }

  exportInvoicesCsv(): void {
    const header = ['Invoice No', 'Patient', 'Status', 'Payment', 'Doctor', 'Total', 'Refunded', 'Due', 'Date'];
    const rows = this.displayedInvoices.map((invoice) => [
      invoice.invoice_number,
      `${invoice.patient.first_name} ${invoice.patient.last_name}`.trim(),
      invoice.status,
      invoice.payment_status,
      invoice.referred_doctor_name || '',
      invoice.total_amount,
      invoice.refunded_amount,
      invoice.due_amount,
      invoice.created_at,
    ]);
    const csv = [header, ...rows].map((row) => row.map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = this.isDueMode ? 'due-payments.csv' : 'billing-list.csv';
    anchor.click();
    URL.revokeObjectURL(url);
  }

  voidLatestInvoice(): void {
    if (!this.latestInvoice || this.latestInvoice.status === 'void') {
      return;
    }

    if (!this.confirmationService.confirmImportant(`Void invoice ${this.latestInvoice.invoice_number}?\n\nUse this only for incorrect or cancelled invoices.`)) {
      return;
    }
    const reason = window.prompt('Enter void reason');
    if (!reason?.trim()) {
      return;
    }

    this.billingService.voidInvoice(this.latestInvoice.id, { reason: reason.trim() }).subscribe((invoice) => {
      this.latestInvoice = invoice;
      this.loadInvoices();
      this.persistState();
      this.notificationService.warning(`Invoice ${invoice.invoice_number} voided. It remains visible for audit with the void reason.`);
    });
  }

  createRefund(): void {
    if (!this.latestInvoice || this.refunding || this.refundForm.invalid || !this.canRefund(this.latestInvoice)) {
      return;
    }

    this.refunding = true;
    const raw = this.refundForm.getRawValue();
    this.billingService
      .createRefund(this.latestInvoice.id, {
        amount: Number(raw.amount ?? 0),
        payment_method: raw.payment_method || 'cash',
        payment_id: raw.payment_id || null,
        reason: raw.reason?.trim() || '',
      })
      .subscribe({
        next: (invoice) => {
          this.refunding = false;
          this.latestInvoice = invoice;
          this.syncPaymentForm(invoice);
          this.syncRefundForm(invoice);
          this.syncReturnForm(invoice);
          this.loadInvoices();
          this.notificationService.warning(`Refund posted for ${invoice.invoice_number}. Receipt history has been updated.`);
        },
        error: () => {
          this.refunding = false;
        },
      });
  }

  createReturn(): void {
    if (!this.latestInvoice || this.returning || this.returnForm.invalid || !this.canReturn(this.latestInvoice)) {
      this.returnForm.markAllAsTouched();
      return;
    }
    const items = this.returnItemsPayload;
    if (!items.length) {
      this.notificationService.warning('Enter a return quantity for at least one invoice item.');
      return;
    }
    this.returning = true;
    const raw = this.returnForm.getRawValue();
    this.billingService
      .createReturn(this.latestInvoice.id, {
        items,
        payment_method: raw.payment_method || 'cash',
        payment_id: raw.payment_id || null,
        reason: raw.reason?.trim() || '',
      })
      .subscribe({
        next: (invoice) => {
          this.returning = false;
          this.latestInvoice = invoice;
          this.syncPaymentForm(invoice);
          this.syncRefundForm(invoice);
          this.syncReturnForm(invoice);
          this.loadInvoices();
          this.notificationService.success(`Return credit recorded for ${invoice.invoice_number}.`, "Review the updated balance and print the credit voucher.");
        },
        error: () => {
          this.returning = false;
        },
      });
  }

  formatStatus(status: string): string {
    return status.replace('_', ' ').toUpperCase();
  }

  canCollectPayment(invoice: BillingInvoice): boolean {
    return invoice.status !== 'void' && invoice.payment_status !== 'paid' && Number(invoice.due_amount) > 0;
  }

  canRefund(invoice: BillingInvoice): boolean {
    return invoice.status !== 'void' && Number(invoice.paid_amount) > 0;
  }

  canReturn(invoice: BillingInvoice): boolean {
    return invoice.status === "posted" && invoice.items.some(item => Number(item.returnable_quantity ?? item.quantity) > 0);
  }

  get returnItemsForm(): FormArray {
    return this.returnForm.controls.items as FormArray;
  }

  get returnTotal(): number {
    if (!this.latestInvoice) {
      return 0;
    }
    return this.latestInvoice.items.reduce((sum, item, index) => {
      const quantity = Number(this.returnItemsForm.at(index)?.get('quantity')?.value || 0);
      if (quantity <= 0) {
        return sum;
      }
      const billedQuantity = Number(item.quantity || 0);
      const unitReturnAmount = billedQuantity > 0 ? Number(item.net_amount ?? item.line_total) / billedQuantity : 0;
      const previous = billedQuantity - Number(item.returnable_quantity ?? item.quantity);
      const cents = (value: number) => Math.round((value + Number.EPSILON) * 100) / 100;
      return sum + cents(unitReturnAmount * (previous + quantity)) - cents(unitReturnAmount * previous);
    }, 0);
  }

  get returnPayout(): number {
    if (!this.latestInvoice) return 0;
    const invoice = this.latestInvoice;
    const credits = invoice.refunds.filter(refund => refund.refund_type === 'return').reduce((sum, refund) => sum + Number(refund.credit_amount ?? refund.amount), 0);
    return Math.min(this.returnTotal, Math.max(0, Number(invoice.paid_amount) - Math.max(0, Number(invoice.total_amount) - credits - this.returnTotal)));
  }

  get returnItemsPayload(): Array<{ invoice_item_id: string; quantity: number }> {
    if (!this.latestInvoice) {
      return [];
    }
    return this.latestInvoice.items
      .map((item, index) => ({ invoice_item_id: item.id, quantity: Number(this.returnItemsForm.at(index)?.get('quantity')?.value || 0) }))
      .filter((item) => item.quantity > 0);
  }

  private isDueInvoice(invoice: BillingInvoiceListItem): boolean {
    return invoice.status === 'posted' && Number(invoice.due_amount) > 0;
  }

  closeInvoicePreview(): void {
    this.isBillPreview = false;
    this.invoicePreviewInvoice = null;
    this.invoicePreviewHtml = null;
    this.invoicePreviewUrl = null;
    this.releasePreviewUrl();
    void this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { printInvoice: null },
      queryParamsHandling: 'merge',
    });
  }

  printInvoicePreview(): void {
    const frameWindow = this.invoiceFrame?.nativeElement.contentWindow;
    if (!this.previewReady || !frameWindow || frameWindow.location.href !== this.invoicePreviewObjectUrl) {
      return;
    }
    frameWindow.focus();
    void printHospitalDocument(frameWindow);
  }

  printStickerPreview(): void {
    if (!this.invoicePreviewInvoice) {
      return;
    }
    this.printStickersByInvoiceId(this.invoicePreviewInvoice.id, this.invoicePreviewInvoice.invoice_number);
  }

  paymentProviderLabel(code?: string | null): string {
    return ({ bkash: 'bKash', nagad: 'Nagad', rocket: 'Rocket', upay: 'Upay', other: 'Other' } as Record<string, string>)[code ?? ''] ?? this.formatStatus(code ?? '');
  }

  formatCurrency(value: string | number): string {
    return new Intl.NumberFormat('en-BD', {
      style: 'currency',
      currency: 'BDT',
      minimumFractionDigits: 2,
    }).format(Number(value));
  }

  private getInvoiceFilters(): BillingInvoiceFilters {
    const raw = this.invoiceFilterForm.getRawValue();
    return {
      q: raw.q?.trim() || undefined,
      internal_referral_user_id: raw.internal_referral_user_id || undefined,
      status: raw.status || undefined,
      payment_status: raw.payment_status || undefined,
      source_module: raw.source_module || undefined,
      date_from: raw.date_from || undefined,
      date_to: raw.date_to || undefined,
    };
  }

  private restoreState(): void {
    if (this.route.snapshot.queryParamMap.get('view') === 'all-pending') {
      this.persistState();
      return;
    }
    const state = this.uiStateService.load<{ filters?: BillingInvoiceFilters }>(BillingDeskComponent.STATE_KEY);
    if (!state?.filters) {
      return;
    }

    this.invoiceFilterForm.patchValue({
      q: state.filters.q ?? '',
      internal_referral_user_id: state.filters.internal_referral_user_id ?? '',
      status: state.filters.status ?? '',
      payment_status: state.filters.payment_status ?? '',
      source_module: state.filters.source_module ?? '',
      date_from: state.filters.date_from ?? '',
      date_to: state.filters.date_to ?? '',
    });
  }

  private persistState(): void {
    this.uiStateService.save(BillingDeskComponent.STATE_KEY, {
      filters: this.getInvoiceFilters(),
    });
  }

  private syncPaymentForm(invoice: BillingInvoice): void {
    this.paymentForm.patchValue({
      amount: Number(invoice.due_amount),
      payment_method: 'cash',
      payment_provider: 'bkash',
      reference_number: '',
      note: '',
    });
  }

  private syncRefundForm(invoice: BillingInvoice): void {
    this.refundForm.patchValue({
      amount: Number(invoice.paid_amount),
      payment_id: '',
      payment_method: 'cash',
      reason: '',
    });
  }

  private syncReturnForm(invoice: BillingInvoice): void {
    this.returnItemsForm.clear();
    for (const item of invoice.items) {
      this.returnItemsForm.push(
        this.fb.group({
          invoice_item_id: [item.id],
          quantity: [0, [Validators.min(0), Validators.max(Number(item.returnable_quantity ?? item.quantity ?? 0))]],
        })
      );
    }
    this.returnForm.patchValue({
      payment_id: '',
      payment_method: 'cash',
      reason: '',
    });
  }

  previewRefund(refund:BillingRefund):void {
    this.isBillPreview = false;
    if(!this.latestInvoice)return;
    const invoice=this.latestInvoice;
    const e=escapePrintHtml;
    const rows=(refund.return_items||[]).map(row=>`<tr><td>${e(String(row['service_name']||''))}</td><td>${e(String(row['quantity']||''))}</td><td>${e(String(row['return_amount']||''))}</td></tr>`).join('');
    this.invoicePreviewInvoice=invoice;
    this.invoicePreviewHtml=`<!doctype html><html><head><title>${e(refund.refund_number)}</title><style>body{font:15px Arial;padding:32px;color:#111}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border-bottom:1px solid #ccc}svg{max-width:100%;height:100px}small{color:#444}</style></head><body><h1>${['return','carried_return'].includes(refund.refund_type||'')?'Return credit invoice':'Refund voucher'}</h1><h2>${e(refund.refund_number)}</h2><p>Original invoice: ${e(invoice.invoice_number)}</p><p>Patient: ${e(invoice.patient.first_name+' '+invoice.patient.last_name)} · ${e(invoice.patient.patient_number)}</p><p>Date: ${e(new Date(refund.refunded_at).toLocaleString())}</p><p>Recorded by: ${e(refund.refunded_by_name||'Billing staff')}</p><table><thead><tr><th>Returned item</th><th>Quantity</th><th>Credit</th></tr></thead><tbody>${rows}</tbody></table><h2>Credit: ${e(this.formatCurrency(refund.credit_amount || 0))}</h2><h2>Paid back: ${e(this.formatCurrency(refund.amount))}</h2><p>Payout method: ${e(refund.payment_method||'cash')}</p><p>Reason: ${e(refund.reason)}</p>${buildBarcodeSvg(invoice.invoice_number)}<small>Barcode opens the original invoice and its credit history.</small><p>Receiver signature: __________________</p></body></html>`;
    this.invoicePreviewUrl=this.buildPreviewUrl(this.invoicePreviewHtml);
  }

  private openInvoicePreview(invoice: BillingInvoice): void {
    if (!this.isBillPreview || this.invoicePreviewInvoice?.id !== invoice.id) {
      this.printOptions = { ...this.printOptions, delivery: reportDeliveryTime(invoice.items), remarks: undefined };
    }
    this.isBillPreview = true;
    this.invoicePreviewInvoice = invoice;
    this.invoicePreviewHtml = this.buildInvoicePrintHtml(invoice);
    this.invoicePreviewUrl = this.buildPreviewUrl(this.invoicePreviewHtml);
  }

  private buildPreviewUrl(html: string): SafeResourceUrl {
    this.previewReady = false;
    this.releasePreviewUrl();
    const objectUrl = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
    this.invoicePreviewObjectUrl = objectUrl;
    return this.sanitizer.bypassSecurityTrustResourceUrl(objectUrl);
  }

  private releasePreviewUrl(): void {
    if (!this.invoicePreviewObjectUrl) {
      return;
    }
    URL.revokeObjectURL(this.invoicePreviewObjectUrl);
    this.invoicePreviewObjectUrl = null;
  }

  private getPatientAgeLabel(dateOfBirth?: string | null): string {
    if (!dateOfBirth) {
      return '-';
    }
    const birthDate = new Date(dateOfBirth);
    if (Number.isNaN(birthDate.getTime())) {
      return '-';
    }
    const now = new Date();
    let years = now.getFullYear() - birthDate.getFullYear();
    const monthDelta = now.getMonth() - birthDate.getMonth();
    if (monthDelta < 0 || (monthDelta === 0 && now.getDate() < birthDate.getDate())) {
      years -= 1;
    }
    return years >= 0 ? `${years}` : '-';
  }

  private amountInWords(value: number): string {
    const whole = Math.floor(Math.abs(value));
    if (whole === 0) {
      return 'Zero';
    }
    const ones = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
    const tens = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
    const scales = ['', 'thousand', 'million', 'billion'];
    const chunkToWords = (chunk: number): string => {
      const parts: string[] = [];
      const hundreds = Math.floor(chunk / 100);
      const remainder = chunk % 100;
      if (hundreds) {
        parts.push(`${ones[hundreds]} hundred`);
      }
      if (remainder >= 20) {
        const ten = Math.floor(remainder / 10);
        const unit = remainder % 10;
        parts.push(unit ? `${tens[ten]}-${ones[unit]}` : tens[ten]);
      } else if (remainder > 0) {
        parts.push(ones[remainder]);
      }
      return parts.join(' ');
    };
    const words: string[] = [];
    let remaining = whole;
    let scaleIndex = 0;
    while (remaining > 0 && scaleIndex < scales.length) {
      const chunk = remaining % 1000;
      if (chunk) {
        const chunkWords = chunkToWords(chunk);
        words.unshift(scales[scaleIndex] ? `${chunkWords} ${scales[scaleIndex]}` : chunkWords);
      }
      remaining = Math.floor(remaining / 1000);
      scaleIndex += 1;
    }
    return words.join(' ').replace(/\b\w/g, (character) => character.toUpperCase());
  }
}
