// Gráficos propios (SVG + HTML), sin librerías: saldo con el límite de pérdida y la caída, calendario y barras.
import { h, s, clear, num, usd, usdSigned, signedPct, compact, fmtTs, fmtDate, showTip, hideTip, tipRow, attachTip, signClass, MESES } from './util.js';

let uid = 0;

function niceTicks(lo, hi, n) {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const raw = span / Math.max(1, n);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

function nearest(pts, t) {
  let a = 0, b = pts.length - 1;
  while (b - a > 1) {
    const mid = (a + b) >> 1;
    if (pts[mid][0] < t) a = mid; else b = mid;
  }
  return t - pts[a][0] <= pts[b][0] - t ? a : b;
}
/** Último valor de una serie escalonada en o antes de t. */
function stepAt(pts, t) {
  if (!pts.length || t < pts[0][0]) return null;
  let a = 0, b = pts.length - 1;
  while (a < b) {
    const mid = (a + b + 1) >> 1;
    if (pts[mid][0] <= t) a = mid; else b = mid - 1;
  }
  return pts[a][1];
}

/**
 * Saldo de la cuenta (línea + lavado), el límite de pérdida de la firma (línea roja cortada) y, debajo, la caída
 * desde el máximo en dólares. `kind` = 'saldo' (telemetría) o 'cerrado' (P&L cerrado acumulado, sin límite).
 */
export function createEquityPanel(root) {
  const id = `eq${++uid}`;
  const hero = h('div', { class: 'hero' });
  const box = h('div', { class: 'chart-box' });
  const ddLabel = h('div', { class: 'label sub', text: 'Caída desde el máximo (USD)' });
  const ddBox = h('div', { class: 'chart-box' });
  const empty = h('div', { class: 'empty', text: 'sin datos todavía' });
  root.append(hero, box, ddLabel, ddBox, empty);
  let pts = [], dd = [], floor = [], kind = 'saldo', width = 0;

  const ro = new ResizeObserver(() => {
    const w = Math.floor(box.clientWidth || root.clientWidth);
    if (w && w !== width) { width = w; draw(); }
  });
  ro.observe(root);

  function update(data) {
    const fin = (p) => Number.isFinite(p[0]) && Number.isFinite(p[1]);
    kind = (data && data.kind) || 'saldo';
    pts = ((data && data.points) || []).filter(fin);
    floor = ((data && data.floor) || []).filter(fin);
    let peak = pts.length ? pts[0][1] : 0;
    if (data && Number.isFinite(data.peak_before)) peak = Math.max(peak, data.peak_before);
    dd = pts.map(([, v]) => { peak = Math.max(peak, v); return v - peak; });
    width = Math.floor(box.clientWidth || root.clientWidth) || width;
    draw();
  }

  function draw() {
    hideTip();
    clear(box); clear(ddBox); clear(hero);
    const has = pts.length >= 2;
    empty.hidden = has;
    for (const el of [hero, box, ddLabel, ddBox]) el.hidden = !has;
    if (!has || !width) return;

    const W = width, H = W < 520 ? 190 : 250, m = { l: 6, r: 62, t: 10, b: 22 };
    const x0 = pts[0][0], x1 = pts[pts.length - 1][0];
    const first = pts[0][1], last = pts[pts.length - 1][1];
    let lo = Infinity, hi = -Infinity;
    for (const [, v] of pts) { if (v < lo) lo = v; if (v > hi) hi = v; }
    const fl = floor.filter((p) => p[0] >= x0 - 1 && p[0] <= x1 + 1);
    for (const [, v] of fl) { if (v < lo) lo = v; if (v > hi) hi = v; }
    const pad = ((hi - lo) || Math.abs(hi) * 0.01 || 1) * 0.08;
    lo -= pad; hi += pad;
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const X = (t) => m.l + ((t - x0) / (x1 - x0 || 1)) * pw;
    const Y = (v) => m.t + (1 - (v - lo) / (hi - lo)) * ph;
    const chg = last - first;
    const what = kind === 'saldo' ? 'Saldo con lo abierto' : 'P&L cerrado acumulado';

    hero.append(
      h('span', { class: 'v', text: kind === 'saldo' ? usd(last, 2) : usdSigned(last, 2) }),
      h('span', { class: `d ${signClass(chg)}`, text: `${usdSigned(chg, 2)}${kind === 'saldo' && first ? ` · ${signedPct(last / first - 1)}` : ''}` }),
      h('span', { class: 't', text: `${what} · ${fmtTs(x0, 'date')} → ${fmtTs(x1, 'date')}` }),
    );

    const svg = s('svg', {
      viewBox: `0 0 ${W} ${H}`, height: H, role: 'img', tabindex: '0',
      'aria-label': `${what}: de ${usd(first, 0)} a ${usd(last, 0)} (${usdSigned(chg, 0)}) en el rango. Flechas izquierda y derecha para recorrerlo.`,
    });
    svg.append(s('defs', null, s('linearGradient', { id, x1: 0, y1: 0, x2: 0, y2: 1 },
      s('stop', { offset: '0%', 'stop-color': 'var(--green)', 'stop-opacity': 0.26 }),
      s('stop', { offset: '100%', 'stop-color': 'var(--green)', 'stop-opacity': 0 }))));
    const yT = niceTicks(lo, hi, 4), yStep = yT.length > 1 ? Math.abs(yT[1] - yT[0]) : 0;
    const big = Math.max(Math.abs(lo), Math.abs(hi)) >= 1e4;
    const yFmt = (v) => (big ? `${num(v / 1e3, yStep >= 1000 || !yStep ? 0 : yStep >= 100 ? 1 : 2)} k` : num(v, yStep && yStep < 1 ? 2 : 0));
    for (const v of yT) {
      const y = Math.round(Y(v)) + 0.5;
      svg.append(s('line', { class: 'gridline', x1: m.l, x2: W - m.r, y1: y, y2: y }),
        s('text', { class: 'tick', x: W - m.r + 8, y: y + 3.5, text: yFmt(v) }));
    }
    const nT = W < 520 ? 3 : 6, span = x1 - x0;
    const mode = span <= 2.5 * 864e5 ? 'full' : span <= 200 * 864e5 ? 'day' : 'month';
    for (let i = 0; i < nT; i++) {
      const t = x0 + (span * i) / (nT - 1);
      svg.append(s('text', { class: 'tick', x: X(t), y: H - 6, 'text-anchor': i === 0 ? 'start' : i === nT - 1 ? 'end' : 'middle', text: fmtTs(t, mode) }));
    }
    let d = '';
    for (let i = 0; i < pts.length; i++) d += `${i ? 'L' : 'M'}${X(pts[i][0]).toFixed(1)},${Y(pts[i][1]).toFixed(1)}`;
    const base = (m.t + ph).toFixed(1);
    svg.append(
      s('path', { d: `${d}L${X(x1).toFixed(1)},${base}L${X(x0).toFixed(1)},${base}Z`, fill: `url(#${id})` }),
      s('line', { class: 'baseline', x1: m.l, x2: W - m.r, y1: m.t + ph + 0.5, y2: m.t + ph + 0.5 }),
    );
    if (fl.length) {                          // límite de pérdida: escalonado (cambia al cierre del día)
      let f = `M${X(Math.max(x0, fl[0][0])).toFixed(1)},${Y(fl[0][1]).toFixed(1)}`;
      for (let i = 1; i < fl.length; i++) f += `H${X(fl[i][0]).toFixed(1)}V${Y(fl[i][1]).toFixed(1)}`;
      f += `H${X(x1).toFixed(1)}`;
      const fy = Y(fl[fl.length - 1][1]);
      svg.append(s('path', { class: 'line floor', d: f }),
        s('text', { class: 'tick floor', x: m.l + 4, y: fy - 5, text: `límite de pérdida ${usd(fl[fl.length - 1][1], 0)}` }));
    }
    svg.append(s('path', { class: 'line', d }), s('circle', { class: 'dotmark', cx: X(x1), cy: Y(last), r: 4 }));
    const cross = s('line', { class: 'cross', y1: m.t, y2: m.t + ph, visibility: 'hidden' });
    const dot = s('circle', { class: 'dotmark', r: 4.5, visibility: 'hidden' });
    svg.append(cross, dot);
    box.append(svg);

    // ---- caída desde el máximo, en dólares (su propio eje, misma escala de tiempo)
    const H2 = 66, m2 = { t: 5, b: 5 };
    let minDD = 0;
    for (const v of dd) if (v < minDD) minDD = v;
    const bottom = Math.min(minDD, -1);
    const Y2 = (v) => m2.t + (v / bottom) * (H2 - m2.t - m2.b);
    const svg2 = s('svg', { viewBox: `0 0 ${W} ${H2}`, height: H2, role: 'img', 'aria-label': `Caída desde el máximo: peor valor del rango ${usd(minDD, 0)}.` });
    let d2 = '';
    for (let i = 0; i < pts.length; i++) d2 += `${i ? 'L' : 'M'}${X(pts[i][0]).toFixed(1)},${Y2(dd[i]).toFixed(1)}`;
    svg2.append(
      s('path', { d: `${d2}L${X(x1).toFixed(1)},${Y2(0).toFixed(1)}L${X(x0).toFixed(1)},${Y2(0).toFixed(1)}Z`, fill: 'var(--red-fill)', 'fill-opacity': 0.16 }),
      s('line', { class: 'baseline', x1: m.l, x2: W - m.r, y1: Y2(0) - 0.5, y2: Y2(0) - 0.5 }),
      s('path', { class: 'line dd', d: d2 }),
      s('text', { class: 'tick', x: W - m.r + 8, y: Y2(0) + 8, text: '$0' }),
      s('text', { class: 'tick', x: W - m.r + 8, y: H2 - 4, text: usd(bottom, 0) }),
    );
    const cross2 = s('line', { class: 'cross', y1: 0, y2: H2, visibility: 'hidden' });
    const dot2 = s('circle', { class: 'dotmark dd', r: 4, visibility: 'hidden' });
    svg2.append(cross2, dot2);
    ddBox.append(svg2);

    // ---- cruz + tooltip compartidos
    let cur = -1;
    const setHover = (i, cx, cy) => {
      cur = i;
      const [t, v] = pts[i];
      const x = X(t);
      for (const [c, dt, y] of [[cross, dot, Y(v)], [cross2, dot2, Y2(dd[i])]]) {
        c.setAttribute('x1', x); c.setAttribute('x2', x); c.setAttribute('visibility', 'visible');
        dt.setAttribute('cx', x); dt.setAttribute('cy', y); dt.setAttribute('visibility', 'visible');
      }
      const lim = stepAt(fl, t);
      showTip(cx, cy, [
        h('div', { class: 'tip-t', text: fmtTs(t, 'full') }),
        tipRow(kind === 'saldo' ? 'Saldo' : 'P&L cerrado', kind === 'saldo' ? usd(v, 2) : usdSigned(v, 2)),
        tipRow('En el rango', usdSigned(v - first, 2), signClass(v - first)),
        tipRow('Caída', usd(dd[i], 2), dd[i] < -0.005 ? 'down' : ''),
        lim != null ? tipRow('Colchón al límite', usd(v - lim, 2), v - lim <= 0 ? 'down' : '') : null,
      ].filter(Boolean));
    };
    const clearHover = () => {
      cur = -1;
      for (const el of [cross, dot, cross2, dot2]) el.setAttribute('visibility', 'hidden');
      hideTip();
    };
    const fromPointer = (el) => (e) => {
      const r = el.getBoundingClientRect();
      const px = (e.clientX - r.left) * (W / r.width);
      setHover(nearest(pts, x0 + ((px - m.l) / pw) * (x1 - x0)), e.clientX, e.clientY);
    };
    for (const el of [svg, svg2]) {
      el.addEventListener('pointermove', fromPointer(el));
      el.addEventListener('pointerdown', fromPointer(el));
      el.addEventListener('pointerleave', clearHover);
    }
    svg.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { clearHover(); return; }
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      const step = Math.max(1, Math.round(pts.length / 60)) * (e.key === 'ArrowLeft' ? -1 : 1);
      const i = Math.max(0, Math.min(pts.length - 1, (cur < 0 ? pts.length - 1 : cur) + step));
      const r = svg.getBoundingClientRect();
      setHover(i, r.left + (X(pts[i][0]) * r.width) / W, r.top + Y(pts[i][1]));
    });
    svg.addEventListener('blur', clearHover);
  }

  return { update, destroy() { ro.disconnect(); } };
}

/** Calendario mensual: una celda por día de trading, teñida por el signo y el tamaño del resultado; el valor siempre va escrito. */
export function renderCalendar(navEl, bodyEl, cal, { onNav, today } = {}) {
  clear(navEl); clear(bodyEl);
  const months = cal.months || [];
  const idx = months.indexOf(cal.month);
  const [yy, mm] = cal.month.split('-').map(Number);
  const go = (delta) => () => {
    if (idx < 0) { if (months.length) onNav(months[delta < 0 ? months.length - 1 : 0]); return; }
    const to = months[idx + delta];
    if (to) onNav(to);
  };
  const prevOff = idx < 0 ? !months.length : idx <= 0;
  const nextOff = idx < 0 ? true : idx >= months.length - 1;
  navEl.append(
    h('button', { class: 'btn small icon ghost', type: 'button', 'aria-label': 'Mes anterior', disabled: prevOff, onclick: go(-1), text: '‹' }),
    h('span', { class: 'm', text: `${MESES[mm - 1]} ${yy}` }),
    h('button', { class: 'btn small icon ghost', type: 'button', 'aria-label': 'Mes siguiente', disabled: nextOff, onclick: go(1), text: '›' }),
  );
  const by = new Map((cal.days || []).map((d) => [d.date, d]));
  let maxAbs = 0;
  for (const d of by.values()) maxAbs = Math.max(maxAbs, Math.abs(Number(d.pnl) || 0));
  const grid = h('div', { class: 'cal', role: 'group', 'aria-label': `Resultado diario de ${MESES[mm - 1]} ${yy}` });
  for (const dow of ['lu', 'ma', 'mi', 'ju', 'vi', 'sá', 'do']) grid.append(h('div', { class: 'dow', text: dow }));
  const offset = (new Date(Date.UTC(yy, mm - 1, 1)).getUTCDay() + 6) % 7;
  const nDays = new Date(Date.UTC(yy, mm, 0)).getUTCDate();
  for (let i = 0; i < offset; i++) grid.append(h('div', { class: 'day blank', 'aria-hidden': 'true' }));
  for (let dnum = 1; dnum <= nDays; dnum++) {
    const iso = `${cal.month}-${String(dnum).padStart(2, '0')}`;
    const row = by.get(iso);
    const isToday = iso === today;
    if (!row) {
      grid.append(h('div', { class: `day nodata${isToday ? ' today' : ''}` }, h('span', { class: 'n', text: dnum })));
      continue;
    }
    const pnl = Number(row.pnl) || 0;
    const k = maxAbs > 0 ? Math.max(0.12, Math.min(1, Math.abs(pnl) / maxAbs)) : 0.12;
    const tone = signClass(pnl) === 'up' ? 'pos' : signClass(pnl) === 'down' ? 'neg' : '';
    const cell = h('div', {
      class: `day ${tone}${isToday ? ' today' : ''}`, tabindex: '0', role: 'img', style: { '--k': k.toFixed(3) },
      'aria-label': `${fmtDate(iso)}: ${usdSigned(pnl, 0)}, ${row.trades ?? 0} operaciones, ${row.wins ?? 0} ganadoras`,
    }, h('span', { class: 'n', text: dnum }), h('span', { class: 'p', text: compact(pnl, true) }));
    attachTip(cell, () => [
      h('div', { class: 'tip-t', text: fmtDate(iso) }),
      tipRow('Resultado', usdSigned(pnl, 2), signClass(pnl)),
      tipRow('Operaciones', String(row.trades ?? 0)),
      tipRow('Ganadoras', String(row.wins ?? 0)),
    ]);
    grid.append(cell);
  }
  bodyEl.append(grid);
  if (!by.size) bodyEl.append(h('div', { class: 'empty', style: { marginTop: '10px' }, text: 'sin operaciones en este mes' }));
  else {
    bodyEl.append(h('div', { class: 'cal-foot' },
      h('span', null, 'Mes ', h('b', { class: signClass(cal.total_pnl), text: usdSigned(cal.total_pnl, 0) }), ' · ',
        h('b', { text: String(cal.trades ?? 0) }), ' operaciones'),
      h('span', null, h('b', { text: String(cal.win_days) }), ' días arriba · ', h('b', { text: String(cal.loss_days) }), ' abajo')));
  }
}

/** Barras horizontales finas con el valor escrito en la punta y tooltip por fila. `ref` dibuja una línea de referencia. */
export function renderHBars(root, items, { fmt = (v) => num(v, 3), color, ref = null, tip = null, label = 'Barras' } = {}) {
  clear(root);
  if (!items.length) { root.append(h('div', { class: 'empty', text: 'sin datos todavía' })); return; }
  let maxV = Math.max(0, ref ?? 0), minV = 0;
  for (const it of items) { maxV = Math.max(maxV, it.value); minV = Math.min(minV, it.value); }
  const span = (maxV - minV) || 1;
  const zero = ((0 - minV) / span) * 100;
  const wrap = h('div', { class: 'hbars', role: 'list', 'aria-label': label, style: { '--bar': color || null } });
  for (const it of items) {
    const len = (Math.abs(it.value) / span) * 100;
    const bar = it.value < 0
      ? h('i', { class: 'negv', style: { right: `${100 - zero}%`, width: `${len}%` } })
      : h('i', { style: { left: `${zero}%`, width: `${len}%` } });
    const track = h('div', { class: 'track' }, bar,
      minV < 0 ? h('span', { class: 'zero', style: { left: `${zero}%` } }) : null,
      ref != null ? h('span', { class: 'ref', style: { left: `${((ref - minV) / span) * 100}%` } }) : null);
    const row = h('div', { class: 'hbar', role: 'listitem', tabindex: '0', 'aria-label': `${it.label}: ${fmt(it.value)}` },
      h('span', { class: 'n', text: it.label }), track, h('span', { class: 'val', text: fmt(it.value) }));
    attachTip(row, () => (tip ? tip(it) : [h('div', { class: 'tip-t', text: it.label }), tipRow('Valor', fmt(it.value))]));
    wrap.append(row);
  }
  root.append(wrap);
}
