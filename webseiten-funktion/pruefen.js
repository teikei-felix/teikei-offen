// Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 01.01.2027
/* Webseiten-Funktion: geht wie ein Gast mit einem iPhone durch alle öffentlichen Seiten von TEIKEI, Seite für Seite, und probiert, ob sie
   funktionieren. Läuft auf einem Rechner von GitHub, ohne KI. Ob eine Seite überhaupt antwortet, schaut der «webseiten-puls» alle 15 Minuten.

     node pruefen.js <ergebnis.json> [--nur wiki,c100] [--hoechstens 5] [--seite <ganze Adresse>] [--browser chromium]

   Rot (etwas geht nicht)                          Gelb (geht, ist aber schwach)
     oeffnet     Seite fehlt, leer, Fehlermeldung    bild     ein Bild lädt nicht
     haengt      Seite steht über 4 Sekunden still   traege   Seite steht über 1,5 Sekunden still
     klappt      Zeile oder Pfeil öffnet das Falsche breit    Inhalt ragt am Handy oder Rechner hinaus
     link        Link führt ins Leere                skript   Fehler in einem Skript
     navigator   kommt nicht oder öffnet nicht       anker    Sprungziel fehlt
     suche       findet ein bekanntes Wort nicht     fremd    Link nach aussen antwortet nicht
     wackelt     hinter einem Vollbild rollt die Seite mit
   Ein roter Befund zählt erst, wenn ein zweiter, frischer Besuch dasselbe sieht.

   Grenzen: nur lesen, nie ein Formular abschicken, nie bestellen, nichts in den Warenkorb. Je Server immer nur eine Seite aufs Mal.
   Verborgene Seiten (home/info/…) und interne Seiten kommen nie vor, denn dieses Ergebnis ist öffentlich. */
const fs = require('fs');
const pw = require('playwright');
const arg = n => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : ''; };
const ZIEL = process.argv[2], HOECHSTENS = +arg('hoechstens') || 1e9, NUR = arg('nur').split(',').filter(Boolean);
const MOTOR = arg('browser') || 'webkit', BIS = Date.now() + (+arg('minuten') || 300) * 6e4;
// Der letzte Stand: dort weitermachen, wo der vorige Gang aufhören musste, und Bekanntes nicht ein zweites Mal bestätigen
const ALT = (() => { try { return JSON.parse(fs.readFileSync(arg('alt'), 'utf8')).orte; } catch (e) { return {}; } })();
const GERAET = { ...pw.devices['iPhone 13'], deviceScaleFactor: 1, locale: 'de-CH', timezoneId: 'Europe/Zurich' };
const VERBORGEN = /\/(info|intern|test|eingang|protocols)(\/|$)|\/pp-/i;
const FASSNICHTAN = /abmeld|logout|warenkorb|cart|checkout|kasse|bestell|order|delete|entfern|hinzuf|\/add|kuendig|kündig|unsubscribe|\/login|\/admin|\/api\/|\.(pdf|zip|docx?|xlsx?|ics|jpe?g|png|webp|svg|mp4|mp3)(\?|$)/i;

const ORTE = [
  { id: 'wiki', name: 'TEIKEI Wiki', start: 'https://wiki.teikei.us/de/home', wiki: true, suche: 'Ernteanteil' },
  { id: 'c100', name: 'Chapter 100', start: 'https://wiki.chapter100.org/de/home', wiki: true },
  { id: 'de', name: 'Agora Deutschland', start: 'https://de.teikei.shop/', max: 40 },
  { id: 'ch', name: 'Agora Schweiz', start: 'https://ch.teikei.shop/', max: 40 },
  { id: 'se', name: 'Agora Schweden', start: 'https://se.teikei.shop/', max: 40 },
  { id: 'ente', name: 'Agora Testsystem', start: 'https://ente.teikei.shop/', max: 15, ohneBilder: true },
  { id: 'shop', name: 'teikei.shop', start: 'https://www.teikei.shop/', max: 10 },
  { id: 'org', name: 'teikei.org', start: 'https://www.teikei.org/', max: 30 },
  { id: 'olive', name: 'teikeiolive.de', start: 'https://www.teikeiolive.de/', max: 30 },
  { id: 'support', name: 'Hilfe', start: 'https://support.teikei.us/', max: 5 },
];

const sauber = u => { try { const x = new URL(u); x.hash = ''; x.search = ''; return decodeURI(x.href); } catch (e) { return ''; } };
const warte = ms => new Promise(r => setTimeout(r, ms));
const mitFrist = (p, ms, w) => Promise.race([p, warte(ms).then(() => { throw new Error(w); })]);

/* ---------- eine Seite ---------- */
const HERZ = () => {   // Herzschlag: wie lange stand die Seite am Stück still?
  window.__still = 0; let l = performance.now(); setInterval(() => { const n = performance.now(); window.__still = Math.max(window.__still, n - l - 50); l = n; }, 50);
  window.print = () => { window.__gedruckt = (window.__gedruckt || 0) + 1; };
};

const MESSEN = async () => {
  const ruhe = n => new Promise(r => setTimeout(r, n)), o = {};
  const H = () => document.documentElement.scrollHeight;
  for (let y = 0, i = 0; y < H() && i < 60; y += innerHeight * 0.9, i++) { scrollTo(0, y); await ruhe(60); }
  await ruhe(700);
  o.text = (document.querySelector('.contents') || document.body).innerText.trim().length;
  o.fehlt = /Diese Seite existiert noch nicht|This page does not exist yet|Internal Server Error|Bad Gateway/i.test(document.body.innerText.slice(0, 3000));
  o.zu = /^\/login/.test(location.pathname) || /Zugriff verweigert|not authorized to view/i.test(document.body.innerText.slice(0, 2000));
  o.bilder = [...document.images].filter(i => i.complete && !i.naturalWidth && /^https?:/.test(i.src) && i.getBoundingClientRect().width > 1).map(i => decodeURI(i.src));
  o.breit = document.documentElement.scrollWidth - innerWidth;
  const ids = new Set([...document.querySelectorAll('[id],a[name]')].flatMap(e => [e.id, e.getAttribute('name')]));
  const sicht = e => e.checkVisibility ? e.checkVisibility() : e.getClientRects().length > 0;
  // Liegt die Startseite als Rahmen über dem ganzen Bildschirm, steht darunter nur der Ersatztext: nicht mitzählen.
  const deckt = [...document.querySelectorAll('iframe')].some(f => { const r = f.getBoundingClientRect(); return r.width > innerWidth * 0.9 && r.height > innerHeight * 0.9; });
  o.links = [...document.querySelectorAll('a[href]')].filter(a => !(deckt && a.closest('.contents')) && /^https?:$/.test(a.protocol)).map(a => ({ u: a.href, t: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0, 60) }));
  o.anker = [...document.querySelectorAll('a[href^="#"]')].filter(a => sicht(a) && a.id !== 'tkx-zum-inhalt' && a.getAttribute('href').length > 1).map(a => a.getAttribute('href')).filter(h => { let z = h.slice(1); try { z = decodeURIComponent(z); } catch (e) {} return /^[\p{L}\d_-]+$/u.test(z) && !ids.has(z) && !ids.has(h.slice(1)); });
  return o;
};

/* Liegt ein Fenster oder Vollbild über der Seite, muss die Seite dahinter stillstehen. Sonst klappt am iPhone die Leiste des Browsers auf und zu,
   und alles wackelt (Produktverantwortung, 02.01.2027). Gibt den Namen des Vollbilds zurück, hinter dem die Seite noch rollt, sonst ''. */
const WACKELT = () => {
  const D = document.documentElement, fest = e => { let f = null; for (; e && e !== document.body && e !== D; e = e.parentElement) if (getComputedStyle(e).position === 'fixed') f = e; return f; };
  let v = [...document.querySelectorAll('dialog[open]')].find(d => d.matches(':modal'));
  for (const e of v ? [] : document.elementsFromPoint(innerWidth / 2, innerHeight / 2)) { const f = fest(e); if (!f) break; const r = f.getBoundingClientRect(); if (r.width >= innerWidth * 0.98 && r.height >= innerHeight * 0.9) { v = f; break; } }
  if (!v || v.closest('[data-tkx-rollt]')) return '';
  // Gilt am html ein eigenes overflow, wirkt «hidden» am body nicht: genau das war der Fehler
  const h = getComputedStyle(D).overflowY, b = getComputedStyle(document.body).overflowY, zu = h === 'hidden' || h === 'clip' || (h === 'visible' && b === 'hidden');
  return !zu && D.scrollHeight > innerHeight + 4 ? (v.getAttribute('aria-label') || v.id || String(v.className).split(' ')[0] || v.tagName.toLowerCase()) : '';
};

async function besuch(browser, ort, url, kern) {
  const ctx = await browser.newContext(GERAET), bef = [], links = [];
  const dazu = (art, was) => { if (!bef.some(b => b.art === art && b.was === was)) bef.push({ art, was: String(was).replace(/\s+/g, ' ').slice(0, 160) }); };
  try {
    const p = await ctx.newPage();
    await p.addInitScript(HERZ);
    p.on('pageerror', e => { if (!/accessing a (cross-origin )?frame|Turnstile|ResizeObserver loop|access control checks|Load failed/.test(e.message)) dazu('skript', e.message); });   // Browserschutz fremder Rahmen ist kein Fehler
    p.on('dialog', d => d.dismiss().catch(() => {}));
    if (!ort.wiki) await ctx.route('**/*', r => r.request().method() === 'GET' || !/form|document/.test(r.request().resourceType()) ? r.continue() : r.abort());
    let a;
    try { a = await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }); await p.waitForLoadState('load', { timeout: 20000 }).catch(() => {}); } catch (e) { dazu('oeffnet', /Timeout/.test(e.message) ? 'nach 60 Sekunden nicht geladen' : e.message.split('\n')[0]); return { bef, links }; }
    if (a && a.status() === 404 && /Ã/.test(sauber(p.url()))) a = await p.goto(Buffer.from(sauber(p.url()), 'latin1').toString('utf8'), { waitUntil: 'domcontentloaded', timeout: 45000 }).catch(() => a);   // Umleitung mit rohem «ä»: der Prüf-Browser liest sie falsch, echte Browser kommen an (02.01.2027)
    if (a && a.status() >= 400) { dazu('oeffnet', 'Antwort ' + a.status() + (sauber(p.url()) !== sauber(url) ? ' auf ' + sauber(p.url()) : '')); return { bef, links, code: a.status() }; }
    await warte(ort.wiki ? 3000 : 1500);

    // Startseiten liegen in einem Rahmen: alles, was im eigenen Rahmen steht, zählt mit
    const rahmen = [p.mainFrame(), ...p.frames().filter(f => f !== p.mainFrame() && (/^about:|^blob:/.test(f.url()) || f.url().startsWith(new URL(url).origin)))];
    const teile = await mitFrist(Promise.all(rahmen.map(f => f.evaluate(MESSEN).catch(e => f === p.mainFrame() ? { fehler: e.message } : {}))), 45000, 'still').catch(() => null);
    const m = teile && { ...teile[0], text: teile.reduce((n, t) => n + (t.text || 0), 0), breit: Math.max(...teile.map(t => t.breit || 0)), ...Object.fromEntries(['links', 'bilder', 'anker'].map(k => [k, teile.flatMap(t => t[k] || [])])) };
    if (!m) { dazu('haengt', 'Seite reagiert 45 Sekunden lang nicht mehr'); return { bef, links }; }
    if (m.fehler) dazu('skript', m.fehler.split('\n')[0]);
    if (!m.fehler && (m.fehlt || m.text < 30)) dazu('oeffnet', m.fehlt ? 'zeigt eine Fehlermeldung statt Inhalt' : 'Seite ist leer');
    if (m.zu) dazu('oeffnet', 'Gäste werden zur Anmeldung geschickt');
    if (!ort.ohneBilder) [...new Set(m.bilder)].slice(0, 6).forEach(b => dazu('bild', b));
    [...new Set(m.anker)].slice(0, 8).forEach(b => dazu('anker', b));
    if (m.breit > 4) dazu('breit', `am Handy ${m.breit} Punkte zu breit`);
    links.push(...m.links);

    if (ort.wiki) for (const b of await klappen(p)) dazu('klappt', b);
    const offen = await p.evaluate(WACKELT).catch(() => ''); if (offen) dazu('wackelt', `hinter «${offen}» rollt die Seite mit`);
    if (kern) await grund(p, ort, dazu);

    const still = Math.round(await p.evaluate(() => window.__still).catch(() => 0));
    if (still > 4000) dazu('haengt', `steht ${(still / 1000).toFixed(1)} Sekunden still`); else if (still > 1500) dazu('traege', `steht ${(still / 1000).toFixed(1)} Sekunden still`);

    await p.setViewportSize({ width: 1280, height: 800 }); await warte(500);
    const br = await p.evaluate(() => document.documentElement.scrollWidth - innerWidth).catch(() => 0);
    if (br > 4) dazu('breit', `am Rechner ${br} Punkte zu breit`);
  } catch (e) { dazu('skript', 'Prüfung abgebrochen: ' + e.message.split('\n')[0]); } finally { await ctx.close().catch(() => {}); }
  return { bef, links };
}

/* Jede aufklappbare Zeile: links auf den Namen tippen, im Seitenende auch rechts auf den Pfeil. Es muss genau diese Zeile auf- und zugehen. */
async function klappen(p) {
  const aus = [];
  const zahl = await p.evaluate(() => { const l = [...document.querySelectorAll('details')].filter(d => { const s = d.querySelector(':scope > summary'); return s && s.getClientRects().length && s.getBoundingClientRect().height > 8; }); l.slice(0, 40).forEach((d, i) => d.setAttribute('data-wf', i)); return Math.min(40, l.length); });
  for (let i = 0; i < zahl; i++) {
    for (const stelle of ['name', 'pfeil', 'daneben']) {   // «daneben»: ein Finger trifft selten die Mitte, 11 Punkte daneben muss noch gelten
      const q = await p.evaluate(([i, stelle]) => {
        const d = document.querySelector(`details[data-wf="${i}"]`), s = d && d.querySelector(':scope > summary'); if (!s || !s.getClientRects().length) return null;
        if (stelle !== 'name' && !/^tkx-se-/.test(d.className)) return null;
        s.scrollIntoView({ block: 'center', behavior: 'instant' }); const r = s.getBoundingClientRect();
        window.__gedruckt = 0; return { x: stelle === 'pfeil' ? r.right - 25 : stelle === 'daneben' ? r.right - 36 : r.left + Math.min(40, r.width / 3), y: r.top + r.height / 2, offen: d.open, name: s.innerText.trim().split('\n')[0].slice(0, 50), ort: location.href };
      }, [i, stelle]);
      if (!q || !q.name) continue;
      await warte(120); await p.touchscreen.tap(q.x, q.y); await warte(350);
      const n = await p.evaluate(i => { const d = document.querySelector(`details[data-wf="${i}"]`); return { offen: d && d.open, druck: window.__gedruckt, ort: location.href }; }, i).catch(() => null);
      const wo = { name: 'Zeile', pfeil: 'Pfeil rechts', daneben: 'knapp links vom Pfeil getippt' }[stelle];
      if (!n || n.ort.split('#')[0] !== q.ort.split('#')[0]) { aus.push(`«${q.name}»: ${wo}, führt auf eine andere Seite`); return aus; }
      if (n.druck) aus.push(`«${q.name}»: ${wo}, öffnet das Drucken statt des Bereichs`);
      else if (n.offen === q.offen) aus.push(`«${q.name}»: ${wo}, reagiert nicht`);
    }
  }
  return aus;
}

/* Grundfunktionen, nur auf den Startseiten: Navigator und Suche */
async function grund(p, ort, dazu) {
  await p.evaluate(() => scrollTo(0, 0)); await warte(300);
  const k = p.locator('#tkx-nv-kugel');
  if (await k.count()) {
    for (let i = 1; i <= 3; i++) {   // mit zwei Fingern zurückholen, dreimal hintereinander
      const da = await p.evaluate(async () => {
        document.documentElement.classList.add('tkx-nv-weg'); await new Promise(r => setTimeout(r, 300));
        const f = (n, l) => { const e = new Event(n, { bubbles: true, cancelable: true }); e.touches = l; e.changedTouches = l; document.body.dispatchEvent(e); };
        const a = { clientX: 120, clientY: 300 }, b = { clientX: 220, clientY: 320 }; f('touchstart', [a]); f('touchstart', [a, b]); await new Promise(r => setTimeout(r, 90)); f('touchend', [a]); f('touchend', []);
        await new Promise(r => setTimeout(r, 500)); return !document.documentElement.classList.contains('tkx-nv-weg');
      });
      if (!da) { dazu('navigator', `kommt mit zwei Fingern nicht zurück (Versuch ${i})`); await p.evaluate(() => document.documentElement.classList.remove('tkx-nv-weg')); break; }
    }
  }
  if (await p.evaluate(() => typeof window.tkxSuche === 'function' && (window.tkxSuche(''), true)).catch(() => false)) {   // das Suchfenster steht für alle Fenster aus dem Kopf
    await warte(900); const offen = await p.evaluate(WACKELT).catch(() => ''); if (offen) dazu('wackelt', `hinter «${offen}» rollt die Seite mit`);
    await p.keyboard.press('Escape').catch(() => {}); await warte(400);
  }
  if (ort.suche) {
    const n = await p.evaluate(async w => { const r = await fetch('/graphql', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: `{pages{search(query:"${w}",locale:"de"){totalHits}}}` }) }); const d = await r.json(); return d.data.pages.search.totalHits; }, ort.suche).catch(() => -1);
    if (!(n > 0)) dazu('suche', `findet «${ort.suche}» nicht`);
  }
}

/* ---------- alle Seiten eines Ortes ---------- */
const ROT = new Set(['oeffnet', 'haengt', 'klappt', 'link', 'navigator', 'suche', 'wackelt']);

async function liste(ort) {   // Wiki.js nennt Gästen, was Gäste lesen dürfen; «limit» zählt Schlagwörter mit, darum so hoch (mit 20000 fehlten 329 öffentliche Seiten)
  if (!ort.wiki) return null;
  const h = new URL(ort.start).origin;
  const r = await fetch(h + '/graphql', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ query: '{pages{list(limit:1000000,orderBy:PATH){path locale isPublished}}}' }) });
  const d = await r.json(), l = (d.data && d.data.pages && d.data.pages.list) || [];
  return l.filter(s => s.isPublished && !VERBORGEN.test('/' + s.path)).map(s => sauber(`${h}/${s.locale}/${s.path}`));
}

async function gibts(url) {   // Linkziel: 1 ja, 0 nein, -1 nicht zu klären (viele Seiten weisen Prüfrechner ab)
  for (let i = 0; i < 2; i++) {
    try {
      const r = await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(15000), headers: { 'User-Agent': GERAET.userAgent, Accept: 'text/html,*/*' } });
      const t = /teikei|chapter100/.test(url) ? (await r.text()).slice(-400000) : (r.body && r.body.cancel(), '');
      if (r.status === 404 || r.status === 410) return 0;
      if (r.ok) return 1;
      if (r.status < 500) return -1;
    } catch (e) { if (i && /ENOTFOUND/.test(String(e.cause && e.cause.code))) return 0; }
    await warte(3000);
  }
  return -1;
}

/* Menschen zuerst: Wird der Server langsam, wartet der Prüfgang (Grund: 01.01.2027 standen Seiten, während unsere Läufe das Wiki abfragten). */
async function ruhe(ort) {
  for (let i = 0; i < 15; i++) {
    const t = Date.now(); await fetch(ort.start, { signal: AbortSignal.timeout(30000) }).then(r => r.text()).catch(() => {});
    if (Date.now() - t < (ort.wiki ? 2500 : 5000)) return; await warte(20000);
  }
}

async function gang(browser, ort) {
  const host = new URL(ort.start).host, aus = { name: ort.name, seiten: 0, nicht_geschafft: 0, befunde: {} }, ziele = new Map();
  let offen = (arg('seite') ? [sauber(arg('seite'))] : await liste(ort).catch(() => null)) || [];
  const gecrawlt = !offen.length; if (!arg('seite')) offen = [sauber(ort.start), ...offen.filter(s => s !== sauber(ort.start))];
  const vorher = ALT[ort.id] || {}, ab = arg('seite') || gecrawlt ? 0 : vorher.weiter ? offen.indexOf(vorher.weiter) : vorher.nicht_geschafft ? offen.length - vorher.nicht_geschafft : 0; if (ab > 1) offen = [offen[0], ...offen.slice(ab), ...offen.slice(1, ab)];
  let zuletzt = 0, gelistet = null; const bekannt = new Set(offen), herkunft = new Map(), fertig = new Set(), besucht = aus.besucht = gecrawlt ? [] : Object.keys(vorher.befunde || {}).filter(u => !offen.includes(u)), max = Math.min(HOECHSTENS, ort.max || 2000);
  for (let i = 0; i < offen.length && aus.seiten < max; i++) {
    if (Date.now() > BIS) { aus.nicht_geschafft = offen.length - i; aus.weiter = offen[i]; break; }
    if (i % 10 === 9) await ruhe(ort);
    const url = offen[i], kern = i < 1; aus.seiten++;
    let e = await besuch(browser, ort, url, kern);
    // Während des Gangs umgezogen oder zurückgezogen: kein Fund. Zeigt noch ein Link dorthin, findet ihn die Linkprüfung.
    if (ort.wiki && /^(404|403)$/.test(e.code) && !arg('seite')) {
      if (!gelistet || Date.now() - gelistet.um > 6e4) gelistet = { um: Date.now(), l: new Set(await liste(ort).catch(() => offen)) };
      if (!gelistet.l.has(url)) { aus.seiten--; besucht.push(url); bekannt.delete(url); console.log(ort.id, 'nicht mehr da', url); continue; }
    }
    const kennt = new Set(((vorher.befunde || {})[url] || []).map(b => b.art + b.was));
    if (e.bef.some(b => ROT.has(b.art) && !kennt.has(b.art + b.was))) { await warte(5000); const z = await besuch(browser, ort, url, kern); z.bef = z.bef.filter(b => !ROT.has(b.art) || e.bef.some(x => x.art === b.art)); if (!z.links.length) z.links = e.links; e = z; }
    // Kein Netz ist kein Fund: Den Ausfall meldet der Wächter «Webseiten-Puls», hier bleibt der alte Stand stehen
    zuletzt = e.bef.some(b => b.art === 'oeffnet' && /nicht geladen/.test(b.was)) ? zuletzt + 1 : 0;
    if (!arg('seite') && (zuletzt >= 4 || (zuletzt && !i))) throw new Error('Server war vom Prüfrechner aus nicht erreichbar');
    for (const l of e.links) {
      const s = sauber(l.u); if (!s) continue;
      const eigen = new URL(l.u).host === host;
      if (gecrawlt && eigen && !bekannt.has(s) && !FASSNICHTAN.test(l.u) && !VERBORGEN.test(new URL(l.u).pathname)) { bekannt.add(s); offen.push(s); herkunft.set(s, url); }
      if (FASSNICHTAN.test(l.u) && eigen) continue;
      if (!ziele.has(s)) ziele.set(s, { u: l.u.split('#')[0], von: url, t: l.t, eigen });
    }
    besucht.push(url);
    if (herkunft.has(url)) e.bef.filter(b => b.art === 'oeffnet').forEach(b => { b.was += ', verlinkt auf ' + herkunft.get(url); });
    if (e.bef.length) aus.befunde[url] = e.bef;
    console.log(ort.id, aus.seiten + '/' + Math.min(max, offen.length), url, e.bef.map(b => b.art + ': ' + b.was).join(' | '));
    if (ort.wiki && i % 25 === 24) await linkziele();
    await warte(1000);
  }
  await linkziele();
  return aus;

  // Linkziele: jedes einmal, der Reihe nach. Interne und verborgene Ziele bleiben aussen vor.
  async function linkziele() { for (const [s, z] of ziele) {
    if (fertig.has(s)) continue; if (Date.now() > BIS + 15 * 6e4) break; fertig.add(s);
    const w = new URL(z.u); if (bekannt.has(s) || (/teikei\.us|chapter100/.test(w.host) && VERBORGEN.test(w.pathname)) || /(^|\.)(facebook|instagram|linkedin|x|twitter|wa|t|whatsapp|tiktok)\.(com|me)$/.test(w.host)) continue;
    const da = await gibts(z.u); if (da === 0) (aus.befunde[z.von] = aus.befunde[z.von] || []).push({ art: z.eigen || /teikei|chapter100/.test(w.host) ? 'link' : 'fremd', was: `«${z.t}» → ${decodeURI(s)}`.slice(0, 220) });
    await warte(z.eigen ? 500 : 50);
  } }
}

(async () => {
  const von = new Date().toISOString(), browser = await pw[MOTOR].launch(), orte = {};
  const wahl = ORTE.filter(o => arg('seite') ? new URL(arg('seite')).host === new URL(o.start).host : !NUR.length || NUR.includes(o.id));
  // Drei Server zugleich, mehr nicht: Sonst misst der Prüfrechner seine eigene Last als Stillstand
  const reihe = [...wahl];
  // Kommt dieser Rechner bei den meisten Seiten gar nicht an, liegt es an ihm: aufhören, in der nächsten Stunde versucht es ein anderer
  const taub = l => { if (wahl.length > 3 && l.length * 2 > wahl.length) { console.error('Kein Netz vom Prüfrechner aus zu: ' + l.join(', ')); process.exit(1); } };
  const da = async o => { for (let i = 0; i < 2; i++) { if (await fetch(o.start, { signal: AbortSignal.timeout(25000) }).then(() => 1, () => 0)) return true; } return false; };
  taub((await Promise.all(wahl.map(async o => await da(o) ? '' : o.id))).filter(Boolean));
  await Promise.all([1, 2, 3].map(async () => { for (let o; (o = reihe.shift());) try { orte[o.id] = await gang(browser, o); } catch (e) { orte[o.id] = { name: o.name, seiten: 0, abgebrochen: e.message.split('\n')[0], befunde: {} }; } }));
  await browser.close();
  taub(Object.keys(orte).filter(k => orte[k].abgebrochen));
  fs.writeFileSync(ZIEL, JSON.stringify({ von, teil: !!(NUR.length || arg('seite') || arg('hoechstens')), bis: new Date().toISOString(), orte }, null, 1));
})();
