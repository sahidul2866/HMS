import { environment } from '../../../environments/environment';

export interface HospitalBranding {
  name: string;
  nameBn?: string;
  tagline?: string;
  address: string;
  directions?: string;
  phones?: string[];
  openingHours?: string;
  logoUrl?: string;
}

export const runtimeConfig: { apiBaseUrl: string; lisIntegrationEnabled?: boolean; hospitalBranding?: HospitalBranding } = {
  apiBaseUrl: environment.apiBaseUrl,
};

export async function loadRuntimeConfig(): Promise<void> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), 3000);
  try {
    const response = await fetch('assets/app-config.json', { cache: 'no-store', signal: controller.signal });
    if (!response.ok) {
      return;
    }

    const payload = (await response.json()) as { apiBaseUrl?: string; lisIntegrationEnabled?: boolean; hospitalBranding?: HospitalBranding };
    runtimeConfig.lisIntegrationEnabled = payload.lisIntegrationEnabled !== false;
    if (payload.apiBaseUrl?.trim()) {
      runtimeConfig.apiBaseUrl = payload.apiBaseUrl.trim();
    }
    if (payload.hospitalBranding?.name && payload.hospitalBranding?.address) {
      runtimeConfig.hospitalBranding = payload.hospitalBranding;
    }
  } catch {
    // Fall back to the default local API base URL.
  } finally {
    window.clearTimeout(timeoutId);
  }
}
