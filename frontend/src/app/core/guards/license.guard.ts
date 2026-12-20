import { runtimeConfig } from '../config/runtime-config';
import { inject } from '@angular/core';
import { CanActivateChildFn, Router, RouteReuseStrategy } from '@angular/router';
import { of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { TabRouteReuseStrategy } from '../services/tab-route-reuse.strategy';
import { ApiCacheService } from '../services/api-cache.service';
import { LicensingService, licensedRoute } from '../services/licensing.service';

export const licenseGuard: CanActivateChildFn = (_route, state) => {
  const router = inject(Router);
  const licensing = inject(LicensingService);
  if (state.url.split('?')[0] === '/laboratory/lis-simulator' && runtimeConfig.lisIntegrationEnabled === false) return router.createUrlTree(['/laboratory']);
  const reuse = inject(RouteReuseStrategy);
  const cache = inject(ApiCacheService);
  const denied = () => {
    if (reuse instanceof TabRouteReuseStrategy) reuse.clear();
    cache.clearAll();
    return router.createUrlTree(['/subscription']);
  };
  if (['/profile', '/subscription', '/'].includes(state.url.split('?')[0])) return true;
  return licensing.access().pipe(
    map(access => licensedRoute(state.url, new Set(access.modules)) ? true : denied()),
    catchError(() => of(denied()))
  );
};
