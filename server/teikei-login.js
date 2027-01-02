/* Im Auftrag der Produktverantwortung Agora · Erstellt über: Konto teikeibrain2 (KI-Assistenz Claude, Claude Code), 02.01.2027
   Einbau für jede TEIKEI Webseite: einmal einloggen, überall erkannt. Ohne Cookies, ohne fremde Programme.
     const login = teikeiLogin({ server: 'https://<server>', webseite: '<kennung>', zurueck: '<genaue Rücksprungadresse>' });
     await login.da()          auf jeder Seite einmal aufrufen: nimmt den Rücksprung an, gibt {name, bild, ziel} oder null
     login.rein()              zum Einloggen, danach zurück auf dieselbe Stelle
     login.raus()              abmelden, hier und auf Wunsch überall
     await login.ruf('GET', 'seiten')   Schnittstelle des Servers, nur wenn die Webseite das darf
   Der Zugang liegt nur in diesem Fenster (sessionStorage) und endet nach zwölf Stunden. Codes und Passkeys sieht allein der Server. */
function teikeiLogin(o) {
  const S = o.server.replace(/\/$/, ''), F = 'tk-login-' + o.webseite, W = 'tk-weg-' + o.webseite;
  const b64 = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''), zufall = n => b64(crypto.getRandomValues(new Uint8Array(n)));
  const lies = n => { try { return JSON.parse(sessionStorage.getItem(n)); } catch (e) { return null; } };
  const halt = () => { const z = lies(F); return z && z.bis > Date.now() ? z : null; };
  async function rein(still) {
    const weg = { pruefwort: zufall(48), state: zufall(18), nonce: zufall(18), stelle: location.href };
    sessionStorage.setItem(W, JSON.stringify(weg));
    const p = b64(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(weg.pruefwort)));
    location.assign(S + '/oauth/authorize?' + new URLSearchParams({ response_type: 'code', client_id: o.webseite, redirect_uri: o.zurueck, scope: 'openid profile email', state: weg.state, nonce: weg.nonce,
      code_challenge: p, code_challenge_method: 'S256', ui_locales: document.documentElement.lang || 'de', ...(still === true ? { prompt: 'none' } : {}) }));
  }
  async function da() {
    const q = new URLSearchParams(location.search), weg = lies(W);
    if (q.has('state') && (q.has('code') || q.has('error')) && location.href.split(/[?#]/)[0] === o.zurueck.split('?')[0]) {
      sessionStorage.removeItem(W);
      // Nur, was dieses Fenster selbst begonnen hat, und nur vom eigenen Server
      if (weg && weg.state === q.get('state') && q.get('iss') === S && q.has('code')) {
        const a = await fetch(S + '/oauth/token', { method: 'POST', body: new URLSearchParams({ grant_type: 'authorization_code', code: q.get('code'), redirect_uri: o.zurueck, client_id: o.webseite, code_verifier: weg.pruefwort }) });
        const t = await a.json();
        if (a.ok) {
          const s = t.id_token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'), d = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s), c => c.charCodeAt(0))));
          if (d.nonce === weg.nonce && d.iss === S && d.aud === o.webseite) sessionStorage.setItem(F, JSON.stringify({ wort: t.access_token, bis: Date.now() + t.expires_in * 1000, mensch: { id: d.sub, name: d.name, bild: d.picture || '', ziel: d.profile || S + '/konto' } }));
        }
      }
      let z = o.zurueck; try { if (weg && new URL(weg.stelle).origin === location.origin) z = weg.stelle; } catch (e) { /* bleibt */ }
      if (z.split('#')[0] === location.href.split(/[?#]/)[0]) history.replaceState(null, '', z); else { location.replace(z); return new Promise(() => {}); }
    }
    const z = halt(); return z ? z.mensch : null;
  }
  async function raus() { sessionStorage.removeItem(F); location.assign(S + '/oauth/abmelden?' + new URLSearchParams({ client_id: o.webseite, post_logout_redirect_uri: location.href.split('#')[0] })); }
  async function ruf(m, w, d) {
    const z = halt(); if (!z) throw Error('anmelden');
    const a = await fetch(S + '/api/' + w, { method: m, headers: { Authorization: 'Bearer ' + z.wort }, body: d === undefined ? undefined : d instanceof Blob || typeof d === 'string' ? d : JSON.stringify(d) });
    if (a.status === 401) sessionStorage.removeItem(F);
    const j = await a.json(); if (!j.ok) throw Error(j.fehler); return j;
  }
  return { da, rein, raus, ruf };
}
