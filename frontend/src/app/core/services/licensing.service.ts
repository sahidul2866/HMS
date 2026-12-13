import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpContext } from '@angular/common/http';
import { Observable, Subject, throwError } from 'rxjs';
import { catchError, switchMap, tap } from 'rxjs/operators';
import { SKIP_ERROR_NOTIFICATION } from '../http/http-context.tokens';
import { runtimeConfig } from '../config/runtime-config';

export interface HospitalSubscription {
  enforced: boolean;
  hospital_id: string | null;
  hospital_name: string;
  status: string;
  license_id: string | null;
  purchased_modules: string[];
  included_modules: string[];
  starts_at: string | null;
  expires_at: string | null;
}

export const routeModules: Array<[string, string]> = [
  ['/opd/nursing', 'M07'], ['/appointments', 'M05'], ['/patients', 'M03'],
  ['/opd', 'M08'], ['/queue', 'M06'], ['/billing', 'M10'], ['/accounting', 'M12'],
  ['/laboratory', 'M16'], ['/sample-collection', 'M15'], ['/radiology', 'M18'],
  ['/report-delivery', 'M18'], ['/info-desk', 'M04'], ['/partner-programs', 'M28'],
  ['/pharmacy', 'M19'], ['/portal', 'M20'], ['/telemedicine', 'M21'], ['/er', 'M22'],
  ['/ipd', 'M29'], ['/ot', 'M35'], ['/blood-bank', 'M36'], ['/catering', 'M38'],
  ['/transport', 'M40'], ['/inventory', 'M43'], ['/hr', 'M46'], ['/reporting', 'M49'],
  ['/diagnostics', 'M16'], ['/information-desk', 'M04'], ['/notifications', 'M01'],
  ['/manual', 'M01'], ['/keyboard', 'M01'], ['/scanner', 'M14'], ['/ai', 'M14'],
  ['/dashboard', 'M13'], ['/configuration', 'M01'], ['/admin', 'M01'],
];

export function licensedRoute(path: string, modules: Set<string>): boolean {
  const clean = path.split(/[?#]/)[0].replace(/\/$/, '');
  if (['/profile', '/subscription', ''].includes(clean)) return true;
  const match = routeModules.find(([prefix]) => clean === prefix || clean.startsWith(`${prefix}/`));
  if (clean === '/diagnostics' || clean.startsWith('/diagnostics/')) return modules.has('M16') || modules.has('M18');
  if (clean === '/report-delivery' || clean.startsWith('/report-delivery/')) return modules.has('M16') || modules.has('M18');
  return !!match && modules.has(match[1]);
}

@Injectable({ providedIn: 'root' })
export class LicensingService {
  private readonly http = inject(HttpClient);
  private readonly url = `${runtimeConfig.apiBaseUrl}/licensing`;
  readonly changed = new Subject<void>();
  private options() { return { context: new HttpContext().set(SKIP_ERROR_NOTIFICATION, true) }; }
  access() { return this.http.get<{ modules: string[] }>(`${this.url}/access`, this.options()); }
  patientAuthFallback<T>(originalError: unknown, request: () => Observable<T>): Observable<T> {
    return this.access().pipe(
      catchError(() => throwError(() => originalError)),
      switchMap(access => access.modules.includes('M20') ? request() : throwError(() => originalError))
    );
  }
  status() { return this.http.get<HospitalSubscription>(`${this.url}/status`, this.options()); }
  catalog() { return this.http.get<Array<{code: string; name: string; available: boolean}>>(`${this.url}/catalog`, this.options()); }
  activate(token: string) {
    return this.http.post<HospitalSubscription>(`${this.url}/activate`, { token }, this.options()).pipe(tap(() => this.changed.next()));
  }
}
