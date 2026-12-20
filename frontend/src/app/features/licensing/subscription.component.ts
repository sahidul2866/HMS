import { CommonModule } from '@angular/common';
import { Component, inject, ChangeDetectionStrategy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HospitalSubscription, LicensingService } from '../../core/services/licensing.service';
import { SessionService } from '../../core/services/session.service';

@Component({
  standalone: true,
  imports: [CommonModule, FormsModule],
  template: `
    <section class="page-card subscription">
      <h1>Hospital subscription</h1>
      @if (error) { <p role="alert" class="error">{{error}}</p> }
      @if (subscription; as s) {
        <h2>{{s.hospital_name}}</h2>
        <p>Subscription status: <strong>{{s.status}}</strong></p>
        @if (s.hospital_id) { <p>Hospital ID: <code>{{s.hospital_id}}</code></p> }
        @if (s.expires_at) { <p>Valid until {{s.expires_at | date:'medium'}}</p> }
        @if (s.status === 'development') { <p>Development mode. Production requires an active hospital license.</p> }
        @if (s.enforced && s.status !== 'active') {
          <p>This hospital needs an active license to open its modules. Your administrator can activate a vendor-issued license below.</p>
        }
        <h3>Purchased modules</h3>
        <ul>@for (code of s.purchased_modules; track code) { <li>{{name(code)}}</li> } @empty { <li>No purchased modules recorded.</li> }</ul>
        <h3>Included features</h3>
        <ul class="modules">@for (code of s.included_modules; track code) { <li>{{name(code)}}</li> }</ul>
        @if (canActivate) {
          <form class="no-smart-input" (ngSubmit)="activate()">
            <h3>Activate or renew</h3>
            <p>Request a license from your vendor using this hospital ID and your preferred modules.</p>
            <label for="license-token">Vendor-issued license</label>
            <textarea id="license-token" name="token" [(ngModel)]="token" rows="5" autocomplete="off" aria-required="true"></textarea>
            <button class="primary-btn" [disabled]="busy || !token.trim()">{{busy ? 'Verifying…' : 'Activate license'}}</button>
          </form>
        }
        @if (message) { <p role="status">{{message}}</p><button class="secondary-btn" type="button" (click)="refresh()">Refresh application</button> }
      } @else { <p>Loading hospital subscription…</p> }
    </section>`,
  changeDetection: ChangeDetectionStrategy.Eager,
  styles: [`:host{display:block;padding:1.5rem}.subscription{max-width:960px;margin:auto;padding:2rem}textarea{display:block;width:100%;margin:.5rem 0 1rem;font-family:monospace}form{border-top:1px solid #ddd;margin-top:2rem;padding-top:1rem}.modules{columns:2}.error{color:#a41919}code{overflow-wrap:anywhere}@media(max-width:650px){.modules{columns:1}}`]
})
export class SubscriptionComponent {
  private readonly licensing = inject(LicensingService);
  private readonly session = inject(SessionService);
  subscription: HospitalSubscription | null = null;
  catalog: Array<{code: string; name: string}> = [];
  token = ''; busy = false; error = ''; message = '';
  get canActivate() { return this.session.hasPermission('settings.configuration.manage'); }
  constructor() {
    this.licensing.catalog().subscribe({next: data => this.catalog = data});
    this.licensing.status().subscribe({next: data => this.subscription = data, error: () => this.error = 'Could not load the subscription. Try again.'});
  }
  name(code: string) { return this.catalog.find(item => item.code === code)?.name || code; }
  refresh() { window.location.reload(); }
  activate() {
    if (!this.token.trim() || this.busy) return;
    this.busy = true; this.error = ''; this.message = '';
    this.licensing.activate(this.token.trim()).subscribe({
      next: data => { this.subscription = data; this.busy = false; this.token = ''; this.message = 'License activated. Reload the application to refresh your available permissions.'; },
      error: error => { this.busy = false; this.error = error?.error?.error?.message || error?.message || 'License could not be activated. Check the hospital ID and validity dates.'; }
    });
  }
}
