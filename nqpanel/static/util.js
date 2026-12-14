// Utilidades compartidas: DOM, formato de números (es-AR), tooltip único y acceso a la API con token.

const NS = 'http://www.w3.org/2000/svg';

function fill(el, props, kids) {
  if (props) {
    for (const [k, v] of Object.entries(props)) {
      if (v == null || v === false) continue;
      if (k === 'class') el.setAttribute('class', v);
      else if (k === 'text') el.textContent = v;
      else if (k === 'style' && typeof v === 'object') {
        for (const [p, val] of Object.entries(v)) {
          if (val == null) continue;
          if (p.startsWith('--')) el.style.setProperty(p, val); else el.style[p] = val;
        }
      } else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (k === 'dataset') Object.assign(el.dataset, v);
      else if (v === true) el.setAttribute(k, '');
      else el.setAttribute(k, v);
    }
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

/** Elemento HTML. Los textos entran siempre como nodos de texto (nunca innerHTML). */
export const h = (tag, props, ...kids) => fill(document.createElement(tag), props, kids);
/** Elemento SVG. */
export const s = (tag, props, ...kids) => fill(document.createElementNS(NS, tag), props, kids);
export const $ = (sel, root = document) => root.querySelector(sel);
export const clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); return el; };
/** Agrega hijos saltando null/false y aplanando listas (el append nativo escribiría "null"). */
export const add = (el, ...kids) => fill(el, null, kids);

// ---------------------------------------------------------------- números y fechas
const NF = new Map();
const nf = (d) => {
  if (!NF.has(d)) NF.set(d, new Intl.NumberFormat('es-AR', { minimumFractionDigits: d, maximumFractionDigits: d }));
  return NF.get(d);
};
const ok = (v) => v != null && Number.isFinite(Number(v));

export function num(v, d = 2) {
  if (!ok(v)) return '—';
  const r = Number(Number(v).toFixed(d));
  return (r < 0 ? '−' : '') + nf(d).format(Math.abs(r));
}
export function signed(v, d = 2) {
  if (!ok(v)) return '—';
  const r = Number(Number(v).toFixed(d));
  return (r > 0 ? '+' : r < 0 ? '−' : '') + nf(d).format(Math.abs(r));
}
export const pct = (v, d = 2) => (ok(v) ? `${num(v * 100, d)} %` : '—');
export const signedPct = (v, d = 2) => (ok(v) ? `${signed(v * 100, d)} %` : '—');
export function compact(v, withSign = false) {
  if (!ok(v)) return '—';
  const a = Math.abs(v);
  let body;
  if (a >= 1e6) body = `${nf(1).format(a / 1e6)} M`;
  else if (a >= 1e4) body = `${nf(0).format(a / 1e3)} k`;
  else if (a >= 1e3) body = `${nf(1).format(a / 1e3)} k`;
  else if (a >= 100) body = nf(0).format(a);
  else body = nf(a >= 10 ? 0 : 1).format(a);
  const zero = Number(a.toFixed(1)) === 0;
  const sign = zero ? '' : v < 0 ? '−' : withSign ? '+' : '';
  return sign + body;
}
/** Precio con decimales según la magnitud. */
export function price(v) {
  if (!ok(v)) return '—';
  const a = Math.abs(v);
  return num(v, a >= 1000 ? 1 : a >= 10 ? 2 : a >= 1 ? 3 : 5);
}
/** Dólares: "$1.234" / "−$1.234,50". */
export const usd = (v, d = 0) => {
  if (!ok(v)) return '—';
  const r = Number(Number(v).toFixed(d));
  return `${r < 0 ? '−' : ''}$${nf(d).format(Math.abs(r))}`;
};
export const usdSigned = (v, d = 0) => {
  if (!ok(v)) return '—';
  const r = Number(Number(v).toFixed(d));
  return `${r > 0 ? '+' : r < 0 ? '−' : ''}$${nf(d).format(Math.abs(r))}`;
};
export const signClass = (v, d = 2) => {
  if (!ok(v)) return 'flat';
  const r = Number(Number(v).toFixed(d));
  return r > 0 ? 'up' : r < 0 ? 'down' : 'flat';
};

const p2 = (n) => String(n).padStart(2, '0');
const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
export const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
/** Las horas del panel son las de esta PC (las mismas que muestra NinjaTrader). */
export function tsParts(ts) {
  const d = new Date(Number(ts));
  return { y: d.getFullYear(), m: d.getMonth(), d: d.getDate(), hh: d.getHours(), mm: d.getMinutes(), ss: d.getSeconds() };
}
export function fmtTs(ts, mode = 'full') {
  if (!ok(ts)) return '—';
  const t = tsParts(ts);
  if (mode === 'time') return `${p2(t.hh)}:${p2(t.mm)}`;
  if (mode === 'clock') return `${p2(t.hh)}:${p2(t.mm)}:${p2(t.ss)}`;
  if (mode === 'day') return `${t.d} ${MES[t.m]}`;
  if (mode === 'month') return `${MES[t.m]} ${String(t.y).slice(2)}`;
  if (mode === 'date') return `${t.d} ${MES[t.m]} ${t.y}`;
  return `${t.d} ${MES[t.m]} ${p2(t.hh)}:${p2(t.mm)}`;
}
export function fmtDate(iso) {             // 'YYYY-MM-DD' -> '12 dic 2026'
  if (!iso || iso.length < 10) return '—';
  return `${Number(iso.slice(8, 10))} ${MES[Number(iso.slice(5, 7)) - 1]} ${iso.slice(0, 4)}`;
}
export function ago(sec) {
  if (!ok(sec)) return 'sin señal';
  const x = Math.max(0, Number(sec));
  if (x < 90) return `hace ${Math.round(x)} s`;
  if (x < 5400) return `hace ${Math.round(x / 60)} min`;
  if (x < 172800) return `hace ${Math.round(x / 3600)} h`;
  return `hace ${Math.round(x / 86400)} d`;
}

// ---------------------------------------------------------------- tooltip único
let tipEl = null;
export function showTip(x, y, content) {
  if (!tipEl) {
    tipEl = h('div', { class: 'tip', role: 'tooltip' });
    document.body.append(tipEl);
  }
  clear(tipEl).append(...(Array.isArray(content) ? content : [content]));
  tipEl.hidden = false;
  const r = tipEl.getBoundingClientRect();
  const vw = document.documentElement.clientWidth, vh = window.innerHeight;
  let left = x + 14;
  if (left + r.width > vw - 8) left = x - r.width - 14;
  left = Math.max(8, Math.min(vw - r.width - 8, left));
  let top = y - r.height - 12;
  if (top < 8) top = Math.min(vh - r.height - 8, y + 16);
  tipEl.style.left = `${Math.round(left)}px`;
  tipEl.style.top = `${Math.round(top)}px`;
}
export function hideTip() { if (tipEl) tipEl.hidden = true; }
/** Fila "etiqueta  valor" para tooltips. */
export const tipRow = (label, value, cls) => h('div', { class: 'tip-row' }, h('span', { text: label }), h('b', { class: cls || '', text: value }));
/** Tooltip por elemento (hover y foco). `build` devuelve nodos. */
export function attachTip(el, build) {
  const at = (e) => {
    if (e.clientX || e.clientY) showTip(e.clientX, e.clientY, build());
    else { const r = el.getBoundingClientRect(); showTip(r.left + r.width / 2, r.top, build()); }
  };
  el.addEventListener('pointerenter', at);
  el.addEventListener('pointermove', at);
  el.addEventListener('pointerleave', hideTip);
  el.addEventListener('focus', at);
  el.addEventListener('blur', hideTip);
  return el;
}

// ---------------------------------------------------------------- toast
let toastTimer = 0;
export function toast(msg, kind = 'ok') {
  const el = $('#toast');
  if (!el) return;
  el.textContent = msg;
  el.dataset.kind = kind;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, Math.min(12000, 4200 + 45 * Math.max(0, String(msg).length - 60)));   // los mensajes largos duran más
}

// ---------------------------------------------------------------- token y API
const KEY = 'nqpanel.token';
let memToken = '';
export const token = {
  get() {
    if (memToken) return memToken;
    try { memToken = localStorage.getItem(KEY) || ''; } catch { /* almacenamiento bloqueado: queda en memoria */ }
    return memToken;
  },
  set(v) {
    memToken = v || '';
    try { if (memToken) localStorage.setItem(KEY, memToken); else localStorage.removeItem(KEY); } catch { /* idem */ }
  },
};

export class ApiError extends Error {
  constructor(status, body) { super(`HTTP ${status}`); this.status = status; this.body = body; }
}
let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn; };

export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(`/api/${path}`, {
    method,
    headers: { 'X-NQPanel-Token': token.get(), ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}) },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: 'no-store',
    credentials: 'omit',
  });
  let data = null;
  try { data = await res.json(); } catch { /* respuesta sin JSON */ }
  if (res.status === 401) { onUnauthorized(); throw new ApiError(401, data); }
  if (!res.ok) throw new ApiError(res.status, data);
  return data;
}

/** Figura pequeña (SVG) para leyendas y chips: la forma codifica la clase además del color. */
export function glyph(shape, color, size = 12) {
  const c = size / 2, r = size / 2 - 1.5;
  const svg = s('svg', { class: 'glyph', width: size, height: size, viewBox: `0 0 ${size} ${size}`, 'aria-hidden': 'true' });
  const fillC = { fill: color }, ring = { fill: 'none', stroke: color, 'stroke-width': 1.8 };
  if (shape === 'ring') svg.append(s('circle', { cx: c, cy: c, r, ...ring }));
  else if (shape === 'square') svg.append(s('rect', { x: c - r * 0.85, y: c - r * 0.85, width: r * 1.7, height: r * 1.7, rx: 1, ...fillC }));
  else if (shape === 'diamond') svg.append(s('polygon', { points: `${c},${c - r - 0.5} ${c + r + 0.5},${c} ${c},${c + r + 0.5} ${c - r - 0.5},${c}`, ...fillC }));
  else if (shape === 'triangle') svg.append(s('polygon', { points: `${c},${c - r - 0.5} ${c + r + 0.5},${c + r} ${c - r - 0.5},${c + r}`, ...fillC }));
  else if (shape === 'circle') svg.append(s('circle', { cx: c, cy: c, r, ...fillC }));
  else svg.append(s('circle', { cx: c, cy: c, r: r * 0.62, ...fillC }));
  return svg;
}

export const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
export const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
