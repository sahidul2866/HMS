import { Injectable, inject } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { ApiCacheService } from '../../../core/services/api-cache.service';
import { ApiBaseService } from '../../../core/services/api-base.service';
import { DataSyncService } from '../../../core/services/data-sync.service';
import { AdminUser, CreateDepartmentPayload, CreateDoctorCategoryPayload, CreateDoctorRoomPayload, CreatePatientPortalAccountPayload, CreateUserPayload, DepartmentOption, DoctorCategoryOption, DoctorRoomOption, EffectiveAccess, ScopeAssignment, ScopeAssignmentPayload, UpdateUserOPDSettingsPayload } from '../models/admin.models';

@Injectable({ providedIn: 'root' })
export class AdminUserService extends ApiBaseService {
  private readonly cache = inject(ApiCacheService);
  private readonly dataSync = inject(DataSyncService);

  list(): Observable<AdminUser[]> {
    return this.cache.get('admin:users', () => this.http.get<AdminUser[]>(this.url('/admin/users')));
  }

  listDoctors(): Observable<AdminUser[]> {
    return this.cache.get('admin:doctors', () => this.http.get<AdminUser[]>(this.url('/users/doctors')));
  }

  listDepartments(forceRefresh = false): Observable<DepartmentOption[]> {
    if (forceRefresh) {
      this.cache.clear('admin:departments');
    }
    return this.cache.get('admin:departments', () => this.http.get<DepartmentOption[]>(this.url('/departments')));
  }

  createDepartment(payload: CreateDepartmentPayload): Observable<DepartmentOption> {
    return this.http.post<DepartmentOption>(this.url('/departments'), payload).pipe(tap(() => this.clearCache()));
  }

  listDoctorCategories(forceRefresh = false): Observable<DoctorCategoryOption[]> {
    if (forceRefresh) this.cache.clear('admin:doctor-categories');
    return this.cache.get('admin:doctor-categories', () => this.http.get<DoctorCategoryOption[]>(this.url('/departments/doctor-categories')));
  }

  createDoctorCategory(payload: CreateDoctorCategoryPayload): Observable<DoctorCategoryOption> {
    return this.http.post<DoctorCategoryOption>(this.url('/departments/doctor-categories'), payload).pipe(tap(() => this.clearCache()));
  }

  listDoctorRooms(forceRefresh = false): Observable<DoctorRoomOption[]> {
    if (forceRefresh) this.cache.clear('admin:doctor-rooms');
    return this.cache.get('admin:doctor-rooms', () => this.http.get<DoctorRoomOption[]>(this.url('/departments/doctor-rooms')));
  }

  createDoctorRoom(payload: CreateDoctorRoomPayload): Observable<DoctorRoomOption> {
    return this.http.post<DoctorRoomOption>(this.url('/departments/doctor-rooms'), payload).pipe(tap(() => this.clearCache()));
  }

  create(payload: CreateUserPayload): Observable<AdminUser> {
    return this.http.post<AdminUser>(this.url('/admin/users'), payload).pipe(
      tap((user) => {
        this.clearCache();
        this.publishUserEvent(user.id, 'User list updated.');
      })
    );
  }

  createPatientPortalAccount(payload: CreatePatientPortalAccountPayload): Observable<AdminUser> {
    return this.http.post<AdminUser>(this.url('/admin/patient-portal-accounts'), payload).pipe(
      tap((user) => {
        this.clearCache();
        this.publishUserEvent(user.id, 'Patient portal account created.');
      })
    );
  }

  updateOPDSettings(userId: string, payload: UpdateUserOPDSettingsPayload): Observable<AdminUser> {
    return this.http.put<AdminUser>(this.url(`/admin/users/${userId}/opd-settings`), payload).pipe(
      tap((user) => {
        this.clearCache();
        this.publishUserEvent(user.id, 'Doctor settings updated.');
      })
    );
  }

  effectiveAccess(userId: string): Observable<EffectiveAccess> {
    return this.http.get<EffectiveAccess>(this.url(`/admin/users/${userId}/effective-access`));
  }

  listUserScopes(userId: string): Observable<ScopeAssignment[]> {
    return this.http.get<ScopeAssignment[]>(this.url('/admin/scopes/users'), { params: { user_id: userId } });
  }

  createUserScope(payload: ScopeAssignmentPayload): Observable<ScopeAssignment> {
    return this.http.post<ScopeAssignment>(this.url('/admin/scopes/users'), payload).pipe(tap(() => this.clearCache()));
  }

  clearCache(): void {
    this.cache.clearPrefix('admin:');
    this.cache.clearPrefix('users:doctors');
  }

  private publishUserEvent(userId: string | null, message: string): void {
    this.dataSync.publish({
      name: 'user.permission.updated',
      entityType: 'user',
      entityId: userId,
      modules: ['admin', 'appointments', 'opd', 'ipd', 'er', 'billing', 'dashboard'],
      cachePrefixes: ['admin:', 'users:', 'appointments:', 'opd:', 'ipd:', 'er:', 'billing:', 'dashboard:'],
      message,
    });
  }
}
