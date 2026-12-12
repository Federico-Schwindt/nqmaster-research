// Arranque del panel: token, navegación por hash, franja de estado y refresco periódico.
import { h, $, clear, api, ApiError, token, setUnauthorizedHandler, fmtTs, ago, num, hideTip } from './util.js';
import { resumenView, mapaView, investigacionView, ajustesView, bitacoraView } from './views.js';

const VIEWS = { resumen: resumenView, mapa: mapaView, investigacion: investigacionView, ajustes: ajustesView, bitacora: bitacoraView };
const TITLES = { resumen: 'Resumen', mapa: 'Mapa', investigacion: 'Investigación', ajustes: 'Ajustes', bitacora: 'Bitácora' };
const STATE_MS = 5000, VIEW_MS = 20000;
const mounted = {};
let state = null, current = null, online = true, running = false, viewBusy = false, stateTimer = 0, viewTimer = 0;

const app = {
  state: () => state,
  setState(st) {
    state = st;
    drawStrip();
    drawNotices();
    for (const v of Object.values(mounted)) v.onState(st);
  },
  pollState,
  fail() { /* un refresco que falla no rompe la vista: queda el último dato */ },
};

// ------------------------------------------------------------------ franja de estado
function pill(label, value, tone, title) {
  return h('span', { class: 'pill', dataset: tone ? { tone } : {}, title: title || null },
    tone ? h('i', { class: 'dot', 'aria-hidden': 'true' }) : null, label ? h('span', { text: label }) : null, value ? h('b', { text: value }) : null);
}
function drawStrip() {
  const el = clear($('#strip'));
  if (!online) el.append(pill('', 'sin conexión con el panel', 'bad', 'No responde el servidor del panel; se muestra el último dato.'));
  if (!state) return;
  const st = state;
  if (st.demo) el.append(h('span', { class: 'pill', dataset: { tone: 'demo' }, title: 'Base de demostración: ningún número de esta pantalla es un resultado.', text: '▲ DATOS DEMO' }));
  if (st.replay) el.append(h('span', { class: 'pill', dataset: { tone: 'demo' }, title: 'Historia reproducida con datos reales; no es operación en vivo.', text: '↻ REPLAY' }));
  const mode = String(st.mode || '').toUpperCase();
  const m = pill('modo', mode, st.mode === 'live' ? 'bad' : st.mode === 'testnet' ? 'warn' : null,
    st.mode === 'live' ? 'Opera con dinero real' : st.mode === 'testnet' ? 'Exchange de prueba' : 'Simulado con precios reales');
  m.classList.add('mode');
  el.append(m);
  if (st.kill) el.append(pill('', '■ INTERRUPTOR ACTIVO', 'bad', 'Cierra todo y no opera hasta que lo levantes en Ajustes.'));
  else if (st.paused) el.append(pill('', '❚❚ EN PAUSA', 'warn', 'No se abren órdenes nuevas.'));
  else if (st.auto_pause) el.append(pill('', '❚❚ PAUSA AUTOMÁTICA', 'warn', 'Límite de pérdida diaria alcanzado: se reanuda mañana (UTC).'));
  else el.append(pill('', 'habilitado', 'ok', 'Sin pausa ni interruptor.'));
  const hb = (st.heartbeat || {}).runner;
  if (!hb) el.append(pill('corredor', 'sin señal', 'warn', 'El corredor todavía no escribió ningún latido.'));
  else if (st.replay) el.append(pill('corredor', 'replay', null, `Último latido hace ${ago(hb.age_s)}: fue una reproducción de historia, no un proceso en vivo.`));
  else el.append(pill('corredor', ago(hb.age_s), hb.age_s < 180 ? 'ok' : hb.age_s < 900 ? 'warn' : 'bad', 'Último latido del proceso que opera.'));
  const eff = st.risk_effective ?? st.risk_scale;
  el.append(pill('riesgo', `×${num(eff, 2)}`, Number(eff) < 1 ? 'warn' : null,
    `Riesgo efectivo = tu escala ×${num(st.risk_scale, 2)} × la del supervisor ×${num(st.llm_risk_scale ?? 1, 2)}.`));
  const v = st.validated || {};
  el.append(pill('validadas', `${v.accepted ?? 0}/${v.total ?? 0}`, null, 'Configuraciones con veredicto ACEPTADA sobre las que hay en la investigación.'));
  const llm = st.llm || {};
  el.append(pill('IA', llm.backend && llm.backend !== 'off' ? `${llm.backend}${llm.last_ts ? ` · ${ago((st.now - llm.last_ts) / 1000)}` : ''}` : 'apagada', null, 'Supervisor: motor y última revisión.'));
  const clock = pill('', `${fmtTs(st.now, 'time')} UTC`, null, 'Hora del servidor');
  clock.classList.add('clock');
  el.append(clock);
}

// ------------------------------------------------------------------ avisos fijos (replay, demo)
let noticeKey = '';
function drawNotices() {
  const st = state || {};
  const key = JSON.stringify([st.demo || false, st.replay || null]);
  if (key === noticeKey) return;
  noticeKey = key;
  const el = clear($('#notices'));
  const r = st.replay;
  if (r && typeof r === 'object') {
    const raw = r.sleeves;
    const sl = Array.isArray(raw) ? raw.join(', ') : raw && typeof raw === 'object' ? Object.keys(raw).join(', ') : raw ? String(raw) : '';
    const note = r.note && !/no es operaci[oó]n en vivo/i.test(String(r.note)) ? String(r.note) : '';   // la nota del corredor suele repetir el aviso
    el.append(h('div', { class: 'banner warn', role: 'note' },
      h('b', { text: 'Historia reproducida con datos reales (replay); no es operación en vivo. ' }),
      `${r.from && r.to ? `Período ${r.from} → ${r.to}. ` : ''}${sl ? `Mangas: ${sl}. ` : ''}${note}`));
  }
  if (st.demo) {
    el.append(h('div', { class: 'banner warn', role: 'note' },
      h('b', { text: 'Base de demostración. ' }), 'Ningún número de esta pantalla es un resultado: sirve solo para ver el panel.'));
  }
  el.hidden = !el.children.length;
}

// ------------------------------------------------------------------ navegación
function viewFromHash() {
  const m = location.hash.match(/^#\/([a-z]+)/);
  return m && VIEWS[m[1]] ? m[1] : 'resumen';
}
function route() {
  if (!running) return;
  const name = viewFromHash();
  if (current === name) return;
  hideTip();
  if (current && mounted[current] && mounted[current].hide) mounted[current].hide();
  for (const sec of document.querySelectorAll('.view')) sec.hidden = sec.id !== `view-${name}`;
  for (const a of document.querySelectorAll('.rail a')) {
    if (a.dataset.view === name) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  current = name;
  document.title = `HELIX · ${TITLES[name]}`;
  if (!mounted[name]) {
    mounted[name] = VIEWS[name]($(`#view-${name}`), app);
    if (state) mounted[name].onState(state);
  }
  if (mounted[name].show) mounted[name].show();
  window.scrollTo(0, 0);
  refreshView();
}

// ------------------------------------------------------------------ refresco
async function pollState() {
  try {
    const st = await api('state');
    online = true;
    app.setState(st);
    return true;
  } catch (e) {
    if (!(e instanceof ApiError)) { online = false; drawStrip(); }
    return false;
  }
}
async function refreshView() {
  const v = mounted[current];
  if (!v || viewBusy) return;
  viewBusy = true;
  try { await v.refresh(); } catch { /* queda el último dato; la franja avisa si no hay conexión */ }
  viewBusy = false;
}
function start() {
  if (running) return;
  running = true;
  $('#gate').hidden = true;
  $('#app').hidden = false;
  current = null;
  route();
  stateTimer = setInterval(() => { if (!document.hidden) pollState(); }, STATE_MS);
  viewTimer = setInterval(() => { if (!document.hidden) refreshView(); }, VIEW_MS);
}
function stop() {
  running = false;
  clearInterval(stateTimer); clearInterval(viewTimer);
  if (current && mounted[current] && mounted[current].hide) mounted[current].hide();
}
function showGate(msg) {
  stop();
  $('#app').hidden = true;
  $('#gate').hidden = false;
  const err = $('#gate-error');
  err.hidden = !msg;
  err.textContent = msg || '';
  $('#gate-token').value = '';
  $('#gate-token').focus();
}

// ------------------------------------------------------------------ arranque
setUnauthorizedHandler(() => { token.set(''); showGate('El token no es válido o cambió. Pegalo de nuevo.'); });

$('#gate-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const v = $('#gate-token').value.trim();
  if (!v) return;
  token.set(v);
  if (await pollState()) start();
  else if (online === false) {
    const err = $('#gate-error');
    err.hidden = false;
    err.textContent = 'No responde el servidor del panel.';
  }
});
$('#logout').addEventListener('click', () => { token.set(''); showGate(''); });
window.addEventListener('hashchange', route);
document.addEventListener('visibilitychange', () => { if (!document.hidden && running) { pollState(); refreshView(); } });

(async function boot() {
  const m = location.hash.match(/^#token=(.+)$/);
  if (m) {                                   // enlace de entrada: #token=...  (el hash nunca viaja al servidor)
    try { token.set(decodeURIComponent(m[1])); } catch { token.set(m[1]); }
    history.replaceState(null, '', `${location.pathname}#/resumen`);
  }
  if (!token.get()) { showGate(''); return; }
  if (await pollState()) start();
  else if (token.get()) { $('#gate').hidden = true; start(); }      // sin conexión: entra igual y avisa en la franja
}());
