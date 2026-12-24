import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const projectRoot = resolve(__dirname, '..');
const outputPath = resolve(projectRoot, 'src/assets/app-config.json');
const apiBaseUrl = process.env.MEDIPROFIT_API_BASE_URL || process.env.HMS_API_BASE_URL || 'http://localhost:8000/api/v1';

const hospitalProfile = process.env.HMS_HOSPITAL_PROFILE
  ? JSON.parse(readFileSync(resolve(process.env.HMS_HOSPITAL_PROFILE), 'utf8'))
  : null;
// Without a profile, keep the branding already in app-config.json instead of dropping it.
const readExistingBranding = () => {
  try {
    return JSON.parse(readFileSync(outputPath, 'utf8')).hospitalBranding;
  } catch {
    return undefined;
  }
};
const hospitalBranding = hospitalProfile?.branding ?? readExistingBranding();
mkdirSync(dirname(outputPath), { recursive: true });
writeFileSync(
  outputPath,
  `${JSON.stringify({ apiBaseUrl, lisIntegrationEnabled: process.env.HMS_LIS_INTEGRATION_ENABLED !== 'false', ...(hospitalBranding ? {hospitalBranding} : {}) }, null, 2)}\n`,
  'utf8'
);

console.log(`Runtime API base URL written to src/assets/app-config.json: ${apiBaseUrl}`);
