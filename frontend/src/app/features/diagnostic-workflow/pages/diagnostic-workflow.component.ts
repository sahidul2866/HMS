import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';

import { NotificationService } from '../../../core/services/notification.service';
import { printInvestigationStickers } from '../../../shared/utils/investigation-sticker-printer';
import { DiagnosticWorkflowService } from '../services/diagnostic-workflow.service';
import { ReportDelivery, SampleCollectionItem, SampleCollectionLookup, SampleCollectionStats } from '../models/diagnostic-workflow.models';
import { printLaboratoryReport } from '../../../shared/utils/laboratory-report-printer';
import { printRadiologyReport } from '../../../shared/utils/radiology-report-printer';

type CollectionForm = { specimenType: string; containerType: string; collectionSite: string; fastingStatus: 'before_fasting' | 'after_fasting' | 'random' | 'unknown'; patientOrigin: 'ipd' | 'opd' | 'ward' | 'cabin' | 'external_walk_in'; wardCabin: string; collectionPhase: string; phaseIntervalMinutes: number | null; scheduledCollectionAt: string; destination: string; note: string; repeatReason: string };

@Component({
  selector: 'app-diagnostic-workflow',
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <section class="workspace-shell">
      <section class="page-card module-hero"><div class="hero-row"><div>
        <div class="hero-kicker">M15 · Sample Collection &amp; Labeling</div>
        <h1 class="page-title">{{ tab === 'samples' ? 'Sample Collection' : 'Report Delivery' }}</h1>
        <p class="page-subtitle">{{ tab === 'samples' ? 'Identify the patient, verify every ordered test, collect each specimen, print the label and hand it over with a traceable event.' : 'Release only cleared reports and record the handover.' }}</p>
      </div></div></section>

      @if (tab === 'samples') { <section class="page-card soft-panel"><div class="panel-head"><div><h2 class="section-title">Collection dashboard</h2><div class="section-copy">Real-time collection throughput for the current branch. Select a card to open its detailed table.</div></div><button class="secondary-btn" type="button" (click)="loadSampleStats()">Refresh metrics</button></div><div class="stats-grid"><button class="metric-card metric-card--clickable metric-card--blue" type="button" (click)="showStatus('today')"><div class="metric-card__head"><span class="metric-card__tag">COLLECTION</span><span class="metric-card__badge">TODAY</span></div><strong>{{ sampleStats.total_daily_collections }}</strong><span>Collected today</span><small>Open today’s collection details</small><i></i></button><button class="metric-card metric-card--clickable metric-card--orange" type="button" (click)="showStatus('pending')"><div class="metric-card__head"><span class="metric-card__tag">QUEUE</span><span class="metric-card__badge">ACTION</span></div><strong>{{ sampleStats.pending_orders }}</strong><span>Pending orders</span><small>Open pending and repeat items</small><i></i></button><button class="metric-card metric-card--clickable metric-card--green" type="button" (click)="showStatus('collected')"><div class="metric-card__head"><span class="metric-card__tag">HANDOVER</span><span class="metric-card__badge">LIVE</span></div><strong>{{ sampleStats.collected }}</strong><span>Awaiting handover</span><small>Open collected samples</small><i></i></button><button class="metric-card metric-card--clickable metric-card--teal" type="button" (click)="showStatus('received')"><div class="metric-card__head"><span class="metric-card__tag">LAB</span><span class="metric-card__badge">RECEIVED</span></div><strong>{{ sampleStats.received }}</strong><span>Received by laboratory</span><small>Open received samples</small><i></i></button></div></section> }

      @if (tab === 'samples') {
        <section class="page-card soft-panel collection-search">
          <div class="panel-head"><div><h2 class="section-title">Patient / order lookup</h2><div class="section-copy">Use a handheld barcode scanner, sample barcode, patient number, patient ID, mobile number or laboratory order number. Scanner input works by typing into the field and pressing Enter.</div></div></div>
          <form class="lookup-form" (ngSubmit)="lookupSamples()">
            <label class="field lookup-field"><span>Scan barcode or type lookup value</span><input [(ngModel)]="lookupQuery" name="sampleLookup" required autofocus autocomplete="off" placeholder="Scan barcode, patient no., ID, mobile or order no." /></label>
            <button class="primary-btn" type="submit" [disabled]="loading || !lookupQuery.trim()">Find patient and tests</button>
            <button class="secondary-btn" type="button" (click)="clearLookup()" [disabled]="!selectedPatient">Clear</button>
          </form>
          @if (lookupError) { <p class="error-note" role="alert">{{ lookupError }}</p> }
        </section>

        @if (selectedPatient) {
          <section class="page-card patient-banner"><div><div class="hero-kicker">Verified patient</div><h2 class="section-title">{{ selectedPatient.patient_name }}</h2><div class="section-copy">{{ selectedPatient.patient_number }} · {{ selectedPatient.mobile || 'No mobile recorded' }}</div></div><div class="patient-banner__meta"><span class="pill">{{ selectedPatient.items.length }} test(s)</span><span class="pill">Collection desk</span></div></section>
        }

        <section class="page-card soft-panel">
          <div class="panel-head"><div><h2 class="section-title">{{ selectedPatient ? 'Ordered tests for this patient' : 'Collection queue' }}</h2><div class="section-copy">{{ statusFilter ? 'Filtered detail view: ' + statusFilter : 'Each row represents one physical specimen.' }} Confirm the specimen, container and collection conditions before printing.</div></div><div class="panel-actions"><button class="secondary-btn" type="button" (click)="clearStatusFilter()" [disabled]="!statusFilter">Show all</button><button class="secondary-btn" type="button" (click)="loadSamples()">Refresh queue</button></div></div>
          @if (loading) { <p role="status" aria-busy="true">Loading collection worklist...</p> }
          @else if (!visibleSamples.length) { <div class="empty-state">{{ selectedPatient ? 'No active laboratory test is available for this patient.' : 'No pending laboratory samples.' }}</div> }
          @else {
            <div class="table-wrap"><table><thead><tr><th>Patient / order</th><th>Test</th><th>Specimen</th><th>Container / conditions</th><th>Status</th><th>Actions</th></tr></thead><tbody>
              @for (item of visibleSamples; track item.id) {
                <tr [class.row--attention]="item.status === 'pending' || item.status === 'rejected'"><td><strong>{{ item.patient_name }}</strong><small>{{ item.patient_number }} · {{ item.order_number }}</small><small>{{ item.source_type === 'legacy_opd' ? 'OPD investigation' : 'Laboratory order' }}</small></td><td><strong>{{ item.test_name }}</strong><small>{{ item.destination || 'Destination not assigned' }}</small></td><td><select [(ngModel)]="collectionForms[item.id].specimenType" [name]="'specimen-' + item.id"><option value="Serum">Serum</option><option value="EDTA">EDTA blood</option><option value="Fluoride">Fluoride plasma</option><option value="Citrate">Citrate plasma</option><option value="Whole blood">Whole blood</option><option value="Urine">Urine</option><option value="Stool">Stool</option><option value="Swab">Swab</option><option value="Microbiology">Microbiology specimen</option><option value="Other">Other</option></select></td><td><select [(ngModel)]="collectionForms[item.id].containerType" [name]="'container-' + item.id"><option value="">Container</option><option value="Plain tube">Plain tube</option><option value="EDTA tube">EDTA tube</option><option value="Fluoride tube">Fluoride tube</option><option value="Citrate tube">Citrate tube</option><option value="Urine container">Urine container</option><option value="Sterile container">Sterile container</option><option value="Swab transport medium">Swab transport medium</option></select><select [(ngModel)]="collectionForms[item.id].fastingStatus" [name]="'fasting-' + item.id"><option value="unknown">Not recorded</option><option value="before_fasting">Before fasting</option><option value="after_fasting">After fasting</option><option value="random">Random</option></select><select [(ngModel)]="collectionForms[item.id].patientOrigin" [name]="'origin-' + item.id"><option value="opd">OPD</option><option value="ipd">IPD</option><option value="ward">Ward</option><option value="cabin">Cabin</option><option value="external_walk_in">External walk-in</option></select><input [(ngModel)]="collectionForms[item.id].wardCabin" [name]="'ward-cabin-' + item.id" placeholder="Ward / cabin" /><input [(ngModel)]="collectionForms[item.id].collectionPhase" [name]="'phase-' + item.id" placeholder="Phase (e.g. 2-hour)" /><input type="number" [(ngModel)]="collectionForms[item.id].phaseIntervalMinutes" [name]="'phase-minutes-' + item.id" placeholder="Minutes" min="0" /><input type="datetime-local" [(ngModel)]="collectionForms[item.id].scheduledCollectionAt" [name]="'schedule-' + item.id" /><input [(ngModel)]="collectionForms[item.id].collectionSite" [name]="'site-' + item.id" placeholder="Collection site" /></td><td><span class="pill" [class.pill--warning]="item.status === 'pending' || item.status === 'rejected'">{{ statusLabel(item.status) }}</span><small>{{ item.sample_barcode || 'No label yet' }}</small>@if (item.repeat_reason) { <small>Reason: {{ item.repeat_reason }}</small> }</td><td class="actions-cell">@if (item.can_collect || item.status === 'pending' || item.status === 'rejected') { <button class="primary-btn" type="button" (click)="collect(item)">{{ item.status === 'rejected' ? 'Collect repeat' : 'Collect & print' }}</button> } @if (item.can_reprint) { <button class="secondary-btn" type="button" (click)="printLabel(item)">Reprint label</button> } @if (item.can_handover) { <button class="secondary-btn" type="button" (click)="updateSample(item, 'handover')">Mark handed over</button> } @if (item.status === 'handed_over') { <button class="secondary-btn" type="button" (click)="updateSample(item, 'receive')">Mark received</button> } @if (item.status === 'collected' || item.status === 'handed_over' || item.status === 'received') { <input [(ngModel)]="collectionForms[item.id].repeatReason" [name]="'reason-' + item.id" placeholder="Repeat/reject reason" /><button class="danger-btn" type="button" (click)="rejectSample(item)">Reject / repeat</button> }</td></tr>
              }
            </tbody></table></div>
          }
        </section>
      } @else {
        <section class="page-card soft-panel"><div class="panel-head"><div><h2 class="section-title">Delivery dashboard</h2><div class="section-copy">Live report-release status for the current branch. Select a card before scanning a patient.</div></div><button class="secondary-btn" type="button" (click)="loadDeliveryStats()">Refresh metrics</button></div><div class="stats-grid"><button class="metric-card metric-card--clickable metric-card--blue" type="button" (click)="showDeliveryStatus('ready')"><div class="metric-card__head"><span class="metric-card__tag">READY</span><span class="metric-card__badge">PRINT</span></div><strong>{{ deliveryStats.ready_reports }}</strong><span>Ready reports</span><small>Show ready reports after lookup</small><i></i></button><button class="metric-card metric-card--clickable metric-card--orange" type="button" (click)="showDeliveryStatus('payment_due')"><div class="metric-card__head"><span class="metric-card__tag">BILLING</span><span class="metric-card__badge">DUE</span></div><strong>{{ deliveryStats.payment_due_reports }}</strong><span>Payment due</span><small>Reports locked until payment</small><i></i></button><button class="metric-card metric-card--clickable metric-card--teal" type="button" (click)="showDeliveryStatus('pending')"><div class="metric-card__head"><span class="metric-card__tag">PENDING</span><span class="metric-card__badge">TAT</span></div><strong>{{ deliveryStats.pending_reports }}</strong><span>Pending reports</span><small>Show tentative completion status</small><i></i></button><button class="metric-card metric-card--clickable metric-card--green" type="button" (click)="showDeliveryStatus(null)"><div class="metric-card__head"><span class="metric-card__tag">DELIVERED</span><span class="metric-card__badge">TODAY</span></div><strong>{{ deliveryStats.delivered_today }}</strong><span>Delivered today</span><small>Scan a patient to view details</small><i></i></button></div></section>
        <section class="page-card soft-panel delivery-search-panel"><div class="panel-head"><div><div class="hero-kicker">Delivery Point</div><h2 class="section-title">Report delivery lookup</h2><div class="section-copy">Scan or type a patient barcode, patient number or mobile number. Due reports remain locked; pending reports show an estimated completion date.</div></div></div>
          <form class="form-grid" (ngSubmit)="lookupDelivery()"><label style="grid-column:1/-1">Scan / patient ID / mobile<input [(ngModel)]="deliveryQuery" name="deliveryQuery" required autofocus placeholder="Scan barcode or type patient number/mobile" /></label><div style="grid-column:1/-1"><button class="primary-btn" type="submit" [disabled]="loading || !deliveryQuery.trim()">Search reports</button></div></form>
          @if (deliveryLookup) { <section class="delivery-result-card"><div class="patient-banner"><div><div class="hero-kicker">Verified patient</div><h2 class="section-title">{{ deliveryLookup.patient_name }}</h2><div class="section-copy">{{ deliveryLookup.patient_number }} · {{ deliveryLookup.mobile || 'No mobile recorded' }}</div></div><div class="delivery-counts"><span class="pill pill--success">Ready: {{ deliveryCount('ready') }}</span><span class="pill pill--warning">Due: {{ deliveryCount('payment_due') }}</span><span class="pill">Pending: {{ deliveryCount('pending') }}</span></div></div><div class="table-wrap delivery-table"><table><thead><tr><th>Serial</th><th>Report</th><th>Department</th><th>Status</th><th>Expected</th><th>Action</th></tr></thead><tbody>@for (report of filteredDeliveryReports(); track report.order_id; let index = $index) { <tr><td><span class="serial-badge">{{ index + 1 }}</span></td><td><strong>{{ report.item_name }}</strong><small>{{ report.visit_number }}</small></td><td>{{ report.service_area }}</td><td><span class="pill" [class.pill--warning]="report.report_release_status !== 'ready'">{{ report.report_release_status === 'payment_due' ? 'Payment Due' : report.report_release_status === 'pending' ? 'Pending' : 'Ready' }}</span></td><td>{{ report.tentative_report_at ? (report.tentative_report_at | date:'medium') : '—' }}</td><td>@if (report.report_release_status === 'ready' && report.report_number) { <button class="primary-btn" type="button" (click)="selectDeliveryReport(report)">Print / deliver</button> } @else if (report.report_release_status === 'ready') { <span class="section-copy">Report reference pending</span> } @else { <span class="section-copy">{{ report.report_release_status === 'payment_due' ? 'Pay at Billing' : 'Await report' }}</span> }</td></tr> }</tbody></table></div></section> }
          @if (selectedDeliveryReport) { <section class="delivery-action-card"><div><div class="hero-kicker">Delivery confirmation</div><h2 class="section-title">{{ selectedDeliveryReport.item_name }}</h2><div class="section-copy">Patient and report identity were filled from the verified lookup.</div></div><form class="form-grid" (ngSubmit)="deliver()"><label>Delivered to<input [(ngModel)]="delivery.delivered_to" name="delivered_to" required /></label><label>Relation<input [(ngModel)]="delivery.receiver_relation" name="receiver_relation" /></label><label style="grid-column:1/-1">Note<textarea [(ngModel)]="delivery.note" name="note" rows="3"></textarea></label><div style="grid-column:1/-1"><button class="primary-btn" type="submit" [disabled]="saving">Record delivery</button></div></form></section> }
          @if (lastDelivery) { <p class="success-note" role="status">Delivered {{ lastDelivery.report_number }} to {{ lastDelivery.delivered_to }}.</p> }
        </section>
      }
    </section>
  `,
  changeDetection: ChangeDetectionStrategy.Eager,
  styles: [`:host{display:block}.lookup-form{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:12px;align-items:end}.lookup-field{margin:0}.patient-banner{display:flex;justify-content:space-between;gap:16px;align-items:center}.patient-banner__meta{display:flex;gap:8px;flex-wrap:wrap}.panel-actions{display:flex;gap:8px;flex-wrap:wrap}.stats-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}.metric-card--clickable{position:relative;overflow:hidden;border:1px solid var(--border);border-top:4px solid var(--accent);border-radius:var(--radius-md);padding:16px 16px 20px;background:linear-gradient(180deg,var(--surface) 0%,var(--surface-soft) 100%);text-align:left;cursor:pointer;box-shadow:var(--shadow-soft);transition:transform .15s ease,box-shadow .15s ease}.metric-card--clickable:hover,.metric-card--clickable:focus-visible{transform:translateY(-2px);box-shadow:var(--shadow-md);outline:2px solid var(--accent)}.metric-card--clickable i{position:absolute;bottom:0;left:0;right:0;height:4px;background:var(--accent);display:block}.metric-card__head{display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:12px}.metric-card__tag,.metric-card__badge{display:inline-flex;align-items:center;border-radius:999px;padding:6px 10px;font-size:.72rem;font-weight:850;letter-spacing:.02em}.metric-card__tag{background:color-mix(in srgb,var(--accent) 12%,white 88%);color:var(--accent)}.metric-card__badge{background:var(--badge-bg,#dcfce7);color:var(--badge-fg,#166534)}.metric-card--blue{--accent:#2563eb}.metric-card--orange{--accent:#f59e0b;--badge-bg:#fee2e2;--badge-fg:#b91c1c}.metric-card--green{--accent:#16a34a}.metric-card--teal{--accent:#0f766e}.stats-grid strong,.stats-grid span,.stats-grid small{display:block}.stats-grid strong{font-size:1.7rem;line-height:1.05;color:var(--ink-deep)}.stats-grid span{color:var(--ink-deep);font-weight:800;margin-top:8px}.stats-grid small{color:var(--muted);margin-top:12px}.delivery-result-card,.delivery-action-card{margin-top:16px;border:1px solid var(--border);border-radius:var(--radius-md);padding:16px;background:linear-gradient(180deg,var(--surface) 0%,var(--surface-soft) 100%)}.delivery-counts{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}.delivery-table table{min-width:980px}.serial-badge{display:inline-grid;place-items:center;width:28px;height:28px;border-radius:50%;background:var(--accent);color:#fff;font-weight:800}.table-wrap{overflow:auto}.table-wrap table{width:100%;border-collapse:collapse;min-width:1180px}.table-wrap th,.table-wrap td{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.table-wrap small{display:block;color:var(--muted);margin-top:3px}.table-wrap select,.table-wrap input{display:block;min-width:145px;margin-bottom:6px}.actions-cell{min-width:190px}.actions-cell button,.actions-cell input{margin-bottom:6px}.row--attention{background:rgba(250,204,21,.06)}.error-note{color:#b91c1c;font-weight:600}.success-note{color:var(--success,#166534);font-weight:600}.danger-btn{border:1px solid #fecaca;background:#fff1f2;color:#b91c1c;border-radius:8px;padding:8px 10px;font-weight:700}@media(max-width:900px){.lookup-form{grid-template-columns:1fr}.patient-banner{align-items:flex-start;flex-direction:column}.delivery-counts{justify-content:flex-start}.stats-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}`],
})
export class DiagnosticWorkflowComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly service = inject(DiagnosticWorkflowService);
  private readonly notifications = inject(NotificationService);
  tab: 'samples' | 'delivery' = (this.route.snapshot.data['workflowTab'] || 'samples') as 'samples' | 'delivery';
  samples: SampleCollectionItem[] = [];
  selectedPatient: SampleCollectionLookup | null = null;
  visibleSamples: SampleCollectionItem[] = [];
  collectionForms: Record<string, CollectionForm> = {};
  lookupQuery = '';
  deliveryQuery = '';
  lookupError = '';
  loading = false;
  saving = false;
  lastDelivery: ReportDelivery | null = null;
  delivery = { invoice_id: '', patient_id: '', report_number: '', report_type: 'laboratory' as 'laboratory' | 'radiology', lab_order_id: undefined as string | undefined, radiology_order_id: undefined as string | undefined, delivered_to: '', receiver_relation: '', note: '' };
  deliveryLookup: any = null;
  selectedDeliveryReport: any = null;
  deliveryFilter: 'ready' | 'payment_due' | 'pending' | null = null;
  deliveryStats = { delivered_today: 0, ready_reports: 0, payment_due_reports: 0, pending_reports: 0 };
  sampleStats: SampleCollectionStats = { total_daily_collections: 0, pending_orders: 0, collected: 0, handed_over: 0, received: 0 };
  statusFilter: 'today' | 'pending' | 'collected' | 'received' | null = null;

  constructor() { if (this.tab === 'samples') { this.loadSamples(); this.loadSampleStats(); } else this.loadDeliveryStats(); }

  loadSamples(): void {
    this.loading = true;
    this.service.listSamples().subscribe({ next: items => { this.samples = items; this.applyStatusFilter(); this.prepareForms(items); this.loading = false; }, error: () => { this.loading = false; this.notifications.error('Unable to load the sample collection queue.'); } });
  }

  loadSampleStats(): void { this.service.sampleStats().subscribe({ next: stats => this.sampleStats = stats, error: error => this.notifications.error(error?.error?.error?.message || 'Unable to load collection metrics.') }); }

  loadDeliveryStats(): void { this.service.reportDeliveryStats().subscribe({ next: stats => this.deliveryStats = stats, error: error => this.notifications.error(error?.error?.error?.message || 'Unable to load delivery metrics.') }); }

  lookupSamples(): void {
    const query = this.lookupQuery.trim();
    if (!query) return;
    this.loading = true;
    this.lookupError = '';
    this.service.lookupSamples(query).subscribe({ next: result => { this.selectedPatient = result; this.visibleSamples = result.items; this.prepareForms(result.items); this.loading = false; }, error: error => { this.selectedPatient = null; this.visibleSamples = []; this.loading = false; this.lookupError = error?.error?.error?.message || 'No patient or diagnostic order matched the lookup.'; } });
  }

  clearLookup(): void { this.selectedPatient = null; this.applyStatusFilter(); this.lookupQuery = ''; this.lookupError = ''; }

  showStatus(filter: 'today' | 'pending' | 'collected' | 'received'): void { this.statusFilter = filter; this.selectedPatient = null; this.lookupError = ''; this.applyStatusFilter(); document.querySelector('.collection-search')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }

  clearStatusFilter(): void { this.statusFilter = null; this.applyStatusFilter(); }

  private applyStatusFilter(): void { const today = new Date().toDateString(); this.visibleSamples = this.statusFilter === 'today' ? this.samples.filter(item => item.collected_at && new Date(item.collected_at).toDateString() === today) : this.statusFilter === 'pending' ? this.samples.filter(item => item.status === 'pending' || item.status === 'rejected') : this.statusFilter ? this.samples.filter(item => item.status === this.statusFilter) : this.samples; }

  collect(item: SampleCollectionItem): void {
    const form = this.collectionForms[item.id];
    this.service.collectSample({ lab_order_item_id: item.lab_order_item_id, specimen_type: form.specimenType, container_type: form.containerType || undefined, collection_site: form.collectionSite || undefined, fasting_status: form.fastingStatus, patient_origin: form.patientOrigin, ward_cabin: form.wardCabin || undefined, collection_phase: form.collectionPhase || undefined, phase_interval_minutes: form.phaseIntervalMinutes || undefined, scheduled_collection_at: form.scheduledCollectionAt ? new Date(form.scheduledCollectionAt).toISOString() : undefined, destination: form.destination || undefined, repeat_reason: form.repeatReason || undefined, note: form.note || undefined }).subscribe({ next: sample => { this.printLabel({ ...item, ...sample, specimen_type: sample.specimen_type || form.specimenType }); this.notifications.success('Sample collected and label sent to print.'); this.refreshCurrentView(); this.loadSampleStats(); }, error: error => this.notifications.error(error?.error?.error?.message || 'Sample collection failed.') });
  }

  printLabel(item: SampleCollectionItem): void {
    if (!item.sample_barcode) { this.notifications.warning('Collect the sample before printing a label.'); return; }
    printInvestigationStickers([{ module: 'SAMPLE', token: item.sample_barcode, patientNumber: item.patient_number, patientName: item.patient_name, testName: item.test_name, roomNumber: item.destination, specimenType: item.specimen_type, quantity: 1 }], `Sample Label - ${item.patient_number}`);
  }

  updateSample(item: SampleCollectionItem, action: 'handover' | 'receive'): void {
    this.service.updateSample(item.id, { action }).subscribe({ next: () => { this.notifications.success(action === 'handover' ? 'Sample marked as handed over.' : 'Sample marked as received by the laboratory.'); this.refreshCurrentView(); }, error: error => this.notifications.error(error?.error?.error?.message || 'Sample status update failed.') });
  }

  rejectSample(item: SampleCollectionItem): void {
    const reason = this.collectionForms[item.id].repeatReason.trim();
    if (!reason) { this.notifications.warning('Enter a rejection or repeat reason first.'); return; }
    this.service.updateSample(item.id, { action: 'reject', reason }).subscribe({ next: () => { this.notifications.success('Sample rejected and marked for repeat collection.'); this.refreshCurrentView(); }, error: error => this.notifications.error(error?.error?.error?.message || 'Sample rejection failed.') });
  }

  statusLabel(status: string): string { return ({ pending: 'Awaiting collection', collected: 'Collected', handed_over: 'Handed over', received: 'Received', rejected: 'Repeat required' } as Record<string, string>)[status] || status.replace('_', ' '); }

  lookupDelivery(): void { const query = this.deliveryQuery.trim(); if (!query) return; this.loading = true; this.selectedDeliveryReport = null; this.service.lookupDelivery(query).subscribe({ next: result => { this.deliveryLookup = result; this.delivery.patient_id = result.patient_id; this.loading = false; }, error: error => { this.deliveryLookup = null; this.loading = false; this.notifications.error(error?.error?.error?.message || 'Patient lookup failed.'); } }); }

  deliveryCount(status: string): number { return this.deliveryLookup?.reports?.filter((report: any) => report.report_release_status === status).length || 0; }

  showDeliveryStatus(filter: 'ready' | 'payment_due' | 'pending' | null): void { this.deliveryFilter = filter; document.querySelector('.delivery-search-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }

  filteredDeliveryReports(): any[] { return this.deliveryFilter ? (this.deliveryLookup?.reports || []).filter((report: any) => report.report_release_status === this.deliveryFilter) : (this.deliveryLookup?.reports || []); }

  selectDeliveryReport(report: any): void { this.selectedDeliveryReport = report; this.delivery.invoice_id = report.invoice_id || ''; this.delivery.report_number = report.report_number || ''; this.delivery.report_type = report.report_type || (report.service_area === 'radiology' ? 'radiology' : 'laboratory'); this.delivery.lab_order_id = report.lab_order_id || undefined; this.delivery.radiology_order_id = report.radiology_order_id || undefined; this.printReadyReport(report); }

  deliver(): void { if (this.saving) return; this.saving = true; this.service.deliverReport({ ...this.delivery, invoice_id: this.delivery.invoice_id || null }).subscribe({ next: delivery => { this.lastDelivery = delivery; this.saving = false; this.notifications.success('Report delivery recorded.'); }, error: error => { this.saving = false; this.notifications.error(error?.error?.error?.message || 'Report delivery failed.'); } }); }

  printReadyReport(report: any): void { const payload = { orderId: report.order_id, visitNumber: report.order_id.slice(0, 8).toUpperCase(), patientNumber: report.patient_number, patientName: report.patient_name, doctorName: 'Consulting Center', testName: report.item_name, resultText: report.result_text || 'Final report available.', verifiedAt: report.completed_at }; const printed = report.service_area === 'laboratory' ? printLaboratoryReport(payload) : printRadiologyReport({ ...payload, studyName: report.item_name, status: report.status, findings: payload.resultText }); if (!printed) this.notifications.warning('Unable to open print preview. Allow popups and try again.'); }

  private prepareForms(items: SampleCollectionItem[]): void { for (const item of items) { const fastingStatus = item.fasting_status === 'fasting' ? 'before_fasting' : item.fasting_status === 'non_fasting' ? 'random' : (item.fasting_status as CollectionForm['fastingStatus']) || 'unknown'; this.collectionForms[item.id] = { specimenType: item.specimen_type || 'Serum', containerType: item.container_type || '', collectionSite: item.collection_site || '', fastingStatus, patientOrigin: (item.patient_origin as CollectionForm['patientOrigin']) || 'opd', wardCabin: item.ward_cabin || '', collectionPhase: item.collection_phase || '', phaseIntervalMinutes: item.phase_interval_minutes || null, scheduledCollectionAt: item.scheduled_collection_at ? item.scheduled_collection_at.slice(0, 16) : '', destination: item.destination || '', note: '', repeatReason: item.repeat_reason || '' }; } }
  private refreshCurrentView(): void { if (this.selectedPatient) this.lookupSamples(); else this.loadSamples(); }
}
