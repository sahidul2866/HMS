export type PatientAgeUnit = 'years' | 'months' | 'days';

export interface PatientAge {
  value: number;
  unit: PatientAgeUnit;
}

export function todayInDhaka(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Dhaka' }).format(new Date());
}

export function calculateAgeFromDob(dob: string, today = todayInDhaka()): PatientAge {
  const born = new Date(`${dob}T00:00:00Z`);
  const now = new Date(`${today}T00:00:00Z`);
  const years = now.getUTCFullYear() - born.getUTCFullYear() - Number(
    now.getUTCMonth() < born.getUTCMonth() ||
    (now.getUTCMonth() === born.getUTCMonth() && now.getUTCDate() < born.getUTCDate()),
  );
  const months = (now.getUTCFullYear() - born.getUTCFullYear()) * 12 + now.getUTCMonth() - born.getUTCMonth() - Number(now.getUTCDate() < born.getUTCDate());
  const days = Math.max(Math.floor((now.getTime() - born.getTime()) / 86400000), 0);
  return years > 0 ? { value: years, unit: 'years' } : months > 0 ? { value: months, unit: 'months' } : { value: days, unit: 'days' };
}

export function normalizePatientAge(value: number | null, unit: PatientAgeUnit): PatientAge | null {
  if (value === null || !Number.isFinite(value) || value < 0) return null;
  if (unit === 'months' && value >= 12) return { value: Math.floor(value / 12), unit: 'years' };
  if (unit === 'days' && value >= 365) return { value: Math.floor(value / 365), unit: 'years' };
  return { value, unit };
}
