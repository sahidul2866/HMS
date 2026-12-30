import { DatePipe, UpperCasePipe } from '@angular/common';
import { Component, Input } from '@angular/core';

interface DiagnosticQueueLine {
  priority?: string;
  tentative_report_at?: string | null;
  status: string;
  visit_date: string;
}

/** Highest priority first, then newest visit, unless the user selects another sort. */
export function prioritySortKey(item: DiagnosticQueueLine): string {
  const finished = ['completed', 'verified', 'cancelled', 'report_completed'].includes(item.status);
  const rank = finished ? 0 : item.priority === 'stat' ? 3 : item.priority === 'urgent' ? 2 : 1;
  return rank + '-' + item.visit_date;
}

@Component({
  standalone: true,
  selector: 'app-diagnostic-priority',
  imports: [DatePipe, UpperCasePipe],
  template: `
    @if (item.priority === 'urgent' || item.priority === 'stat') {
      <b [class.stat]="item.priority === 'stat'">{{ item.priority | uppercase }}</b>
    }
    @if (item.tentative_report_at) {
      <span>Report due {{ item.tentative_report_at | date:'dd MMM, h:mm a' }}</span>
    }
  `,
  styles: [`
    :host { display: inline-flex; align-items: center; flex-wrap: wrap; gap: .45rem; }
    :host:empty { display: none; }
    b, span { font-size: .8rem; line-height: 1.45; }
    b { padding: .18rem .55rem; border-radius: .4rem; background: #fff1d6; color: #844500; }
    b.stat { background: #a51930; color: #fff; }
    span { font-weight: 600; color: #39576d; }
  `],
})
export class DiagnosticPriorityComponent {
  @Input({ required: true }) item!: DiagnosticQueueLine;
}
