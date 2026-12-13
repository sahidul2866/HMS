import { Injectable } from '@angular/core';
import { Observable, catchError, of, throwError } from 'rxjs';

import { ApiBaseService } from './api-base.service';
import { ApiCacheService } from './api-cache.service';
import { LicensingService } from './licensing.service';
import { User } from '../models/auth.models';
import { inject } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class CurrentUserService extends ApiBaseService {
  private readonly cache = inject(ApiCacheService);
  private readonly licensing = inject(LicensingService);
  private currentUser$?: Observable<User>;

  getCurrentUser(): Observable<User> {
    return this.currentUser$ ?? this.cache.get('auth:me', () =>
      this.http.get<User>(this.url('/auth/me')).pipe(
        catchError((error) => {
          if (error?.status !== 401) {
            return throwError(() => error);
          }
          return this.licensing.patientAuthFallback(error, () => this.http.get<User>(this.url('/patient-auth/me')));
        })
      )
    );
  }

  setCachedUser(user: User): void {
    this.cache.clear('auth:me');
    this.currentUser$ = of(user);
  }

  clearCache(): void {
    this.currentUser$ = undefined;
    this.cache.clear('auth:me');
  }
}
