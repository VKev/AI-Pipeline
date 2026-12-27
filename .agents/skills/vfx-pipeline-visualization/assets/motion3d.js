/* ================= motion trong 3D =================
   Hai nguồn đường bay, cùng một camera và một đồng hồ:
   'plan'  : phần space của báo cáo vfx-motion (hạt, vòng, vector lực), pipeline.py đã đặt lại theo chỗ đứng của bản dựng
   'built' : đọc thẳng từ runtime của vfx-creator, tức là đường mà từng lớp đang bay
   Chọn một part thì mặc định xem 'built', vì mỗi part có đúng các lớp của nó. */
const v3 = { add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len: a => Math.hypot(a[0], a[1], a[2]), norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, mix: (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k],
  spin: (p, k, a) => { const c = Math.cos(a), s = Math.sin(a), x = v3.cross(k, p), d = v3.dot(k, p) * (1 - c); return [0, 1, 2].map(i => p[i] * c + x[i] * s + k[i] * d); } };
const X3 = D.motion && D.motion.space || null, CAMS = X3 && { pos: X3.camera.pos, target: v3.add(X3.camera.pos, X3.camera.f), vfov: X3.camera.vfov }, CAM0 = S ? Object.values(S.cameras)[0] : CAMS;
const ONECAM = !!(S && CAMS && v3.len(v3.sub(CAM0.pos, CAMS.pos)) < .05 && Math.abs(CAM0.vfov - CAMS.vfov) < .5); // hai báo cáo chung một camera thì vẽ chồng được
const can3d = () => !!(X3 || V), is3D = id => id === 'motion' ? can3d() && !A.flat : !!IS3D[id] && (id === 'mesh' || !PLANS[id] || viewOf(id) !== 'plan');
const sourceOf = o => { const want = o.src || (o.part ? 'built' : 'plan'); return want === 'built' ? V ? 'built' : 'plan' : X3 ? 'plan' : 'built'; };

/* tâm xoay: nằm trên tia nhìn qua giữa khung, ở độ sâu của effect, nên xoay mà hình không trượt khỏi khung */
const CENTRE = (() => {
  if (S) { const a = ((LAYERS.find(l => l.rig) || {}).rig || {}).at || (S.fire || {}).at; if (a) return a; } if (!CAM0) return null;
  const q = (S && (S.components || []).map(c => c.at).filter(Boolean)) || []; if (!q.length && X3) q.push(...X3.components.map(c => c.at)); if (!q.length) return [0, .6, 0];
  const f = v3.norm(v3.sub(CAM0.target, CAM0.pos)), r = v3.norm(v3.cross(f, [0, 1, 0])), u = v3.cross(r, f), F = .5 / Math.tan(CAM0.vfov * Math.PI / 360), d = q.reduce((a, p) => a + v3.dot(v3.sub(p, CAM0.pos), f), 0) / q.length;
  return v3.add(CAM0.pos, v3.add(v3.mul(f, d), v3.add(v3.mul(r, ((FOCUS[0] + FOCUS[2]) / 2 - .5) * AR / F * d), v3.mul(u, (.5 - (FOCUS[1] + FOCUS[3]) / 2) / F * d))));
})();
function eyeOf(o) { // xoay camera ref quanh tâm effect: effect đứng yên trên khung hình
  if (o.cam) return o.cam; const g = o.base || CAM0; if (!o.yaw && !o.pitch) return g;
  const side = v3.norm(v3.cross(v3.sub(g.target, g.pos), [0, 1, 0])), go = p => v3.add(CENTRE, v3.spin(v3.spin(v3.sub(p, CENTRE), side, o.pitch || 0), [0, 1, 0], o.yaw || 0)); const far = 1 + .16 * (1 - Math.cos(o.yaw || 0)) / 2 + .22 * Math.abs(Math.sin(o.pitch || 0)), T = go(g.target); return { ...g, pos: v3.add(T, v3.mul(v3.sub(go(g.pos), T), far)), target: T }; // lùi ra một chút: nhìn ngang hay từ trên thì effect trải dài hơn
}
function ray3(o, w, h) { // điểm trong không gian ra điểm trên canvas, kèm độ sâu
  const g = eyeOf(o), f = v3.norm(v3.sub(g.target, g.pos)), r = v3.norm(v3.cross(f, [0, 1, 0])), u = v3.cross(r, f), F = H / 2 / Math.tan(g.vfov * Math.PI / 360), [x0, y0, x1, y1] = o.crop, sx = w / ((x1 - x0) * W), sy = h / ((y1 - y0) * H);
  const at = P => { const q = v3.sub(P, g.pos), d = v3.dot(q, f); return d < .1 ? null : [(W / 2 + F * v3.dot(q, r) / d - x0 * W) * sx, (H / 2 - F * v3.dot(q, u) / d - y0 * H) * sy, d]; }; at.px = d => F * sx / d; at.pos = g.pos; at.f = f; return at;
}

/* ---------- đồng hồ của báo cáo motion ---------- */
function planBeat(t) { const k = X3.clock; if (!SECS) return t; if (!REAL || !Array.isArray(k)) return beat(t); return t < k[0][1] || t > k[k.length - 1][1] + 1e-3 ? null : onClock(k, t); }
const planEnd = () => REAL && Array.isArray(X3.clock) ? X3.clock[X3.clock.length - 1][1] : 1e9;
function keyAt(q, t) { const n = q.length; if (t < q[0][0] - 1e-4 || t > q[n - 1][0] + 1e-4) return null; let i = 0; while (i < n - 2 && q[i + 1][0] < t) i++; const a = q[i], b = q[Math.min(i + 1, n - 1)], u = a === b ? 0 : clamp((t - a[0]) / (b[0] - a[0] || 1), 0, 1); return [1, 2, 3, 4, 5].map(j => a[j] + (b[j] - a[j]) * u); }

/* ---------- nét vẽ dùng chung ---------- */
const PEN = (c, d, at) => {
  const line = (pts, col, w, a) => { if (pts.length < 2) return; c.globalAlpha = a; c.strokeStyle = col; c.lineWidth = w; c.beginPath(); let pen = false; for (const P of pts) { const q = P && at(P); if (!q) { pen = false; continue; } pen ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1]); pen = true; } c.stroke(); };
  const fadeLine = (pts, col, w, a) => { for (let i = 1; i < pts.length; i++) { const p = at(pts[i - 1]), q = at(pts[i]); if (!p || !q) break; const k = 1 - i / pts.length; c.globalAlpha = a * k; c.strokeStyle = col; c.lineWidth = Math.max(.6 * d, w * k); c.beginPath(); c.moveTo(p[0], p[1]); c.lineTo(q[0], q[1]); c.stroke(); } };
  const dot = (P, r, col, a) => { const q = at(P); if (!q) return; c.globalAlpha = a; c.fillStyle = col; c.beginPath(); c.arc(q[0], q[1], Math.max(1.1 * d, r), 0, 7); c.fill(); return q; };
  const head = (P, from, col, a, size = 7) => { const q = at(P), p = at(from); if (!q || !p) return; const k = Math.atan2(q[1] - p[1], q[0] - p[0]), s = size * d; if (Math.hypot(q[0] - p[0], q[1] - p[1]) < .4) return; c.globalAlpha = a; c.fillStyle = col; c.beginPath(); c.moveTo(q[0] + Math.cos(k) * s * .35, q[1] + Math.sin(k) * s * .35); c.lineTo(q[0] - Math.cos(k - .45) * s, q[1] - Math.sin(k - .45) * s); c.lineTo(q[0] - Math.cos(k + .45) * s, q[1] - Math.sin(k + .45) * s); c.closePath(); c.fill(); };
  const ring = (P, n, r, col, w, a) => { const e1 = v3.norm(v3.cross(n, Math.abs(n[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), e2 = v3.cross(n, e1), p = []; for (let i = 0; i <= 56; i++) { const k = i / 56 * 6.2832; p.push(v3.add(P, v3.add(v3.mul(e1, r * Math.cos(k)), v3.mul(e2, r * Math.sin(k))))); } line(p, col, w, a); };
  return { line, fadeLine, dot, head, ring };
};
function floor3(c, d, at, o) { // sàn y = 0, ô 1 mét: chỗ dựa để mắt đọc được chiều sâu
  const R = 7, x0 = Math.round(CENTRE[0]), z0 = Math.round(CENTRE[2]), pen = PEN(c, d, at); for (let i = -R; i <= R; i++) for (let j = -R; j < R; j++) { const a = .16 * Math.max(0, 1 - Math.hypot(i, j) / R); if (a < .01) continue; pen.line([[x0 + i, 0, z0 + j], [x0 + i, 0, z0 + j + 1]], '#fff', d * .8, a); pen.line([[x0 + j, 0, z0 + i], [x0 + j + 1, 0, z0 + i]], '#fff', d * .8, a); }
  for (const P of Object.values(X3 && (ONECAM || !S) ? X3.anchors : {})) { if (P[1] < .1) continue; c.setLineDash([3 * d, 4 * d]); pen.line([[P[0], 0, P[2]], P], '#fff', d, .3); c.setLineDash([]); }
  c.globalAlpha = 1;
}

/* ---------- nguồn 1: báo cáo motion ---------- */
const PLAN = X3 ? X3.items : [], phaseHue = id => part$[id] ? hue(part$[id]) : null, compHue = (() => { const m = {}, own = ['#6cb7e6', '#e58f63', '#b893e0', '#84cf9c', '#dcc063', '#dd86ab', '#8fa3ea']; return id => m[id] || (m[id] = !PARTS.length ? own[X3.components.findIndex(c => c.id === id) % own.length] : (() => { /* chưa có part thì tô theo component cho dễ phân biệt */ const n = {}; PARTS.filter(p => p.group === id).forEach(p => { const k = hue(p); n[k] = (n[k] || 0) + p.members.length; }); return (Object.entries(n).sort((a, b) => b[1] - a[1])[0] || ['#d8d8d8'])[0]; })()); })();
function drawPlan(c, d, at, o, hit) {
  const s = planBeat(o.t), pen = PEN(c, d, at), mine = PLAN.filter(a => !o.part || a.p === o.part); let n = 0;
  if (o.full) for (const a of mine) pen.line(a.q.map(k => k.slice(1, 4)), phaseHue(a.p) || compHue(a.c), d, .22);
  if (s == null) return 0; const all = []; for (const a of mine) { const k = keyAt(a.q, s); if (!k || k[4] <= .02) continue; const p = at(k); if (p) all.push([a, k, p]); } all.sort((x, y) => y[2][2] - x[2][2]);
  for (const [a, k, p] of all) {
    const col = phaseHue(a.p) || compHue(a.c), r = k[3] * at.px(p[2]), long = a.k === 'ribbon', life = a.q[a.q.length - 1][0] - a.q[0][0]; n++;
    if (a.l) { pen.line(a.l, col, 3.4 * d, k[4] * .35); pen.line(a.l, '#fff', 1.3 * d, k[4]); } // sét: hiện nguyên đường gãy khúc
    else if (a.k === 'ring') pen.ring(k, a.n || [0, 1, 0], k[3], col, 1.8 * d, k[4] * .9);
    else if (a.k === 'ball') { c.globalAlpha = k[4] * .8; c.strokeStyle = col; c.lineWidth = 1.4 * d; c.beginPath(); c.arc(p[0], p[1], r, 0, 7); c.stroke(); c.globalAlpha *= .1; c.fillStyle = col; c.fill(); }
    else { const many = a.q.length > 40 && !long, back = (long ? .34 : many ? .06 : .14) * life, L = long || many ? 14 : 7, tr = [k]; /* đường dài nhiều mốc (bị lốc cuốn): vệt ngắn, lấy mẫu dày cho khỏi gãy khúc */ if (o.trail !== false || long) for (let i = 1; i <= L; i++) { const q = keyAt(a.q, s - back * i / L); if (!q) break; tr.push(q); } pen.fadeLine(tr, col, clamp((long ? 1.5 : .8) * r, 1.2 * d, 5 * d), k[4] * (long ? .95 : .65)); pen.dot(k, Math.min(long ? r * .7 : r * .55, 5.5 * d), col, k[4]); }
    if (hit) hit.push([p[0], p[1], Math.max(r, 5 * d), a.p, a.s ? `thành phần ${a.s}` : `nhóm hạt ${a.e}`]);
  } c.globalAlpha = 1; return n;
}
/* vector lực: dài và dày theo độ mạnh, vọt lên ở đỉnh rồi hạ về mức giữ */
function level3(v, s) { const [a, b] = v.time, off = v.kind === 'pull' ? .05 : .25; if (s < a - .02 || s > b + off) return 0; const out = s > b ? 1 - (s - b) / off : 1, u = (s - a) / Math.max(.01, b - a); if (v.kind === 'swirl') return out * (.25 + .6 * Math.min(1, (s - a) / Math.min(1, .35 * (b - a))) + .15 * Math.max(0, ...v.peaks.map(p => 1 - Math.min(1, Math.abs(s - p) / .5)))); if (v.kind === 'pull') return out * (.35 + .65 * u * u); if (v.kind === 'weight' || v.kind === 'lift') return out * Math.min(1, .3 + u * 4) * .8; const k = Math.max(0, ...v.peaks.map(p => s < p - .045 ? 0 : Math.exp(-Math.max(0, s - p) / .28))); return out * (!v.peaks.length ? 1 : v.kind === 'blast' ? k : .45 + .55 * k); }
const FWORD = { push: 'đẩy thẳng', pull: 'hút vào', react: 'giật ngược', hit: 'dội lại', blast: 'bung ra', spread: 'loang theo mặt', weight: 'kéo xuống', lift: 'bốc lên', swirl: 'xoáy quanh trục' };
/* vật cứng: khung dây trắng có gạch, chỗ lực chạm vào là một đĩa nhỏ kèm pháp tuyến */
const SHAPE3 = { plane: 'mặt phẳng', box: 'hộp', capsule: 'trụ đầu tròn', sphere: 'cầu' };
const joltAt = (q, s) => (q.jolt || []).reduce((x, j) => { const t = s - j.time; if (t <= 0) return x; const u = 1 / 24, z = (t - u) / (j.settle || .3) * 4; return x + j.dist * (t < u ? t / u : (1 + z) * Math.exp(-1.35 * z) * Math.cos(.9 * z)); }, 0);
function solids3(c, w, h, d, at, o, col = '#f4f4f4') {
  const L = X3 && X3.solids || []; if (!L.length) return; const pen = PEN(c, d, at), sec = o.t, V0 = X3.vectors || [], eye = at.pos, e2 = n => { const a = v3.norm(v3.cross(n, Math.abs(n[1]) > .9 ? [1, 0, 0] : [0, 1, 0])); return [a, v3.cross(n, a)]; }, sphere = (P, r, a) => { const f = v3.norm(v3.sub(eye, P)); pen.ring(P, f, r, col, 1.5 * d, a); }, put = [];
  for (const q of L) {
    const g = q.look, hit = (X3.contacts || []).filter(m => m.solid === q.id), push = V0.find(v => v.kind === 'push' && hit.some(m => m.force === v.id && m.part === 'target')), off = push ? v3.mul(push.dir, joltAt(q, sec)) : [0, 0, 0], mv = P => v3.add(P, off), live = hit.some(m => { const v = V0.find(x => x.id === m.force); return v && level3(v, sec) > .1; }), A = live ? .8 : .42; let top;
    if (q.shape === 'plane') { const [x, y] = e2(g.n), R = g.size || 2.5, P = (i, j) => v3.add(g.p, v3.add(v3.mul(x, i * R), v3.mul(y, j * R))); pen.line([P(-1, -1), P(1, -1), P(1, 1), P(-1, 1), P(-1, -1)], col, 1.4 * d, A * .7); for (let i = -7; i <= 7; i++) { const k = i / 4; const a = [Math.max(-1, k - 1), Math.max(-1, -k - 1)], b = [Math.min(1, k + 1), Math.min(1, 1 - k)]; if (Math.abs(k) < 2) pen.line([P(Math.max(-1, k - 1), Math.min(1, k + 1)), P(Math.min(1, k + 1), Math.max(-1, k - 1))], col, .8 * d, A * .28); } top = P(.8, 0); }
    else if (q.shape === 'box') { const P = (i, j, k) => mv(v3.add(g.c, v3.add(v3.mul(g.x, i * g.half[0]), v3.add([0, j * g.half[1], 0], v3.mul(g.z, k * g.half[2]))))); for (const j of [-1, 1]) pen.line([P(-1, j, -1), P(1, j, -1), P(1, j, 1), P(-1, j, 1), P(-1, j, -1)], col, 1.4 * d, A); for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) pen.line([P(i, -1, k), P(i, 1, k)], col, 1.4 * d, A); top = P(0, 1, 0); }
    else if (q.shape === 'sphere') { sphere(mv(g.c), g.r, A); pen.ring(mv(g.c), [0, 1, 0], g.r, col, d, A * .5); top = mv(v3.add(g.c, [0, g.r, 0])); }
    else { const a = mv(g.a), b = mv(g.b), ax = v3.norm(v3.sub(b, a)), len = v3.len(v3.sub(b, a)), f = v3.sub(eye, v3.mix(a, b, .5)), side = v3.norm(v3.cross(ax, f)), n = Math.max(1, Math.min(7, Math.round(len / Math.max(.25, g.r * .7)))); for (const k of [-1, 1]) pen.line([v3.add(a, v3.mul(side, k * g.r)), v3.add(b, v3.mul(side, k * g.r))], col, 1.5 * d, A); if (g.r > .06) { const fr = v3.norm(f), cap = (P, s0) => { const o2 = []; for (let i = 0; i <= 14; i++) { const t = i / 14 * Math.PI; o2.push(v3.add(P, v3.add(v3.mul(side, Math.cos(t) * g.r), v3.mul(ax, s0 * Math.sin(t) * g.r)))); } pen.line(o2, col, 1.5 * d, A); }; cap(b, 1); cap(a, -1); for (let i = 0; i <= n; i++) pen.ring(v3.mix(a, b, i / n), ax, g.r, col, .8 * d, A * .3); } top = v3.add(b, v3.mul(ax, g.r)); }
    if (top) put.push([q, top, live]);
  }
  for (const m of X3.contacts || []) { const v = V0.find(x => x.id === m.force), k = v ? level3(v, sec) : 0; if (k <= .05 || v.kind === 'weight') continue; pen.ring(v3.add(m.at, v3.mul(m.n, .01)), m.n, .16 + .1 * k, '#fff', 2.4 * d, .5 + .5 * k); pen.line([m.at, v3.add(m.at, v3.mul(m.n, .42))], '#fff', 1.4 * d, .8 * k); }
  c.globalAlpha = 1; if (!o.labels) return; for (const [q, P, live] of put) { const p = at(P); if (!p || p[0] < 0 || p[0] > w || p[1] < 0 || p[1] > h) continue; c.globalAlpha = live ? 1 : .75; tag(c, `${q.id} ${q.name}`, clamp(p[0] + 6 * d, 6 * d, w - 150 * d), clamp(p[1] - 12 * d, 14 * d, h - 34 * d), d, { size: 13 }); c.globalAlpha = 1; }
}
function forces3(c, w, h, d, at, o) {
  const V3 = X3 && X3.vectors || []; if (!V3.length) return; const grp = o.part && (part$[o.part] || {}).group, U = ((V3[0].span || 4)) * .4, put = [], sec = o.t;
  const ball = (i, n) => { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y), k = i * 2.39996; return [r * Math.cos(k), y, r * Math.sin(k)]; }, cone = (n, k, a) => { const e1 = v3.norm(v3.cross(n, Math.abs(n[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), e2 = v3.cross(n, e1); return v3.norm(v3.add(v3.mul(n, Math.cos(k)), v3.add(v3.mul(e1, Math.sin(k) * Math.cos(a)), v3.mul(e2, Math.sin(k) * Math.sin(a))))); };
  const shaft = (a, b, wd, al) => { const p = at(a), q = at(b); if (!p || !q) return null; const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy); if (L < 3 * d) return q; const hd = Math.min(L * .55, (5 + wd * 2.2) * d), ux = dx / L, uy = dy / L; for (const [col, ex, o2] of [['#0c0c0c', 3, .7], ['#f4f4f4', 0, 1]]) { c.globalAlpha = al * o2; c.strokeStyle = c.fillStyle = col; c.lineWidth = (wd + ex) * d; c.lineCap = 'round'; c.beginPath(); c.moveTo(p[0], p[1]); c.lineTo(q[0] - ux * hd * .8, q[1] - uy * hd * .8); c.stroke(); const k = hd * .55 + ex * d / 2, m = ex * d / 2; c.beginPath(); c.moveTo(q[0] + ux * m, q[1] + uy * m); c.lineTo(q[0] - ux * hd - uy * k, q[1] - uy * hd + ux * k); c.lineTo(q[0] - ux * hd + uy * k, q[1] - uy * hd - ux * k); c.closePath(); c.fill(); } c.lineCap = 'butt'; c.globalAlpha = 1; return q; };
  for (const v of V3.slice().reverse()) {
    if (grp && !(v.use || {})[grp]) continue; const k = level3(v, sec); if (k <= .03) continue; const p = v.strength / 10, L = U * (.35 + .65 * p) * (.45 + .55 * k), wd = (1.2 + 4.5 * p) * (.5 + .5 * k), al = .35 + .6 * k, O = v.at; let tip = null;
    if (v.kind === 'push') tip = shaft(O, v3.add(O, v3.mul(v.dir, Math.min(L * 1.5, (v.span || 1e9) * .93))), wd, al);
    else if (v.kind === 'pull') { const R = U * (.3 + .7 * p); for (let i = 0; i < 9; i++) { const e = ball(i, 9), q = shaft(v3.add(O, v3.mul(e, R)), v3.add(O, v3.mul(e, R * (.62 - .4 * k))), wd * .7, al); if (!i) tip = at(v3.add(O, v3.mul(e, R * 1.05))) || q; } }
    else if (v.kind === 'blast') for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283 + .4, e = O[1] < .15 ? [Math.cos(a), .14, Math.sin(a)] : ball(i, 7), q = shaft(v3.add(O, v3.mul(e, L * .35)), v3.add(O, v3.mul(e, L)), wd * .75, al); if (!i) tip = q; }
    else if (v.kind === 'spread') { const n = v.n || [0, 1, 0]; for (let i = 0; i < 8; i++) { const e = cone(n, 1.5, i / 8 * 6.283 + .2), q = shaft(v3.add(O, v3.mul(e, L * .3)), v3.add(O, v3.mul(e, L)), wd * .75, al); if (!i) tip = q; } }
    else if (v.kind === 'react' || v.kind === 'hit') { tip = shaft(O, v3.add(O, v3.mul(v.dir, L)), wd, al); const n = v.kind === 'hit' ? 6 : 5; for (let i = 0; i < n; i++) shaft(O, v3.add(O, v3.mul(cone(v.dir, v.kind === 'hit' ? 1.05 : .72, i / n * 6.283 + .3), L * .72)), wd * .5, al * .8); }
    else if (v.kind === 'swirl') { // vòng xoáy quanh trục: ba tầng, mỗi tầng ba cung có đầu mũi tên, quay theo chiều gió
      const n = v.about || [0, 1, 0], e1 = v3.norm(v3.cross(n, Math.abs(n[1]) > .9 ? [0, 0, 1] : [0, 1, 0])), e2 = v3.cross(n, e1), R0 = (v.field && (v.field.radius || v.field.felt)) || U * .5, J = v.loops || [[0, R0 * .5], [R0 * .8, R0]], way = v.way || 1;
      J.forEach(([y, r], j) => { for (let i = 0; i < 3; i++) { const P = []; for (let q = 0; q <= 14; q++) { const a = way * (sec * 2.4 + i * 2.0944 + j * .7 + q / 14 * 1.55); P.push(v3.add(O, v3.add(v3.mul(n, y), v3.add(v3.mul(e1, r * Math.cos(a)), v3.mul(e2, r * Math.sin(a)))))); } const Z = P.slice(0, 13).map(at); if (Z.some(x => !x)) continue; for (const [col, ex, o2] of [['#0c0c0c', 3, .7], ['#f4f4f4', 0, 1]]) { c.globalAlpha = al * o2; c.strokeStyle = col; c.lineWidth = (wd * .6 + ex) * d; c.lineCap = 'round'; c.beginPath(); Z.forEach((x, q) => q ? c.lineTo(x[0], x[1]) : c.moveTo(x[0], x[1])); c.stroke(); } c.lineCap = 'butt'; c.globalAlpha = 1; const q = shaft(P[11], P[14], wd * .6, al); if (j === J.length - 1 && !tip) tip = q; } });
    }
    else { const y = v.dir[1], b = v3.add(O, [y < 0 ? .55 : -.35, y < 0 ? U * .62 : .55, 0]); tip = shaft(b, v3.add(b, v3.mul(v.dir, Math.min(L * 1.1, y < 0 ? U * .58 : 9))), wd, al); }
    const F = v.field, R = F && (F.radius || (v.main ? F.felt : 0)); // trường lực: vùng mà lực này còn tác động
    if (R) { const pen = PEN(c, d, at), col = '#f4f4f4', a = .16 + .2 * k; c.setLineDash([5 * d, 5 * d]); if (v.kind === 'push') for (let i = 0; i <= 5; i++) pen.ring(v3.add(O, v3.mul(v.dir, (v.span || 3) * i / 5)), v.dir, R, col, d, a); else if (v.kind === 'spread') pen.ring(O, v.n || [0, 1, 0], R, col, 1.3 * d, a + .1); else if (v.kind === 'pull' || v.kind === 'blast') { pen.ring(O, [0, 1, 0], R, col, d, a); pen.ring(O, v3.norm(v3.sub(at.pos, O)), R, col, d, a); } else if (v.dir && v.kind !== 'weight') { const e = v3.add(O, v3.mul(v.dir, R * .8)); pen.ring(e, v.dir, R * .6, col, d, a); } c.setLineDash([]); c.globalAlpha = 1; }
    if (tip) put.push([v, tip, al]);
  }
  if (!o.labels) return; const used = []; for (const [v, q, al] of put.reverse()) { const text = `${v.id} ${v.word || FWORD[v.kind]}`; c.font = `600 ${13 * d}px Bahnschrift,"Segoe UI",sans-serif`; const tw = c.measureText(text).width + 12 * d, x = clamp(q[0] + 8 * d, 6 * d, w - tw - 6 * d); let y = clamp(q[1] - 6 * d, 14 * d, h - 14 * d); for (let i = 0; i < 14 && used.some(u => Math.abs(u[1] - y) < 21 * d && x < u[0] + u[2] + 4 * d && u[0] < x + tw + 4 * d); i++) y += (i % 2 ? -1 : 1) * (i + 1) * 11 * d; used.push([x, y, tw]); c.globalAlpha = Math.min(1, al + .2); tag(c, text, x, y, d, { size: 13 }); c.globalAlpha = 1; }
}

/* ---------- nguồn 2: đường thật của từng lớp trong bản dựng ---------- */
function curveOf(L, p, s) { // đường cong 3D của một dải ở đúng khoảnh khắc này, kèm đoạn đang nhìn thấy [a, b]
  const K = V.curves.at, k = p.path2 ? K(L.morphCurve || 'linear', s.u) : 0, off = p.drift ? K(L.driftCurve || 'linear', s.u) : 0, hold = typeof L.stick === 'string' && (V.inside.held || {})[L.stick];
  const Q = p.path.P.map((q, i) => { if (k && p.path2.P[i]) q = v3.mix(q, p.path2.P[i], k); if (off) q = v3.add(q, v3.mul(p.drift, off)); return hold ? hold.move(q) : q; }), one = L.uv === 'stroke', b = clamp(K(L.head == null ? 1 : L.head, s.u), 0, 1); let a = L.tail == null ? 0 : clamp(K(L.tail, s.u), 0, 1);
  const wide = (p.wid || .1) * K(L.widCurve, s.u) * K(L.sizeCurve, s.u); if (one) { const m = (D.fx.dims || {})[(L.tex || {}).main] || [6, 1], g = (L.frame || {}).grid || [1, 1], cell = m[0] / g[0] / (m[1] / g[1]); a = Math.max(0, b - (p.len || (p.wid || .1) * cell) * K(L.lenCurve, s.u) / (p.path.L || 1)); }
  return { Q, S: p.path.S, a, b, wide, half: x => wide * K(L.profile, one ? clamp((x - a) / Math.max(b - a, 1e-3), 0, 1) : x) * .5 };
}
const cutPath = (e, n = 24) => { const o = [], N = e.Q.length - 1; for (let i = 0; i <= n; i++) { const f = mix(e.a, e.b, i / n) * N, j = Math.min(N - 1, Math.floor(f)); o.push(v3.mix(e.Q[j], e.Q[j + 1], f - j)); } return o; };
const wander = (() => { const m = {}; return L => m[L.id] == null ? m[L.id] = V.parts.get(L.id).slice(0, 12).some(p => { const a = V.inside.where(L, p, 0, V.curves); return [.2, .5, .9].some(k => v3.len(v3.sub(V.inside.where(L, p, p.life * k, V.curves), a)) > .03); }) : m[L.id]; })();
function drawBuilt(c, w, h, d, at, o, hit) {
  const I = V.inside, F = I.FLOATS, pen = PEN(c, d, at), K = clocksAt(o.t), cam = VFX.camera(eyeOf(o), AR), solid = []; let n = 0;
  for (const L of LAYERS) {
    const own = partOf(L.id); if (o.part && own !== o.part) continue; const col = PHASE[L.phase], lt = local(L, o.t, K), P = V.parts.get(L.id), quiet = o.part ? 1 : P.length > 40 ? .6 : .85;
    if (L.mesh === 'path') { for (const p of P) { if (!p.path) continue; if (o.full) pen.line(p.path.P.filter((_, i) => i % 2 === 0), col, d, Math.min(.3, 6 / P.length)); const s = I.state(L, p, lt); if (!s || s.a <= .02) continue; const e = curveOf(L, p, s); if (e.b - e.a < 1e-3) continue; n++; const q = cutPath(e), a = clamp(s.a, .25, 1) * quiet; if (o.trail !== false && L.uv === 'stroke') pen.line(e.Q, col, d * .8, a * .3); pen.line(q, col, (o.part ? 2.2 : 1.5) * d, a); if (e.a > .001 || e.b < .999 || L.uv === 'stroke') pen.head(q[q.length - 1], q[q.length - 3], col, a); if (hit) { const m = at(q[q.length >> 1]); if (m) hit.push([m[0], m[1], 12 * d, own, `lớp ${L.id}`]); } } continue; }
    const flat = L.mesh === 'quad' || L.mesh === 'ribbon'; if (wander(L)) for (const p of P) {
      if (o.full) { const q = []; for (let i = 0; i <= 18; i++) q.push(I.where(L, p, p.life * i / 18, V.curves)); pen.line(q, col, d, Math.min(.35, 9 / P.length + .08)); }
      const s = I.state(L, p, lt); if (!s || s.a <= .02) continue; n++; const a = clamp(s.a, .3, 1) * quiet, back = Math.min(s.age, p.life * .3), tr = [s.pos]; if (o.trail !== false) for (let i = 1; i <= 8; i++) tr.push(I.where(L, p, s.age - back * i / 8, V.curves)); pen.fadeLine(tr, col, 2 * d, a * .8); const q = pen.dot(s.pos, 2 * d, col, a); if (tr.length > 1 && v3.len(v3.sub(tr[0], tr[8])) > .02) pen.head(s.pos, tr[1], col, a, 6); if (hit && q) hit.push([q[0], q[1], 7 * d, own, `lớp ${L.id}`]);
    }
    if (!flat) { solid.push(L.id); continue; }
    if (!wander(L)) { const m = I.instances(L, lt, cam), buf = I.inUse; n += m; for (let i = 0; i < m; i++) { const b = i * F, O = [buf[b + 3], buf[b + 7], buf[b + 11]], Y = [buf[b + 4], buf[b + 5], buf[b + 6]], X = [buf[b], buf[b + 1], buf[b + 2]], q = at(O); if (!q) continue; if (/velocity|radial|upright/.test(L.orient || '')) { const e = v3.mul(Y, .5), a = v3.sub(O, e), z = v3.add(O, e); pen.line([a, z], col, 1.6 * d, .9 * quiet); pen.head(z, a, col, .9 * quiet, 6); } else if (L.orient === 'face' || L.orient === 'ground') pen.ring(O, v3.norm(v3.cross(X, L.orient === 'ground' ? [buf[b + 8], buf[b + 9], buf[b + 10]] : Y)), v3.len(X) / 2, col, 1.6 * d, .85); else { const r = v3.len(X) / 2 * at.px(q[2]); c.globalAlpha = .75 * quiet; c.strokeStyle = col; c.lineWidth = 1.3 * d; c.beginPath(); c.arc(q[0], q[1], Math.max(1.5 * d, r), 0, 7); c.stroke(); } if (hit) hit.push([q[0], q[1], 9 * d, own, `lớp ${L.id}`]); } }
  }
  c.globalAlpha = 1; if (solid.length) { const s = new Set(solid); n += wires(c, w, h, { ...o, d, part: null, faint: .5 }, id => s.has(id)).length; } return n;
}

let HIT3 = [];
function motion3(c, w, h, o) {
  const src = sourceOf(o), shared = src === 'built' || ONECAM, q = shared || !S ? o : { ...o, base: CAMS }, d = o.d; c.fillStyle = '#141414'; c.fillRect(0, 0, w, h);
  if (V && shared) { scene(c, w, h, q, 'dark', null, o.ghost ? pickShow({ ...o, solo: true }) : () => false, { bloom: 0, lit: false, person: true }); c.fillStyle = `rgba(20,20,20,${o.ghost ? .45 : .3})`; c.fillRect(0, 0, w, h); }
  else if (!o.yaw && !o.pitch && !o.cam) photo(c, lens(o.crop, w), w, h, imageAt(o.t), .84);
  const at = ray3(q, w, h), hit = o.labels ? [] : null; if (o.cam) c.lineCap = 'round'; floor3(c, d, at, q); const n = src === 'plan' ? drawPlan(c, d, at, q, hit) : drawBuilt(c, w, h, d, at, q, hit); if (hit) HIT3 = hit; if (o.solid !== false && X3 && (src === 'plan' || ONECAM)) solids3(c, w, h, d, at, q); if (o.force !== false && X3 && (src === 'plan' || ONECAM)) forces3(c, w, h, d, at, q);
  if (o.labels) { const late = src === 'plan' && o.t > planEnd() + 1e-3; tag(c, late ? `Báo cáo motion dừng ở ${vi(planEnd(), 1)} s, bật Đường bay bản dựng để xem tiếp` : `${src === 'plan' ? 'Theo báo cáo motion' : 'Đường bay trong bản dựng'}, ${n} hạt đang sống. Ô sàn 1 m`, 10 * d, h - 16 * d, d, { size: 13 }); } return n;
}
/* camera riêng cho một part: nhìn vào giữa đường bay của nó, đủ xa để thấy trọn đường */
const round3 = {};
function around3(p, yaw = 0, pitch = 0) {
  const k = p.id; if (!round3[k]) { const pts = []; if (V) for (const L of layersOf(p.id)) for (const q of V.parts.get(L.id).slice(0, 60)) { if (q.path) q.path.P.forEach((x, i) => i % 4 || pts.push(x)); else for (const u of [0, .3, .6, .95]) { const x = V.inside.where(L, q, q.life * u, V.curves), r = (q.len || q.size || .1) * (L.size && !q.len ? 1 : 1) * .5; pts.push(x, v3.add(x, [r, r, r]), v3.sub(x, [r, r, r])); } } if (!pts.length) PLAN.filter(a => a.p === p.id).forEach(a => a.q.forEach(x => pts.push(x.slice(1, 4)))); if (!pts.length) return null;
    const lo = [0, 1, 2].map(i => Math.min(...pts.map(q => q[i]))), hi = [0, 1, 2].map(i => Math.max(...pts.map(q => q[i]))), o = v3.mul(v3.add(lo, hi), .5), r = pts.map(q => v3.len(v3.sub(q, o))).sort((a, b) => a - b); round3[k] = { o, R: Math.max(.3, r[Math.floor(r.length * .97)]) }; }
  const { o, R } = round3[k], b = v3.norm(v3.sub(CAM0.pos, CAM0.target)), side = v3.norm(v3.cross(v3.mul(b, -1), [0, 1, 0])), e = v3.spin(v3.spin(b, side, pitch), [0, 1, 0], yaw), far = R * 1.12 / Math.sin(CAM0.vfov * Math.PI / 360); return { pos: v3.add(o, v3.mul(e, far)), target: o, vfov: CAM0.vfov };
}
const WIDE = (() => { const k = 1.6 / AR; return k <= 1 ? [(1 - k) / 2, 0, (1 + k) / 2, 1] : [0, (1 - 1 / k) / 2, 1, (1 + 1 / k) / 2]; })(), ANGLES = [['Góc ref', 0, 0], ['Xoay 90°', Math.PI / 2, -.15], ['Từ trên', 0, -1.25]];
const views3 = p => { if (!can3d()) return ''; const a = ANGLES.map(([n, y, x]) => [n, around3(p, y, x)]).filter(q => q[1]); if (!a.length) return ''; return `<div class="three">${a.map(([n, cam]) => `<figure>${job({ step: 'motion', t: best(p).t, part: p.id, cam, crop: WIDE, full: true, force: false, solid: false, w: 260, h: 162 })}<figcaption>${n}</figcaption></figure>`).join('')}</div><p class="dim">${V ? 'Đường bay trọn đời của mọi hạt trong part, đọc từ bản dựng.' : 'Đường bay theo báo cáo motion.'} Đường mờ là cả quãng, nét đậm là chỗ đang ở lúc ${vi(best(p).t, 2)} ${REAL ? 's' : ''}.</p>`; };
const forcesOn = g => (X3 && X3.vectors || []).filter(v => (v.use || {})[g]), sec3 = v => SECS ? `${vi(v, 2)} s` : vi(v, 2), range3 = q => [].concat(q).map(v => vi(v, 2)).join('–') + (SECS ? ' s' : '');
const forceTable = q => q.length ? `<table><tr><th>Lực</th><th>Lúc</th><th class="num">Mạnh</th></tr>${q.map(v => `<tr><td style="white-space:normal"><b>${v.id}</b> ${esc(v.name)}<br><span class="dim">${esc(v.word || FWORD[v.kind])}${v.main ? ', lực chính' : v.on ? `, từ vật ${v.on}` : ''}${v.field && (v.field.radius || v.field.felt) ? `, trường lực ${v.field.shape} ${vi(v.field.radius || v.field.felt, 1)} m` : ''}</span></td><td style="white-space:nowrap">${range3(v.time)}${(v.peaks || []).length ? `<br><span class="dim">đỉnh ${v.peaks.map(x => vi(x, 2)).join(' và ')}</span>` : ''}</td><td class="num">${vi(v.strength, 1)}</td></tr>`).join('')}</table>` : '';
/* các tầng lọn trong một thân xoáy: cùng chiều, khác tốc độ */
const strataTable = q => { const L = (q || []).filter(c => (c.strata || []).length); return L.length ? `<h3>Tầng lọn trong thân xoáy</h3><table><tr><th>Tầng, từ trong ra</th><th>Tốc độ</th><th>Một vòng</th></tr>${L.map(c => c.strata.map(([id, name, share, deg, lap]) => `<tr><td style="white-space:normal"><b>${esc(id)}</b> ${esc(name)}<br><span class="dim">${esc(c.name)}</span></td><td><span style="display:inline-block;height:8px;border-radius:2px;background:currentColor;opacity:.7;width:${Math.round(share * 60)}px"></span> ${vi(share, 2)}× gió, ${vi(deg)}°/s</td><td>${vi(lap, 2)} s</td></tr>`).join('')).join('')}</table>` : ''; };
const solidTable = q => (q || []).length ? `<h3>Vật cứng và phản lực</h3><table><tr><th>Vật</th><th>Đáp lại</th></tr>${q.map(s => { const m = (X3.contacts || []).filter(k => k.solid === s.id); return `<tr><td style="white-space:normal"><b>${s.id}</b> ${esc(s.name)}<br><span class="dim">${SHAPE3[s.shape]}, ${esc(s.matter)}, ${esc(s.hold)}</span></td><td style="white-space:normal">${esc((s.gives || []).join(', '))}${m.length ? `<br><span class="dim">${m.map(k => `${k.force}${k.answers.length ? ` → ${k.answers.join(', ')}` : ''}`).join('; ')}</span>` : ''}${(s.bad || []).map(b => `<br><span class="late">${esc(b)}</span>`).join('')}</td></tr>`; }).join('')}</table>` : X3 && (X3.vectors || []).length ? '<p class="late">Bước Motion chưa khai vật cứng, nên chưa biết lực đập vào đâu và cái gì đẩy ngược lại.</p>' : '';
const chain3 = () => (X3 && X3.forces || []).length ? `<h3>Chuỗi sự kiện</h3><ol>${X3.forces.map(f => `<li><b>${esc(f.name)}</b>, ${range3(f.time)}</li>`).join('')}</ol>` : '';
const remade3 = () => { const q = (X3 && X3.components || []).filter(c => c.why); return q.length ? `<details><summary>Đổi gì so với ảnh ref</summary>${q.map(c => `<p><b>${c.id} ${esc(c.name)}.</b> ${esc(c.why)}</p>`).join('')}</details>` : ''; };
