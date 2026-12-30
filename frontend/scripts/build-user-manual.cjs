// Run with node scripts/build-user-manual.cjs from frontend. No network access needed.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const source = path.resolve(__dirname, '../src/assets/manual');
const destination = path.resolve(__dirname, '../../output/manual/Save-On-HMS-User-Manual.html');
const read = name => fs.readFileSync(path.join(source, name), 'utf8');
const chapters = read('chapters.js');
const {roles, groups, entries} = JSON.parse(chapters.split('const manual = ')[1].trim().replace(/;$/, ''));
const screens = {};
for (const role of roles) {
  assert(groups[role.g] && entries.some(e => e.role === role.code), role.code);
}
for (const e of entries) {
  assert(roles.some(r => r.code === e.role) && !screens[e.screen], e.screen);
  assert(/^[a-z0-9_-]+$/.test(e.screen));
  assert(e.rows.length >= 5 && [e.t, ...e.rows].every(row => row.length === 2 && row.every(t => t.trim().length)), e.screen);
  screens[e.screen] = 'data:image/jpeg;base64,' + fs.readFileSync(path.join(source, 'screens', e.screen + '.jpg')).toString('base64');
}
const html = read('index.html')
  .replace('<link rel="stylesheet" href="guide.css">', () => '<style>' + read('guide.css') + '</style>')
  .replace('  <script src="chapters.js" defer></script>', '')
  .replace('  <script src="guide.js" defer></script>', '')
  .replace('</body>', () => '<script>\n' + chapters + '\nwindow.manualScreens=' + JSON.stringify(screens) +
    ';\n' + read('guide.js') + '\n</script>\n</body>');
fs.mkdirSync(path.dirname(destination), {recursive: true});
fs.writeFileSync(destination, html, 'utf8');
console.log(destination, roles.length - 1, 'roles,', entries.length, 'tasks with images');
