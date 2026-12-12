// Arranque del panel: token, navegación por hash, franja de estado y refresco periódico.
import { h, $, clear, api, ApiError, token, setUnauthorizedHandler, fmtTs, ago, hideTip } from './util.js';
import { resumenView, planView, modulosView, campanaView, mapaView, supervisorView, bitacoraView, ajustesView } from './views.js';

const VIEWS = { resumen: resumenView, plan: planView, modulos: modulosView, campana: campanaView, mapa: mapaView, supervisor: supervisorView, bitacora: bitacoraView, ajustes: ajustesView };
const TITLES = { resumen: 'Resumen', plan: 'Plan del día', modulos: 'Módulos', campana: 'Campaña', mapa: 'Mapa', supervisor: 'Supervisor', bitacora: 'Bitácora', ajustes: 'Ajustes' };
const STATE_MS = 5000, VIEW_MS = 20000;
const mounted = {};
let state = null, current = null, online = true, running = false, stateTimer = 0, viewTimer = 0;
const busyViews = new Set();

const app = {
  state: () => state,
  setState(st) {
    state = st;
    drawStrip();
    drawNotices();
    for (const v of Object.values(mounted)) v.onState(st);
  },
  pollState,
  refresh: () => refreshView(),
  fail() { /* un refresco que falla no rompe la vista: queda el último dato */ },
};

// ------------------------------------------------------------------ franja de estado
function pill(label, value, tone, title) {
  return h('span', { class: 'pill', dataset: tone ? { tone } : {}, title: title || null },
    tone ? h('i', { class: 'dot', 'aria-hidden': 'true' }) : null, label ? h('span', { text: label }) : null, value ? h('b', { text: value }) : null);
}
function drawStrip() {
  const el = clear($('#strip'));
  if (!online) el.append(pill('', 'sin conexión con el panel', 'bad', 'No responde el programa del panel (¿se cerró la ventana negra?); se muestra el último dato.'));
  if (!state) return;
  const st = state, live = st.live || {};
  if (st.demo) el.append(h('span', { class: 'pill', dataset: { tone: 'demo' }, title: 'Datos simulados: ningún número de esta pantalla es un resultado.', text: '▲ DATOS DEMO' }));
  if (!live.nt_ok) el.append(pill('', 'no encuentro NinjaTrader', 'bad', `No existe la carpeta ${live.nt_dir}. Corregila en Ajustes.`));
  const notTaken = live.paused && live.pause_ack && (live.pause_ack.no || []).length;
  if (notTaken) el.append(pill('', '❚❚ PAUSA NO TOMADA', 'bad', `El archivo de pausa existe pero ${live.pause_ack.no.join(', ')} sigue operando: revisá el parámetro PauseFile.`));
  else if (live.paused) el.append(pill('', '❚❚ EN PAUSA', 'warn', 'Existe el archivo de pausa: NQMaster no abre operaciones nuevas.'));
  else el.append(pill('', 'habilitado', 'ok', 'Sin archivo de pausa: NQMaster opera normalmente.'));
  el.append(pill('mercado', st.market_open ? 'abierto' : 'cerrado', null, 'Horario de los futuros del CME (no contempla feriados).'));
  const withTele = (st.accounts || []).filter((a) => a.age_s != null);
  if (!withTele.length) el.append(pill('estrategia', 'sin telemetría', 'warn', 'NQMaster todavía no escribió telemetría: compilá el NQMaster.cs nuevo y activá la estrategia.'));
  else {
    const age = Math.min(...withTele.map((a) => a.age_s));
    const tone = !st.market_open ? null : age < 420 ? 'ok' : age < 900 ? 'warn' : 'bad';
    el.append(pill('estrategia', ago(age), tone, 'Última vez que NQMaster escribió su estado (lo hace al menos cada 5 minutos mientras corre).'));
  }
  const open = (st.accounts || []).filter((a) => a.pos).length;
  el.append(pill('cuentas', `${(st.accounts || []).length}${open ? ` · ${open} con posición` : ''}`, null, 'Cuentas que el panel conoce.'));
  const tk = st.tracking;
  if (tk) el.append(pill('vs. investigación', tk.status, tk.status === 'muy por debajo' ? 'bad' : tk.status === 'por debajo' ? 'warn' : null,
    'Lo operado contra lo esperado por la investigación, módulo por módulo. Detalle en Módulos.'));
  const llm = st.llm || {};
  el.append(pill('supervisor', llm.backend && llm.backend !== 'off' ? `${llm.status || 'encendido'}${llm.last_ts ? ` · ${ago((st.now - llm.last_ts) / 1000)}` : ''}` : 'apagado', null, 'Claude como supervisor: estado y última revisión.'));
  const clock = pill('', fmtTs(st.now, 'time'), null, 'Hora de esta PC');
  clock.classList.add('clock');
  el.append(clock);
}

// ------------------------------------------------------------------ avisos fijos (demo)
let noticeKey = '';
function drawNotices() {
  const st = state || {};
  const key = JSON.stringify([st.demo || false]);
  if (key === noticeKey) return;
  noticeKey = key;
  const el = clear($('#notices'));
  if (st.demo) {
    el.append(h('div', { class: 'banner warn', role: 'note' },
      h('b', { text: 'Datos de demostración. ' }), 'Operaciones sorteadas para mostrar el panel: ningún número de esta pantalla es un resultado ni una proyección. El panel real se abre con el acceso directo "Panel NQMaster".'));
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
  document.title = `NQMaster · ${TITLES[name]}`;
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
  const name = current, v = mounted[name];
  if (!v || busyViews.has(name)) return;     // por vista: un refresco lento de una pantalla no frena a la siguiente
  busyViews.add(name);
  try { await v.refresh(); } catch (e) { if (!(e instanceof ApiError) && !(e instanceof TypeError && /fetch/i.test(e.message))) console.error(e); }   // queda el último dato; la franja avisa si no hay conexión
  busyViews.delete(name);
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
    err.textContent = 'No responde el programa del panel.';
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
