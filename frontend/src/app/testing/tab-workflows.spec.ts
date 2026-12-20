import { Component, ChangeDetectionStrategy } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { NavigationEnd, provideRouter, Router, RouterOutlet, RouteReuseStrategy } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { Subject } from 'rxjs';
import { User } from '../core/models/auth.models';
import { SessionService } from '../core/services/session.service';
import { TabService } from '../core/services/tab.service';
import { TabRouteReuseStrategy } from '../core/services/tab-route-reuse.strategy';

describe('connected module navigation',()=>{
 it('keeps the requested route and earlier work after more than eight pages',()=>{
  sessionStorage.removeItem('hms.tabs');
  const events=new Subject<NavigationEnd>(),navigate=jasmine.createSpy('navigateByUrl');
  const evict=jasmine.createSpy('evict');
  TestBed.configureTestingModule({providers:[TabService,{provide:Router,useValue:{events,routerState:{snapshot:{root:{data:{tabLabel:'Workflow'},firstChild:null}}},navigateByUrl:navigate}},{provide:TabRouteReuseStrategy,useValue:{evict,clear:()=>{}}}]});
  const service=TestBed.inject(TabService);
  const paths=['dashboard','blood-bank/donors','blood-bank/screening','blood-bank/collection','blood-bank/testing','blood-bank/components','blood-bank/requests','blood-bank/crossmatch','blood-bank/issue','blood-bank/transfusion'];
  paths.forEach((path,index)=>events.next(new NavigationEnd(index,'/'+path,'/'+path)));
  expect(service.activePath()).toBe('/blood-bank/transfusion');expect(service.tabs().length).toBe(10);expect(navigate).not.toHaveBeenCalled();expect(evict).not.toHaveBeenCalled();
  service.clear();
 });
});

@Component({ standalone: true, imports: [RouterOutlet], changeDetection: ChangeDetectionStrategy.Eager,
 template: '<router-outlet />' })
class WorkspaceLayout {}

@Component({ standalone: true, changeDetection: ChangeDetectionStrategy.Eager,
 template: '<input aria-label="Draft">' })
class WorkspacePage {}

@Component({ standalone: true, changeDetection: ChangeDetectionStrategy.Eager,
 template: 'Sign in' })
class SignInPage {}

describe('workspace tab reuse', () => {
  let session: SessionService;
  let strategy: TabRouteReuseStrategy;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [
      provideRouter([
        { path: 'auth/login', component: SignInPage },
        { path: '', component: WorkspaceLayout, children: [
          { path: 'dashboard', component: WorkspacePage },
          { path: 'patients', component: WorkspacePage },
        ] },
      ]),
      TabRouteReuseStrategy,
      { provide: RouteReuseStrategy, useExisting: TabRouteReuseStrategy },
    ] });
    session = TestBed.inject(SessionService);
    strategy = TestBed.inject(TabRouteReuseStrategy);
    session.setUser({ id: 'first' } as User);
  });

  it('restores the dashboard tab without treating its layout as a dashboard', async () => {
    const harness = await RouterTestingHarness.create('/dashboard');
    const draft = harness.routeNativeElement!.querySelector('input')!;
    draft.value = 'active draft';
    await harness.navigateByUrl('/patients');

    const layout = TestBed.inject(Router).routerState.snapshot.root.firstChild!;
    expect(strategy.shouldDetach(layout)).toBeFalse();
    expect(strategy.shouldAttach(layout)).toBeFalse();
    await harness.navigateByUrl('/dashboard');
    expect(harness.routeNativeElement!.querySelector('input')!.value).toBe('active draft');
  });

  it('discards both active and background tabs when the session ends', async () => {
    const harness = await RouterTestingHarness.create('/dashboard');
    harness.routeNativeElement!.querySelector('input')!.value = 'first dashboard';
    await harness.navigateByUrl('/patients');
    harness.routeNativeElement!.querySelector('input')!.value = 'first patient';

    session.clear();
    strategy.clear();
    await harness.navigateByUrl('/auth/login', SignInPage);
    session.setUser({ id: 'second' } as User);

    await harness.navigateByUrl('/dashboard', WorkspaceLayout);
    expect(harness.routeNativeElement!.querySelector('input')!.value).toBe('');
    await harness.navigateByUrl('/patients', WorkspaceLayout);
    expect(harness.routeNativeElement!.querySelector('input')!.value).toBe('');
  });
});
