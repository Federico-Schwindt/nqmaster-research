// Las ocho vistas del panel. Cada una arma su esqueleto una vez y después solo actualiza datos.
import { h, add, clear, num, usd, usdSigned, pct, signClass, fmtTs, fmtDate, ago, api, ApiError, toast, tipRow, glyph } from './util.js';
import { createEquityPanel, renderCalendar, renderHBars } from './charts.js';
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
const viewHead = (title, sub, ...right) => h('div', { class: 'view-h' }, h('div', null, h('h1', { text: title }), sub ? h('p', { text: sub }) : null), ...right);
const kv = (pairs) => h('div', { class: 'kv' }, pairs.filter(Boolean).map(([k, v, cls]) => h('div', null, h('span', { class: 'k', text: k }), h('span', { class: `v ${cls || ''}`, text: v }))));
const sub = (text) => h('div', { class: 'label sub', style: { marginTop: '0' }, text });
const stack = (gap, ...kids) => h('div', { class: 'stack', style: { gap: `${gap}px` } }, ...kids);
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const note = (text) => h('p', { class: 'note', text });
/** Tabla simple: cols = [{label, cls, hide, title}], rows = arrays de celdas (texto, nodo o {text, cls, node}); rowCls opcional por fila. */
function table(cols, rows, { max, rowCls } = {}) {
  const cell = (c, v) => {
    const o = v && typeof v === 'object' && !v.nodeType ? v : { text: v };
    const td = h('td', { class: `${c.cls || ''} ${c.hide ? 'hide-sm' : ''} ${o.cls || ''}` });
    add(td, o.node || (o.text ?? '—'));
    return td;
  };
  return h('div', { class: `scroll-x${max ? ' scroll-y' : ''}`, style: max ? { maxHeight: `${max}px` } : null }, h('table', { class: 'tbl' },
    h('thead', null, h('tr', null, cols.map((c) => h('th', { class: `${c.cls || ''} ${c.hide ? 'hide-sm' : ''}`, title: c.title || null, text: c.label })))),
    h('tbody', null, rows.map((r, i) => h('tr', { class: rowCls ? rowCls(i) : null }, r.map((v, j) => cell(cols[j], v)))))));
}
function levelChip(level) {
  if (level === 'error' || level === 'critico') return h('span', { class: 'chip bad', text: level === 'critico' ? '✕ Crítico' : '✕ Atender' });
  if (level === 'warn' || level === 'aviso') return h('span', { class: 'chip warn', text: '▲ Aviso' });
  return h('span', { class: 'chip', text: '· Info' });
}
function statusChip(st) {
  if (st === 'muy por debajo') return h('span', { class: 'chip bad', text: '✕ Muy por debajo' });
  if (st === 'por debajo') return h('span', { class: 'chip warn', text: '▲ Por debajo' });
  if (st === 'en línea') return h('span', { class: 'chip ok', text: '✓ En línea' });
  return h('span', { class: 'chip', text: st || '—' });
}
function meter(frac, tone) {
  const f = Math.max(0, Math.min(1, Number(frac) || 0));
  return h('div', { class: `meter ${tone || ''}`, role: 'presentation' }, h('i', { style: { width: `${(f * 100).toFixed(1)}%` } }));
}
function field(label, input, hint) {
  return h('label', { class: 'field' }, h('span', { class: 'label', text: label }), input, hint ? h('span', { class: 'hint', text: hint }) : null);
}
const errText = (e, fallback) => (e instanceof ApiError && e.body && e.body.detail ? String(e.body.detail) : fallback);
/** 'YYYY-MM-DD HH:MM:SS' (hora de Nueva York) -> '12 dic 10:31'. */
const etShort = (s) => (s && s.length >= 16 ? `${fmtDate(s.slice(0, 10)).replace(/ \d{4}$/, '')} ${s.slice(11, 16)}` : '—');
const MODE = { Eval: 'Evaluación', Funded: 'Fondeada', Off: 'Sin reglas de prop' };
const ACTOR = { human: 'Vos', llm: 'Supervisor (Claude)', system: 'Panel' };

// ================================================================== RESUMEN
export function resumenView(root, app) {
  let account = null, accKey = '';
  const T = {};
  const tile = (key, label) => {
    const v = h('div', { class: 'v', text: '—' }), sb = h('div', { class: 'sub' }), mt = h('div');
    T[key] = { v, sub: sb, extra: mt };
    return h('section', { class: 'card kpi' }, h('h2', { class: 'label', text: label }), v, sb, mt);
  };
  const kpis = h('div', { class: 'grid g-kpi' },
    tile('eq', 'Saldo'), tile('cushion', 'Colchón al límite'), tile('day', 'Resultado del día'), tile('goal', 'Meta'),
    tile('wr', 'Winrate'), tile('pf', 'Profit factor'), tile('pnl', 'P&L cerrado'), tile('dd', 'Peor racha'));

  const picker = h('select', { 'aria-label': 'Cuenta', style: { width: 'auto', minWidth: '190px' }, onchange: () => { account = picker.value; draw(app.state()); refresh().catch(app.fail); } });
  const pickWrap = h('div', { hidden: true }, picker);

  const alertsCard = card('Avisos');
  let alertsKey = '';

  let range = '30';
  const eq = card('Saldo', h('span', { class: 'grow' }),
    seg([['7', '7 d'], ['30', '30 d'], ['90', '90 d'], ['0', 'Todo']], range, (v) => { range = v; loadEquity().catch(app.fail); }, 'Rango del gráfico'));
  const eqChart = h('div'), eqNote = h('p', { class: 'note', style: { marginTop: '8px' } });
  eq.body.append(eqChart, eqNote);
  const panel = createEquityPanel(eqChart);

  let month = null;
  const calNav = h('div', { class: 'cal-nav' });
  const cal = card('Calendario', calNav);
  const calBody = h('div');
  cal.body.append(calBody, h('p', { class: 'note', style: { marginTop: '8px' }, text: 'Días de trading: la sesión que abre a las 18:00 de Nueva York cuenta para el día siguiente.' }));

  const acct = card('Cuenta');
  const ctrl = card('Pausa');
  const trades = card('Últimas operaciones', h('span', { class: 'note', text: 'hora de Nueva York' }));
  let acctKey = '', ctrlKey = '', lastTrades = null, lastEq = null, lastCal = null;

  [eq, cal, acct, ctrl, trades].forEach((c, i) => { c.el.style.order = String(i + 1); });   // en pantallas angostas se apilan en este orden
  root.append(viewHead('Resumen', 'Lo que NQMaster hizo en NinjaTrader, leído de sus archivos. Este panel no envía órdenes.', pickWrap),
    alertsCard.el, kpis,
    h('div', { class: 'cols' }, h('div', { class: 'col' }, eq.el, trades.el), h('div', { class: 'col' }, cal.el, acct.el, ctrl.el)));

  const current = (st) => ((st && st.accounts) || []).find((a) => a.account === account) || null;

  function drawPicker(st) {
    const accts = st.accounts || [];
    const list = accts.map((a) => a.account);
    if (account === null || (account && !list.includes(account))) account = list.length ? list[0] : '';
    const key = accts.map((a) => `${a.account}:${a.inactive ? 1 : 0}`).join('|');
    if (key !== accKey) {
      accKey = key;
      clear(picker);
      for (const a of accts) picker.append(h('option', { value: a.account, text: a.inactive ? `${a.account} (inactiva)` : a.account }));
      if (list.length > 1) picker.append(h('option', { value: '', text: 'Todas las cuentas' }));
      pickWrap.hidden = list.length < 2;
    }
    picker.value = account;
  }

  function drawAlerts(st) {
    const al = st.alerts || [];
    const key = JSON.stringify(al);
    if (key === alertsKey) return;
    alertsKey = key;
    clear(alertsCard.body);
    if (!al.length) { alertsCard.body.append(note('Sin avisos: las reglas del panel no encuentran nada para atender.')); return; }
    alertsCard.body.append(h('div', { class: 'alerts' }, al.map((a) => h('div', { class: 'alert', dataset: { level: a.level } },
      levelChip(a.level), h('div', { class: 't', text: a.title }), h('div', { class: 'd', text: a.detail })))));
  }

  function setTile(key, value, cls, subText, extra) {
    const t = T[key];
    t.v.textContent = value;
    t.v.className = `v ${cls || ''}`;
    t.sub.textContent = subText || '';
    clear(t.extra);
    if (extra) t.extra.append(extra);
  }

  function drawKpis(st) {
    const a = current(st);
    const k = a ? a.trades : st.totals || {};
    if (a && a.eq != null) {
      const open = a.un ? ` · abierto ${usdSigned(a.un, 0)}` : '';
      setTile('eq', usd(a.eq, 2), '', (a.start ? `cerrado · inicio ${usd(a.start)} · ${usdSigned(a.profit, 0)}` : 'saldo cerrado') + open);
    } else setTile('eq', '—', '', a ? 'sin telemetría de saldo' : 'elegí una cuenta');
    if (a && a.cushion != null) {
      const f = a.cushion_frac;
      const tone = f == null ? '' : f < 0.1 ? 'bad' : f < 0.25 ? 'warn' : '';
      const withOpen = a.un ? (a.open_stale ? ' · con lo abierto de hace más de 2 min' : ' · con lo abierto') : '';
      setTile('cushion', usd(a.cushion, 0), a.cushion <= 0 ? 'down' : '', (f != null ? `${pct(Math.min(f, 9.99), 0)} del drawdown de ${usd(a.dd)}` : 'hasta el límite de pérdida') + withOpen, f != null ? meter(f, tone) : null);
    } else setTile('cushion', '—', '', a ? 'sin telemetría de saldo' : '');
    if (a && a.day_pnl != null) setTile('day', usdSigned(a.day_pnl, 2), signClass(a.day_pnl), 'día de trading en curso, con lo abierto');
    else setTile('day', '—', '', '');
    if (a && a.goal) {
      const g = a.goal;
      setTile('goal', pct(g.frac, 0), g.frac >= 1 ? 'up' : '', `${g.kind}: ${usd(g.done, 0)} de ${usd(g.at, 0)}`, meter(g.frac));
    } else setTile('goal', '—', '', a && a.mode === 'Off' ? 'cuenta sin reglas de prop' : '');
    setTile('wr', k.n ? pct(k.wr, 1) : '—', '', k.n ? `${num(k.n, 0)} operaciones cerradas` : 'sin operaciones');
    setTile('pf', k.pf != null ? num(k.pf, 2) : '—', '', k.n ? `gana ${usd(k.avg_win, 0)} · pierde ${usd(k.avg_loss, 0)} por operación` : '');
    setTile('pnl', k.n ? usdSigned(k.pnl, 2) : '—', k.n ? signClass(k.pnl) : '', k.n ? `${usdSigned(k.avg, 2)} por operación` : '');
    setTile('dd', k.n ? usd(-k.max_dd, 0) : '—', '', k.n ? `mayor caída del P&L cerrado${a ? ` · ${a.days} días` : ''}` : '');
  }

  function drawAccount(st) {
    const a = current(st);
    const key = JSON.stringify([a && [a.mode, a.preset, a.profile, a.instrument, a.contracts, a.qty, a.pos, a.spos, a.open_stale, a.status, a.sim, Math.round((a.age_s || 0) / 30), a.edge_file, a.prop_file, a.source, a.inactive]]);
    if (key === acctKey) return;
    acctKey = key;
    clear(acct.body);
    if (!a) { acct.body.append(empty(account === '' && (st.accounts || []).length ? 'Elegí una cuenta para ver su detalle.' : 'Todavía no hay cuentas: activá NQMaster con la telemetría encendida.')); return; }
    const side = (p) => (p === 0 ? 'plana' : `${p > 0 ? 'larga' : 'corta'} ${Math.abs(p)}`);
    const differs = a.spos != null && a.pos != null && a.spos !== a.pos;
    const pos = a.pos == null ? '—' : side(a.pos) + (differs ? ` (la estrategia: ${side(a.spos)})` : '');
    const e = a.edge_file, p = a.prop_file;
    acct.body.append(stack(12,
      kv([['Modo', MODE[a.mode] || a.mode || '—'], ['Preset', a.preset || '—'], ['Perfil', a.profile || '—'], ['Instrumento', a.instrument || '—'],
        ['Contratos', a.contracts != null ? String(a.contracts) + (a.qty != null && a.qty !== a.contracts ? ` (hoy entra con ${a.qty})` : '') : '—'],
        [a.spos == null ? 'Posición' : 'Posición de la cuenta', pos, differs ? 'down' : a.pos ? (a.pos > 0 ? 'up' : 'down') : ''],
        ['Estado', a.status || '—'], ['Última señal', a.age_s != null ? ago(a.age_s) : 'sin telemetría'],
        ['Tipo de cuenta', a.sim ? 'simulada' : 'real'], p && p.best_day != null ? ['Mejor día del ciclo', usd(p.best_day, 0)] : null,
        e ? ['Monitor de borde', e.alarm ? 'ALARMA' : 'normal', e.alarm ? 'down' : ''] : null]),
      e && e.modules_off && e.modules_off.length ? note(`Módulos apagados por el monitor: ${e.modules_off.join(', ')}.`) : null,
      a.open_stale ? h('div', { class: 'banner warn', text: 'Hay una posición abierta y la última foto tiene más de dos minutos: el colchón y el resultado del día no incluyen lo que se movió desde entonces.' }) : null,
      a.inactive ? h('div', { class: 'banner info', text: 'Cuenta inactiva: está plana y no escribe hace más de 4 días (evaluación terminada o estrategia apagada). Lo que ves es su última foto y ya no genera avisos.' }) : null,
      a.source !== 'telemetry' ? h('div', { class: 'banner warn', text: 'Esta cuenta se conoce solo por logs de texto o por un CSV importado: sin la telemetría no hay saldo ni colchón.' }) : null));
  }

  function drawCtrl(st) {
    const live = st.live || {};
    const key = JSON.stringify([live.paused, live.pause_note, live.nt_ok, live.pause_ack]);
    if (key === ctrlKey) return;
    ctrlKey = key;
    clear(ctrl.body);
    if (!live.nt_ok) { ctrl.body.append(empty('Primero indicá la carpeta de NinjaTrader en Ajustes.')); return; }
    if (live.paused) {
      const btn = h('button', { class: 'btn primary', type: 'button', text: 'Reanudar', onclick: async () => {
        btn.disabled = true;
        try {
          const r = await api('resume', { method: 'POST' });
          if (r && r.warning) toast(r.warning, 'bad'); else toast('Pausa quitada: NQMaster vuelve a operar.');
          await app.pollState();
        } catch (e) { toast(errText(e, 'No pude quitar la pausa.'), 'bad'); }
        btn.disabled = false;
      } });
      const ack = live.pause_ack || {};
      const yes = ack.yes || [], no = ack.no || [], unk = ack.unknown || [];
      ctrl.body.append(stack(10, h('div', { class: 'banner warn', text: `Archivo de pausa creado${live.pause_since ? ` el ${fmtTs(live.pause_since)}` : ''}. Las posiciones abiertas siguen con sus órdenes de salida.` }),
        yes.length ? h('div', { class: 'banner info', text: `Confirmado por la estrategia: ${yes.join(', ')} ya no abre operaciones nuevas.` }) : null,
        no.length ? h('div', { class: 'banner bad', text: `${no.join(', ')} NO tomó la pausa: la estrategia sigue diciendo que opera. Revisá que su parámetro PauseFile sea ${live.pause_file ? live.pause_file.split(/[\\/]/).pop() : 'el mismo archivo'}.` }) : null,
        unk.length ? h('div', { class: 'banner warn', text: `Sin confirmar todavía en ${unk.join(', ')}: la estrategia lo informa en su próxima barra (hasta un minuto con el mercado abierto). Si no está corriendo, no hay nada que confirmar.` }) : null,
        !yes.length && !no.length && !unk.length ? note('Ninguna cuenta con telemetría activa: no hay quién confirme la pausa.') : null,
        live.pause_note ? h('pre', { class: 'pre', text: live.pause_note }) : null, h('div', { class: 'controls' }, btn)));
      return;
    }
    const reason = h('input', { type: 'text', placeholder: 'Motivo (opcional)', maxlength: '200', 'aria-label': 'Motivo de la pausa' });
    const btn = h('button', { class: 'btn danger', type: 'button', text: 'Pausar entradas nuevas', onclick: async () => {
      btn.disabled = true;
      try {
        const r = await api('pause', { method: 'POST', body: { reason: reason.value } });
        if (r && r.warning) toast(r.warning, 'bad'); else toast('Archivo de pausa creado: mirá abajo si la estrategia lo confirma.');
        await app.pollState();
      } catch (e) { toast(errText(e, 'No pude crear la pausa.'), 'bad'); }
      btn.disabled = false;
    } });
    ctrl.body.append(stack(10, note('Crea el archivo de pausa que NQMaster revisa en cada barra. No cierra posiciones: solo impide entradas nuevas en todas las cuentas de esta PC.'), reason, h('div', { class: 'controls' }, btn)));
  }

  function drawTrades(d) {
    if (same(d, lastTrades)) return;
    lastTrades = d;
    clear(trades.body);
    if (!d.rows.length) { trades.body.append(empty('sin operaciones cerradas todavía')); return; }
    trades.body.append(table(
      [{ label: 'Salida' }, { label: 'Módulo' }, { label: 'Lado' }, { label: 'Cant.', cls: 'r', hide: true }, { label: 'Entrada', cls: 'r', hide: true }, { label: 'Salida', cls: 'r', hide: true },
        { label: 'Resultado', cls: 'r' }, { label: 'Cerró por', hide: true }],
      d.rows.map((t) => [etShort(t.out_et), { text: t.sig, cls: 'sym' },
        { node: h('span', { class: `chip ${t.dir > 0 ? 'long' : 'short'}` }, h('i', { class: 'sq' }), t.dir > 0 ? 'Largo' : 'Corto') },
        String(t.qty), num(t.in_px, 2), num(t.out_px, 2), { text: usdSigned(t.pnl, 2), cls: signClass(t.pnl) }, t.exit_name || '—']), { max: 420 }),
    d.total > d.rows.length ? h('p', { class: 'note', style: { marginTop: '8px' }, text: `Se muestran las últimas ${d.rows.length} de ${num(d.total, 0)}.` }) : null);
  }

  async function loadEquity() {
    const d = await api(`equity?account=${encodeURIComponent(account || '')}&days=${range}`);
    if (same(d, lastEq)) return;
    lastEq = d;
    eq.head.querySelector('.label').textContent = d.kind === 'saldo' ? 'Saldo con lo abierto y límite de pérdida' : 'P&L cerrado acumulado';
    eqNote.textContent = d.kind === 'saldo'
      ? 'La línea roja cortada es el límite de pérdida que calcula NQMaster con las reglas de la firma. El saldo oficial es siempre el de la firma.'
      : (d.points.length ? 'Sin telemetría de saldo para esta selección: se muestra la suma de las operaciones cerradas.' : '');
    panel.update(d);
  }
  async function loadCal() {
    const d = await api(`calendar?account=${encodeURIComponent(account || '')}${month ? `&month=${month}` : ''}`);
    if (same(d, lastCal)) return;
    lastCal = d;
    renderCalendar(calNav, calBody, d, { onNav: (m) => { month = m; loadCal().catch(app.fail); } });
  }
  async function refresh() {
    if (account === null) return;
    const [t] = await Promise.all([api(`trades?account=${encodeURIComponent(account || '')}&limit=60`), loadEquity(), loadCal()]);
    drawTrades(t);
  }
  function draw(st) {
    if (!st) return;
    drawPicker(st); drawAlerts(st); drawKpis(st); drawAccount(st); drawCtrl(st);
  }
  return { refresh, onState(st) { const first = account === null; draw(st); if (first) refresh().catch(app.fail); } };
}

// ================================================================== MÓDULOS
export function modulosView(root, app) {
  let setKey = 'REAL', last = null;
  const track = card('Lo operado contra la investigación');
  const live = card('Por módulo, en vivo');
  const bars = card('Resultado por módulo');
  const barsBody = h('div');
  bars.body.append(barsBody);
  const ref = card('Referencia de la investigación', h('span', { class: 'grow' }),
    seg([['REAL', 'MNQ real 24-26'], ['C24', 'NQ 24-26'], ['IS', 'NQ 20-23']], setKey, (v) => { setKey = v; if (last) drawRef(last); }, 'Período de la referencia'));
  const prof = card('Perfiles: Ultra contra WR70Plus');
  root.append(viewHead('Módulos', 'Cada entrada de NQMaster contra su referencia, en dólares por contrato MNQ.'),
    h('div', { class: 'grid g-2-1' }, stack(16, track.el, live.el), bars.el), ref.el, prof.el);

  function drawLive(d) {
    const m = d.live, t = m.total;
    clear(track.body);
    if (!t) track.body.append(empty('Todavía no hay operaciones de módulos con referencia.'));
    else {
      track.body.append(stack(12,
        h('div', { class: 'chips' }, statusChip(t.status), h('span', { class: 'note', text: `${num(t.n, 0)} operaciones` })),
        kv([['Operado', usdSigned(t.actual, 0), signClass(t.actual)], ['Esperado', usdSigned(t.expected, 0)], ['Diferencia', usdSigned(t.gap, 0), signClass(t.gap)], ['z', num(t.z, 2)]]),
        note(`Esperado = lo que rindió cada módulo en la investigación, por la cantidad y el tamaño de tus operaciones. z mide la diferencia en desvíos: por debajo de ${num(m.z_watch, 1)} es para mirar y de ${num(m.z_bad, 1)} es para frenar y revisar. Es un seguimiento del panel; la regla auditada que apaga módulos es el monitor de borde de NQMaster.`)));
    }
    clear(live.body);
    if (!m.rows.length) { live.body.append(empty('sin operaciones todavía')); renderHBars(barsBody, []); return; }
    live.body.append(table(
      [{ label: 'Módulo' }, { label: 'Ops', cls: 'r' }, { label: 'WR', cls: 'r' }, { label: 'WR inv.', cls: 'r', hide: true, title: 'Winrate del módulo en la investigación' },
        { label: '$/op', cls: 'r' }, { label: '$/op inv.', cls: 'r', hide: true, title: 'Promedio por operación en la investigación' }, { label: 'z', cls: 'r' },
        { label: 'Total', cls: 'r' }, { label: 'Estado' }],
      m.rows.map((r) => [{ text: r.sig, cls: 'sym' }, num(r.n, 0), pct(r.wr, 0), r.ref_wr != null ? pct(r.ref_wr, 0) : '—',
        { text: usdSigned(r.avg, 1), cls: signClass(r.avg) }, r.ref_avg != null ? usdSigned(r.ref_avg, 1) : '—', r.z != null ? num(r.z, 2) : '—',
        { text: usdSigned(r.usd, 0), cls: signClass(r.usd) }, { node: statusChip(r.status) }]), { max: 460 }),
    h('p', { class: 'note', style: { marginTop: '8px' }, text: `Con menos de ${m.min_n} operaciones un módulo no dice nada: el estado queda en "pocas operaciones".` }));
    renderHBars(barsBody, [...m.rows].sort((a, b) => b.usd - a.usd).map((r) => ({ label: r.sig, value: r.usd, n: r.n })), {
      fmt: (v) => usdSigned(v, 0), color: 'var(--blue)', label: 'Resultado en vivo por módulo',
      tip: (it) => [h('div', { class: 'tip-t', text: it.label }), tipRow('Resultado', usdSigned(it.value, 2), signClass(it.value)), tipRow('Operaciones', String(it.n))],
    });
  }
  function drawRef(d) {
    clear(ref.body);
    const set = (d.sets || {})[setKey] || {}, tot = (d.total || {})[setKey];
    const rows = (d.reference || []).filter((r) => r.sets && r.sets[setKey]).sort((a, b) => b.sets[setKey].n - a.sets[setKey].n);
    if (!rows.length) { ref.body.append(empty('Falta nqpanel/data/reference.json.')); return; }
    ref.body.append(stack(12,
      tot ? kv([['Período', set.label || setKey], ['Operaciones', num(tot.n, 0)], ['Winrate', pct(tot.wr, 1)], ['Profit factor', num(tot.pf, 2)],
        ['Por día', usd(tot.usd_per_day, 0)], ['Por operación', usd(tot.usd_per_trade, 1)], ['Mayor caída', usd(-tot.max_dd, 0)], ['Días ganadores', pct(tot.win_days, 0)]]) : null,
      table([{ label: 'Módulo' }, { label: 'Ops', cls: 'r' }, { label: 'Ops/año', cls: 'r', hide: true }, { label: 'WR', cls: 'r' }, { label: 'PF', cls: 'r' }, { label: '$/op', cls: 'r' },
        { label: 'Ganadora', cls: 'r', hide: true }, { label: 'Perdedora', cls: 'r', hide: true }],
      rows.map((r) => { const x = r.sets[setKey]; return [{ text: r.sig, cls: 'sym' }, num(x.n, 0), num(x.per_year, 0), pct(x.wr, 0), num(x.pf, 2), { text: usdSigned(x.avg, 1), cls: signClass(x.avg) }, usd(x.avg_win, 0), usd(x.avg_loss, 0)]; }), { max: 460 }),
      note(`${d.unit || ''}. Set de campaña sobre un contrato MNQ. ${d.source || ''}`)));
  }
  function drawProf(d) {
    clear(prof.body);
    const p = d.profiles || {};
    const rows = [];
    for (const name of ['Ultra', 'WR70Plus']) {
      for (const k of ['IS', 'C24', 'REAL']) {
        const x = (p[name] || {})[k];
        if (x) rows.push([{ text: name, cls: 'sym' }, ((d.sets || {})[k] || {}).label || k, num(x.n, 0), pct(x.wr, 1), num(x.pf, 2), usd(x.usd_per_trade, 1), usd(x.usd_per_day, 0), num(x.trades_per_day, 1), usd(-x.max_dd, 0), pct(x.win_days, 0)]);
      }
    }
    if (!rows.length) { prof.body.append(empty('sin datos de perfiles')); return; }
    prof.body.append(stack(12,
      table([{ label: 'Perfil' }, { label: 'Período', cls: 'wrap' }, { label: 'Ops', cls: 'r', hide: true }, { label: 'WR', cls: 'r' }, { label: 'PF', cls: 'r' }, { label: '$/op', cls: 'r', hide: true },
        { label: '$/día', cls: 'r' }, { label: 'Ops/día', cls: 'r', hide: true }, { label: 'Mayor caída', cls: 'r' }, { label: 'Días ganadores', cls: 'r', hide: true }], rows),
      note('WR70Plus apaga las entradas de winrate más bajo (LON, ON07, MOM13, MOM1030, el segundo lote de VW13 y VOLB a favor de tendencia): gana unos 7 puntos de winrate y deja de ganar una parte por día. Un contrato MNQ, reglas de octubre; el set de campaña de arriba es posterior y por eso sus totales difieren.'),
      p._source ? note(String(p._source)) : null));
  }
  async function refresh() {
    const d = await api('modules');
    if (same(d, last)) return;
    last = d;
    drawLive(d); drawRef(d); drawProf(d);
  }
  return { refresh, onState() {} };
}

// ================================================================== PLAN DEL DÍA
const TL_FROM = 3 * 60, TL_TO = 16 * 60;      // de 03:00 a 16:00 de Nueva York: ahí entran todos los setups
const hm = (t) => Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5));
const tlPos = (m) => Math.max(0, Math.min(100, ((m - TL_FROM) / (TL_TO - TL_FROM)) * 100));
const PLAN_ST = {
  pendiente: ['', '◷ Pendiente'], 'en ventana': ['warn', '● En ventana'], 'operó': ['ok', '✓ Operó'], 'sin señal': ['', '– Sin señal'],
  'sin datos': ['', '· Sin datos'], 'no corría': ['warn', '✕ No corría'], apagado: ['', '○ Apagado'], abierta: ['ok', '● Abierta'], 'entró': ['warn', '● Entró, sin cierre'], virtual: ['', '◌ Virtual'], 'apagado hoy': ['', '○ Apagado hoy'], 'no aplica': ['', '○ No aplica hoy'], 'no opera': ['warn', '▲ No opera'],
};
const GRADE = { firme: ['ok', 'Firme'], positiva: ['', 'Positiva'], floja: ['warn', 'Floja'], 'pocas operaciones': ['', 'Pocas ops'] };
function freqText(r) {
  if (r.sig === 'CPI09') return 'solo días de CPI';
  const f = r.day_freq;
  if (!(f > 0)) return '—';
  return f >= 0.45 ? `${Math.round(f * 10)} de cada 10 días` : `1 de cada ${Math.round(1 / f)} días`;
}
const sideText = (l) => (l == null ? '—' : l >= 0.995 ? 'solo largos' : l <= 0.005 ? 'solo cortos' : `${num(l * 100, 0)} % largos`);

export function planView(root, app) {
  let last = null, account = '', accKey = '';
  const picker = h('select', { 'aria-label': 'Cuenta', style: { width: 'auto', minWidth: '190px' }, onchange: () => { account = picker.value; last = null; refresh().catch(app.fail); } });
  const pickWrap = h('div', { hidden: true }, picker);
  const day = card('Sesión');
  const exp = card('Qué esperar de un día');
  const tl = card('Setups por horario', h('span', { class: 'note', text: 'hora de Nueva York' }));
  const det = card('Cada setup: regla, historia y tamaño');
  root.append(viewHead('Plan del día', 'Qué tiene armado NQMaster en la sesión, con qué historia y con qué tamaño. Describe lo validado; no predice el día.', pickWrap),
    h('div', { class: 'grid g-3-2' }, day.el, exp.el), tl.el, det.el);

  function drawDay(d) {
    clear(day.body);
    const chips = h('div', { class: 'chips' });
    if (d.fomc) chips.append(h('span', { class: 'chip warn', text: '▲ FOMC: no opera' }));
    if (d.cpi) chips.append(h('span', { class: 'chip', text: 'CPI 08:30' }));
    if (d.paused) chips.append(h('span', { class: 'chip warn', text: '❚❚ En pausa' }));
    if (d.sim) chips.append(h('span', { class: 'chip', text: 'Simulación' }));
    chips.append(h('span', { class: 'chip', text: `Perfil ${d.profile}` }));
    day.body.append(stack(12,
      h('div', null, h('div', { class: 'plan-date', text: `${d.weekday} ${fmtDate(d.date)}` }),
        h('p', { class: 'note', text: d.started ? `Sesión en curso · ${d.now_et.slice(11)} en Nueva York` : 'Próxima sesión: el mercado está cerrado o todavía no llegó ese día.' })),
      chips,
      kv([['Cuenta', d.account || 'sin cuenta'], ['Tamaño por entrada', num(d.size != null ? d.size : d.contracts, 0)], ['Setups armados', num(d.armed, 0)],
        d.started ? ['Operado hoy', d.traded.n ? `${d.traded.n} · ${usdSigned(d.traded.pnl, 0)}` : 'nada todavía', d.traded.n ? signClass(d.traded.pnl) : ''] : null]),
      d.flags.length ? h('div', { class: 'plan-flags' }, d.flags.map((f) => h('div', { class: 'plan-flag' }, levelChip(f.level), h('div', null, h('b', { text: f.title }), h('p', { class: 'note', text: f.detail }))))) : null));
  }
  function drawExp(d) {
    clear(exp.body);
    const e = d.expect;
    if (!e) { exp.body.append(empty(d.fomc ? 'Día de FOMC: NQMaster no opera.' : 'Falta nqpanel/data/dayplan.json.')); return; }
    exp.body.append(stack(12,
      kv([['Edge completo', usdSigned(e.full, 0), signClass(e.full)], ['Edge −35 %', usdSigned(e.haircut, 0), signClass(e.haircut)], ['Edge cero', usd(0, 0)]]),
      kv([['Día flojo (1 de cada 10)', usdSigned(e.p10, 0), 'down'], ['Día bueno (1 de cada 10)', usdSigned(e.p90, 0), 'up'], ['Peor día', usdSigned(e.worst, 0), 'down'],
        ['Días ganadores', pct(e.win_days, 0)], ['Operaciones por día', num(e.trades, 1)]]),
      note(`Promedio por día en MNQ real 2024-26 (${num(e.days, 0)} días con operaciones), por el tamaño actual de la cuenta (${num(d.size != null ? d.size : d.contracts, 0)} por entrada). Los tres casos son el promedio de muchos días, no lo que va a pasar hoy: un día suelto cae casi siempre entre el flojo y el bueno. No es una promesa de ingreso.`)));
  }
  function drawTl(d) {
    clear(tl.body);
    if (!d.rows.length) { tl.body.append(empty('Falta nqpanel/data/dayplan.json: corré python -m nqpanel.build_data en el repo.')); return; }
    const nowM = d.started ? hm(d.now_et.slice(11)) : null;
    const ticks = [3, 5, 7, 9, 11, 13, 15];
    const axis = h('div', { class: 'tl-row tl-axis', 'aria-hidden': 'true' }, h('span'),
      h('div', { class: 'tl-ticks' }, ticks.map((t) => h('span', { style: { left: `${tlPos(t * 60)}%` }, text: `${String(t).padStart(2, '0')}:00` }))), h('span'));
    const wrap = h('div', { class: 'tl', role: 'list', 'aria-label': 'Ventana horaria de cada setup' }, axis);
    for (const r of d.rows) {
      const a = tlPos(hm(r.from)), b = tlPos(hm(r.to));
      const st = PLAN_ST[r.status] || ['', r.status];
      const track = h('div', { class: 'tl-track' },
        h('span', { class: 'rth', style: { left: `${tlPos(570)}%`, right: '0' } }),
        h('i', { style: { left: `${a}%`, width: `${Math.max(0, b - a)}%` } }),
        nowM != null && nowM >= TL_FROM && nowM <= TL_TO ? h('span', { class: 'now', style: { left: `${tlPos(nowM)}%` } }) : null);
      const win = r.from === r.to ? r.from : `${r.from} a ${r.to}`;
      const row = h('div', { class: 'tl-row', role: 'listitem', tabindex: '0', dataset: { st: r.status }, 'aria-label': `${r.sig}: ${win}, ${st[1]}` },
        h('span', { class: 'n', text: r.sig }), track, h('span', { class: 'st', text: r.status === 'operó' && r.done ? `✓ ${usdSigned(r.done.pnl, 0)}` : st[1] }));
      wrap.append(row);
    }
    tl.body.append(wrap, h('p', { class: 'note', style: { marginTop: '10px' },
      text: 'Cada barra es la ventana en la que ese setup entró en la investigación (del 5 % al 95 % de sus entradas). La zona más clara es la sesión regular (09:30 a 16:00) y la línea vertical es la hora actual. Que un setup esté armado no quiere decir que vaya a entrar: entra solo si aparece su condición.' }));
  }
  function drawDet(d) {
    clear(det.body);
    if (!d.rows.length) { det.body.append(empty('sin datos')); return; }
    const list = h('div', { class: 'plan-list' });
    for (const r of d.rows) {
      const st = PLAN_ST[r.status] || ['', r.status], g = GRADE[r.grade] || ['', r.grade];
      const real = r.sets.REAL || r.sets.C24 || {};
      const pf = ['IS', 'C24', 'REAL'].map((k) => (r.sets[k] && r.sets[k].pf != null ? num(r.sets[k].pf, 2) : '—')).join(' / ');
      const off = ['apagado', 'apagado hoy', 'no aplica', 'no opera'].includes(r.status);
      list.append(h('article', { class: 'plan-item', dataset: off ? { off: '1' } : {} },
        h('div', { class: 'hd' },
          h('span', { class: 't', text: r.from === r.to ? r.from : `${r.from}–${r.to}` }), h('h3', { class: 'sig', text: r.sig }), h('span', { class: 'note', text: r.session }),
          h('span', { class: 'grow' }),
          h('span', { class: `chip ${st[0]}`, text: r.status === 'operó' && r.done ? `✓ Operó ${usdSigned(r.done.pnl, 0)}` : st[1] }),
          h('span', { class: `chip ${g[0]}`, title: `Historia: ${r.grade_why}`, text: g[1] })),
        h('p', { class: 'note', text: r.rule || 'sin descripción' }),
        kv([['WR real', real.wr != null ? pct(real.wr, 0) : '—'], ['PF por período', pf], ['Frecuencia', freqText(r)], ['Dirección', sideText(r.long)],
          ['Contratos', num(r.qty, 0)], ['Si pierde', r.typ_loss != null ? usdSigned(r.typ_loss, 0) : '—', 'down'], ['Si gana', r.typ_win != null ? usdSigned(r.typ_win, 0) : '—', 'up']])));
    }
    det.body.append(stack(12, list,
      note(`PF por período = NQ 2020-23 / NQ 2024-26 / MNQ real 2024-26. ${d.grade_rule}`),
      note('“Si pierde” y “Si gana” son el promedio de las perdedoras y de las ganadoras en MNQ real 2024-26, por el tamaño con que hoy entra cada setup; una operación suelta puede ser mayor. Un modelo que intentó elegir entre estas operaciones según el contexto del día se probó y se descartó (experimento 13): por eso el plan muestra la historia de cada setup y no un pronóstico.'),
      note(`${d.note || ''} Fuente: ${d.source || ''}`)));
  }
  function syncPicker(st) {
    const accts = (st && st.accounts) || [];
    const key = JSON.stringify(accts.map((a) => [a.account, a.inactive]));
    if (key === accKey) return;
    accKey = key;
    clear(picker).append(h('option', { value: '', text: 'La cuenta más reciente' }), ...accts.map((a) => h('option', { value: a.account, text: a.inactive ? `${a.account} (inactiva)` : a.account })));
    if (!accts.some((a) => a.account === account)) account = '';
    picker.value = account;
    pickWrap.hidden = accts.length < 2;
  }
  async function refresh() {
    const d = await api(`dayplan?account=${encodeURIComponent(account)}`);
    if (same(d, last)) return;
    last = d;
    drawDay(d); drawExp(d); drawTl(d); drawDet(d);
  }
  return { refresh, onState: syncPicker };
}

// ================================================================== CAMPAÑA
export function campanaView(root, app) {
  let last = null;
  const seatCard = card('Qué cuenta comprar');
  const prog = card('Plazo hasta el primer cobro');
  const caja = card('Caja');
  const all = card('Todas las configuraciones medidas');
  const lim = card('Qué no dicen estos números');
  root.append(viewHead('Campaña', 'Con qué cuenta empezar según la caja, y cómo viene. Son simulaciones: no prometen ingresos.'),
    seatCard.el, h('div', { class: 'grid g-1-1' }, stack(16, prog.el, lim.el), caja.el), all.el);

  const METRICS = [
    ['Cobra dentro de 22 días hábiles', 'p22', (v) => `${num(v, 1)} %`], ['Dentro de 44', 'p44', (v) => `${num(v, 1)} %`], ['Dentro de 66', 'p66', (v) => `${num(v, 1)} %`],
    ['Cobra dentro de 12 meses', 'P_cobra_12m', (v) => `${num(v, 1)} %`], ['Día mediano del primer cobro', 'dias_med', (v) => num(v, 0)],
    ['Primer cobro, mediana', 'primer_cobro_med', (v) => usd(v, 0)], ['La caja se agota', 'P_ruina', (v) => `${num(v, 1)} %`],
    ['Neto a 12 meses, mediana', 'neto_med', (v) => usdSigned(v, 0)], ['Neto a 12 meses, el 10 % peor queda debajo de', 'neto_p10', (v) => usdSigned(v, 0)],
    ['Termina el año en negativo', 'P_anio_neg', (v) => `${num(v, 1)} %`], ['Evals compradas por año', 'evals_anio', (v) => num(v, 1)],
  ];
  const EDGES = [['completo', 'Edge completo'], ['menos_35', 'Edge −35 %'], ['cero', 'Edge cero']];
  const KIND = { eval: 'eval', activacion: 'activación', reset: 'reset', cobro: 'cobro', otro: 'otro' };
  const fee = (v) => usd(v, Number.isInteger(Number(v)) ? 0 : 2);     // hay precios con centavos

  function drawSeat(d) {
    clear(seatCard.body);
    const sx = d.seat;
    if (!sx) { seatCard.body.append(empty('Falta nqpanel/data/campaign.json.')); return; }
    const cols = [{ label: 'Medida', cls: 'wrap' }];
    for (const [, lab] of EDGES) for (const p of ['T1', 'T2']) cols.push({ label: `${lab} · ${p}`, cls: 'r brk', hide: p === 'T1' });
    const rows = METRICS.map(([lab, key, fmt]) => {
      const r = [lab];
      for (const [e] of EDGES) for (const p of ['T1', 'T2']) { const x = (sx.r || {})[`${e} | ${p}`]; r.push(x && x[key] != null ? fmt(x[key]) : '—'); }
      return r;
    });
    const isChosen = sx.id === d.chosen;
    seatCard.body.append(stack(12,
      h('div', { class: 'lead' }, h('b', { text: sx.id.replace(/ \| /g, ' · ') })),
      h('div', { class: 'chips' },
        isChosen ? h('span', { class: `chip ${d.confirmed ? 'ok' : 'warn'}`, text: d.confirmed ? `✓ Elegida y confirmada (experimento ${d.experiment || 12})` : '▲ Elegida, sin confirmar' }) : h('span', { class: 'chip', text: 'Configuración que elegiste ver' }),
        sx.tag ? h('span', { class: 'chip warn', text: sx.tag === 'condicional' ? '▲ Condicional: reglas sin confirmar' : `▲ ${sx.tag}` }) : null,
        h('span', { class: 'chip', text: `Eval ${fee(sx.fee)}` }), h('span', { class: 'chip', text: `Caja simulada ${usd(d.bankroll, 0)}` }),
        !isChosen ? h('button', { class: 'chip', type: 'button', text: '↺ Volver a la elegida', onclick: () => setSeat('') }) : null),
      table(cols, rows),
      note(`T1 = ${(d.periods || {}).T1 || ''}; T2 = ${(d.periods || {}).T2 || ''}. ${num(d.paths, 0)} caminos por caso, ${d.horizon_days} días hábiles. Los tres casos son el mismo sistema con el promedio por operación completo, recortado 35 % y en cero.`),
      (d.notes || []).length ? h('ul', { class: 'bul' }, d.notes.map((t) => h('li', { text: t }))) : null,
      note(String(d.source || ''))));
  }
  async function setSeat(id) {
    try { await api('settings', { method: 'POST', body: { key: 'seat', value: id } }); last = null; await Promise.all([refresh(), app.pollState()]); } catch (e) { toast(errText(e, 'No pude cambiar la configuración.'), 'bad'); }
  }
  function drawProgress(d) {
    clear(prog.body);
    const p = d.progress, sx = d.seat;
    const x = sx && sx.r ? sx.r['menos_35 | T2'] : null;
    if (!p) { prog.body.append(empty('Cargá en Caja la compra de la primera eval para medir el plazo.')); return; }
    const maxD = Math.max(88, p.bdays + 8);
    const at = (n) => `${((n / maxD) * 100).toFixed(1)}%`;
    prog.body.append(stack(10,
      kv([[p.paid ? 'Primer cobro en el día hábil' : 'Día hábil', String(p.bdays)], ['Primera eval', fmtDate(p.since)], p.paid ? ['Primer cobro', fmtDate(p.first_payout)] : null]),
      h('div', { class: 'track-days', role: 'img', 'aria-label': `Día hábil ${p.bdays} desde la primera eval; marcas en 22, 44 y 66` },
        h('div', { class: 'bar' }), h('div', { class: 'fillb', style: { width: at(Math.min(p.bdays, maxD)) } }),
        [22, 44, 66].map((n) => h('div', { class: 'mk', style: { left: at(n) } }, h('span', { text: `${n} d${x ? ` · ${num(x[`p${n}`], 0)} %` : ''}` })))),
      x ? note(`Las marcas dicen qué parte de los caminos simulados ya había cobrado a los 22, 44 y 66 días hábiles con el edge recortado 35 % (arranques 2023-26). Con el edge completo esos valores suben y con edge cero bajan: la tabla tiene los tres.`) : null,
      note('Días hábiles de lunes a viernes, sin descontar feriados.')));
  }
  function drawCaja(d) {
    clear(caja.body);
    const L = d.ledger, sx = d.seat;
    const today = new Date(); const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`;
    const fDate = h('input', { type: 'date', value: iso, required: true });
    const fKind = h('select', null, h('option', { value: 'eval', text: 'Compra de eval' }), h('option', { value: 'activacion', text: 'Activación de fondeada' }),
      h('option', { value: 'reset', text: 'Reset' }), h('option', { value: 'cobro', text: 'Cobro (retiro recibido)' }), h('option', { value: 'otro', text: 'Otro (con signo)' }));
    const fAmt = h('input', { type: 'number', step: '0.01', placeholder: sx ? String(sx.fee) : '0', required: true });
    const fNote = h('input', { type: 'text', maxlength: '200', placeholder: 'Cuenta o nota (opcional)' });
    const form = h('form', { class: 'form-grid', style: { gridTemplateColumns: 'repeat(2, minmax(0, 1fr))' }, autocomplete: 'off', onsubmit: async (e) => {
      e.preventDefault();
      try {
        await api('ledger', { method: 'POST', body: { date: fDate.value, kind: fKind.value, amount: Number(fAmt.value), note: fNote.value } });
        toast('Movimiento guardado.'); last = null; await Promise.all([refresh(), app.pollState()]);
      } catch (err) { toast(errText(err, 'No pude guardar el movimiento.'), 'bad'); }
    } }, field('Fecha', fDate), field('Tipo', fKind), field('Importe en USD', fAmt, 'Gastos y cobros se escriben en positivo; el signo lo pone el tipo.'), field('Nota', fNote),
    h('div', { class: 'field' }, h('span', { class: 'label', text: ' ' }), h('button', { class: 'btn primary', type: 'submit', text: 'Agregar' })));
    const rows = L.rows || [];
    caja.body.append(stack(14,
      kv([['Caja hoy', usd(L.cash, 0), L.cash < (sx ? sx.fee : 0) ? 'down' : ''], ['Caja inicial', usd(L.start, 0)], ['Gastado', usd(L.spent, 0)], ['Cobrado', usd(L.paid, 0)],
        ['Neto', usdSigned(L.net, 0), signClass(L.net)], ['Evals compradas', String(L.evals)], ['Cobros', String(L.payouts)]]),
      sx ? note(`Con ${usd(L.cash, 0)} alcanzan ${Math.max(0, Math.floor(L.cash / sx.fee))} evals más de ${sx.plaza} a ${fee(sx.fee)}. La caja inicial se cambia en Ajustes.`) : null,
      form,
      rows.length ? table([{ label: 'Fecha' }, { label: 'Tipo' }, { label: 'Importe', cls: 'r' }, { label: 'Caja', cls: 'r' }, { label: '' }],
        rows.map((r) => [{ node: h('span', { title: r.note || r.account || null, text: fmtDate(r.date) }) }, KIND[r.kind] || r.kind, { text: usdSigned(r.amount, 2), cls: signClass(r.amount) }, usd(r.cash, 0),
          { node: h('button', { class: 'btn small ghost icon', type: 'button', 'aria-label': `Borrar el movimiento del ${r.date}`, title: 'Borrar', text: '✕', onclick: async () => {
            try { await api(`ledger/${r.id}`, { method: 'DELETE' }); last = null; await Promise.all([refresh(), app.pollState()]); } catch (err) { toast(errText(err, 'No pude borrarlo.'), 'bad'); }
          } }) }]), { max: 300 }) : empty('Sin movimientos: cargá la compra de la primera eval.')));
  }
  function drawAll(d) {
    clear(all.body);
    const g = (c, k, m) => { const x = (c.r || {})[k]; return x ? x[m] : null; };
    const rows = [...(d.candidates || [])].sort((a, b) => (g(b, 'menos_35 | T1', 'p44') ?? -1) - (g(a, 'menos_35 | T1', 'p44') ?? -1));
    if (!rows.length) { all.body.append(empty('sin datos')); return; }
    const pc = (v) => (v == null ? '—' : `${num(v, 1)} %`);
    all.body.append(stack(10,
      table([{ label: 'Configuración', cls: 'wrap' }, { label: 'Eval', cls: 'r', hide: true }, { label: 'Cobra ≤ 44 d · T1', cls: 'r brk', title: 'Cobra dentro de 44 días hábiles, edge −35 %, arranques 2020-22' },
        { label: 'Cobra ≤ 44 d · T2', cls: 'r brk', title: 'Ídem, arranques 2023-26' }, { label: 'Agota caja · T2', cls: 'r brk', title: 'La caja se agota, edge −35 %, arranques 2023-26' }, { label: 'Neto 12 m · T2', cls: 'r brk', hide: true, title: 'Neto a 12 meses, mediana, edge −35 %' },
        { label: 'Agota · edge 0', cls: 'r brk', hide: true, title: 'La caja se agota con edge cero, arranques 2023-26' }],
      rows.map((c) => [{ node: h('span', null, h('button', { class: 'lnk', type: 'button', title: 'Ver sus tres casos arriba', text: c.id.replace(/ \| /g, ' · '), onclick: () => { setSeat(c.id === d.chosen ? '' : c.id); window.scrollTo(0, 0); } }),
        c.id === d.chosen ? h('span', { class: 'chip ok', style: { marginLeft: '8px' }, text: 'elegida' }) : c.id === d.base ? h('span', { class: 'chip', style: { marginLeft: '8px' }, text: 'base' }) : null,
        c.tag ? h('span', { class: 'chip warn', style: { marginLeft: '8px' }, text: c.tag }) : null) },
        fee(c.fee), pc(g(c, 'menos_35 | T1', 'p44')), pc(g(c, 'menos_35 | T2', 'p44')), pc(g(c, 'menos_35 | T2', 'P_ruina')),
        usdSigned(g(c, 'menos_35 | T2', 'neto_med'), 0), pc(g(c, 'cero | T2', 'P_ruina'))]),
      { max: 520, rowCls: (i) => (rows[i].id === d.chosen ? 'pick' : rows[i].id === d.base ? 'base' : null) }),
      note(`Ordenadas por la medida primaria del experimento ${d.experiment || 12}: probabilidad de cobrar dentro de 44 días hábiles con el edge recortado 35 %. La regla de elección exige además, con arranques 2020-22, que la caja se agote en no más del 25 % de los caminos con −35 % (10 % con el edge completo) y que el neto mediano a 12 meses sea positivo con −35 %, y que la elegida confirme con arranques 2023-26 sin dejar menos del 90 % del neto de la base: por eso hay filas arriba de la elegida que no se eligen. Tocá una para ver sus tres casos.`)));
  }
  function drawLim(d) {
    clear(lim.body);
    lim.body.append(h('ul', { class: 'bul' }, (d.limits || []).map((t) => h('li', { text: t }))));
  }
  async function refresh() {
    const d = await api('campaign');
    if (same(d, last)) return;
    last = d;
    drawSeat(d); drawProgress(d); drawCaja(d); drawAll(d); drawLim(d);
  }
  return { refresh, onState() {} };
}

// ================================================================== MAPA
export function mapaView(root) {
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
  const mapEmpty = empty('sin datos: falta nqpanel/data/graph.json');
  const map = card('Mapa de conocimiento');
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
    const allN = graph.list();
    const kinds = [...new Set(allN.map((n) => n.kind))].sort((a, b) => kindInfo(a).plural.localeCompare(kindInfo(b).plural));
    for (const kind of kinds) {
      const info = kindInfo(kind);
      const items = allN.filter((n) => n.kind === kind).sort((a, b) => b.weight - a.weight || a.label.localeCompare(b.label));
      listBox.append(h('div', null, h('div', { class: 'label sub', text: `${info.plural} · ${items.length}` }),
        h('div', { class: 'chips' }, items.map((n) => h('button', { class: 'chip', type: 'button', style: { textTransform: 'none', letterSpacing: '0' },
          onclick: () => graph.pin(n.id, { focus: true }) }, glyph(info.shape, kindColor(kind)), n.label)))));
    }
  }
  const LABELS = { que: 'Qué es', estado: 'Estado', veredicto: 'Veredicto', resumen: 'Resumen', archivo: 'Archivo', regla: 'Regla', fuente: 'Fuente' };
  function dataBlock(data) {
    if (data == null) return null;
    if (typeof data !== 'object') return h('p', { class: 'why', text: String(data) });
    const simple = [], rest = {};
    for (const [k, v] of Object.entries(data)) {
      if (v == null || v === '') continue;
      if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') simple.push([k, v]); else rest[k] = v;
    }
    return stack(8,
      simple.map(([k, v]) => h('div', null, sub(LABELS[k] || k), h('p', { class: 'why', style: { color: 'var(--ink)', fontSize: '13px', overflowWrap: 'anywhere' }, text: String(v) }))),
      Object.keys(rest).length ? h('pre', { tabindex: '0', text: JSON.stringify(rest, null, 2) }) : null);
  }
  function drawNode(n) {
    clear(nodeCard.body);
    if (!n) { nodeCard.body.append(empty('Tocá un nodo del mapa para ver qué es y con qué se conecta.')); return; }
    const info = kindInfo(n.kind);
    nodeCard.body.append(stack(12,
      h('div', { class: 'ttl', text: n.label }),
      h('div', { class: 'chips' }, h('span', { class: 'chip' }, glyph(info.shape, kindColor(n.kind)), info.label), h('span', { class: 'chip', text: GROUPS[info.group].label }),
        h('button', { class: 'chip', type: 'button', onclick: () => graph.pin(null), text: '✕ Soltar' })),
      dataBlock(n.data),
      n.neighbors.length ? h('div', null, sub(`Conectado con · ${n.neighbors.length}`),
        h('div', { class: 'nb' }, n.neighbors.map((v) => {
          const vi = kindInfo(v.kind);
          return h('button', { type: 'button', onclick: () => graph.pin(v.id, { focus: true }) },
            glyph(vi.shape, kindColor(v.kind)), h('span', { class: 'l', text: v.label }), h('span', { class: 'k', text: `${v.dir === 'out' ? '→' : '←'} ${v.edge || ''}` }));
        }))) : null));
  }
  drawNode(null);

  root.append(viewHead('Mapa', 'Cómo se conecta el sistema: perfiles, módulos, cuentas, reglas, experimentos y lo que ya se descartó.'),
    h('div', { class: 'grid g-2-1' }, map.el, nodeCard.el));

  async function refresh() {
    const g = await api('graph');
    const has = (g.nodes || []).length > 0;
    mapEmpty.hidden = has; wrap.hidden = !has || listBtn.getAttribute('aria-pressed') === 'true'; legend.hidden = !has;
    if (!has) return;
    if (graph.setData(g)) {
      const c = graph.counts ? graph.counts() : null;
      stat.textContent = c ? `${c.nodes} nodos · ${c.edges} enlaces` : `${g.nodes.length} nodos · ${g.edges.length} enlaces`;
      drawLegend();
      if (!listBox.hidden) drawList();
    }
  }
  return { refresh, onState() {}, show() { graph.setActive(true); }, hide() { graph.setActive(false); } };
}

// ================================================================== SUPERVISOR
export function supervisorView(root, app) {
  let last = null, busy = false, dirty = false;
  const rep = card('Última revisión');
  const cfg = card('Motor y permisos');
  const log = card('Historial');
  const preview = h('div', { hidden: true });
  root.append(viewHead('Supervisor', 'Claude lee lo mismo que ves en el panel y lo deja por escrito. No opera ni cambia parámetros: lo único que puede hacer, si lo habilitás, es pausar.'),
    h('div', { class: 'cols c-3-2' }, h('div', { class: 'col' }, rep.el, log.el), h('div', { class: 'col' }, cfg.el)));

  const ST = { ok: ['chip ok', '✓ Sin novedades'], atencion: ['chip warn', '▲ Hay algo para mirar'], pausar: ['chip bad', '✕ Recomienda pausar'] };

  async function run(btn) {
    if (busy) return;
    busy = true; btn.disabled = true; btn.textContent = 'Revisando…';
    try {
      const r = await api('supervisor/run', { method: 'POST', body: {} });
      if (r.error) toast(`El supervisor falló: ${r.error}`, 'bad');
      else if (r.skipped) toast(`No corrió: ${r.skipped}.`, 'bad');
      else toast('Revisión lista.');
    } catch (e) { toast(errText(e, 'No pude correr la revisión.'), 'bad'); }
    busy = false; last = null;
    await Promise.all([refresh(), app.pollState()]);
  }
  async function showPrompt() {
    try {
      const r = await api('supervisor/run', { method: 'POST', body: { dry: true } });
      clear(preview).append(stack(8, sub('Esto es todo lo que recibe el modelo'), h('pre', { class: 'pre', tabindex: '0', text: r.prompt }), sub('Instrucciones fijas'), h('pre', { class: 'pre', tabindex: '0', text: r.system })));
      preview.hidden = false;
    } catch (e) { toast(errText(e, 'No pude armar la vista previa.'), 'bad'); }
  }

  function drawReport(d) {
    clear(rep.body);
    const on = d.settings.llm_backend !== 'off';
    const runBtn = h('button', { class: 'btn primary', type: 'button', text: 'Revisar ahora', disabled: !on, title: on ? null : 'Primero elegí un motor', onclick: () => run(runBtn) });
    const dryBtn = h('button', { class: 'btn ghost', type: 'button', text: 'Ver qué se le manda', onclick: showPrompt });
    const r = d.report, out = r && r.out;
    const parts = [];
    if (!out) parts.push(empty(on ? 'Todavía no hay revisiones. Tocá "Revisar ahora".' : 'El supervisor está apagado. Elegí un motor a la derecha para usarlo.'));
    else {
      const [cls, text] = ST[out.status] || ['chip', out.status];
      const u = r.usage || {};
      parts.push(
        h('div', { class: 'chips' }, h('span', { class: cls, text }), h('span', { class: 'note', text: `${fmtTs(r.ts)} · ${u.backend === 'api' ? `API (${u.model || ''})` : 'Claude Code'}${u.cost_usd_est != null ? ` · ${usd(u.cost_usd_est, 3)}` : ''}` })),
        h('p', { class: 'lead', style: { fontSize: '14px' }, text: out.assessment }),
        out.reason ? note(`Por qué: ${out.reason}`) : null,
        r.note ? h('div', { class: `banner ${r.applied ? '' : 'warn'}`, text: `Pausa: ${r.note}.` }) : null,
        (out.alerts || []).length ? h('div', null, sub('Alertas'), h('div', { class: 'alerts' }, out.alerts.map((a) => h('div', { class: 'alert', dataset: { level: a.severity === 'critico' ? 'error' : a.severity === 'aviso' ? 'warn' : 'info' } },
          levelChip(a.severity), h('div', { class: 't', text: a.title }), h('div', { class: 'd', text: a.detail }))))) : null,
        (out.checks || []).length ? h('div', null, sub('Para verificar hoy'), h('ul', { class: 'bul' }, out.checks.map((t) => h('li', { text: t })))) : null,
        (out.questions || []).length ? h('div', null, sub('Preguntas para vos'), h('ul', { class: 'bul' }, out.questions.map((t) => h('li', { text: t })))) : null);
    }
    parts.push(h('div', { class: 'controls' }, runBtn, dryBtn), preview);
    rep.body.append(stack(12, parts));
  }

  function drawCfg(d) {
    clear(cfg.body);
    const s = d.settings, en = d.engines;
    const save = async (key, value) => {
      try { await api('settings', { method: 'POST', body: { key, value } }); toast('Guardado.'); dirty = false; last = null; await Promise.all([refresh(), app.pollState()]); } catch (e) { toast(errText(e, 'Valor inválido.'), 'bad'); dirty = false; last = null; refresh().catch(app.fail); }
    };
    const backend = h('select', { onchange: () => save('llm_backend', backend.value) },
      h('option', { value: 'off', text: 'Apagado' }), h('option', { value: 'claude_code', text: 'Claude Code de esta PC (suscripción)' }), h('option', { value: 'api', text: 'API de Anthropic (clave en el entorno)' }));
    backend.value = s.llm_backend;
    const numInput = (key, step) => { const i = h('input', { type: 'number', step, value: String(s[key]), oninput: () => { dirty = true; }, onchange: () => save(key, Number(i.value)) }); return i; };
    const model = h('input', { type: 'text', value: s.llm_model || '', placeholder: s.llm_backend === 'api' ? d.default_api_model : 'el del motor', spellcheck: 'false', oninput: () => { dirty = true; }, onchange: () => save('llm_model', model.value.trim()) });
    const can = h('input', { type: 'checkbox', checked: s.llm_can_pause, onchange: () => save('llm_can_pause', can.checked) });
    const yes = (b) => h('span', { class: `chip ${b ? 'ok' : ''}`, text: b ? '✓ sí' : '○ no' });
    cfg.body.append(stack(14,
      h('div', { class: 'form-grid' },
        field('Motor', backend, 'Claude Code usa la sesión que ya tenés abierta en esta PC, sin clave. La API cobra por uso.'),
        field('Modelo', model, 'Vacío = el modelo por defecto del motor.'),
        field('Revisar cada (horas)', numInput('llm_every_hours', '1'), '0 = solo cuando tocás "Revisar ahora".'),
        field('Presupuesto diario (USD)', numInput('llm_daily_budget_usd', '0.1'), `Solo con la API. Gastado hoy: ${usd(d.spent_today, 3)}.`)),
      h('label', { class: 'switch' }, can, h('span', { class: 'tr' }), h('span', { class: 'st', text: 'Puede pausar las entradas nuevas' })),
      note('Con el permiso encendido, si la revisión concluye "pausar", el supervisor crea el archivo de pausa. Nunca lo quita: reanudar lo hacés vos desde Resumen.'),
      h('div', null, sub('Qué hay en esta PC'), h('ul', { class: 'hard' },
        h('li', null, 'Programa claude en el PATH', yes(en.claude_code)), h('li', null, 'Paquete anthropic instalado', yes(en.api_sdk)), h('li', null, 'ANTHROPIC_API_KEY definida', yes(en.api_key)))),
      d.next_due ? note(`Próxima revisión automática: ${fmtTs(d.next_due)} (mientras el panel esté abierto).`) : null,
      note('La clave de la API nunca se escribe en el panel ni en la base: se lee de la variable de entorno ANTHROPIC_API_KEY de Windows.')));
  }

  function drawLog(d) {
    clear(log.body);
    const rows = d.decisions || [];
    if (!rows.length) { log.body.append(empty('sin registros todavía')); return; }
    log.body.append(h('div', { class: 'list scroll-y' }, rows.map((x) => h('div', { class: 'row' },
      h('div', { class: 'meta' }, h('span', { class: 'chip', text: ACTOR[x.actor] || x.actor }), h('span', { class: 'mono', style: { color: 'var(--ink)' }, text: x.action }),
        x.action === 'pausar' || x.action === 'review' ? h('span', { class: `chip ${x.applied ? 'ok' : ''}`, text: x.action === 'review' ? (x.params && x.params.status) || 'revisión' : x.applied ? '✓ aplicada' : '○ sin aplicar' }) : null,
        h('span', { text: fmtTs(x.ts) })),
      x.rationale ? h('div', { class: 'why', text: x.rationale }) : null,
      x.action !== 'review' && x.params && Object.keys(x.params).length ? h('div', { class: 'meta' }, h('span', { style: { overflowWrap: 'anywhere' }, text: JSON.stringify(x.params) })) : null))));
  }

  async function refresh() {
    if (busy || dirty) return;
    const d = await api('supervisor');
    if (same(d, last)) return;
    last = d;
    drawReport(d); drawCfg(d); drawLog(d);
  }
  return { refresh, onState() {} };
}

// ================================================================== BITÁCORA
export function bitacoraView(root, app) {
  let level = '', account = '', last = null, accKey = '';
  const picker = h('select', { 'aria-label': 'Cuenta', style: { width: 'auto', minWidth: '170px' }, onchange: () => { account = picker.value; last = null; refresh().catch(app.fail); } });
  const ev = card('Eventos', h('span', { class: 'grow' }), picker,
    seg([['', 'Todo'], ['avisos', 'Solo avisos']], level, (v) => { level = v; last = null; refresh().catch(app.fail); }, 'Filtro de nivel'));
  const imp = card('Importar operaciones de NinjaTrader (CSV)');
  root.append(viewHead('Bitácora', 'Todo lo que NQMaster fue escribiendo, más lo que hiciste desde el panel.'), h('div', { class: 'cols' }, h('div', { class: 'col' }, ev.el), h('div', { class: 'col' }, imp.el)));

  const file = h('input', { type: 'file', accept: '.csv,text/csv,text/plain' });
  const acc = h('input', { type: 'text', placeholder: 'p. ej. Sim101', maxlength: '80', spellcheck: 'false' });
  const tz = h('select', null, h('option', { value: 'local', text: 'La hora de esta PC' }), h('option', { value: 'America/New_York', text: 'Nueva York' }),
    h('option', { value: 'America/Chicago', text: 'Chicago' }), h('option', { value: 'UTC', text: 'UTC' }));
  const btn = h('button', { class: 'btn primary', type: 'submit', text: 'Importar' });
  imp.body.append(h('form', { class: 'stack', style: { gap: '12px' }, onsubmit: async (e) => {
    e.preventDefault();
    const f = file.files && file.files[0];
    if (!f) { toast('Elegí el archivo CSV.', 'bad'); return; }
    btn.disabled = true;
    try {
      const text = await f.text();
      const r = await api('import', { method: 'POST', body: { csv: text, account: acc.value.trim(), tz: tz.value } });
      toast(`${r.new} operaciones nuevas de ${r.rows} filas${r.bad ? ` (${r.bad} ilegibles)` : ''}. Fechas leídas como ${r.date_order}${r.date_ambiguous ? ' (ningún día pasa de 12: verificá que sea así)' : ''}.`, r.date_ambiguous ? 'warn' : undefined);
      last = null; await Promise.all([refresh(), app.pollState()]);
    } catch (err) { toast(errText(err, 'No pude importar el CSV.'), 'bad'); }
    btn.disabled = false;
  } },
  note('Sirve para cargar historia anterior a la telemetría o un backtest del Strategy Analyzer: clic derecho sobre la grilla Trades → Export → CSV. Importar dos veces el mismo archivo no duplica nada.'),
  field('Archivo', file), field('Cuenta', acc, 'El nombre con el que querés verla en el panel. Vacío = la columna Account del CSV.'),
  field('Las horas del CSV están en', tz), h('div', { class: 'controls' }, btn)));

  function drawPicker(st) {
    const list = (st.accounts || []).map((a) => a.account);
    const key = list.join('|');
    if (key === accKey) return;
    accKey = key;
    clear(picker).append(h('option', { value: '', text: 'Todas las cuentas' }), ...list.map((a) => h('option', { value: a, text: a })));
    picker.value = list.includes(account) ? account : '';
    account = picker.value;
  }
  const EV = { start: 'arranque', fill: 'entrada', exit: 'salida', trade: 'operación', virtual: 'virtual', warn: 'aviso', log: 'log', panel: 'panel', supervisor: 'supervisor', import: 'importación' };
  function draw(d) {
    clear(ev.body);
    if (!d.rows.length) { ev.body.append(empty(level ? 'sin avisos' : 'sin eventos todavía')); return; }
    ev.body.append(h('div', { class: 'list scroll-y', style: { maxHeight: '640px' } }, d.rows.map((r) => h('div', { class: 'row' },
      h('div', { class: 'meta' }, levelChip(r.level), h('span', { class: 'chip', text: EV[r.ev] || r.ev }), h('span', { text: fmtTs(r.ts) }), r.account ? h('span', { text: r.account }) : null),
      h('div', { class: 'msg', text: r.message })))));
  }
  async function refresh() {
    const d = await api(`events?limit=300&level=${level}&account=${encodeURIComponent(account)}`);
    if (same(d, last)) return;
    last = d;
    draw(d);
  }
  return { refresh, onState(st) { if (st) drawPicker(st); } };
}

// ================================================================== AJUSTES
export function ajustesView(root, app) {
  let last = null, dirty = false;
  const folder = card('Carpeta de NinjaTrader');
  const gen = card('General');
  const info = card('Este panel');
  const lim = card('Qué puede y qué no puede hacer');
  lim.body.append(h('ul', { class: 'bul' },
    h('li', { text: 'Lee los archivos que NQMaster escribe en la carpeta de NinjaTrader (telemetría, logs, estado). No se conecta al bróker ni a la firma.' }),
    h('li', { text: 'No envía órdenes y no cambia ningún parámetro de la estrategia: eso se hace solo en NinjaTrader.' }),
    h('li', { text: 'Lo único que escribe en la carpeta de NinjaTrader es el archivo de pausa, cuando tocás Pausar (o el supervisor, si le diste el permiso).' }),
    h('li', { text: 'Atiende solo en esta PC (127.0.0.1) y pide el token en cada pedido.' }),
    h('li', { text: 'El saldo y el límite de pérdida son los que calcula NQMaster: el dato oficial es siempre el de la firma.' })));
  root.append(viewHead('Ajustes', 'Dónde lee el panel y cómo avisa.'), h('div', { class: 'grid g-1-1' }, stack(16, folder.el, gen.el), stack(16, info.el, lim.el)));

  function draw(d) {
    const save = async (key, value) => {
      try { await api('settings', { method: 'POST', body: { key, value } }); toast('Guardado.'); } catch (e) { toast(errText(e, 'Valor inválido.'), 'bad'); }
      dirty = false; last = null; await Promise.all([refresh(), app.pollState()]);
    };
    clear(folder.body);
    const path = h('input', { type: 'text', value: d.nt_dir, spellcheck: 'false', oninput: () => { dirty = true; } });
    folder.body.append(h('form', { class: 'stack', style: { gap: '12px' }, onsubmit: async (e) => {
      e.preventDefault();
      try { await api('nt_dir', { method: 'POST', body: { path: path.value } }); toast('Carpeta guardada.'); } catch (err) { toast(errText(err, 'No pude guardar la carpeta.'), 'bad'); }
      dirty = false; last = null; await Promise.all([refresh(), app.pollState()]);
    } },
    h('div', { class: 'chips' }, h('span', { class: `chip ${d.nt_ok ? 'ok' : 'bad'}`, text: d.nt_ok ? '✓ La carpeta existe' : '✕ No existe' })),
    field('Ruta', path, 'Es la carpeta "NinjaTrader 8" dentro de Documentos (ahí están bin, templates y los nqmaster_logs).'),
    h('div', { class: 'controls' }, h('button', { class: 'btn', type: 'submit', text: 'Guardar carpeta' }))));

    clear(gen.body);
    const v = d.values;
    const numIn = (key, step) => { const i = h('input', { type: 'number', step, value: String(v[key]), oninput: () => { dirty = true; }, onchange: () => save(key, Number(i.value)) }); return i; };
    const pf = h('input', { type: 'text', value: v.pause_file, spellcheck: 'false', oninput: () => { dirty = true; }, onchange: () => save('pause_file', pf.value.trim()) });
    gen.body.append(h('div', { class: 'form-grid' },
      field('Caja inicial para evals (USD)', numIn('bankroll_start', '50'), 'El punto de partida de la pantalla Campaña.'),
      field('Avisar si no hay señal en (minutos)', numIn('stale_minutes', '1'), 'Con el mercado abierto. NQMaster escribe al menos cada 5 minutos.'),
      field('Archivo de pausa', pf, 'El mismo nombre que el parámetro PauseFile de NQMaster.')));

    clear(info.body);
    info.body.append(stack(10, kv([['Versión', (app.state() || {}).version || '—'], ['Dirección', `${d.host}:${d.port}`]]),
      h('div', null, sub('Base de datos y token'), h('pre', { class: 'pre', text: d.state_dir })),
      note('Para entrar desde otro navegador de esta PC usá el enlace que muestra la ventana del panel (o el comando python -m nqpanel token). "Salir" olvida el token en este navegador.')));
  }
  async function refresh() {
    if (dirty) return;
    const d = await api('settings');
    if (same(d, last)) return;
    last = d;
    draw(d);
  }
  return { refresh, onState() {} };
}
