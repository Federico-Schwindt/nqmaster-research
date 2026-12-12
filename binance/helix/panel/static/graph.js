// "Cáscara neuronal": grafo de conocimiento sobre una esfera 3D que rota, dibujado en <canvas> con proyección propia.
// Codificación: 3 tonos validados (estrategia, aprendizaje, mercado) + neutro (control); la FORMA distingue la clase
// dentro de cada grupo, así la identidad nunca depende solo del color.
import { h, cssVar, reducedMotion, showTip, hideTip } from './util.js';

export const GROUPS = {
  estrategia: { label: 'Estrategia', color: '--blue' },
  aprendizaje: { label: 'Aprendizaje', color: '--orange' },
  mercado: { label: 'Mercado', color: '--aqua' },
  control: { label: 'Control', color: '--neutral' },
  otro: { label: 'Otros', color: '--ink-3' },
};
export const KINDS = {
  sleeve: { group: 'estrategia', shape: 'diamond', shell: 0.3, label: 'Manga', plural: 'Mangas', key: true },
  family: { group: 'estrategia', shape: 'circle', shell: 0.62, label: 'Familia', plural: 'Familias', key: true },
  config: { group: 'estrategia', shape: 'dot', shell: 1.0, label: 'Configuración', plural: 'Configuraciones' },
  model: { group: 'aprendizaje', shape: 'square', shell: 0.3, label: 'Modelo', plural: 'Modelos', key: true },
  feature: { group: 'aprendizaje', shape: 'dot', shell: 1.0, label: 'Característica', plural: 'Características' },
  lesson: { group: 'aprendizaje', shape: 'triangle', shell: 0.8, label: 'Lección', plural: 'Lecciones' },
  experiment: { group: 'aprendizaje', shape: 'ring', shell: 0.8, label: 'Experimento', plural: 'Experimentos' },
  decision: { group: 'aprendizaje', shape: 'diamond', shell: 0.8, label: 'Decisión', plural: 'Decisiones' },
  asset: { group: 'mercado', shape: 'dot', shell: 1.0, label: 'Activo', plural: 'Activos' },
  instrument: { group: 'mercado', shape: 'diamond', shell: 0.62, label: 'Instrumento', plural: 'Instrumentos', key: true },
  regime: { group: 'mercado', shape: 'ring', shell: 0.62, label: 'Régimen', plural: 'Regímenes', key: true },
  risk: { group: 'control', shape: 'square', shell: 0.62, label: 'Riesgo', plural: 'Riesgo' },
  data: { group: 'control', shape: 'ring', shell: 0.62, label: 'Datos', plural: 'Datos' },
};
/** Una clase que el panel no conoce igual se dibuja: punto gris, con su nombre tal cual. */
export const kindInfo = (kind) => KINDS[kind] || { group: 'otro', shape: 'dot', shell: 0.9, label: String(kind || 'sin clase'), plural: String(kind || 'sin clase') };
export const kindColor = (kind) => cssVar(GROUPS[kindInfo(kind).group].color);

const TAU = Math.PI * 2;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export function createGraph(wrap, { onPin = () => {}, onChange = () => {} } = {}) {
  const canvas = h('canvas', {
    tabindex: '0', role: 'img',
    'aria-label': 'Mapa de conocimiento en una esfera 3D. Arrastrá para rotar, rueda o pellizco para acercar, flechas para girar. El botón "Ver como lista" muestra lo mismo como lista.',
  });
  wrap.append(canvas);
  const ctx = canvas.getContext('2d');
  let W = 0, H = 0, dpr = 1;
  let nodes = [], edges = [], byId = new Map(), adj = new Map(), sig = '';
  let yaw = 0.55, pitch = -0.22, zoom = 1, vyaw = 0, vpitch = 0;
  let hoverId = null, pinnedId = null, query = '', matches = new Set();
  const hiddenKinds = new Set();
  let active = false, raf = 0, auto = !reducedMotion(), dragging = false, anim = null, inside = false;
  const col = {};
  const palette = () => {
    for (const [g, v] of Object.entries(GROUPS)) col[g] = cssVar(v.color);
    col.ink = cssVar('--ink'); col.ink2 = cssVar('--ink-2'); col.bg = '#080b0d';
  };
  palette();

  // ------------------------------------------------------------ datos y disposición
  function setData(g) {
    const s2 = `${g.nodes.length}:${g.edges.length}:${g.nodes.reduce((a, n) => Math.max(a, n.updated_at || 0), 0)}`;
    if (s2 === sig) return false;
    sig = s2;
    nodes = g.nodes.map((n) => ({
      id: n.id, kind: n.kind, label: n.label || n.id, weight: Math.max(0.2, Number(n.weight) || 1), data: n.data, updated_at: n.updated_at,
      info: kindInfo(n.kind), dx: 0, dy: 0, dz: 1, x: 0, y: 0, z: 0, sx: 0, sy: 0, sz: 0, k: 1, r: 3,
    }));
    byId = new Map(nodes.map((n) => [n.id, n]));
    edges = g.edges.filter((e) => byId.has(e.src) && byId.has(e.dst) && e.src !== e.dst)
      .map((e) => ({ a: byId.get(e.src), b: byId.get(e.dst), kind: e.kind, weight: Number(e.weight) || 1 }));
    adj = new Map(nodes.map((n) => [n.id, []]));
    for (const e of edges) {
      adj.get(e.a.id).push({ node: e.b, kind: e.kind, dir: 'out' });
      adj.get(e.b.id).push({ node: e.a, kind: e.kind, dir: 'in' });
    }
    layout();
    if (pinnedId && !byId.has(pinnedId)) { pinnedId = null; onPin(null); }
    setQuery(query);
    requestDraw();
    return true;
  }

  function layout() {
    const n = nodes.length;
    if (!n) return;
    // arranque determinista: espiral de Fibonacci con las clases contiguas (bandas por grupo)
    const order = [...nodes].sort((a, b) => {
      const ka = `${a.info.group}|${a.kind}|${a.id}`, kb = `${b.info.group}|${b.kind}|${b.id}`;
      return ka < kb ? -1 : ka > kb ? 1 : 0;
    });
    const ga = Math.PI * (3 - Math.sqrt(5));
    order.forEach((nd, i) => {
      const yy = 1 - (2 * (i + 0.5)) / n, rr = Math.sqrt(Math.max(0, 1 - yy * yy)), th = ga * i;
      nd.dx = Math.cos(th) * rr; nd.dy = yy; nd.dz = Math.sin(th) * rr;
    });
    // relajación: los vecinos se acercan en dirección (quedan como rayos entre capas) y los de una misma capa se separan
    const deg = new Map(nodes.map((nd) => [nd.id, Math.max(1, adj.get(nd.id).length)]));
    const iters = n > 900 ? 0 : n > 450 ? 26 : 80;
    for (let it = 0; it < iters; it++) {
      const step = 0.5 * (1 - it / iters) + 0.05;
      for (const nd of nodes) { nd.fx = 0; nd.fy = 0; nd.fz = 0; }
      for (const e of edges) {
        const ddx = e.b.dx - e.a.dx, ddy = e.b.dy - e.a.dy, ddz = e.b.dz - e.a.dz;
        const ka = 0.55 / Math.sqrt(deg.get(e.a.id)), kb = 0.55 / Math.sqrt(deg.get(e.b.id));
        e.a.fx += ddx * ka; e.a.fy += ddy * ka; e.a.fz += ddz * ka;
        e.b.fx -= ddx * kb; e.b.fy -= ddy * kb; e.b.fz -= ddz * kb;
      }
      for (let i = 0; i < n; i++) {
        const a = nodes[i];
        for (let j = i + 1; j < n; j++) {
          const b = nodes[j];
          if (a.info.shell !== b.info.shell) continue;
          const ddx = a.dx - b.dx, ddy = a.dy - b.dy, ddz = a.dz - b.dz;
          const d2 = ddx * ddx + ddy * ddy + ddz * ddz + 1e-4;
          if (d2 > 0.6) continue;
          const f = 0.02 / d2;
          a.fx += ddx * f; a.fy += ddy * f; a.fz += ddz * f;
          b.fx -= ddx * f; b.fy -= ddy * f; b.fz -= ddz * f;
        }
      }
      for (const nd of nodes) {
        const fm = Math.hypot(nd.fx, nd.fy, nd.fz);
        const lim = fm > 0.6 ? 0.6 / fm : 1;
        nd.dx += nd.fx * lim * step; nd.dy += nd.fy * lim * step; nd.dz += nd.fz * lim * step;
        const m = Math.hypot(nd.dx, nd.dy, nd.dz) || 1;
        nd.dx /= m; nd.dy /= m; nd.dz /= m;
      }
    }
    for (const nd of nodes) {
      const R = nd.info.shell;
      nd.x = nd.dx * R; nd.y = nd.dy * R; nd.z = nd.dz * R;
    }
  }

  // ------------------------------------------------------------ proyección y dibujo
  const visible = (nd) => !hiddenKinds.has(nd.kind);

  function project() {
    const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    const R = Math.min(W, H) * 0.44 * zoom, D = 3.1;
    const size = clamp(Math.min(W, H) / 560, 0.72, 1.2) * Math.sqrt(zoom);
    for (const nd of nodes) {
      const x1 = nd.x * cy + nd.z * sy, z1 = -nd.x * sy + nd.z * cy;
      const y2 = nd.y * cp - z1 * sp, z2 = nd.y * sp + z1 * cp;
      const k = D / (D - z2);
      nd.sx = W / 2 + x1 * R * k; nd.sy = H / 2 - y2 * R * k; nd.sz = z2; nd.k = k;
      nd.r = clamp(1.5 + 1.75 * Math.sqrt(nd.weight), 2.4, 9.5) * k * size * 0.8;
    }
    return { R, D, cy, sy, cp, sp };
  }

  function shell(p) {
    ctx.lineWidth = 1;
    ctx.strokeStyle = 'rgba(255,255,255,0.07)';
    ctx.beginPath(); ctx.arc(W / 2, H / 2, p.R * (p.D / Math.sqrt(p.D * p.D - 1)), 0, TAU); ctx.stroke();
    ctx.strokeStyle = 'rgba(255,255,255,0.045)';
    for (let c = 0; c < 3; c++) {
      ctx.beginPath();
      for (let i = 0; i <= 72; i++) {
        const t = (i / 72) * TAU, a = Math.cos(t), b = Math.sin(t);
        const x = c === 0 ? a : c === 1 ? a : 0, y = c === 0 ? b : c === 1 ? 0 : a, z = c === 0 ? 0 : b;
        const x1 = x * p.cy + z * p.sy, z1 = -x * p.sy + z * p.cy;
        const y2 = y * p.cp - z1 * p.sp, z2 = y * p.sp + z1 * p.cp;
        const k = p.D / (p.D - z2);
        const px = W / 2 + x1 * p.R * k, py = H / 2 - y2 * p.R * k;
        if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
      }
      ctx.stroke();
    }
  }

  function drawNode(nd, color, alpha, strong) {
    const { sx: x, sy: y } = nd, r = nd.r * (strong ? 1.25 : 1);
    ctx.globalAlpha = alpha;
    ctx.fillStyle = color; ctx.strokeStyle = color;
    if (strong) { ctx.shadowColor = color; ctx.shadowBlur = 14; }
    ctx.beginPath();
    switch (nd.info.shape) {
      case 'ring': ctx.lineWidth = Math.max(1.4, r * 0.36); ctx.arc(x, y, r, 0, TAU); ctx.stroke(); break;
      case 'square': ctx.rect(x - r * 0.88, y - r * 0.88, r * 1.76, r * 1.76); ctx.fill(); break;
      case 'diamond': ctx.moveTo(x, y - r * 1.25); ctx.lineTo(x + r * 1.25, y); ctx.lineTo(x, y + r * 1.25); ctx.lineTo(x - r * 1.25, y); ctx.closePath(); ctx.fill(); break;
      case 'triangle': ctx.moveTo(x, y - r * 1.25); ctx.lineTo(x + r * 1.2, y + r * 0.95); ctx.lineTo(x - r * 1.2, y + r * 0.95); ctx.closePath(); ctx.fill(); break;
      default: ctx.arc(x, y, r, 0, TAU); ctx.fill();
    }
    ctx.shadowBlur = 0;
    if (nd.info.shape !== 'ring') {                       // anillo del color del fondo: separa marcas que se pisan
      ctx.globalAlpha = alpha * 0.9; ctx.lineWidth = 1.2; ctx.strokeStyle = col.bg; ctx.stroke();
    }
    if (nd.info.shape === 'circle') {
      ctx.globalAlpha = alpha * 0.55; ctx.lineWidth = 1.2; ctx.strokeStyle = color;
      ctx.beginPath(); ctx.arc(x, y, r + 3.2, 0, TAU); ctx.stroke();
    }
  }

  function draw() {
    raf = 0;
    if (!active || !W || !H) return;
    if (anim) {
      const t = clamp((performance.now() - anim.t0) / anim.dur, 0, 1), e = 1 - (1 - t) ** 3;
      yaw = anim.y0 + anim.dy * e; pitch = anim.p0 + anim.dp * e;
      if (t >= 1) anim = null;
    } else if (!dragging) {
      yaw += vyaw; pitch = clamp(pitch + vpitch, -1.35, 1.35);
      vyaw *= 0.93; vpitch *= 0.93;
      if (Math.abs(vyaw) < 1e-4) vyaw = 0;
      if (Math.abs(vpitch) < 1e-4) vpitch = 0;
      if (auto && !hoverId && !inside) yaw += 0.0017;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const p = project();
    ctx.globalAlpha = 1;
    shell(p);

    const focusId = hoverId || pinnedId;
    const near = new Set();
    if (focusId && byId.has(focusId)) { near.add(focusId); for (const a of adj.get(focusId)) near.add(a.node.id); }
    const searching = query.length > 0;
    const lit = (nd) => (focusId ? near.has(nd.id) : searching ? matches.has(nd.id) : true);

    // enlaces
    ctx.lineCap = 'round';
    for (const e of edges) {
      if (!visible(e.a) || !visible(e.b)) continue;
      const depth = (e.a.sz + e.b.sz) / 2, t = (depth + 1) / 2;
      const touch = focusId && (e.a.id === focusId || e.b.id === focusId);
      if (touch) {
        const other = e.a.id === focusId ? e.b : e.a;
        ctx.globalAlpha = 0.75; ctx.strokeStyle = col[other.info.group]; ctx.lineWidth = 1.4;
      } else {
        ctx.globalAlpha = (0.05 + 0.13 * t) * (focusId || searching ? 0.35 : 1);
        ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 0.8;
      }
      ctx.beginPath(); ctx.moveTo(e.a.sx, e.a.sy); ctx.lineTo(e.b.sx, e.b.sy); ctx.stroke();
    }

    // nodos, de atrás hacia adelante
    const sorted = nodes.filter(visible).sort((a, b) => a.sz - b.sz);
    for (const nd of sorted) {
      const t = (nd.sz + 1) / 2, on = lit(nd);
      const strong = nd.id === focusId || nd.id === pinnedId || (searching && !focusId && matches.has(nd.id));
      drawNode(nd, col[nd.info.group], on ? 0.34 + 0.66 * t : 0.1 + 0.1 * t, strong && on);
    }
    for (const id of [pinnedId, hoverId]) {
      const nd = id && byId.get(id);
      if (!nd || !visible(nd)) continue;
      ctx.globalAlpha = 0.95; ctx.strokeStyle = col.ink; ctx.lineWidth = 1.5;
      ctx.setLineDash(id === pinnedId ? [] : [3, 3]);
      ctx.beginPath(); ctx.arc(nd.sx, nd.sy, nd.r * 1.25 + 6, 0, TAU); ctx.stroke();
      ctx.setLineDash([]);
    }

    // etiquetas: pocas, en tinta de texto (nunca del color de la serie) y sin pisarse
    const cand = [];
    const push = (nd, pri) => { if (nd && visible(nd) && !cand.some((c) => c.nd === nd)) cand.push({ nd, pri }); };
    push(byId.get(pinnedId), 0); push(byId.get(hoverId), 0);
    if (focusId && byId.has(focusId)) {
      [...adj.get(focusId)].sort((a, b) => b.node.weight - a.node.weight).slice(0, 14).forEach((a) => push(a.node, 1));
    } else if (searching) {
      [...matches].map((id) => byId.get(id)).sort((a, b) => b.sz - a.sz).slice(0, 14).forEach((nd) => push(nd, 1));
    } else {
      for (const nd of sorted) if (nd.info.key && nd.sz > 0.05) push(nd, 2);
      for (const nd of [...sorted].reverse().slice(0, 40)) if (nd.sz > 0.55 && nd.weight >= 1.8) push(nd, 3);
    }
    cand.sort((a, b) => a.pri - b.pri || b.nd.sz - a.nd.sz);
    ctx.font = `500 ${W < 520 ? 10.5 : 11.5}px ${cssFont}`;
    ctx.textBaseline = 'middle';
    const placed = [];
    for (const { nd, pri } of cand) {
      const text = nd.label.length > 36 ? `${nd.label.slice(0, 35)}…` : nd.label;
      const tw = ctx.measureText(text).width, gap = nd.r * 1.25 + 7;
      let x = nd.sx + gap, align = 'left';
      if (x + tw > W - 6) { x = nd.sx - gap; align = 'right'; }
      const box = { x: align === 'left' ? x : x - tw, y: nd.sy - 8, w: tw, h: 16 };
      if (box.x < 4 || box.y < 2 || box.y + box.h > H - 2) { if (pri > 0) continue; }
      if (placed.some((q) => box.x < q.x + q.w + 4 && q.x < box.x + box.w + 4 && box.y < q.y + q.h + 1 && q.y < box.y + box.h + 1)) { if (pri > 0) continue; }
      placed.push(box);
      ctx.textAlign = align;
      ctx.globalAlpha = 1; ctx.lineWidth = 3.5; ctx.strokeStyle = 'rgba(8,11,13,0.92)'; ctx.lineJoin = 'round';
      ctx.strokeText(text, x, nd.sy);
      ctx.fillStyle = pri === 0 ? col.ink : col.ink2;
      ctx.fillText(text, x, nd.sy);
    }
    ctx.globalAlpha = 1;
    if (!document.hidden && (anim || vyaw || vpitch || (auto && !hoverId && !inside && !dragging))) raf = requestAnimationFrame(draw);
  }
  const cssFont = cssVar('--mono') || 'monospace';
  const requestDraw = () => { if (!raf && active) raf = requestAnimationFrame(draw); };

  // ------------------------------------------------------------ interacción
  function hit(mx, my) {
    let best = null;
    for (const nd of nodes) {
      if (!visible(nd)) continue;
      const d = Math.hypot(nd.sx - mx, nd.sy - my);
      if (d <= Math.max(nd.r * 1.25 + 5, 13) && (!best || nd.sz > best.sz)) best = nd;
    }
    return best;
  }
  function pin(id, { focus = false, silent = false } = {}) {
    pinnedId = id && byId.has(id) ? id : null;
    const nd = pinnedId ? byId.get(pinnedId) : null;
    if (nd && focus) focusOn(nd);
    if (!silent) onPin(nd ? describe(nd) : null);
    requestDraw();
  }
  function describe(nd) {
    return { id: nd.id, kind: nd.kind, label: nd.label, weight: nd.weight, data: nd.data, updated_at: nd.updated_at,
      neighbors: adj.get(nd.id).map((a) => ({ id: a.node.id, label: a.node.label, kind: a.node.kind, edge: a.kind, dir: a.dir })) };
  }
  function focusOn(nd) {
    const rho = Math.hypot(nd.dx, nd.dz);
    const ty = Math.atan2(-nd.dx, nd.dz), tp = clamp(Math.atan2(nd.dy, rho), -1.35, 1.35);
    let dy = (ty - yaw) % TAU;
    if (dy > Math.PI) dy -= TAU;
    if (dy < -Math.PI) dy += TAU;
    vyaw = 0; vpitch = 0;
    if (reducedMotion()) { yaw += dy; pitch = tp; anim = null; } else anim = { y0: yaw, dy, p0: pitch, dp: tp - pitch, t0: performance.now(), dur: 650 };
    requestDraw();
  }
  function setQuery(q) {
    query = (q || '').trim().toLowerCase();
    matches = new Set();
    if (query) for (const nd of nodes) if (visible(nd) && (`${nd.label} ${nd.id} ${nd.kind}`).toLowerCase().includes(query)) matches.add(nd.id);
    requestDraw();
    return [...matches].map((id) => byId.get(id));
  }

  const ptrs = new Map();
  let moved = 0, pinch = 0;
  const pinchDist = () => { const [a, b] = [...ptrs.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  const local = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  canvas.addEventListener('pointerdown', (e) => {
    try { canvas.setPointerCapture(e.pointerId); } catch { /* sin captura */ }
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (ptrs.size === 1) { dragging = true; moved = 0; vyaw = 0; vpitch = 0; anim = null; canvas.classList.add('dragging'); }
    else if (ptrs.size === 2) pinch = pinchDist();
    hideTip();
  });
  canvas.addEventListener('pointermove', (e) => {
    const p = ptrs.get(e.pointerId);
    if (p && ptrs.size >= 2) {
      p.x = e.clientX; p.y = e.clientY;
      const d = pinchDist();
      if (pinch > 0) zoom = clamp(zoom * (d / pinch), 0.6, 3.2);
      pinch = d; moved += 10; requestDraw();
      return;
    }
    if (p && dragging) {
      const dx = e.clientX - p.x, dy = e.clientY - p.y;
      p.x = e.clientX; p.y = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
      yaw += dx * 0.0062; pitch = clamp(pitch + dy * 0.0062, -1.35, 1.35);
      vyaw = dx * 0.0062; vpitch = dy * 0.0062;
      requestDraw();
      return;
    }
    const [mx, my] = local(e);
    const nd = hit(mx, my);
    const id = nd ? nd.id : null;
    if (id !== hoverId) { hoverId = id; canvas.style.cursor = id ? 'pointer' : ''; requestDraw(); }
    if (nd) showTip(e.clientX, e.clientY, [h('div', { class: 'tip-t', text: nd.label }), h('div', { text: `${nd.info.label} · ${adj.get(nd.id).length} enlaces` })]);
    else hideTip();
  });
  const up = (e) => {
    const had = ptrs.delete(e.pointerId);
    if (ptrs.size < 2) pinch = 0;
    if (ptrs.size === 0) {
      dragging = false; canvas.classList.remove('dragging');
      if (had && e.type === 'pointerup' && moved < 6) {
        const [mx, my] = local(e);
        const nd = hit(mx, my);
        pin(nd && nd.id !== pinnedId ? nd.id : null);
      }
      requestDraw();
    }
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('pointerenter', () => { inside = true; });
  canvas.addEventListener('pointerleave', () => { inside = false; if (hoverId) { hoverId = null; } hideTip(); requestDraw(); });
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    zoom = clamp(zoom * Math.exp(-e.deltaY * 0.0012), 0.6, 3.2);
    requestDraw();
  }, { passive: false });
  canvas.addEventListener('keydown', (e) => {
    const k = e.key;
    if (k === 'ArrowLeft') yaw -= 0.14; else if (k === 'ArrowRight') yaw += 0.14;
    else if (k === 'ArrowUp') pitch = clamp(pitch - 0.14, -1.35, 1.35); else if (k === 'ArrowDown') pitch = clamp(pitch + 0.14, -1.35, 1.35);
    else if (k === '+' || k === '=') zoom = clamp(zoom * 1.15, 0.6, 3.2); else if (k === '-') zoom = clamp(zoom / 1.15, 0.6, 3.2);
    else if (k === 'Escape') pin(null);
    else return;
    e.preventDefault(); anim = null; requestDraw();
  });

  const ro = new ResizeObserver(() => {
    const w = Math.floor(wrap.clientWidth), hh = Math.floor(wrap.clientHeight);
    if (!w || !hh) return;
    dpr = Math.min(2.5, window.devicePixelRatio || 1);
    if (w !== W || hh !== H || canvas.width !== Math.round(w * dpr)) {
      W = w; H = hh; canvas.width = Math.round(w * dpr); canvas.height = Math.round(hh * dpr);
    }
    requestDraw();
  });
  ro.observe(wrap);
  const onVis = () => { if (!document.hidden) requestDraw(); };
  document.addEventListener('visibilitychange', onVis);

  return {
    setData,
    setActive(v) { active = v; if (v) { palette(); requestDraw(); } else if (raf) { cancelAnimationFrame(raf); raf = 0; } },
    setKindHidden(kind, hide) { if (hide) hiddenKinds.add(kind); else hiddenKinds.delete(kind); setQuery(query); onChange(); },
    isKindHidden: (kind) => hiddenKinds.has(kind),
    setQuery,
    pin,
    zoomBy(f) { zoom = clamp(zoom * f, 0.6, 3.2); requestDraw(); },
    toggleAuto() { auto = !auto; requestDraw(); return auto; },
    isAuto: () => auto,
    kinds() {
      const m = new Map();
      for (const nd of nodes) m.set(nd.kind, (m.get(nd.kind) || 0) + 1);
      return m;
    },
    list: () => nodes.map((nd) => ({ id: nd.id, kind: nd.kind, label: nd.label, weight: nd.weight })),
    counts: () => ({ nodes: nodes.length, edges: edges.length }),
    pinned: () => pinnedId,
    destroy() { ro.disconnect(); document.removeEventListener('visibilitychange', onVis); if (raf) cancelAnimationFrame(raf); },
  };
}
