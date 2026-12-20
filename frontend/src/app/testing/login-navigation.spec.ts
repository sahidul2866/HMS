import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Component, ChangeDetectionStrategy } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';

import { runtimeConfig } from '../core/config/runtime-config';
import { authGuard, loginGuard } from '../core/guards/auth.guard';
import { User } from '../core/models/auth.models';
import { NotificationService } from '../core/services/notification.service';
import { SessionService } from '../core/services/session.service';
import { TabRouteReuseStrategy } from '../core/services/tab-route-reuse.strategy';
import { TokenStorageService } from '../core/services/token-storage.service';
import { LoginComponent } from '../features/auth/pages/login/login.component';

@Component({ standalone: true, changeDetection: ChangeDetectionStrategy.Eager,
 template: 'Workspace' })
class WorkspaceComponent {}

describe('login navigation', () => {
  const staff = { id: 'staff', effective_permissions: ['dashboard.view'] } as User;
  let harness: RouterTestingHarness;
  let http: HttpTestingController;
  let router: Router;
  let session: SessionService;
  let notices: jasmine.SpyObj<NotificationService>;
  let allowLeavingLogin: boolean;

  beforeEach(async () => {
    allowLeavingLogin = true;
    notices = jasmine.createSpyObj('NotificationService', ['success', 'warning']);
    TestBed.configureTestingModule({ providers: [
      provideHttpClient(), provideHttpClientTesting(), TabRouteReuseStrategy,
      { provide: NotificationService, useValue: notices },
      { provide: TokenStorageService, useValue: jasmine.createSpyObj('TokenStorageService', ['setTokens']) },
      provideRouter([
        { path: 'auth/login', component: LoginComponent, canActivate: [loginGuard], canDeactivate: [() => allowLeavingLogin] },
        { path: 'dashboard', component: WorkspaceComponent, canActivate: [authGuard] },
        { path: 'portal', component: WorkspaceComponent, canActivate: [authGuard] },
      ]),
    ] });
    http = TestBed.inject(HttpTestingController);
    router = TestBed.inject(Router);
    session = TestBed.inject(SessionService);
    session.setAnonymous();
    harness = await RouterTestingHarness.create();
  });

  afterEach(() => http.verify());

  function acceptLogin(component: LoginComponent, user: User): void {
    component.submit();
    http.expectOne(`${runtimeConfig.apiBaseUrl}/auth/login`).flush({
      user, tokens: { access_token: 'synthetic-access', refresh_token: 'synthetic-refresh' },
    });
  }

  it('opens the staff dashboard once and announces success after it opens', async () => {
    const login = await harness.navigateByUrl('/auth/login', LoginComponent);
    const navigate = spyOn(router, 'navigateByUrl').and.callThrough();
    acceptLogin(login, staff);
    expect(notices.success).not.toHaveBeenCalled();
    await harness.fixture.whenStable();
    expect(navigate).toHaveBeenCalledOnceWith('/dashboard', { replaceUrl: true });
    expect(router.url).toBe('/dashboard');
    expect(notices.success).toHaveBeenCalledOnceWith('Login successful.');
  });

  it('opens the portal on a login URL with a restored patient session', async () => {
    session.initialize({ ...staff, effective_permissions: ['patient.portal.view'], patient_id: 'patient' });
    await harness.navigateByUrl('/auth/login', WorkspaceComponent);
    expect(router.url).toBe('/portal');
  });

  it('keeps a temporary-password login on the reset form until the update succeeds', async () => {
    const login = await harness.navigateByUrl('/auth/login', LoginComponent);
    acceptLogin(login, { ...staff, must_reset_password: true });
    await harness.fixture.whenStable();
    expect(router.url).toBe('/auth/login');
    expect(login.resetRequired).toBeTrue();
    expect(notices.success).not.toHaveBeenCalled();

    login.resetForm.controls.new_password.setValue('updated-password');
    login.submitReset();
    http.expectOne(`${runtimeConfig.apiBaseUrl}/auth/reset-password`).flush(null);
    await harness.fixture.whenStable();
    expect(router.url).toBe('/dashboard');
    expect(notices.success).toHaveBeenCalledOnceWith('Password updated.');
  });

  it('returns a restored temporary-password session to the reset form on a protected URL', async () => {
    session.initialize({ ...staff, must_reset_password: true });
    const login = await harness.navigateByUrl('/dashboard', LoginComponent);
    expect(router.url).toBe('/auth/login');
    expect(login.resetRequired).toBeTrue();
    expect(login.resetForm.controls.current_password.value).toBe('');
  });

  it('explains a cancelled navigation without showing login success', async () => {
    const login = await harness.navigateByUrl('/auth/login', LoginComponent);
    allowLeavingLogin = false;
    acceptLogin(login, staff);
    await harness.fixture.whenStable();
    expect(notices.success).not.toHaveBeenCalled();
    expect(login.errorMessage).toContain('workspace could not open');
    expect(login.loading).toBeFalse();
    expect(router.url).toBe('/auth/login');
  });
});
