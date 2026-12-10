import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { SessionService } from '../services/session.service';

export const authGuard: CanActivateFn = () => {
  const sessionService = inject(SessionService);
  const router = inject(Router);

  if (!sessionService.snapshot.initialized) {
    return false;
  }

  const { authenticated, user } = sessionService.snapshot;
  return authenticated && !user?.must_reset_password ? true : router.createUrlTree(['/auth/login']);
};

export const loginGuard: CanActivateFn = () => {
  const landingRoute = inject(SessionService).getLandingRoute();
  return landingRoute === '/auth/login' ? true : inject(Router).parseUrl(landingRoute);
};

