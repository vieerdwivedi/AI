// Executes the monitor dashboard's own <script> against a live monitor with a stub DOM, then prints
// what it rendered as JSON. Used by tests/test_monitor.py (skipped when node is not installed).
//
//   node dashboard_smoke.js BASE_URL [PAGE_TOKEN] [FETCH_TOKEN]
//     PAGE_TOKEN   the ?token= the browser would have in its address bar (what the page sends to the API)
//     FETCH_TOKEN  token used here to download the page itself (defaults to PAGE_TOKEN)
const vm = require('vm');
const [base, pageToken = '', fetchToken = pageToken] = process.argv.slice(2);
const origin = new URL(base).origin;

class El {
  constructor(tag) { this.tag = tag; this.children = []; this.textContent = ''; this.className = ''; this.style = {};
    this.scrollTop = 0; this.clientHeight = 100; this.scrollHeight = 100; this.max = 0; this.value = 0; }
  append(...kids) { this.children.push(...kids); }
  replaceChildren(...kids) { this.children = kids; }
  text() { return [this.textContent, ...this.children.map(c => c.text())].filter(Boolean).join(' | '); }
}

(async () => {
  const headers = fetchToken ? { Authorization: 'Bearer ' + fetchToken } : {};
  const res = await fetch(origin + '/', { headers });
  if (!res.ok) { console.log(JSON.stringify({ pageStatus: res.status })); return; }
  const html = await res.text();
  const script = html.match(/<script>([\s\S]*)<\/script>/)[1];

  const created = [], byId = {};
  const document = {
    getElementById: id => (byId[id] ||= new El('#' + id)),
    createElement: tag => { created.push(tag); return new El(tag); },
  };
  const ctx = { document, location: { search: pageToken ? '?token=' + pageToken : '' },
    fetch: (p, opts) => fetch(origin + p, opts), setInterval: () => 0, URLSearchParams, Date, Math, Promise,
    Object, String, Array, JSON, Error, console };
  vm.createContext(ctx);
  vm.runInContext(script, ctx);          // runs the page script (it also kicks off a first refresh)
  await vm.runInContext('refresh()', ctx);  // run one full refresh and wait for it

  const t = id => byId[id] ? byId[id].text() : '';
  console.log(JSON.stringify({
    pageStatus: res.status, pill: t('pill'), pillClass: byId.pill ? byId.pill.className : '', title: t('title'), sub: t('sub'),
    run: t('run'), reasons: t('reasons'), plan: t('plan'), tiles: t('tiles'), alerts: t('alerts'), runs: t('runs'), events: t('events'),
    eventLines: byId.events ? byId.events.children.length : 0, createdTags: [...new Set(created)],
    progressValue: ((byId.plan ? byId.plan.children : []).find(c => c.tag === 'progress') || {}).value,
  }));
})().catch(e => { console.log(JSON.stringify({ crash: String(e && e.stack || e) })); process.exit(1); });
