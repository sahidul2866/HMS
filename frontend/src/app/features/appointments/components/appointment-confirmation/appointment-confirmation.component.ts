import { CommonModule } from '@angular/common';
import { afterNextRender, Injector, AfterViewInit, Component, ElementRef, EventEmitter, Input, OnDestroy, Output, ViewChild, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { Subscription } from 'rxjs';
import { SessionService } from '../../../../core/services/session.service';
import { barcodeSvg } from '../../../../shared/utils/barcode';
import { AppointmentConfirmation, AppointmentJourneyService } from '../../services/appointment-journey.service';

@Component({selector: 'app-appointment-confirmation', standalone: true,
  imports: [CommonModule, FormsModule], templateUrl: './appointment-confirmation.component.html',
  styleUrls: ['./appointment-confirmation.component.scss']})
export class AppointmentConfirmationComponent implements AfterViewInit, OnDestroy {
  @Input({required: true}) appointmentId = '';
  @Input() portal = false;
  @Input() serialMode = false;
  @Output() closed = new EventEmitter<void>();
  @ViewChild('dialog') dialog!: ElementRef<HTMLDialogElement>;
  @ViewChild('barcode') barcode?: ElementRef<HTMLDivElement>;
  readonly session = inject(SessionService);
  private readonly api = inject(AppointmentJourneyService);
  private readonly injector = inject(Injector);
  private readonly router = inject(Router);
  data: AppointmentConfirmation | null = null;
  loading = true; busy = false; error = ''; help = '';
  clinicalFields = { current_problem: '', history: '', allergy: '' };
  vitalFields = { temperature: '', pulse: '', respiratory_rate: '', systolic_bp: '', diastolic_bp: '', spo2: '', weight: '', height: '', pain_score: '' };
  private request?: Subscription;
  private previousFocus = document.activeElement as HTMLElement | null;

  ngAfterViewInit(): void { this.dialog.nativeElement.showModal(); this.load(); }
  ngOnDestroy(): void { this.request?.unsubscribe(); this.dialog.nativeElement.close(); this.previousFocus?.focus(); }
  load(): void {
    this.loading = true; this.error = ''; this.request?.unsubscribe();
    this.request = this.api.confirmation(this.appointmentId, this.portal).subscribe({next: data => {
      this.data = data; this.loading = false;
      afterNextRender(() => { if (this.barcode) this.barcode.nativeElement.innerHTML = barcodeSvg(data.appointment_number); }, {injector: this.injector});
    }, error: () => { this.loading = false; this.error = 'Could not retrieve confirmation. Please retry. / তথ্য পাওয়া যায়নি। আবার চেষ্টা করুন।'; }});
  }
  close(): void { this.closed.emit(); }
  get confirmedSerial(): boolean { return !!this.data?.serial_confirmed; }
  get canBill(): boolean { return !this.portal && this.session.hasPermission('billing.invoice.create') && !['cancelled', 'completed'].includes(this.data?.appointment_status || ''); }
  get canAssess(): boolean { return !this.portal && this.session.hasPermission('opd.nursing.assess') && !!this.data?.serial_confirmed && this.data.attendance_status === 'present' && !this.data.nursing_assessed; }
  time(value: string | null): string { return value ? new Intl.DateTimeFormat('en-GB', {timeZone: 'Asia/Dhaka', dateStyle: 'medium', timeStyle: 'short'}).format(new Date(value)) : 'Not recorded / উল্লেখ নেই'; }
  money(value: string | number | null): string { return value == null ? '—' : new Intl.NumberFormat('en-BD', {style: 'currency', currency: 'BDT'}).format(Number(value)); }
  status(value: string): string {
    const labels: Record<string, string> = {scheduled: 'Booked / বুক করা হয়েছে', confirmed: 'Booked / বুক করা হয়েছে', checked_in: 'Checked in / উপস্থিত',
      completed: 'Completed / সম্পন্ন', cancelled: 'Cancelled / বাতিল', pending: 'Pending / বাকি', unpaid: 'Unpaid / অপরিশোধিত', partial: 'Partial / আংশিক', paid: 'Paid / পরিশোধিত',
      not_assigned: 'Not assigned / বরাদ্দ হয়নি', not_arrived: 'Not checked in / চেক-ইন হয়নি', present: 'Present / উপস্থিত', awaiting_arrival: 'Awaiting arrival / উপস্থিতির অপেক্ষায়',
      waiting_nursing: 'Waiting for nursing assessment / নার্সিং মূল্যায়নের অপেক্ষায়', waiting: 'Ready for doctor / ডাক্তারের জন্য প্রস্তুত', billing_hold: 'Billing pending / বিলিং বাকি'};
    return labels[value] || value.replaceAll('_', ' ');
  }
  bill(): void {
    if (this.portal) {
      this.close();
      void this.router.navigate(['/portal'], {queryParams: {tab: 'billing', appointmentReference: this.data?.appointment_number}});
      return;
    }
    if (this.busy || !this.canBill) return;
    this.busy = true; this.error = '';
    this.request = this.api.handover(this.appointmentId).subscribe({next: target => {
      this.busy = false; this.close();
      void this.router.navigate([target.invoice_id ? '/billing/list' : '/billing/create'], {queryParams: target.invoice_id ? {invoiceId: target.invoice_id} : {patientId: target.patient_id, opdVisitId: target.visit_id, appointmentId: this.appointmentId}});
    }, error: error => {
      this.busy = false;
      this.error = error.error?.error?.message || 'Billing handover failed. Retry / আবার চেষ্টা করুন।';
    }});
  }
  contact(): void {
    const phone = this.data?.hospital_phone;
    if (phone && /^[+\d\s()-]+$/.test(phone)) window.location.href = 'tel:' + phone.replace(/[^+\d]/g, '');
    else this.help = 'Please contact the hospital Information Desk. A telephone number has not been configured. / হাসপাতালের তথ্যকেন্দ্রে যোগাযোগ করুন। ফোন নম্বর সেট করা নেই।';
  }
  viewAppointments(): void {
    this.close();
    if (this.portal) void this.router.navigate(['/portal'], {queryParams: {tab: 'appointments'}});
    else void this.router.navigate(['/appointments'], {queryParams: {appointmentId: this.appointmentId}});
  }
  nursing(): void { this.close(); void this.router.navigate(['/opd/nursing']); }
  assess(): void {
    const vitals = Object.entries(this.vitalFields).filter(([, value]) => value.trim()).map(([key, value]) => `${key}: ${value}`).join(' | ');
    if (!this.canAssess || this.busy || vitals.length < 3) return;
    this.busy = true;
    this.request = this.api.assess(this.appointmentId, vitals, this.clinicalFields.current_problem, this.clinicalFields.history, this.clinicalFields.allergy).subscribe({next: data => { this.data = data; this.busy = false; }, error: error => { this.busy = false; this.error = error.error?.error?.message || 'Assessment was not saved.'; }});
  }
  private documentHtml(receipt = false): string {
    const d = this.data!;
    const escape = (text: unknown) => String(text ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]!));
    const content = this.dialog.nativeElement.querySelector('.slip-content')?.innerHTML || '';
    return `<!doctype html><html><head><meta charset="utf-8"><title>${escape(receipt ? d.receipt_references.join(', ') : d.appointment_number)}</title><style>
      @page{size:A4;margin:12mm}body{font:14px/1.5 'Nirmala UI','Noto Sans Bengali',Arial,sans-serif;color:#172c3b;max-width:760px;margin:auto}h2{font-size:20px}dl{display:grid;grid-template-columns:1fr 1fr;gap:6px}dt{font-weight:bold}dd{margin:0}p{margin:8px 0}svg{max-width:100%;height:85px}.serial{font-size:24px;font-weight:bold}.bilingual{border:1px solid #aac6cd;padding:10px;margin:12px 0}.statuses{display:flex;gap:10px;flex-wrap:wrap}.status{padding:4px}button,textarea{display:none}</style></head><body>${receipt ? '<h2>Payment receipt / পেমেন্ট রসিদ</h2><p>' + escape(d.receipt_references.join(', ')) + '</p>' : ''}${content}</body></html>`;
  }
  download(receipt = false): void {
    if (!this.data || receipt && !this.data.receipt_references.length) return;
    const url = URL.createObjectURL(new Blob([this.documentHtml(receipt)], {type: 'text/html;charset=utf-8'}));
    const a = document.createElement('a'); a.href = url; a.download = `${receipt ? 'receipt' : this.confirmedSerial ? 'serial' : 'appointment'}-${this.data.appointment_number}.html`; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  print(): void {
    if (!this.data) return;
    const popup = window.open('', '_blank', 'width=850,height=900');
    if (!popup) { this.error = 'Allow pop-ups to print / প্রিন্ট করতে পপ-আপ অনুমতি দিন।'; return; }
    popup.document.write(this.documentHtml()); popup.document.close();
    void popup.document.fonts.ready.then(() => { popup.focus(); popup.print(); });
  }
}
