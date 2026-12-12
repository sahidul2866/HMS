import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { runtimeConfig } from '../config/runtime-config';

export interface ModuleAvailability {
  module_code: string;
  module_name: string;
  phase: string;
  enabled: boolean;
}

@Injectable({ providedIn: 'root' })
export class ModuleRegistryService {
  private readonly http = inject(HttpClient);

  availability(): Observable<ModuleAvailability[]> {
    return this.http.get<ModuleAvailability[]>(`${runtimeConfig.apiBaseUrl}/configuration/modules/availability`);
  }
}
