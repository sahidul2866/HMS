'use strict';
(() => {
  const { roles, groups, entries } = manual;
  const byId = id => document.getElementById(id);
  const q = byId('search');
  const reading = byId('reading');
  const directory = byId('directory');
  const zoom = byId('zoom');
  const printing = byId('printing');
  const escape = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
  let lang = new URLSearchParams(location.search).get('lang') === 'bn' ? 1 : 0;
  let current = 0;
  const pick = (en, bn) => lang ? bn : en;
  const number = n => n.toLocaleString(pick('en-GB', 'bn-BD'));
  const roleOf = entry => roles.find(r => r.code === entry.role);
  const screenUrl = key => window.manualScreens?.[key] || 'screens/' + key + '.jpg';
  const topics = entries.map(e => [e.role, ...roleOf(e).n, ...e.t, e.path, ...e.rows.flat()].join(' ').toLowerCase().normalize());
  function updateLanguage() {
    document.documentElement.lang = pick('en','bn');
    byId('en').setAttribute('aria-pressed', lang === 0);
    byId('bn').setAttribute('aria-pressed', lang === 1);
    byId('subtitle').textContent = pick('HMS user manual', 'এইচএমএস ব্যবহার নির্দেশিকা');
    byId('browse').textContent = pick('Contents','সূচি');
    byId('print').textContent = pick('Print','প্রিন্ট');
    byId('close').textContent = pick('Close','বন্ধ করুন');
    q.placeholder = pick('Find a role or task…','ভূমিকা বা কাজ খুঁজুন…');
    q.setAttribute('aria-label', q.placeholder);
    printing.querySelector('h2').textContent = pick('Print in English','বাংলায় প্রিন্ট করুন');
    byId('printone').textContent = pick('This task','এই কাজ');
    byId('printrole').textContent = pick('All tasks for this role','এই ভূমিকার সব কাজ');
    byId('printall').textContent = pick('Entire manual','সম্পূর্ণ নির্দেশিকা');
    byId('cancel').textContent = pick('Cancel','বাতিল');
  }
  function index(reveal = false) {
    const query = q.value.trim().toLowerCase().normalize();
    let count = 0, html = '';
    groups.forEach((group, i) => {
      let part = '';
      for (const role of roles.filter(r => r.g === i)) {
        const matches = entries.filter((e,j) => e.role === role.code && topics[j].includes(query));
        if (!matches.length) continue;
        count += matches.length;
        const expanded = entries[current].role === role.code;
        part += `<a class="${expanded ? 'active' : ''}" href="#${matches[0].screen}">${role.n[lang]}<span>${number(matches.length)}</span></a>`;
        if (expanded || query) {
          for (const e of matches) {
            const selected = e === entries[current];
            part += `<a class="sub${selected ? ' active' : ''}" ${selected ? 'aria-current="page"' : ''} href="#${e.screen}">${escape(e.t[lang])}</a>`;
          }
        }
      }
      if (part) html += `<h3>${group[lang]}</h3>${part}`;
    });
    byId('index').innerHTML = html;
    byId('stats').textContent = query
      ? pick(`${count} matching tasks`,`${number(count)}টি কাজ পাওয়া গেছে`)
      : pick(`${roles.length - 1} roles · ${entries.length} illustrated tasks`,`${number(roles.length - 1)}টি ভূমিকা · ${number(entries.length)}টি সচিত্র কাজ`);
    if (reveal) {
      const target = directory.querySelector('[aria-current]');
      if (target) directory.scrollTop = Math.max(0, target.offsetTop - directory.clientHeight / 2);
    }
  }
  function chapter(e, j) {
    const title = escape(e.t[lang]);
    const rows = e.rows.map(pair => escape(pair[lang]));
    const last = rows.pop();
    const first = rows.shift();
    const imageText = pick('Enlarge screenshot','ছবি বড় করুন');
    return `<article>
      <div class="chapter"><span>${roleOf(e).n[lang]}</span><span>HMS &nbsp; / &nbsp; ${number(j+1)} · ${number(entries.length)}</span></div>
      <h1>${title}</h1><div class="path" lang="en">${escape(e.path)}</div>
      <p class="intro">${first}</p>
      <figure><button aria-label="${imageText}"><img width="1600" height="1000" alt="${title}" src="${screenUrl(e.screen)}"></button>
      <figcaption><span>${pick('HMS training screen · Sample records','এইচএমএস প্রশিক্ষণ · নমুনা তথ্য')}</span><span>${imageText} ↗</span></figcaption></figure>
      <ol>${rows.map(step => `<li>${step}</li>`).join('')}</ol>
      <div class="note"><b>${pick('What to check','যা খেয়াল রাখবেন')}</b>${last}</div>
    </article>`;
  }
  function link(j, forward) {
    const e = entries[j];
    if (!e) return '';
    return `<a href="#${e.screen}" class="${forward ? 'forward' : ''}"><small>${forward ? pick('Next →','পরবর্তী →') : pick('← Previous','← আগেরটি')} · ${roleOf(e).n[lang]}</small>${escape(e.t[lang])}</a>`;
  }
  function show(scroll = true) {
    const hash = location.hash.slice(1);
    current = Math.max(0, entries.findIndex(e => e.screen === hash || e.role === hash));
    const entry = entries[current];
    document.title = entry.t[lang] + ' · Save On HMS';
    reading.innerHTML = chapter(entry, current) + `<nav class="next">${link(current-1,false)}${link(current+1,true)}</nav>`;
    index(true);
    if (scroll) window.scrollTo(0,0);
  }
  function toggleDirectory(open) {
    directory.classList.toggle('open', open);
    byId('browse').setAttribute('aria-expanded', open);
    if (open) { index(true); q.focus(); }
  }
  byId('browse').onclick = () => toggleDirectory(!directory.classList.contains('open'));
  q.oninput = () => { directory.scrollTop = 0; index(); };
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && directory.classList.contains('open')) toggleDirectory(false);
  });
  document.addEventListener('click', event => {
    if (event.target.closest('a')) {
      q.value = '';
      toggleDirectory(false);
      if (event.target.closest('a').hash === location.hash) show();
    } else if (event.target.closest('figure button')) {
      const entry = entries[current];
      zoom.querySelector('strong').textContent = entry.t[lang];
      const img = zoom.querySelector('img');
      img.src = screenUrl(entry.screen);
      img.alt = entry.t[lang];
      img.classList.remove('full');
      zoom.showModal();
      img.parentNode.scrollTo(0,0);
    } else if (event.target.closest('main')) toggleDirectory(false);
  });
  zoom.querySelector('img').onclick = event => event.target.classList.toggle('full');
  byId('close').onclick = () => zoom.close();
  byId('print').onclick = () => printing.showModal();
  byId('cancel').onclick = () => printing.close();
  for (const [i,code] of ['en','bn'].entries()) {
    byId(code).onclick = () => {
      lang = i;
      // Query changes via replaceState may be unavailable for a local file.
      const url = new URL(location.href);
      url.searchParams.set('lang', code);
      try { history.replaceState(null, '', url); } catch { /* The current page still switches languages. */ }
      updateLanguage();
      show(false);
    };
  }
  async function printScope(scope) {
    printing.close();
    const y = window.scrollY;
    const selected = entries.map((e,j) => [e,j]).filter(([e,j]) =>
      scope === 'all' || (scope === 'role' ? e.role === entries[current].role : j === current));
    const before = current;
    reading.setAttribute('aria-busy','true');
    try {
      reading.innerHTML = selected.map(([e,j]) => chapter(e,j)).join('');
      await Promise.all([...reading.querySelectorAll('img')].map(img => img.decode()));
      await document.fonts.ready;
      if (current === before) window.print();
    } catch {
      window.alert(pick('A screenshot could not load. Reopen the complete guide and try again.', 'একটি ছবি লোড হয়নি। সম্পূর্ণ নির্দেশিকা আবার খুলে চেষ্টা করুন।'));
    } finally {
      reading.removeAttribute('aria-busy');
      show(false);
      if (current === before) window.scrollTo(0,y);
    }
  }
  for (const scope of ['one','role','all']) byId('print'+scope).onclick = () => printScope(scope);
  window.addEventListener('hashchange', () => show());
  updateLanguage();
  show();
})();
