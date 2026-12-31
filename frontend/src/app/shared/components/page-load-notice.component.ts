import { DOCUMENT } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, NavigationError, Router } from '@angular/router';

// A tab left open during deployment can still reference a retired lazy bundle.
// Let the user finish unsaved work before reloading the application.
@Component({
  selector: 'app-page-load-notice',
  standalone: true,
  template: `
    @if (failedRoute()) {
      <aside role="alert">
        <div>
          <strong>Could not open this page</strong>
          <p>Check your connection and save any open work before reloading.</p>
        </div>
        <button type="button" class="primary-btn" (click)="reloadPage()">Reload page</button>
        <button type="button" class="secondary-btn" (click)="failedRoute.set(null)">Dismiss</button>
      </aside>
    }
  `,
  styles: [`
    aside { position:fixed; z-index:10000; top:1rem; left:50%; transform:translateX(-50%);
      display:flex; align-items:center; flex-wrap:wrap; gap:.75rem; padding:1rem;
      width:min(44rem, calc(100% - 2rem)); box-sizing:border-box; border:1px solid var(--border);
      color:var(--text); background:var(--surface, white); border-radius:12px;
      box-shadow:0 8px 30px rgb(15 23 42 / 20%); }
    aside div { flex:1 1 18rem; }
    p { margin:.25rem 0 0; font-size:.9rem; }
  `],
})
export class PageLoadNoticeComponent {
  private readonly document = inject(DOCUMENT);
  readonly failedRoute = signal<string | null>(null);

  constructor() {
    inject(Router).events.pipe(takeUntilDestroyed()).subscribe(event => {
      if (event instanceof NavigationEnd) this.failedRoute.set(null);
      if (event instanceof NavigationError) {
        const message = String(event.error?.message ?? event.error);
        const moduleFailed = /failed to fetch dynamically imported module|error loading dynamically imported module|importing a module script failed|loading chunk .* failed/i.test(message);
        this.failedRoute.set(moduleFailed ? event.url : null);
      }
    });
  }

  reloadPage(): void {
    const route = this.failedRoute();
    const win = this.document.defaultView;
    if (!win || !route) return;
    // HashLocationStrategy uses the fragment for the requested page. Reloading
    // makes the browser fetch a fresh document without replaying a submission.
    win.history.replaceState(null, '', '#' + route);
    win.location.reload();
  }
}
