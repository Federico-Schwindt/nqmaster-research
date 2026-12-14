// Las cinco vistas del panel. Cada una arma su esqueleto una vez y después solo actualiza datos.
import { h, add, clear, num, signed, pct, signedPct, price, signClass, fmtTs, fmtDate, api, ApiError, toast, tipRow, glyph } from './util.js';
import { createEquityPanel, renderCalendar, renderHBars, weightBar } from './charts.js';
import { createGraph, GROUPS, KINDS, kindInfo, kindColor } from './graph.js';

// ------------------------------------------------------------------ piezas comunes
const empty = (text = 'sin datos todavía') => h('div', { class: 'empty', text });
function card(label, ...headRight) {
  const head = h('div', { class: 'card-h' }, h('h2', { class: 'label', text: label }), ...headRight);
  const body = h('div', { class: 'card-b' });
  const el = h('section', { class: 'card' }, head, body);
  return { el, head, body };
}
function seg(options, value, onChange, label) {
  const el = h('div', { class: 'seg', role: 'group', 'aria-label': label });
  const set = (v) => { for (const b of el.children) b.setAttribute('aria-pressed', String(b.dataset.v === String(v))); };
  for (const [v, text] of options) {
    el.append(h('button', { type: 'button', dataset: { v: String(v) }, text, onclick: () => { set(v); onChange(v); } }));
  }
  set(value);
  el.set = set;
  return el;
}
const viewHead = (title, sub) => h('div', { class: 'view-h' }, h('h1', { text: title }), sub ? h('p', { text: sub }) : null);
const kv = (pairs) => h('div', { class: 'kv' }, pairs.filter(Boolean).map(([k, v, cls]) => h('div', null, h('span', { class: 'k', text: k }), h('span', { class: `v ${cls || ''}`, text: v }))));
const sub = (text) => h('div', { class: 'label sub', style: { marginTop: '0' }, text });
const stack = (gap, ...kids) => h('div', { class: 'stack', style: { gap: `${gap}px` } }, ...kids);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const isoDay = (v) => String(v ?? '').replace(/^(\d{4})(\d{2})(\d{2})$/, '$1-$2-$3');
/** Tabla simple: cols = [{label, cls, hide}], rows = arrays de celdas (texto, nodo o {text, cls}). */
function table(cols, rows, { max } = {}) {
  const cell = (c, v) => {
    const o = v && typeof v === 'object' && !v.nodeType ? v : { text: v };
    const td = h('td', { class: `${c.cls || ''} ${c.hide ? 'hide-sm' : ''} ${o.cls || ''}` });
    add(td, o.node || (o.text ?? '—'));
    return td;
  };
  return h('div', { class: `scroll-x${max ? ' scroll-y' : ''}`, style: max ? { maxHeight: `${max}px` } : null }, h('table', { class: 'tbl' },
    h('thead', null, h('tr', null, cols.map((c) => h('th', { class: `${c.cls || ''} ${c.hide ? 'hide-sm' : ''}`, title: c.title || null, text: c.label })))),
    h('tbody', null, rows.map((r) => h('tr', null, r.map((v, i) => cell(cols[i], v)))))));
}

function verdictChip(v) {
  if (v === 'ACEPTADA') return h('span', { class: 'chip ok', text: '✓ Aceptada' });
  if (v === 'elegida, rechazada') return h('span', { class: 'chip bad', title: 'Elegida en IS, rechazada en la comprobación', text: '✕ Rechazada' });
  if (v === 'control') return h('span', { class: 'chip warn', title: 'Mismas características con el objetivo mezclado', text: '◇ Control nulo' });
  return h('span', { class: 'chip', text: v || 'sin veredicto' });
}
function levelChip(level) {
  if (level === 'error' || level === 'critico') return h('span', { class: 'chip bad', text: level === 'critico' ? '✕ Crítico' : '✕ Error' });
  if (level === 'warn' || level === 'aviso') return h('span', { class: 'chip warn', text: '▲ Aviso' });
  return h('span', { class: 'chip', text: '· Info' });
}
/** Parámetros de una decisión: en línea si son cortos, plegados si son largos. */
function paramsBlock(p) {
  if (!p || typeof p !== 'object' || !Object.keys(p).length) return null;
  const txt = JSON.stringify(p);
  if (txt.length <= 140) return h('div', { class: 'meta' }, h('span', { style: { overflowWrap: 'anywhere' }, text: txt }));
  return h('details', { class: 'params' }, h('summary', { text: 'Ver parámetros' }), h('pre', { tabindex: '0', text: JSON.stringify(p, null, 2) }));
}
const ACTOR = { human: 'Humano', llm: 'Supervisor IA', supervisor: 'Supervisor IA', risk: 'Riesgo', system: 'Sistema' };
function decisionRow(d) {
  return h('div', { class: 'row' },
    h('div', { class: 'meta' },
      h('span', { class: 'chip', text: ACTOR[d.actor] || d.actor || '—' }),
      h('span', { class: 'mono', style: { color: 'var(--ink)' }, text: d.action || '—' }),
      h('span', { class: `chip ${d.applied ? 'ok' : ''}`, text: d.applied ? '✓ Aplicada' : '○ Sin aplicar' }),
      h('span', { text: `${fmtTs(d.ts)} UTC` }),
      d.backend ? h('span', { text: d.backend }) : null),
    d.rationale ? h('div', { class: 'why', text: d.rationale }) : null,
    paramsBlock(d.params));
}

// ================================================================== RESUMEN
export function resumenView(root, app) {
  const T = {};
  const tile = (key, label) => {
    const v = h('div', { class: 'v', text: '—' }), sb = h('div', { class: 'sub' });
    const lb = h('h2', { class: 'label', text: label });
    T[key] = { v, sub: sb, label: lb };
    return h('section', { class: 'card kpi' }, lb, v, sb);
  };
  const kpis = h('div', { class: 'grid g-kpi' },
    tile('equity', 'Capital'), tile('day', 'P&L del día'), tile('total', 'P&L total'), tile('sharpe', 'Sharpe'),
    tile('win', 'Días ganadores'), tile('pf', 'Profit factor'), tile('dd', 'Caída máxima'), tile('lev', 'Apalancamiento'));

  // curva de capital
  let range = '90', asTable = false, lastEq = null;
  const tableBtn = h('button', { class: 'btn small ghost', type: 'button', 'aria-pressed': 'false', text: 'Tabla', title: 'Ver los mismos datos como tabla',
    onclick: () => { asTable = !asTable; tableBtn.setAttribute('aria-pressed', String(asTable)); tableBtn.textContent = asTable ? 'Gráfico' : 'Tabla'; eqChart.hidden = asTable; eqTable.hidden = !asTable; } });
  const eq = card('Curva de capital', h('span', { class: 'grow' }),
    seg([['30', '30 d'], ['90', '90 d'], ['365', '1 a'], ['0', 'Todo']], range, (v) => { range = v; loadEquity().catch(app.fail); }, 'Rango de la curva'), tableBtn);
  const eqChart = h('div'), eqTable = h('div', { hidden: true });
  eq.body.append(eqChart, eqTable);
  const panel = createEquityPanel(eqChart);

  // calendario
  let month = null, lastCal = null;
  const calNav = h('div', { class: 'cal-nav' });
  const cal = card('Calendario', calNav);
  const calBody = h('div');
  cal.body.append(calBody);

  // riesgo y mercado
  const ctx = card('Riesgo y mercado');
  let ctxKey = '';

  // posiciones y operaciones
  const posCount = h('span', { class: 'note' });
  const pos = card('Posiciones abiertas', h('span', { class: 'grow' }), h('div', { class: 'chips' }, posCount,
    h('span', { class: 'chip long' }, h('i', { class: 'sq' }), 'Largo'), h('span', { class: 'chip short' }, h('i', { class: 'sq' }), 'Corto')));
  const fills = card('Últimas operaciones');
  let lastPos = null, lastFills = null;

  // dos columnas independientes en escritorio; en pantallas angostas se apilan en el orden 1..5
  [eq, cal, ctx, pos, fills].forEach((c, i) => { c.el.style.order = String(i + 1); });
  root.append(viewHead('Resumen', 'Capital, resultado y exposición. Horas en UTC.'), kpis,
    h('div', { class: 'cols' }, h('div', { class: 'col' }, eq.el, pos.el), h('div', { class: 'col' }, cal.el, ctx.el, fills.el)));

  // lo operado contra el backtest de los mismos días (lo calcula el corredor en cada rebalanceo)
  function trackBlock(tk) {
    const t = tk && tk.seguimiento;
    if (!t || !t.n) return null;
    const bad = t.veredicto === 'frenar y revisar', warn = t.veredicto === 'atención';
    return [
      h('div', { class: 'chips' }, sub('Seguimiento vs. backtest'), h('span', { class: `chip${bad ? ' short' : ''}`, text: t.veredicto })),
      kv([['Real', signedPct(t.real_total, 1), signClass(t.real_total, 3)], ['Modelo', signedPct(t.modelo_total, 1), signClass(t.modelo_total, 3)],
        ['Brecha anual', signedPct(t.brecha_anual, 1), bad || warn ? 'down' : '']]),
      h('p', { class: 'note', text: `${t.n} días (${t.desde} → ${t.hasta}). Brecha = real − modelo, ± ${pct(t.brecha_anual_error, 1)} de error. Negativa y sostenida quiere decir que operar cuesta más de lo que supone el backtest.` }),
    ];
  }

  function drawContext(st) {
    const key = JSON.stringify([st.risk_scale, st.llm_risk_scale, st.market_context, st.last_rebalance, st.tracking]);
    if (key === ctxKey) return;
    ctxKey = key;
    const mc = st.market_context, lr = st.last_rebalance;
    clear(ctx.body).append(stack(12,
      kv([['Riesgo efectivo', `×${num(st.risk_effective, 2)}`, st.risk_effective < 1 ? 'down' : ''], ['Tu escala', `×${num(st.risk_scale, 2)}`], ['Escala del supervisor', `×${num(st.llm_risk_scale, 2)}`]]),
      h('p', { class: 'note', text: 'Riesgo efectivo = tu escala × la del supervisor. El supervisor solo puede bajar la suya.' }),
      mc && typeof mc === 'object' ? [
        h('div', { class: 'chips' }, sub('Mercado'), h('span', { class: 'chip', text: `Régimen: ${mc.label ?? '—'}` })),
        kv([['BTC 1 d', signedPct(mc.btc_ret_1d, 1), signClass(mc.btc_ret_1d, 3)], ['BTC 7 d', signedPct(mc.btc_ret_7d, 1), signClass(mc.btc_ret_7d, 3)],
          ['BTC 30 d', signedPct(mc.btc_ret_30d, 1), signClass(mc.btc_ret_30d, 3)], ['Vol. BTC 30 d', pct(mc.btc_vol_30d, 0)],
          ['Amplitud 30 d', pct(mc.amplitud_30d, 0)], ['Funding anual', signedPct(mc.funding_anual_universo, 1)]]),
        h('p', { class: 'note', text: `${mc.fuente ? `Fuente: ${mc.fuente}. ` : ''}Amplitud = parte del universo${Array.isArray(mc.universo) ? ` (${mc.universo.length} activos)` : ''} que sube en 30 días.${mc.ts ? ` Dato del ${fmtTs(mc.ts)} UTC.` : ''}` }),
      ] : empty('sin contexto de mercado todavía'),
      trackBlock(st.tracking),
      lr && lr.ts ? h('p', { class: 'note', text: `Último rebalanceo: ${fmtTs(lr.ts)} UTC · ${lr.orders ?? 0} órdenes · ${lr.targets ?? 0} objetivos.` }) : null));
  }
  function onState(st) {
    const k = st.kpis || {};
    const set = (key, text, cls, sb) => { T[key].v.textContent = text; T[key].v.className = `v ${cls || ''}`; T[key].sub.textContent = sb || ''; };
    T.equity.v.className = 'v';
    clear(T.equity.v).append(num(st.equity), h('small', { text: 'USDT' }));
    T.equity.sub.textContent = st.equity == null ? 'sin datos todavía' : `máx. ${num(st.equity_peak)} · ${pct(st.drawdown, 1)} del máx.`;
    const stale = st.pnl_day_date && st.today && st.pnl_day_date !== st.today;
    T.day.label.textContent = stale ? `P&L del ${fmtDate(st.pnl_day_date).replace(/ \d{4}$/, '')}` : 'P&L del día';
    set('day', signed(st.pnl_day), signClass(st.pnl_day), stale ? `${signedPct(st.pnl_day_pct)} · último día con datos` : `${signedPct(st.pnl_day_pct)} hoy`);
    set('total', signed(st.pnl_total), signClass(st.pnl_total), `${signedPct(st.pnl_total_pct)} desde ${num(st.start_equity, 0)}`);
    const short = k.days > 0 && k.days < 30 ? ' · muestra corta' : '';
    set('sharpe', num(k.sharpe, 2), '', k.days ? `${k.days} días · vol ${pct(k.vol, 1)}${short}` : 'sin días cerrados todavía');
    set('win', pct(k.win_days, 1), '', k.days ? `mejor ${signedPct(k.best_day)} · peor ${signedPct(k.worst_day)}` : '');
    set('pf', num(k.profit_factor, 2), '', k.days ? `esperanza ${signed(k.expectancy_day)} USDT/día` : '');
    set('dd', pct(k.max_dd, 1), k.max_dd < -0.00005 ? 'down' : '', k.days ? `actual ${pct(st.drawdown, 1)}${k.cagr != null ? ` · CAGR ${signedPct(k.cagr, 1)}` : ''}` : '');
    set('lev', st.gross == null ? '—' : `${num(st.gross, 2)}×`, '', st.gross == null ? '' : `neto ${signed(st.net, 2)}× · abierto ${signed(st.upnl)} USDT`);
    drawContext(st);
  }

  function drawEqTable(d) {
    clear(eqTable);
    const rows = [...(d.daily || [])].reverse();
    if (!rows.length) { eqTable.append(empty()); return; }
    const R = { cls: 'r' };
    eqTable.append(table([{ label: 'Fecha' }, { label: 'P&L', ...R }, { label: 'Retorno', ...R }, { label: 'Capital', ...R }, { label: 'Comisiones', ...R, hide: true },
      { label: 'Funding', ...R, hide: true }, { label: 'Rotación', ...R, hide: true }, { label: 'Apal.', ...R, hide: true, title: 'Apalancamiento bruto al cierre' }, { label: 'Oper.', ...R }],
    rows.map((r) => [fmtDate(r.date), { text: signed(r.pnl), cls: signClass(r.pnl) }, { text: signedPct(r.ret), cls: signClass(r.ret, 4) }, num(r.equity), num(r.fees), signed(r.funding),
      pct(r.turnover, 0), r.gross ? `${num(r.gross, 2)}×` : '—', String(r.trades ?? '—')]), { max: 420 }));
  }
  async function loadEquity() {
    const d = await api(`equity${range !== '0' ? `?days=${range}` : ''}`);
    if (same(d, lastEq)) return;
    lastEq = d;
    panel.update(d);
    drawEqTable(d);
  }
  async function loadCalendar(m) {
    if (m !== undefined) month = m;
    const d = await api(`calendar${month ? `?month=${month}` : ''}`);
    month = d.month;
    if (same(d, lastCal)) return;
    lastCal = d;
    renderCalendar(calNav, calBody, d, { onNav: (to) => loadCalendar(to).catch(app.fail), today: new Date().toISOString().slice(0, 10) });
  }
  function drawPositions(rows) {
    clear(pos.body);
    posCount.textContent = rows.length ? `${rows.length} abiertas` : '';
    if (!rows.length) { pos.body.append(empty('sin posiciones abiertas')); return; }
    const maxAbs = rows.reduce((a, r) => Math.max(a, Math.abs(r.weight || 0)), 1e-6);
    const R = { cls: 'r' };
    pos.body.append(table([{ label: 'Símbolo' }, { label: 'Lado', hide: true }, { label: 'Peso', title: 'Peso sobre el capital: + largo, − corto' }, { label: 'Nocional', ...R, hide: true },
      { label: 'Entrada', ...R, hide: true }, { label: 'Marca', ...R, hide: true }, { label: 'P&L abierto', ...R }],
    rows.map((r) => [
      { node: [h('div', { class: 'sym', text: r.symbol }), (r.sleeves || []).length
        ? h('div', { class: 'dimmer sleeve-tags' }, r.sleeves.map((x) => h('span', { text: x }))) : null] },      // una manga por línea si no entran
      { node: h('span', { class: `chip ${r.side}` }, h('i', { class: 'sq' }), r.side === 'long' ? 'Largo' : 'Corto') },
      { node: weightBar(r.weight || 0, maxAbs) },
      num(r.notional, 0), price(r.entry), price(r.mark), { text: signed(r.upnl), cls: signClass(r.upnl) }])));
  }
  function drawFills(rows) {
    clear(fills.body);
    if (!rows.length) { fills.body.append(empty('sin operaciones todavía')); return; }
    fills.body.append(h('div', { class: 'list' }, rows.map((f) => {
      const buy = String(f.side).toUpperCase() === 'BUY';
      return h('div', { class: 'row fill' },
        h('span', { class: `chip ${buy ? 'long' : 'short'}` }, h('i', { class: 'sq' }), buy ? 'Compra' : 'Venta'),
        h('div', { style: { minWidth: '0' } }, h('div', { class: 'a', text: f.symbol }),
          h('div', { class: 'b' }, h('span', { text: `${price(f.qty)} a ${price(f.price)}` }), h('span', { text: `com. ${num(f.fee, 2)}` }))),
        h('div', { class: 'c' },
          h('div', { class: f.realized ? signClass(f.realized) : 'dimmer', text: f.realized ? signed(f.realized) : '—' }),
          h('div', { class: 'b', text: fmtTs(f.ts) })));
    })));
  }
  async function refresh() {
    const [p, f] = await Promise.all([api('positions'), api('fills?limit=12'), loadEquity(), loadCalendar()]);
    if (!same(p, lastPos)) { lastPos = p; drawPositions(p.positions || []); }
    if (!same(f, lastFills)) { lastFills = f; drawFills(f.fills || []); }
  }
  return { refresh, onState };
}

// ================================================================== MAPA
const METRIC = {
  ic_oos: 'IC fuera de muestra', ic_is: 'IC en muestra', ic_nulo: 'IC control nulo', t_ic_oos: 't del IC (OOS)', hit_rate: 'Acierto de signo', folds: 'Tramos walk-forward',
  horizon_days: 'Horizonte (días)', universo: 'Universo', sharpe_is: 'Sharpe IS', sharpe_oos: 'Sharpe OOS', config: 'Configuración',
};
function metricText(k, v) {
  if (typeof v !== 'number') return String(v);
  if (k === 'hit_rate') return pct(v, 1);
  if (Number.isInteger(v)) return num(v, 0);
  return num(v, Math.abs(v) < 1 ? 3 : 2);
}
const STATUS = { champion: ['ok', '★ Campeón'], sombra: ['warn', '◌ En sombra'], rechazado: ['bad', '✕ Rechazado'] };
const statusChip = (st) => { const [cls, text] = STATUS[String(st || '').toLowerCase()] || ['', st || 'sin estado']; return h('span', { class: `chip ${cls}`, text }); };

export function mapaView(root, app) {
  // ---- tarjeta del mapa
  const search = h('input', { type: 'search', placeholder: 'Buscar nodo…', 'aria-label': 'Buscar nodo en el mapa', spellcheck: 'false' });
  const found = h('span', { class: 'note', 'aria-live': 'polite' });
  const listBtn = h('button', { class: 'btn small ghost', type: 'button', 'aria-pressed': 'false', text: 'Ver como lista' });
  const wrap = h('div', { class: 'graph-wrap' });
  const stat = h('div', { class: 'graph-stat' });
  const autoBtn = h('button', { class: 'btn small icon', type: 'button' });
  const hud = h('div', { class: 'graph-hud' },
    h('button', { class: 'btn small icon', type: 'button', 'aria-label': 'Alejar', text: '−', onclick: () => graph.zoomBy(1 / 1.25) }),
    h('button', { class: 'btn small icon', type: 'button', 'aria-label': 'Acercar', text: '+', onclick: () => graph.zoomBy(1.25) }),
    autoBtn);
  const legend = h('div', { class: 'legend' });
  const listBox = h('div', { class: 'node-list', hidden: true });
  const mapEmpty = empty('sin datos todavía: el mapa se llena cuando corre la investigación y el corredor');
  const map = card('Cáscara neuronal · mapa de conocimiento');
  map.body.append(h('div', { class: 'map-tools', style: { marginBottom: '10px' } }, search, found, listBtn), wrap, mapEmpty, listBox, legend);

  const nodeCard = card('Nodo seleccionado');
  nodeCard.el.classList.add('node-card');
  const graph = createGraph(wrap, { onPin: drawNode, onChange: drawLegend });
  wrap.append(stat, hud);
  const setAutoBtn = () => { const on = graph.isAuto(); autoBtn.textContent = on ? '❚❚' : '▶'; autoBtn.setAttribute('aria-label', on ? 'Pausar la rotación' : 'Reanudar la rotación'); autoBtn.title = on ? 'Pausar la rotación' : 'Reanudar la rotación'; };
  autoBtn.addEventListener('click', () => { graph.toggleAuto(); setAutoBtn(); });
  setAutoBtn();
  search.addEventListener('input', () => {
    const m = graph.setQuery(search.value);
    found.textContent = search.value.trim() ? `${m.length} coincidencias` : '';
  });
  search.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    const m = graph.setQuery(search.value);
    if (m.length) graph.pin(m[0].id, { focus: true });
  });
  listBtn.addEventListener('click', () => {
    const on = listBtn.getAttribute('aria-pressed') !== 'true';
    listBtn.setAttribute('aria-pressed', String(on));
    listBtn.textContent = on ? 'Ver como esfera' : 'Ver como lista';
    listBox.hidden = !on; wrap.hidden = on;
    if (on) drawList();
  });

  function drawLegend() {
    clear(legend);
    const counts = graph.kinds();
    const byGroup = new Map();
    for (const kind of [...Object.keys(KINDS).filter((k) => counts.has(k)), ...[...counts.keys()].filter((k) => !KINDS[k])]) {
      const g = kindInfo(kind).group;
      if (!byGroup.has(g)) byGroup.set(g, []);
      byGroup.get(g).push(kind);
    }
    for (const [g, kinds] of byGroup) {
      legend.append(h('div', { class: 'grp' }, h('span', { text: GROUPS[g].label }), kinds.map((kind) => {
        const info = kindInfo(kind), off = graph.isKindHidden(kind);
        return h('button', { class: 'chip', type: 'button', 'aria-pressed': String(!off), title: off ? 'Mostrar' : 'Ocultar',
          onclick: () => graph.setKindHidden(kind, !off) },
        glyph(info.shape, kindColor(kind)), info.plural, h('span', { class: 'cnt', text: String(counts.get(kind)) }));
      })));
    }
  }
  function drawList() {
    clear(listBox);
    const all = graph.list();
    const kinds = [...new Set(all.map((n) => n.kind))].sort((a, b) => kindInfo(a).plural.localeCompare(kindInfo(b).plural));
    for (const kind of kinds) {
      const info = kindInfo(kind);
      const items = all.filter((n) => n.kind === kind).sort((a, b) => b.weight - a.weight || a.label.localeCompare(b.label));
      listBox.append(h('div', null, h('div', { class: 'label sub', text: `${info.plural} · ${items.length}` }),
        h('div', { class: 'chips' }, items.map((n) => h('button', { class: 'chip', type: 'button', style: { textTransform: 'none', letterSpacing: '0' },
          onclick: () => graph.pin(n.id, { focus: true }) }, glyph(info.shape, kindColor(kind)), n.label)))));
    }
  }
  function drawNode(n) {
    clear(nodeCard.body);
    if (!n) { nodeCard.body.append(empty('Tocá un nodo del mapa para ver qué es y con qué se conecta.')); return; }
    const info = kindInfo(n.kind);
    nodeCard.body.append(stack(12,
      h('div', { class: 'ttl', text: n.label }),
      h('div', { class: 'chips' }, h('span', { class: 'chip' }, glyph(info.shape, kindColor(n.kind)), info.label), h('span', { class: 'chip', text: GROUPS[info.group].label }),
        h('button', { class: 'chip', type: 'button', onclick: () => graph.pin(null), text: '✕ Soltar' })),
      kv([['Peso', num(n.weight, 2)], ['Enlaces', String(n.neighbors.length)], n.updated_at ? ['Actualizado', fmtTs(n.updated_at)] : null]),
      n.data != null ? h('div', null, sub('Datos'), h('pre', { tabindex: '0', text: JSON.stringify(n.data, null, 2) })) : null,
      n.neighbors.length ? h('div', null, sub('Vecinos'),
        h('div', { class: 'nb' }, n.neighbors.map((v) => {
          const vi = kindInfo(v.kind);
          return h('button', { type: 'button', onclick: () => graph.pin(v.id, { focus: true }) },
            glyph(vi.shape, kindColor(v.kind)), h('span', { class: 'l', text: v.label }), h('span', { class: 'k', text: `${v.dir === 'out' ? '→' : '←'} ${v.edge || ''}` }));
        }))) : null));
  }
  drawNode(null);

  // ---- lo que aprendió el modelo
  const ml = card('Lo que aprendió el modelo');
  let lastMl = null, showAll = false;
  const impTip = (it) => [h('div', { class: 'tip-t', text: it.label }), tipRow('Importancia', num(it.value, 5)),
    h('div', { text: it.value < 0 ? 'Negativa: al mezclarla el modelo no empeora (ruido).' : 'Caída del IC al mezclar esta característica.' })];
  function drawMl(d) {
    clear(ml.body);
    const models = d.models || [];
    const m = d.champion || d.shadow || models[0];
    const live = d.ml_live && typeof d.ml_live === 'object' ? d.ml_live : null;
    if (!m && !live) { ml.body.append(empty('sin modelo entrenado todavía')); return; }
    const parts = [];
    if (!d.champion) parts.push(h('div', { class: 'banner warn', text: 'Ningún modelo pasó el protocolo; el mejor queda en sombra: se mide con datos nuevos pero no mueve dinero.' }));
    if (m) {
      const imp = m.importance || [];
      const bars = h('div');
      renderHBars(bars, (showAll ? imp : imp.slice(0, 12)).map((x) => ({ label: x.feature, value: x.value })),
        { fmt: (v) => num(v, 4), color: 'var(--orange)', label: 'Importancia por permutación', tip: impTip });
      parts.push(
        h('div', { class: 'chips' }, h('span', { class: 'mono', style: { fontWeight: '600', fontSize: '15px' }, text: m.name || `modelo ${m.id}` }), statusChip(m.status)),
        kv([['Entrenado', m.trained_at ? fmtTs(m.trained_at, 'date') : '—'], m.train_rows != null ? ['Filas', num(m.train_rows, 0)] : null,
          ...Object.entries(m.metrics || {}).slice(0, 10).map(([k, v]) => [METRIC[k] || k, metricText(k, v)])]),
        h('div', null, sub(`Importancia de las características (permutación)${imp.length > 12 && !showAll ? ` · 12 de ${imp.length}` : ''}`), bars),
        imp.length > 12 ? h('button', { class: 'btn small ghost', type: 'button', text: showAll ? 'Ver solo las 12 primeras' : `Ver las ${imp.length}`, onclick: () => { showAll = !showAll; drawMl(d); } }) : null);
    }
    if (live) {
      const top = Array.isArray(live.top_features) ? live.top_features.filter((x) => Array.isArray(x) && x.length >= 2).map(([label, value]) => ({ label: String(label), value: Number(value) || 0 })) : [];
      const bars = h('div');
      if (top.length) renderHBars(bars, top, { fmt: (v) => num(v, 4), color: 'var(--orange)', label: 'Características que más pesan hoy', tip: impTip });
      parts.push(h('div', null, sub('Seguimiento con datos nuevos'), stack(10,
        h('div', { class: 'chips' }, h('span', { class: 'chip warn', text: `◌ ${live.status || 'sin estado'}` }), live.ts ? h('span', { class: 'note', text: `dato del ${fmtTs(live.ts)} UTC` }) : null),
        kv([live.ic_30d != null ? ['IC 30 d', num(live.ic_30d, 3)] : null, live.ic_90d != null ? ['IC 90 d', num(live.ic_90d, 3)] : null, live.ic_365d != null ? ['IC 365 d', num(live.ic_365d, 3)] : null,
          live.horizon_days != null ? ['Horizonte (días)', num(live.horizon_days, 0)] : null, live.fits != null ? ['Reentrenos', num(live.fits, 0)] : null,
          live.train_rows != null ? ['Filas', num(live.train_rows, 0)] : live.rows != null ? ['Filas', num(live.rows, 0)] : null]),
        top.length ? h('div', null, sub('Características que más pesan hoy'), bars) : null)));
    }
    const others = models.filter((x) => !m || x.id !== m.id);
    if (others.length) {
      parts.push(h('div', null, sub('Otros modelos'), h('div', { class: 'list' }, others.slice(0, 6).map((x) => h('div', { class: 'row' }, h('div', { class: 'meta' },
        h('span', { class: 'mono', style: { color: 'var(--ink)' }, text: x.name || `modelo ${x.id}` }), statusChip(x.status),
        x.metrics && x.metrics.ic_oos != null ? h('span', { text: `IC OOS ${num(x.metrics.ic_oos, 3)}` }) : null,
        x.metrics && x.metrics.sharpe_oos != null ? h('span', { text: `Sharpe OOS ${num(x.metrics.sharpe_oos, 2)}` }) : null))))));
    }
    ml.body.append(stack(12, parts));
  }

  // ---- lo que sabe el supervisor
  const brain = card('Lo que sabe el supervisor');
  let lastBrain = null, lastBackend = null;
  function drawBrain(d) {
    clear(brain.body);
    const llm = (app.state() || {}).llm || {};
    const lessons = d.lessons || [], decisions = d.decisions || [], exps = d.experiments || [];
    const rep = d.supervisor_report && typeof d.supervisor_report === 'object' ? d.supervisor_report : null;
    const out = rep && rep.out && typeof rep.out === 'object' ? rep.out : null;
    const left = [], right = [];
    const on = llm.backend && llm.backend !== 'off';
    left.push(h('div', { class: 'note', text: on
      ? `Motor: ${llm.backend}. Última revisión: ${llm.last_ts ? `${fmtTs(llm.last_ts)} UTC` : 'todavía ninguna'}.`
      : out ? 'El supervisor está apagado ahora (llm_backend = off): no revisa solo. Abajo queda su última revisión; se enciende en Ajustes.'
        : 'El supervisor está apagado (llm_backend = off): no hay revisiones todavía. Se enciende en Ajustes. Las lecciones de abajo salen de la investigación.' }));
    if (out) {
      const reg = out.regime || {}, risk = out.risk || {};
      left.push(h('div', null, sub(`Última revisión · ${fmtTs(rep.ts)} UTC`), stack(10,
        out.assessment ? h('p', { class: 'why', style: { color: 'var(--ink)', fontSize: '13.5px' }, text: out.assessment }) : null,
        h('div', { class: 'chips' },
          reg.label ? h('span', { class: 'chip', text: `Régimen: ${reg.label}${reg.confidence != null ? ` · confianza ${pct(reg.confidence, 0)}` : ''}` }) : null,
          risk.action ? h('span', { class: `chip ${risk.action === 'mantener' ? '' : 'warn'}`, text: `Riesgo: ${risk.action}${risk.action === 'ajustar_escala' ? ` a ×${num(risk.llm_risk_scale, 2)}` : ''}` }) : null,
          h('span', { class: `chip ${rep.applied ? 'ok' : ''}`, text: rep.applied ? '✓ Aplicada' : '○ Sin cambios' })),
        reg.evidence ? h('p', { class: 'note', text: `Evidencia del régimen: ${reg.evidence}` }) : null,
        risk.reason ? h('p', { class: 'note', text: `Motivo: ${risk.reason}` }) : null,
        rep.note ? h('p', { class: 'note', text: `Resultado: ${rep.note}` }) : null)));
      if ((out.alerts || []).length) {
        left.push(h('div', null, sub('Alertas'), h('div', { class: 'list' }, out.alerts.map((a) => h('div', { class: 'row' },
          h('div', { class: 'meta' }, levelChip(a.severity), h('span', { class: 'ttl', text: a.title || '' })), a.detail ? h('div', { class: 'why', text: a.detail }) : null)))));
      }
      if ((out.questions || []).length) {
        left.push(h('div', null, sub('Preguntas para vos'), h('div', { class: 'list' }, out.questions.map((q) => h('div', { class: 'row' }, h('div', { class: 'msg', text: String(q) }))))));
      }
    }
    // la revisión que ya se muestra arriba no se repite como decisión
    const shown = decisions.filter((d) => !(out && d.action === 'review' && d.rationale === out.assessment));
    if (shown.length) left.push(h('div', null, sub('Últimas decisiones'), h('div', { class: 'list' }, shown.slice(0, 5).map(decisionRow))));
    const wide = left.length <= 1;                      // supervisor apagado: las lecciones ocupan todo el ancho, en dos columnas
    const listCls = wide ? 'list two' : 'list';
    if (lessons.length) {
      right.push(h('div', null, sub(`Lecciones · ${lessons.length}`),
        h('div', { class: listCls }, lessons.slice(0, 8).map((l) => {
          const dd = l.data && typeof l.data === 'object' ? l.data : {};
          return h('div', { class: 'row' },
            h('button', { type: 'button', style: { all: 'unset', cursor: 'pointer', fontWeight: '600', fontSize: '13px', overflowWrap: 'anywhere', color: 'var(--ink)' }, title: 'Ver en el mapa',
              onclick: () => { graph.pin(l.id, { focus: true }); wrap.scrollIntoView({ block: 'center', behavior: 'auto' }); }, text: l.label }),
            dd.detail ? h('div', { class: 'why', text: dd.detail }) : null,
            dd.evidence ? h('div', { class: 'note', text: `Evidencia: ${dd.evidence}` }) : null,
            h('div', { class: 'meta' }, glyph('triangle', kindColor('lesson')), dd.source ? h('span', { class: 'chip', text: dd.source }) : null, h('span', { text: fmtTs(l.updated_at) })));
        }))));
    }
    if (exps.length) {
      right.push(h('div', null, sub(`Experimentos · ${exps.length}`),
        h('div', { class: listCls }, exps.slice(0, 6).map((x) => {
          const dd = x.data && typeof x.data === 'object' ? x.data : {};
          const res = dd.resultado || dd.veredicto;
          return h('div', { class: 'row' }, h('div', { class: 'ttl', text: x.label }),
            dd.hypothesis ? h('div', { class: 'why', text: `Hipótesis: ${dd.hypothesis}` }) : null,
            dd.test ? h('div', { class: 'note', text: `Prueba: ${dd.test}` }) : null,
            h('div', { class: 'meta' }, glyph('ring', kindColor('experiment')), dd.status ? h('span', { class: 'chip', text: dd.status }) : null, res ? h('span', { text: String(res) }) : null));
        }))));
    }
    if (!out && !lessons.length && !decisions.length && !exps.length) left.push(empty('sin lecciones ni decisiones todavía'));
    brain.body.append(wide || !right.length ? stack(14, left, right) : h('div', { class: 'grid g-1-1' }, stack(14, left), stack(14, right)));
  }

  // en pantallas angostas el nodo elegido queda pegado al mapa: mapa, nodo, modelo, supervisor
  [map, nodeCard, ml, brain].forEach((c, i) => { c.el.style.order = String(i + 1); });
  root.append(viewHead('Mapa', 'Qué conoce el sistema y cómo se conecta. Arrastrá para rotar; tocá un nodo para fijarlo.'),
    h('div', { class: 'cols c-3-2' }, h('div', { class: 'col' }, map.el, brain.el), h('div', { class: 'col' }, nodeCard.el, ml.el)));

  async function refresh() {
    const [g, m, b] = await Promise.all([api('graph'), api('ml'), api('brain')]);
    const has = (g.nodes || []).length > 0;
    mapEmpty.hidden = has; legend.hidden = !has;
    if (listBtn.getAttribute('aria-pressed') !== 'true') wrap.hidden = !has;
    if (graph.setData({ nodes: g.nodes || [], edges: g.edges || [] })) {
      const c = graph.counts();
      stat.textContent = `${c.nodes} nodos · ${c.edges} enlaces`;
      drawLegend();
      if (!listBox.hidden) drawList();
    }
    if (!same(m, lastMl)) { lastMl = m; drawMl(m); }
    const backend = ((app.state() || {}).llm || {}).backend;
    if (!same(b, lastBrain) || backend !== lastBackend) { lastBrain = b; lastBackend = backend; drawBrain(b); }
  }
  return { refresh, onState() {}, show() { graph.setActive(true); }, hide() { graph.setActive(false); } };
}

// ================================================================== INVESTIGACIÓN
const CHECK = {
  '1_is_sharpe': 'IS: Sharpe neto ≥ 1,0',
  '2_oos_sharpe': 'OOS: Sharpe ≥ 0,5 y retorno > 0',
  '3_oos_estres': 'OOS con costos al doble: retorno > 0',
  '4_oos_demora': 'OOS con 1 h de demora: Sharpe ≥ 70 %',
  '5_vecinos_oos': 'Vecinos de grilla: mediana OOS > 0',
};
const FAMILY = { A: 'Tendencia (TSMOM)', B: 'Sección cruzada', C1: 'Carry de funding', C2: 'Cash-and-carry', D: 'ML de sección cruzada' };
const CASES = [['completo', 'Edge completo', 'El edge tal como se midió.'], ['menos_35', 'Edge −35 %', 'El mismo resultado con 35 % menos de edge.'], ['cero', 'Edge cero', 'Sin edge: solo quedan costos y funding.']];
const isPick = (r) => r.verdict === 'ACEPTADA' || r.verdict === 'elegida, rechazada';

export function investigacionView(root) {
  let data = null, last = null, fam = '', onlyPicks = false, sort = { key: 'is', dir: -1 }, pickFam = null, showMods = false;
  const lead = card('Tasa base');
  const picks = h('div', { class: 'grid g-auto' });
  const pickSeg = h('div');
  const detail = card('Detalle de la elegida', h('span', { class: 'grow' }), pickSeg);
  const filters = h('div', { class: 'chips' });
  const tblBox = h('div');
  const tbl = card('Todas las configuraciones', h('span', { class: 'grow' }), filters);
  tbl.body.append(tblBox);
  const nq = card('NQMaster sobre QQQUSDT');
  root.append(viewHead('Investigación', 'Protocolo pre-registrado: se elige en IS y se comprueba en OOS sin re-optimizar.'),
    lead.el, picks, detail.el, tbl.el, nq.el);

  const COLS = [
    { key: 'id', label: 'Configuración', get: (r) => r.id, text: true },
    { key: 'family', label: 'Familia', get: (r) => r.family, text: true, hide: true },
    { key: 'is', label: 'Sharpe IS', pre: 'Sharpe ', short: 'IS', get: (r) => r.is_m.sharpe },
    { key: 'oos', label: 'Sharpe OOS', pre: 'Sharpe ', short: 'OOS', get: (r) => r.oos_m.sharpe },
    { key: 'cagr', label: 'CAGR OOS', get: (r) => r.oos_m.cagr, fmt: (v) => signedPct(v, 1), hide: true },
    { key: 'dd', label: 'Caída máx. OOS', get: (r) => r.oos_m.maxdd, fmt: (v) => pct(v, 1), hide: true },
    { key: 'stress', label: 'Costos ×2', get: (r) => (r.stress_m.stress || r.stress_m || {}).sharpe, hide: true, title: 'Sharpe OOS con comisión y slippage al doble' },
    { key: 'delay', label: 'Demora 1 h', get: (r) => (r.stress_m.delay || {}).sharpe, hide: true, title: 'Sharpe OOS con la ejecución demorada una hora' },
    { key: 'verdict', label: 'Veredicto', get: (r) => r.verdict, text: true },
  ];

  function drawLead() {
    clear(lead.body);
    const rows = data.rows || [], sum = data.summary || {};
    if (!rows.length) { lead.body.append(empty('sin datos todavía: corré el protocolo (python -m helix.research.protocol)')); return; }
    const real = rows.filter((r) => r.verdict !== 'control');
    const br = sum.base_rate || {}, pr = sum.protocol || {}, fp = (sum.extra || {}).false_positive;
    const total = br.total ?? real.length;
    const pIs = br.pasan_IS ?? real.filter((r) => r.is_m.sharpe >= 1).length;
    const pBoth = br.pasan_IS_y_OOS ?? real.filter((r) => r.is_m.sharpe >= 1 && r.oos_m.sharpe >= 0.5).length;
    const acc = real.filter((r) => r.verdict === 'ACEPTADA').length;
    const fams = new Set(real.map((r) => r.family)).size;
    add(lead.body, stack(8,
      h('p', { class: 'lead' },
        'Se miraron ', h('b', { text: String(total) }), ' configuraciones. ', h('b', { text: String(pIs) }), ' pasan el filtro de IS (Sharpe ≥ 1) y ',
        h('b', { text: String(pBoth) }), ' de esas también pasan OOS. Se eligió una por familia con una regla fijada antes de mirar: ',
        h('b', { class: acc ? 'up' : 'down', style: { whiteSpace: 'nowrap' }, text: `${acc} de ${fams}` }), acc === 1 ? ' quedó aceptada.' : ' quedaron aceptadas.'),
      Array.isArray(pr.IS) && Array.isArray(pr.OOS) ? h('p', { class: 'note', text: `IS ${pr.IS[0]} → ${pr.IS[1]} (acá se elige). OOS ${pr.OOS[0]} → ${pr.OOS[1]} (acá solo se comprueba).` }) : null,
      fp && fp.p_una != null ? h('p', { class: 'note', text: `Riesgo de falso positivo: una familia sin edge pasaría la regla por azar el ${pct(fp.p_una, 1)} de las veces; al menos una de las ${fams}, el ${pct(fp.p_al_menos_una, 1)}.` }) : null,
      acc === 0 ? h('p', { class: 'note', text: 'Sin mangas aceptadas el sistema queda plano en modo papel.' }) : null));
  }
  function drawPicks() {
    clear(picks);
    const sel = (data.summary || {}).selection || {};
    for (const [f, sI] of Object.entries(sel)) {
      const checks = sI.checks || {};
      picks.append(h('section', { class: 'card sel-card' },
        h('div', { class: 'card-h', style: { marginBottom: '0' } }, h('h2', { class: 'label', text: `${f} · ${FAMILY[f] || 'familia'}` })),
        h('div', { class: 'id', text: sI.pick || '—' }),
        h('div', { class: 'chips' }, sI.accepted ? h('span', { class: 'chip ok', text: '✓ Aceptada' }) : h('span', { class: 'chip bad', text: '✕ Rechazada' }),
          sI.is_sharpe != null ? h('span', { class: 'chip', text: `Sharpe IS ${num(sI.is_sharpe, 2)}` }) : null,
          sI.plateau_ok === false ? h('span', { class: 'chip warn', text: '▲ Sin plateau' }) : null),
        h('ul', null, Object.entries(CHECK).filter(([k]) => k in checks).map(([k, text]) =>
          h('li', null, h('b', { class: checks[k] ? 'up' : 'down', text: checks[k] ? '✓' : '✕' }), h('span', { text }))))));
    }
    picks.hidden = !picks.children.length;
  }
  function drawDetail() {
    const sum = data.summary || {}, sel = sum.selection || {}, ex = sum.extra || {};
    const fams = Object.keys(sel);
    detail.el.hidden = !fams.length;
    if (!fams.length) return;
    if (!sel[pickFam]) pickFam = fams.find((f) => sel[f].accepted) || fams[0];
    clear(pickSeg).append(seg(fams.map((f) => [f, `${sel[f].accepted ? '✓' : '✕'} ${f}`]), pickFam, (v) => { pickFam = v; drawDetail(); }, 'Familia de la elegida'));
    const sI = sel[pickFam], cid = sI.pick, x = (ex.picks || {})[cid] || {};
    const R = { cls: 'r' }, parts = [];
    parts.push(h('div', { class: 'chips' }, h('span', { class: 'mono', style: { fontWeight: '600', fontSize: '15px' }, text: cid }),
      sI.accepted ? h('span', { class: 'chip ok', text: '✓ Aceptada' }) : h('span', { class: 'chip bad', text: '✕ Rechazada' }),
      h('span', { class: 'note', text: FAMILY[pickFam] || '' }),
      x.is_active_from ? h('span', { class: 'note', text: `· IS con posiciones desde ${fmtDate(x.is_active_from)}${x.is_active_sharpe != null ? ` (Sharpe ${num(x.is_active_sharpe, 2)})` : ''}` }) : null));
    // tres casos: nunca una sola cifra
    if (x.three_cases_oos || x.three_cases_is) {
      const o = x.three_cases_oos || {}, i = x.three_cases_is || {};
      const sh = (c) => (c && c.vol != null && c.vol < 0.01 ? { text: 'n/a', cls: 'dimmer' } : { text: num(c && c.sharpe, 2), cls: signClass(c && c.sharpe) });
      parts.push(h('div', null, sub('Tres casos · neto de costos y funding'),
        table([{ label: 'Caso' }, { label: 'CAGR OOS', ...R }, { label: 'Total OOS', ...R }, { label: 'Caída máx. OOS', ...R, hide: true }, { label: 'Sharpe OOS', ...R },
          { label: 'CAGR IS', ...R, hide: true }, { label: 'Sharpe IS', ...R, hide: true }],
        CASES.map(([k, name, tip]) => {
          const a = o[k] || {}, b = i[k] || {};
          return [{ node: [h('div', { class: 'sym', text: name }), h('div', { class: 'dimmer hide-sm', style: { fontSize: '11px' }, text: tip })] },
            { text: signedPct(a.cagr, 1), cls: signClass(a.cagr, 3) }, { text: signedPct(a.total, 1), cls: signClass(a.total, 3) }, pct(a.maxdd, 1), sh(a),
            { text: signedPct(b.cagr, 1), cls: signClass(b.cagr, 3) }, sh(b)];
        })),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: 'Son resultados de backtest sobre datos reales, no una promesa: lo que valga en vivo se mide en vivo. Con edge cero el Sharpe no aplica (casi no hay volatilidad, solo costo).' })));
    }
    if (x.bootstrap_oos) {
      const b = x.bootstrap_oos, sp = b.sharpe_p5_p25_p50_p75_p95 || [], cg = b.cagr_p5_p25_p50_p75_p95 || [];
      parts.push(h('div', null, sub('Incertidumbre del OOS (bootstrap por bloques)'),
        kv([['Sharpe p5', num(sp[0], 2), signClass(sp[0])], ['Sharpe mediana', num(sp[2], 2), signClass(sp[2])], ['Sharpe p95', num(sp[4], 2), signClass(sp[4])],
          ['CAGR p5', signedPct(cg[0], 1), signClass(cg[0], 3)], ['CAGR mediana', signedPct(cg[2], 1), signClass(cg[2], 3)], ['CAGR p95', signedPct(cg[4], 1), signClass(cg[4], 3)],
          b.prob_sharpe_le_0 != null ? ['P(Sharpe ≤ 0)', pct(b.prob_sharpe_le_0, 1)] : null, b.prob_cagr_le_0 != null ? ['P(CAGR ≤ 0)', pct(b.prob_cagr_le_0, 1)] : null])));
    }
    if ((x.by_year || []).length) {
      const oos0 = Array.isArray((sum.protocol || {}).OOS) ? Number(String(sum.protocol.OOS[0]).slice(0, 4)) : null;
      parts.push(h('div', null, sub('Por año'),
        table([{ label: 'Año' }, { label: 'Retorno', ...R }, { label: 'Sharpe', ...R }, { label: 'Caída máx.', ...R }, { label: 'Bruto', ...R, hide: true }, { label: 'Funding', ...R, hide: true },
          { label: 'Costos', ...R, hide: true }],
        x.by_year.map((y) => [{ node: [h('span', { class: 'sym', text: String(y.year) }), oos0 ? h('span', { class: 'chip', style: { marginLeft: '8px' }, text: y.year >= oos0 ? 'OOS' : 'IS' }) : null] },
          { text: signedPct(y.ret, 1), cls: signClass(y.ret, 3) }, { text: num(y.sharpe, 2), cls: signClass(y.sharpe) }, pct(y.maxdd, 1),
          signedPct(y.gross, 1), signedPct(y.funding, 1), y.cost != null ? pct(-Math.abs(y.cost), 1) : '—']))));
    }
    const hr = (ex.hour_robustness || {})[cid];
    if (hr && Object.keys(hr).length) {
      parts.push(h('div', null, sub('Robustez por hora de rebalanceo (UTC)'),
        table([{ label: 'Hora' }, { label: 'Sharpe IS', ...R }, { label: 'Sharpe OOS', ...R }, { label: 'CAGR OOS', ...R }, { label: 'Caída máx. OOS', ...R, hide: true }],
          Object.keys(hr).sort().map((hh) => {
            const a = hr[hh].IS || {}, b = hr[hh].OOS || {};
            return [{ node: [h('span', { class: 'sym', text: `${hh}:00` }), hh === '00' ? h('span', { class: 'chip', style: { marginLeft: '8px' }, text: 'base' }) : null] },
              { text: num(a.sharpe, 2), cls: signClass(a.sharpe) }, { text: num(b.sharpe, 2), cls: signClass(b.sharpe) }, { text: signedPct(b.cagr, 1), cls: signClass(b.cagr, 3) }, pct(b.maxdd, 1)];
          })),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: 'Si el resultado solo existiera a una hora sería un artefacto: se mira que el signo y el tamaño se sostengan en las seis.' })));
    }
    const bs = (ex.band_sensitivity || {})[cid];
    if (bs && Object.keys(bs).length) {
      parts.push(h('div', null, sub('Sensibilidad a la banda sin operar'),
        table([{ label: 'Banda' }, { label: 'Sharpe IS', ...R }, { label: 'Sharpe OOS', ...R }, { label: 'CAGR OOS', ...R }, { label: 'Rotación anual', ...R, hide: true },
          { label: 'Costo anual', ...R, hide: true }],
        Object.keys(bs).sort((a, b) => Number(a) - Number(b)).map((b) => {
          const i = bs[b].IS || {}, o = bs[b].OOS || {};
          return [{ text: pct(Number(b), 2), cls: 'sym' }, { text: num(i.sharpe, 2), cls: signClass(i.sharpe) }, { text: num(o.sharpe, 2), cls: signClass(o.sharpe) },
            { text: signedPct(o.cagr, 1), cls: signClass(o.cagr, 3) }, o.turnover_yr != null ? `${num(o.turnover_yr, 0)}×` : '—', o.cost_yr != null ? pct(-Math.abs(o.cost_yr), 1) : '—'];
        })),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: 'La banda evita operar diferencias de peso chicas: baja la rotación y el costo. Se mira que el resultado no dependa de un valor puntual.' })));
    }
    const sx = ex.stop;
    if (sx && sx.config === cid && sx.grid) {
      parts.push(h('div', null, sub('Stop de catástrofe por posición (anexo G)'),
        table([{ label: 'Movimiento en contra' }, { label: 'Sharpe IS', ...R }, { label: 'Sharpe OOS', ...R }, { label: 'CAGR OOS', ...R, hide: true }, { label: 'Peor día OOS', ...R },
          { label: 'Stops en 7 años', ...R, hide: true }],
        Object.keys(sx.grid).sort((a, b) => Number(a) - Number(b)).map((x) => {
          const i = sx.grid[x].IS || {}, o = sx.grid[x].OOS || {};
          return [{ node: [h('span', { class: 'sym', text: Number(x) ? pct(Number(x), 0) : 'sin stop' }), Number(x) === sx.pick ? h('span', { class: 'chip', style: { marginLeft: '8px' }, text: 'elegido en IS' }) : null] },
            { text: num(i.sharpe, 2), cls: signClass(i.sharpe) }, { text: num(o.sharpe, 2), cls: signClass(o.sharpe) }, { text: signedPct(o.cagr, 1), cls: signClass(o.cagr, 3) },
            pct(o.worst_day, 1), num((i.stops || 0) + (o.stops || 0), 0)];
        })),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: `${sx.accepted ? 'Aceptado' : 'No aceptado'} por la regla registrada antes de calcular. Acota la pérdida de un corto que se dispara; la mejora sale casi toda de un solo evento, así que las cifras de la manga siguen siendo las de "sin stop".` })));
    }
    const ev = ex.envelope;
    if (ev && ev.config === cid && ev.horizons) {
      const tri = (c) => `${signedPct(c.p5, 1)} / ${signedPct(c.p50, 1)} / ${signedPct(c.p95, 1)}`;
      const y = ev.years_to_t2;
      parts.push(h('div', null, sub('Qué esperar en vivo (remuestreo del OOS)'),
        table([{ label: 'Plazo' }, { label: 'Edge completo · p5 / mediana / p95', ...R }, { label: 'Termina en pérdida', ...R }, { label: 'Caída ≥ 25 %', ...R, hide: true },
          { label: 'Edge cero · p5 / mediana / p95', ...R, hide: true }, { label: 'Sin edge iguala la mediana', ...R, hide: true }],
        Object.keys(ev.horizons).sort((a, b) => Number(a) - Number(b)).map((H) => {
          const r = ev.horizons[H], c = r.completo || {}, z = r.cero || {};
          return [{ text: `${H} días`, cls: 'sym' }, tri(c), pct(c.prob_neg, 0), pct(c.prob_dd_25, 0), tri(z), pct(r.cero_supera_mediana_completo, 0)];
        })),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: `Con el edge intacto igual hay rachas malas: mirá la columna "Termina en pérdida".${y ? ` Con este Sharpe hacen falta unos ${num(y, 0)} años en vivo para distinguir el edge de la suerte.` : ''} En pocos meses lo que sí se puede medir es si la ejecución real cuesta lo que supone el backtest.` })));
    }
    if ((sI.neighbors || []).length) {
      parts.push(h('div', null, sub('Vecinos de grilla (Sharpe OOS)'), h('div', { class: 'chips' }, sI.neighbors.map((nb, k) => {
        const v = (sI.neighbors_oos_sharpe || [])[k];
        return h('span', { class: 'chip', style: { textTransform: 'none', letterSpacing: '0' } }, nb, h('b', { class: signClass(v), style: { marginLeft: '6px' }, text: num(v, 2) }));
      }))));
    }
    const cl = ex.carry_liquidation;
    if (cl && String(cid).startsWith('C2') && Object.keys(cl).length) {
      parts.push(h('div', null, sub('Riesgo de liquidación de la pata corta'),
        table([{ label: 'Activo' }, { label: 'Peor suba en 1 día', ...R }, { label: 'Fecha', ...R }, { label: 'Tiempo en posición', ...R }],
          Object.entries(cl).map(([sym, v]) => [{ text: sym, cls: 'sym' }, { text: signedPct(v.peor_suba_1d, 0), cls: 'down' }, v.fecha ? fmtDate(v.fecha) : '—', pct(v.dias_en_posicion, 0)])),
        h('p', { class: 'note', style: { marginTop: '8px' }, text: 'El perpetuo corto necesita margen para aguantar esa suba sin liquidarse; el spot que lo cubre no sirve de garantía en la misma cuenta.' })));
    }
    if (parts.length === 1) parts.push(empty('sin detalle adicional para esta configuración'));
    clear(detail.body).append(stack(16, parts));
  }
  function drawFilters() {
    clear(filters);
    const fams = [...new Set((data.rows || []).map((r) => r.family))].sort();
    const mk = (v, text) => h('button', { class: 'chip', type: 'button', 'aria-pressed': String(fam === v), text, onclick: () => { fam = v; drawFilters(); drawTable(); } });
    add(filters, mk('', 'Todas'), fams.map((f) => mk(f, f)),
      h('button', { class: 'chip', type: 'button', 'aria-pressed': String(onlyPicks), text: 'Solo elegidas', onclick: () => { onlyPicks = !onlyPicks; drawFilters(); drawTable(); } }));
  }
  function drawTable() {
    clear(tblBox);
    let rows = (data.rows || []).filter((r) => (!fam || r.family === fam) && (!onlyPicks || isPick(r)));
    if (!(data.rows || []).length) { tblBox.append(empty()); return; }
    if (!rows.length) { tblBox.append(empty('ninguna configuración con ese filtro')); return; }
    const col = COLS.find((c) => c.key === sort.key) || COLS[2];
    rows = [...rows].sort((a, b) => {
      const va = col.get(a), vb = col.get(b);
      if (col.text) return String(va).localeCompare(String(vb)) * sort.dir;
      return ((va ?? -Infinity) - (vb ?? -Infinity)) * sort.dir;
    });
    const th = (c) => h('th', { class: `${c.text ? '' : 'r'} ${c.hide ? 'hide-sm' : ''}`, 'aria-sort': sort.key === c.key ? (sort.dir > 0 ? 'ascending' : 'descending') : null, title: c.title || null },
      h('button', { type: 'button', 'aria-label': `Ordenar por ${c.label}`, onclick: () => { sort = { key: c.key, dir: sort.key === c.key ? -sort.dir : (c.text ? 1 : -1) }; drawTable(); } },
        c.pre ? h('span', { class: 'hide-sm', text: c.pre }) : null, c.short || c.label, sort.key === c.key ? (sort.dir > 0 ? ' ↑' : ' ↓') : ''));
    const td = (c, r) => {
      const v = c.get(r);
      if (c.key === 'verdict') {
        const ch = r.params && r.params.checks;
        return h('td', null, h('div', { class: 'chips', style: { flexWrap: 'nowrap' } }, verdictChip(v),
          ch ? h('span', { class: 'checks hide-sm', role: 'img', 'aria-label': Object.entries(CHECK).map(([k, t]) => `${t}: ${ch[k] ? 'sí' : 'no'}`).join('; ') },
            Object.keys(CHECK).filter((k) => k in ch).map((k) => h('i', { class: ch[k] ? 'y' : 'n', title: `${CHECK[k]}: ${ch[k] ? 'pasa' : 'no pasa'}`, text: ch[k] ? '✓' : '✕' }))) : null));
      }
      if (c.text) return h('td', { class: `${c.key === 'id' ? 'sym' : 'dim'} ${c.hide ? 'hide-sm' : ''}`, text: String(v ?? '—') });
      const sharpe = !c.fmt;
      return h('td', { class: `r ${c.hide ? 'hide-sm' : ''} ${sharpe || c.key === 'cagr' ? signClass(v) : ''}`, text: c.fmt ? c.fmt(v) : num(v, 2) });
    };
    tblBox.append(h('div', { class: 'scroll-x scroll-y', style: { maxHeight: '560px' } }, h('table', { class: 'tbl' },
      h('thead', null, h('tr', null, COLS.map(th))),
      h('tbody', null, rows.map((r) => h('tr', { class: isPick(r) ? 'pick' : '' }, COLS.map((c) => td(c, r))))))),
    h('p', { class: 'note', style: { marginTop: '10px' }, text: `${rows.length} filas. Sharpe neto de costos y funding. Tocá un encabezado para ordenar.` }));
  }
  function drawNq() {
    clear(nq.body);
    const d = data.nq_on_qqq;
    if (!d || !d.costos) { nq.body.append(empty('sin datos todavía')); return; }
    const c = d.costos, sc = Object.entries(c.escenarios || {});
    const isRef = (name) => /^MNQ/i.test(name);
    const bin = sc.filter(([name]) => !isRef(name));
    const pass = bin.filter(([, v]) => v.pasa).length;
    const bars = h('div');
    renderHBars(bars, sc.map(([name, v]) => ({ label: name, value: v.costo_rt_pct, row: v })), {
      fmt: (v) => `${num(v, 3)} %`, color: 'var(--blue)', ref: c.bruto_medio_pct, label: 'Costo de ida y vuelta por escenario',
      tip: (it) => [h('div', { class: 'tip-t', text: it.label }), tipRow('Costo ida y vuelta', `${num(it.value, 3)} %`), tipRow('Edge bruto medio', `${num(c.bruto_medio_pct, 3)} %`),
        tipRow('Neto por trade', `${signed(it.row.neto_por_trade_pct, 3)} %`, signClass(it.row.neto_por_trade_pct, 3))],
    });
    const sg = d.seguimiento, mods = Object.entries(c.por_modulo || {});
    const R = { cls: 'r' };
    const pf = (v) => ({ text: num(v, 2), cls: v >= 1 ? 'up' : 'down' });
    add(nq.body, stack(14,
      h('p', { class: 'lead' }, 'Con comisiones de Binance ', h('b', { class: pass ? 'up' : 'down', text: `${pass} de ${bin.length}` }),
        ` escenarios pasan. El edge bruto medio es ${num(c.bruto_medio_pct, 3)} % del nocional por trade (${num(c.trades, 0)} trades, ${fmtDate(isoDay(c.desde))} a ${fmtDate(isoDay(c.hasta))}).`),
      h('div', null, sub('Costo de ida y vuelta (% del nocional) · la línea punteada es el edge bruto medio'), bars),
      table([{ label: 'Escenario' }, { label: 'Costo i/v', ...R }, { label: 'PF', ...R }, { label: 'PF estrés', ...R, hide: true }, { label: 'Neto / trade', ...R, hide: true },
        { label: 'Aciertos', ...R, hide: true }, { label: '¿Pasa?' }],
      sc.map(([name, v]) => [{ cls: 'wrap', node: [h('span', { class: 'sym', style: { marginRight: '8px' }, text: name }), isRef(name) ? h('span', { class: 'chip', text: 'referencia' }) : null] },
        `${num(v.costo_rt_pct, 3)} %`, pf(v.pf), num(v.pf_estres, 2), { text: `${signed(v.neto_por_trade_pct, 3)} %`, cls: signClass(v.neto_por_trade_pct, 3) }, pct(v.win_rate, 1),
        { node: v.pasa ? h('span', { class: 'chip ok', text: '✓ Pasa' }) : h('span', { class: 'chip bad', text: '✕ No pasa' }) }])),
      sg ? h('p', { class: 'note', text: `QQQUSDT sigue a MNQ: correlación ${num(sg.correlacion, 4)}, pendiente ${num(sg.pendiente, 3)} sobre ${num(sg.n, 0)} trades (diferencia mediana ${num(sg.dif_abs_mediana_pb, 1)} pb). El movimiento es el mismo; lo que cambia es el costo.` }) : null,
      mods.length ? h('div', null, h('button', { class: 'btn small ghost', type: 'button', 'aria-expanded': String(showMods), text: showMods ? 'Ocultar el detalle por módulo' : `Ver el detalle por módulo (${mods.length})`,
        onclick: () => { showMods = !showMods; drawNq(); } })) : null,
      mods.length && showMods ? table([{ label: 'Módulo' }, { label: 'Trades', ...R }, { label: 'Bruto / trade', ...R }, { label: 'PF MNQ', ...R }, { label: 'PF taker 0,05 %', ...R },
        { label: 'PF taker 0,04 %', ...R, hide: true }, { label: 'PF maker+taker', ...R, hide: true }],
      mods.map(([name, v]) => [{ text: name, cls: 'sym' }, num(v.n, 0), `${signed(v.bruto_pct, 3)} %`, pf(v.pf_mnq), pf(v.pf_T05), pf(v.pf_T04), pf(v.pf_M0T4)])) : null));
  }
  async function refresh() {
    const d = await api('research');
    if (same(d, last)) return;
    last = d; data = d;
    drawLead(); drawPicks(); drawDetail(); drawFilters(); drawTable(); drawNq();
  }
  return { refresh, onState() {} };
}

// ================================================================== AJUSTES
const FIELD = {
  mode: { g: 'modo', label: 'Modo', help: 'paper simula con precios reales; testnet usa el exchange de prueba; live opera con dinero real.' },
  capital_base: { g: 'modo', label: 'Capital de referencia', unit: 'USDT', help: 'Capital con el que arranca el modo papel.' },
  require_validated: { g: 'modo', label: 'Solo mangas validadas', help: 'Solo operan las mangas con veredicto ACEPTADA en la investigación.' },
  risk_scale: { g: 'riesgo', label: 'Tu escala de riesgo', unit: '×', help: 'Multiplica todas las posiciones.' },
  llm_risk_scale: { g: 'riesgo', label: 'Escala del supervisor', unit: '×', help: 'La mueve el supervisor (solo hacia abajo de 1). Riesgo efectivo = tu escala × esta. Podés corregirla.' },
  target_vol: { g: 'riesgo', label: 'Volatilidad objetivo', pct: true, help: 'Anual, por manga.' },
  gross_leverage_cap: { g: 'riesgo', label: 'Tope de apalancamiento bruto', unit: '×' },
  weight_cap: { g: 'riesgo', label: 'Peso máximo por activo', pct: true },
  daily_loss_limit: { g: 'riesgo', label: 'Límite de pérdida diaria', pct: true, help: 'Al superarlo no se envían órdenes nuevas hasta el día siguiente. No cierra posiciones.' },
  position_stop: { g: 'riesgo', label: 'Stop de catástrofe por posición', pct: true, help: 'Cierra la posición que va esto en contra desde el último rebalanceo. 0 = apagado.' },
  drawdown_kill: { g: 'riesgo', label: 'Interruptor por caída', pct: true, help: 'Caída desde el máximo que cierra todo y detiene el sistema.' },
  universe_size: { g: 'universo', label: 'Tamaño del universo', unit: 'activos' },
  rebalance_hour_utc: { g: 'universo', label: 'Hora de rebalanceo', unit: 'h UTC' },
  no_trade_band: { g: 'universo', label: 'Banda sin operar', pct: true, help: 'No opera diferencias de peso menores a este valor.' },
  llm_backend: { g: 'ia', label: 'Motor del supervisor', help: 'off: apagado · claude_code: tu suscripción · api: la clave queda en el .env del servidor, nunca en el panel.' },
  llm_model: { g: 'ia', label: 'Modelo', help: 'Vacío = el de por defecto del motor.' },
  llm_every_hours: { g: 'ia', label: 'Revisión cada', unit: 'h' },
  llm_can_reduce_risk: { g: 'ia', label: 'Puede bajar el riesgo', help: 'Nunca puede subirlo.' },
  llm_can_pause: { g: 'ia', label: 'Puede pausar', help: 'Nunca puede levantar una pausa.' },
  llm_daily_budget_usd: { g: 'ia', label: 'Presupuesto diario', unit: 'USD', help: 'Solo con el motor api.' },
  ml_retrain_days: { g: 'ml', label: 'Reentrenar cada', unit: 'días' },
};
const FORM_GROUPS = [['modo', 'Modo y capital'], ['riesgo', 'Riesgo'], ['universo', 'Universo y ejecución'], ['mangas', 'Mangas'], ['ia', 'Supervisor IA'], ['ml', 'ML'], ['otros', 'Otros']];
const ENUM_TEXT = { paper: 'paper · simulado', testnet: 'testnet · exchange de prueba', live: 'live · dinero real', off: 'off · apagado', claude_code: 'claude_code · suscripción', api: 'api · clave del servidor' };
const HARD_TEXT = {
  max_gross_leverage: ['Apalancamiento bruto máximo', (v) => `${num(v, 1)}×`],
  max_weight_per_asset: ['Peso máximo por activo', (v) => pct(v, 0)],
  max_target_vol: ['Volatilidad objetivo máxima', (v) => pct(v, 0)],
  min_daily_loss_limit: ['Límite diario mínimo', (v) => pct(v, 0)],
  max_daily_loss_limit: ['Límite diario máximo', (v) => pct(v, 0)],
  max_drawdown_kill: ['Interruptor por caída máximo', (v) => pct(v, 0)],
  max_universe: ['Universo máximo', (v) => `${num(v, 0)} activos`],
};
const trim = (v) => String(Number(Number(v).toFixed(6)));

export function ajustesView(root, app) {
  let meta = null, orig = {}, draft = {}, errors = {}, loaded = false, confirm = null, busy = false, liveOk = false;
  const ctrl = card('Control');
  const hard = card('Topes duros');
  const form = h('form', { class: 'stack', novalidate: true, onsubmit: (e) => { e.preventDefault(); save(); } });
  const bar = h('div', { class: 'save-bar', hidden: true });
  root.append(viewHead('Ajustes', 'Lo que definís vos. Los cambios quedan en la bitácora.'), ctrl.el, form, hard.el, bar);

  const dirtyKeys = () => Object.keys(draft).filter((k) => !same(draft[k], orig[k]));

  // ---- control
  function drawCtrl() {
    const st = app.state() || {};
    clear(ctrl.body);
    const status = st.kill
      ? h('div', { class: 'banner', text: 'Interruptor de emergencia ACTIVO: el corredor cierra todo y no opera hasta que lo levantes.' })
      : st.paused ? h('div', { class: 'banner warn', text: 'Sistema en pausa: no se abren órdenes nuevas; las posiciones quedan como están.' })
        : st.auto_pause ? h('div', { class: 'banner warn', text: 'Pausa automática por límite de pérdida diaria: se reanuda sola al día siguiente (UTC).' })
          : h('p', { class: 'note', text: 'Sin pausa ni interruptor. Pausar deja las posiciones; el interruptor las cierra todas.' });
    const act = (action, okMsg) => async () => {
      if (busy) return;
      busy = true;
      try {
        const r = await api('control', { method: 'POST', body: { action } });
        confirm = null;
        toast(okMsg, 'ok');
        if (r && r.state) app.setState(r.state);
      } catch (e) { toast(e instanceof ApiError && e.body && e.body.error ? e.body.error : 'No se pudo aplicar la acción.', 'bad'); }
      busy = false;
      drawCtrl();
    };
    const ask = (id) => () => { confirm = id; drawCtrl(); };
    const cancel = h('button', { class: 'btn', type: 'button', text: 'Cancelar', onclick: () => { confirm = null; drawCtrl(); } });
    let body;
    if (confirm === 'kill') {
      body = h('div', { class: 'confirm', role: 'alertdialog', 'aria-label': 'Confirmar interruptor de emergencia' },
        h('span', { text: '¿Activar el interruptor? Se cierran todas las posiciones a mercado y el sistema deja de operar.' }),
        h('button', { class: 'btn danger solid', type: 'button', text: 'Sí, cerrar todo', onclick: act('kill', 'Interruptor activado.') }), cancel);
    } else if (confirm === 'reset_kill') {
      body = h('div', { class: 'confirm', role: 'alertdialog', 'aria-label': 'Confirmar levantar el interruptor' },
        h('span', { text: '¿Levantar el interruptor? El sistema vuelve a operar en el próximo rebalanceo.' }),
        h('button', { class: 'btn danger', type: 'button', text: 'Sí, levantar', onclick: act('reset_kill', 'Interruptor levantado.') }), cancel);
    } else if (confirm === 'rebase') {
      body = h('div', { class: 'confirm', role: 'alertdialog', 'aria-label': 'Confirmar depósito o retiro' },
        h('span', { text: '¿Declarar un depósito o retiro? El corredor toma el capital actual como nueva referencia de caída: el interruptor por caída vuelve a medir desde acá.' }),
        h('button', { class: 'btn primary', type: 'button', text: 'Sí, declarar', onclick: act('rebase', 'Declarado: el corredor lo toma en su próximo ciclo.') }), cancel);
    } else {
      const off = ((st.llm || {}).backend || 'off') === 'off';
      body = h('div', { class: 'controls' },
        st.paused ? h('button', { class: 'btn primary', type: 'button', text: '▶ Reanudar', onclick: act('resume', 'Reanudado.') })
          : h('button', { class: 'btn', type: 'button', text: '❚❚ Pausar', onclick: act('pause', 'Pausado.') }),
        st.kill ? h('button', { class: 'btn danger', type: 'button', text: 'Levantar interruptor', onclick: ask('reset_kill') })
          : h('button', { class: 'btn danger', type: 'button', text: '■ Interruptor de emergencia', onclick: ask('kill') }),
        h('button', { class: 'btn', type: 'button', text: 'Pedir revisión al supervisor ahora', disabled: off, title: off ? 'El supervisor está apagado (llm_backend = off)' : null,
          onclick: act('supervisor_now', 'Revisión pedida: el corredor la toma en su próximo ciclo.') }),
        h('button', { class: 'btn', type: 'button', text: 'Declarar depósito o retiro', disabled: Boolean(st.rebase_pending),
          title: st.rebase_pending ? 'Ya está pedido: el corredor lo toma en su próximo ciclo' : 'Para que un depósito o un retiro no cuenten como ganancia o como caída', onclick: ask('rebase') }),
        off ? h('span', { class: 'note', text: 'El supervisor está apagado: se enciende abajo, en Supervisor IA.' }) : null,
        st.rebase_pending ? h('span', { class: 'note', text: 'Depósito o retiro declarado: pendiente de que el corredor lo tome.' }) : null);
    }
    ctrl.body.append(stack(12, status, body));
  }

  // ---- formulario
  function hint(key, f) {
    const lim = meta.limits[key];
    if (!lim) return f.help || '';
    const [lo, hi] = lim;
    const range = f.pct ? `Entre ${trim(lo * 100)} % y ${trim(hi * 100)} %.` : hi >= 1e6 ? `Mínimo ${num(lo, Number.isInteger(lo) ? 0 : 2)}.` : `Entre ${num(lo, Number.isInteger(lo) ? 0 : 2)} y ${num(hi, Number.isInteger(hi) ? 0 : 2)}.`;
    return f.help ? `${f.help} ${range}` : range;
  }
  /** El servidor contesta con la clave interna y fracciones ("target_vol fuera de rango [0.02, 0.4]"): se dice en las unidades del campo. */
  function friendly(key, f, msg) {
    if (!msg) return null;
    const lim = meta.limits[key];
    if (lim && /fuera de rango|debe ser un número/.test(msg)) {
      const k = f.pct ? 100 : 1, u = f.pct ? ' %' : '';
      return lim[1] >= 1e6 ? `Tiene que ser un número de ${trim(lim[0] * k)}${u} o más.` : `Tiene que ser un número entre ${trim(lim[0] * k)}${u} y ${trim(lim[1] * k)}${u}.`;
    }
    return msg.replace(new RegExp(`^${key}\\s+`), '').replace(/^./, (c) => c.toUpperCase());
  }
  function field(key) {
    const f = FIELD[key] || { label: key };
    const id = `f-${key}`;
    const err = friendly(key, f, errors[key]);
    const errEl = err ? h('span', { class: 'error', id: `${id}-e`, role: 'alert', text: err }) : null;
    const hintEl = h('span', { class: 'hint', id: `${id}-h`, text: hint(key, f) });
    const described = `${id}-h${err ? ` ${id}-e` : ''}`;
    let control;
    if (meta.bools.includes(key)) {
      const st = h('span', { class: 'st', text: draft[key] ? 'Sí' : 'No' });
      const inp = h('input', { type: 'checkbox', id, checked: Boolean(draft[key]), 'aria-describedby': described,
        onchange: () => { draft[key] = inp.checked; st.textContent = inp.checked ? 'Sí' : 'No'; drawBar(); } });
      return h('div', { class: 'field' }, h('span', { class: 'label', text: f.label }), h('label', { class: 'switch' }, inp, h('span', { class: 'tr' }), st), hintEl, errEl);
    }
    if (meta.enums[key]) {
      control = h('select', { id, 'aria-describedby': described, 'aria-invalid': err ? 'true' : null,
        onchange: () => { draft[key] = control.value; liveOk = false; drawBar(); } },
      meta.enums[key].map((v) => h('option', { value: v, selected: draft[key] === v, disabled: key === 'mode' && v === 'live' && !meta.allow_live, text: ENUM_TEXT[v] || v })));
      const extra = key === 'mode' && !meta.allow_live ? h('span', { class: 'hint', text: 'live está bloqueado: definí HELIX_ALLOW_LIVE=1 en el .env del servidor.' }) : null;
      return h('div', { class: 'field' }, h('label', { class: 'label', for: id, text: f.label }), control, hintEl, extra, errEl);
    }
    if (key in meta.limits) {
      const [lo, hi] = meta.limits[key];
      const k = f.pct ? 100 : 1;
      control = h('input', { type: 'number', id, inputmode: 'decimal', step: 'any', min: trim(lo * k), max: trim(hi * k), value: trim(draft[key] * k),
        'aria-describedby': described, 'aria-invalid': err ? 'true' : null,
        oninput: () => { const v = parseFloat(control.value); draft[key] = Number.isFinite(v) ? Number((v / k).toFixed(10)) : control.value; drawBar(); } });
      return h('div', { class: 'field' }, h('label', { class: 'label', for: id, text: f.label }),
        h('div', { class: 'inp' }, control, h('span', { class: 'unit', text: f.pct ? '%' : (f.unit || '') })), hintEl, errEl);
    }
    control = h('input', { type: 'text', id, value: draft[key] ?? '', maxlength: '80', spellcheck: 'false', 'aria-describedby': described, 'aria-invalid': err ? 'true' : null,
      oninput: () => { draft[key] = control.value; drawBar(); } });
    return h('div', { class: 'field' }, h('label', { class: 'label', for: id, text: f.label }), control, hintEl, errEl);
  }
  function sleevesEditor() {
    const sl = draft.sleeves || {};
    const ids = Object.keys(sl);
    if (!ids.length) return empty('sin mangas todavía: las llena la investigación cuando acepta una configuración');
    const sumEl = h('p', { class: 'note' });
    const drawSum = () => {
      const tot = ids.reduce((a, id) => a + (sl[id].enabled ? Number(sl[id].alloc) || 0 : 0), 0);
      sumEl.textContent = `Suma de las mangas activas: ${trim(tot * 100)} % (no puede pasar de 100 %). Con "Solo mangas validadas" activo, una manga sin veredicto ACEPTADA no opera aunque esté habilitada.`;
      sumEl.className = tot > 1 + 1e-9 ? 'error' : 'note';
    };
    const rows = ids.map((id) => {
      const st = h('span', { class: 'st', text: sl[id].enabled ? 'Activa' : 'Apagada' });
      const chk = h('input', { type: 'checkbox', checked: Boolean(sl[id].enabled), 'aria-label': `Manga ${id} activa`,
        onchange: () => { sl[id] = { ...sl[id], enabled: chk.checked }; st.textContent = chk.checked ? 'Activa' : 'Apagada'; drawSum(); drawBar(); } });
      const alloc = h('input', { type: 'number', inputmode: 'decimal', step: 'any', min: '0', max: '100', value: trim((Number(sl[id].alloc) || 0) * 100), 'aria-label': `Asignación de ${id} en porcentaje`,
        oninput: () => { const v = parseFloat(alloc.value); sl[id] = { ...sl[id], alloc: Number.isFinite(v) ? Number((v / 100).toFixed(10)) : 0 }; drawSum(); drawBar(); } });
      return h('div', { class: 'sleeve' }, h('span', { class: 'id', text: id }), h('label', { class: 'switch' }, chk, h('span', { class: 'tr' }), st),
        h('div', { class: 'field' }, h('div', { class: 'inp' }, alloc, h('span', { class: 'unit', text: '%' }))));
    });
    drawSum();
    return stack(10, h('div', { class: 'sleeves' }, rows), sumEl, errors.sleeves ? h('span', { class: 'error', role: 'alert', text: errors.sleeves }) : null);
  }
  function drawForm() {
    clear(form);
    const keys = Object.keys(meta.values).filter((k) => !['paused', 'kill', 'sleeves'].includes(k));
    for (const [g, title] of FORM_GROUPS) {
      const c = card(title);
      if (g === 'mangas') c.body.append(sleevesEditor());
      else {
        const ks = keys.filter((k) => (FIELD[k] ? FIELD[k].g : 'otros') === g);
        if (!ks.length) continue;
        c.body.append(h('div', { class: 'form-grid' }, ks.map(field)));
      }
      form.append(c.el);
    }
    if (errors._) form.prepend(h('div', { class: 'banner', role: 'alert', text: errors._ }));
  }
  function drawHard() {
    clear(hard.body).append(stack(10,
      h('p', { class: 'note', text: 'Están en el código (helix/settings.py). Ni este panel ni el supervisor pueden pasarlos: para cambiarlos hay que editar el archivo y reiniciar.' }),
      h('ul', { class: 'hard' }, Object.entries(meta.hard).map(([k, v]) => {
        const [label, fmt] = HARD_TEXT[k] || [k, (x) => String(x)];
        return h('li', null, h('span', { text: label }), h('b', { text: fmt(v) }));
      }))));
  }
  function drawBar() {
    const dirty = dirtyKeys();
    bar.hidden = !dirty.length;
    clear(bar);
    if (!dirty.length) return;
    const toLive = dirty.includes('mode') && draft.mode === 'live';
    const liveChk = toLive ? h('label', { class: 'switch' },
      h('input', { type: 'checkbox', checked: liveOk, onchange: (e) => { liveOk = e.target.checked; drawBar(); } }), h('span', { class: 'tr' }),
      h('span', { class: 'st', style: { color: 'var(--red)' }, text: 'Entiendo que pasa a operar con dinero real' })) : null;
    add(bar, h('span', { class: 'grow', text: `${dirty.length} ${dirty.length === 1 ? 'cambio sin guardar' : 'cambios sin guardar'}` }), liveChk,
      h('button', { class: 'btn', type: 'button', text: 'Descartar', onclick: () => { draft = structuredClone(orig); errors = {}; liveOk = false; drawForm(); drawBar(); } }),
      h('button', { class: `btn ${toLive ? 'danger solid' : 'primary'}`, type: 'button', disabled: busy || (toLive && !liveOk), text: toLive ? 'Guardar y pasar a LIVE' : 'Guardar cambios', onclick: save }));
  }
  async function save() {
    const dirty = dirtyKeys();
    if (!dirty.length || busy) return;
    if (dirty.includes('mode') && draft.mode === 'live' && !liveOk) return;
    busy = true; drawBar();
    try {
      const r = await api('settings', { method: 'PUT', body: Object.fromEntries(dirty.map((k) => [k, draft[k]])) });
      errors = {};
      orig = structuredClone(r.values); draft = structuredClone(r.values); meta.values = r.values; liveOk = false;
      toast(`Guardado: ${(r.changed || []).length} ${(r.changed || []).length === 1 ? 'ajuste' : 'ajustes'}.`, 'ok');
      app.pollState();
    } catch (e) {
      if (e instanceof ApiError && e.status === 400 && e.body && e.body.errors) {
        errors = e.body.errors;
        toast('No se guardó nada: revisá los campos marcados.', 'bad');
      } else { errors = { _: 'No se pudo guardar (sin conexión con el panel).' }; toast('No se pudo guardar.', 'bad'); }
    }
    busy = false;
    drawForm(); drawBar();
    const bad = form.querySelector('[aria-invalid="true"]');
    if (bad) bad.focus();
  }
  async function refresh() {
    if (loaded && dirtyKeys().length) return;                 // no pisar lo que se está editando
    const d = await api('settings');
    if (loaded && same(d.values, orig) && same(d.limits, meta.limits)) return;
    meta = d; orig = structuredClone(d.values); draft = structuredClone(d.values); errors = {}; loaded = true;
    drawForm(); drawHard(); drawBar();
  }
  drawCtrl();
  let lastKey = '';
  return { refresh, onState(st) { const k = `${st.paused}|${st.kill}|${st.auto_pause}|${st.rebase_pending}|${(st.llm || {}).backend}`; if (k !== lastKey) { lastKey = k; drawCtrl(); } } };
}

// ================================================================== BITÁCORA
export function bitacoraView(root) {
  let level = '', actor = '', lastE = null, lastD = null;
  const evBox = h('div'), deBox = h('div');
  const ev = card('Eventos', h('span', { class: 'grow' }),
    seg([['', 'Todos'], ['info', 'Info'], ['warn', 'Avisos'], ['error', 'Errores']], level, (v) => { level = v; lastE = null; loadEvents().catch(() => {}); }, 'Filtrar eventos por nivel'));
  const de = card('Decisiones', h('span', { class: 'grow' }),
    seg([['', 'Todas'], ['human', 'Humano'], ['llm', 'Supervisor'], ['risk', 'Riesgo']], actor, (v) => { actor = v; drawDecisions(); }, 'Filtrar decisiones por actor'));
  ev.body.append(evBox); de.body.append(deBox);
  root.append(viewHead('Bitácora', 'Todo lo que pasó y quién lo decidió. Horas en UTC.'), h('div', { class: 'grid g-1-1' }, ev.el, de.el));

  function drawEvents(rows) {
    clear(evBox);
    if (!rows.length) { evBox.append(empty(level ? 'sin eventos de ese nivel' : 'sin eventos todavía')); return; }
    evBox.append(h('div', { class: 'list scroll-y', style: { maxHeight: '640px' } }, rows.map((e) => h('div', { class: 'row' },
      h('div', { class: 'meta' }, levelChip(e.level), h('span', { text: `${fmtTs(e.ts)} UTC` }), h('span', { text: `${e.source || '—'} · ${e.kind || '—'}` })),
      h('div', { class: 'msg', text: e.message || '' })))),
    h('p', { class: 'note', style: { marginTop: '10px' }, text: `Últimos ${rows.length} eventos${level ? ' de ese nivel' : ''}.` }));
  }
  function drawDecisions() {
    clear(deBox);
    const all = (lastD && lastD.decisions) || [];
    const rows = all.filter((d) => !actor || d.actor === actor || (actor === 'llm' && d.actor === 'supervisor'));
    if (!rows.length) { deBox.append(empty(all.length ? 'sin decisiones de ese actor' : 'sin decisiones todavía: acá quedan las tuyas, las del supervisor y las del control de riesgo')); return; }
    deBox.append(h('div', { class: 'list scroll-y', style: { maxHeight: '640px' } }, rows.map(decisionRow)));
  }
  async function loadEvents() {
    const d = await api(`events?limit=200${level ? `&level=${level}` : ''}`);
    if (same(d, lastE)) return;
    lastE = d;
    drawEvents(d.events || []);
  }
  async function refresh() {
    const [, b] = await Promise.all([loadEvents(), api('brain')]);
    if (!lastD || !same(b.decisions, lastD.decisions)) { lastD = b; drawDecisions(); }
  }
  return { refresh, onState() {} };
}
