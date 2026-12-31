import { CommonModule } from '@angular/common';
import { Component, DestroyRef, EventEmitter, Input, Output, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { SessionService } from '../../../core/services/session.service';
import { BilledTest, SampleCollectionLookup, SampleLabel } from '../models/diagnostic-workflow.models';
import { DiagnosticWorkflowService } from '../services/diagnostic-workflow.service';

@Component({
  selector: 'app-sample-labels',
  standalone: true,
  imports: [CommonModule],
  template: `
    <section class="page-card soft-panel">
      <div class="panel-head">
        <div>
          <h2 class="section-title">Billed tests &amp; stickers</h2>
          <div class="section-copy">{{ bill.invoice_number }} · {{ bill.invoice_date | date:'dd MMM yyyy, hh:mm a' }} · {{ bill.payment_status | titlecase }}</div>
        </div>
        <span class="pill">{{ bill.tests.length }} {{ bill.tests.length === 1 ? 'test' : 'tests' }} · {{ groups.length }} {{ groups.length === 1 ? 'sticker' : 'stickers' }}</span>
      </div>
      @if (bill.scanned_label) {
        <p>Showing only tests linked to sticker <strong>{{ bill.scanned_label }}</strong>.</p>
      }
      @if (groups.length) {
        <p class="section-copy">Each row prints on one sticker. Select rows to combine their codes or print a subset. Printing does not record collection.</p>
        <div class="label-list">
          @for (group of groups; track group[0].id; let i = $index) {
            <div class="label-row" [class.chosen]="selected.has(group)">
              <label>
                <input type="checkbox" [checked]="selected.has(group)" [disabled]="busy" (change)="toggle(group)" />
                <span class="index">{{ i+1 }}</span>
                <span class="tests">
                  @for (test of group; track test.id) {
                    <span>@if (test.code) { <b>{{ test.code }}</b> } {{ test.name }}</span>
                  }
                </span>
              </label>
              <small>{{ group[0].department | titlecase }}</small>
              @if (group.length > 1) {
                <button class="secondary-btn" type="button" [disabled]="busy" (click)="separate(group)">Separate</button>
              }
            </div>
          }
        </div>
        @if (session.hasPermission('laboratory.manage')) {
          <div class="label-actions">
            <button class="secondary-btn" type="button" [disabled]="busy || selected.size < 2" (click)="combine()">Combine selected</button>
            @if (selected.size) {
              <button class="secondary-btn" type="button" [disabled]="busy" (click)="selected.clear()">Clear selection</button>
              <button class="primary-btn" type="button" [disabled]="busy" (click)="prepare(true)">Preview selected ({{ selected.size }})</button>
            } @else {
              <button class="primary-btn" type="button" [disabled]="busy" (click)="prepare(false)">Preview all stickers ({{ groups.length }})</button>
            }
          </div>
        }
        @if (error) { <p role="alert">{{ error }}</p> }
      } @else { <p class="section-copy">This invoice has no active diagnostic tests.</p> }
    </section>
  `,
  styles: [`
    :host { display:block; min-width:0 }
    .panel-head { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; margin-bottom:10px }
    .label-list { margin:12px 0; border:1px solid var(--line,#d9e4ea); border-radius:12px; overflow:hidden }
    .label-row,.label-row label,.label-actions { display:flex; gap:12px; align-items:center }
    .label-row { padding:10px 14px; flex-wrap:wrap }
    .label-row + .label-row { border-top:1px solid var(--line,#d9e4ea) }
    .label-row label { cursor:pointer; flex:1 1 230px; margin:0; min-width:0 }
    .label-row.chosen { background:color-mix(in srgb,var(--accent) 9%,transparent) }
    .label-row input { width:17px; height:17px; min-height:0; margin:0; flex:none; accent-color:var(--accent) }
    .index,small { color:var(--muted); font-size:.85rem }
    .tests { display:grid; gap:5px; overflow-wrap:anywhere }
    .tests b { color:var(--primary,#086974); margin-right:6px; font-variant-numeric:tabular-nums }
    .label-actions { justify-content:flex-end; flex-wrap:wrap }
    [role=alert] { color:#b91c1c }
  `],
})
export class SampleLabelsComponent {
  private readonly service = inject(DiagnosticWorkflowService);
  private readonly destroyRef = inject(DestroyRef);
  readonly session = inject(SessionService);
  @Input({required: true}) bill!: SampleCollectionLookup;
  @Output() preview = new EventEmitter<SampleLabel[]>();
  groups: BilledTest[][] = [];
  selected = new Set<BilledTest[]>();
  busy = false;
  error = '';

  ngOnChanges(): void {
    this.groups = this.bill.scanned_label ? [this.bill.tests] : this.bill.tests.map(test => [test]);
    this.selected.clear();
    this.busy = false;
    this.error = '';
  }

  toggle(group: BilledTest[]): void {
    this.error = '';
    if (this.selected.has(group)) this.selected.delete(group);
    else this.selected.add(group);
  }

  combine(): void {
    const chosen = this.groups.filter(group => this.selected.has(group));
    if (chosen.length < 2) return;
    const tests = chosen.flat();
    if (new Set(tests.map(t => t.department)).size > 1) {
      this.error = 'Select tests from the same department for one sticker.';
      return;
    }
    this.groups = this.groups.flatMap(group => group === chosen[0] ? [tests] : this.selected.has(group) ? [] : [group]);
    this.selected.clear();
  }

  separate(group: BilledTest[]): void {
    this.groups = this.groups.flatMap(row => row === group ? group.map(test => [test]) : [row]);
    this.selected.clear();
    this.error = '';
  }

  prepare(onlySelected: boolean): void {
    const bill = this.bill;
    if (!bill.invoice_id || this.busy) return;
    const groups = this.groups.filter(row => !onlySelected || this.selected.has(row));
    this.busy = true;
    this.error = '';
    this.service.prepareLabels(bill.patient_id, bill.invoice_id, groups.map(group => group.map(t => t.id)))
      .pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
        next: labels => {
          if (bill !== this.bill) return;
          this.busy = false;
          this.preview.emit(labels);
        },
        error: err => {
          if (bill !== this.bill) return;
          this.busy = false;
          this.error = err.error?.error?.message || 'Could not prepare stickers. Refresh the invoice and try again.';
        },
      });
  }
}
