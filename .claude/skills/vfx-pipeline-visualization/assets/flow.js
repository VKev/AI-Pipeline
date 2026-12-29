/* ================= Hồ sơ của bước: quy trình, lệnh đã chạy, kết quả in ra, ảnh, cổng đo, và mọi dữ liệu bước đó đã ghi =================
   assets/flow.json khai từng mục của quy trình và dữ liệu nào hiện ở mục nào; assets/fields.json gọi tên từng khóa.
   Không gì bị giấu: khóa chưa có tên vẫn hiện bằng tên gốc, dữ liệu và lệnh chưa mục nào nhận thì nằm ở cuối hồ sơ. */
const DOSSIER = (() => {
  const LOG = J('book-log') || {}, FLOW = D.flow || {}, F0 = D.fields || {}, WORDS = F0.words || {}, PATHS = F0.paths || {}, HIDE = new Set(F0.hide || []), DEEP = new Set(F0.deep || []);
  const NAME = { bbox: 'BBox', parts: 'Part', motion: 'Motion', d3: '3D', post: 'Màn hình', texture: 'Texture', animation: 'Animation', creator: 'Bản dựng', story: 'Lời giải thích' };
  const MADEAT = BOOK.made || {}, GATES = BOOK.gates || {}, raw$ = {}, raw = k => k in raw$ ? raw$[k] : raw$[k] = J('step-' + k);
  const at = p => { const [k, ...r] = p.split('.'), v = r.reduce((o, q) => o == null ? null : o[q], raw(k)); return v == null && k === 'd3' && r[0] === 'space' ? at(['motion', ...r].join('.')) : v; };
  const num = x => typeof x === 'number', str = x => typeof x === 'string', arr = Array.isArray, obj = v => !!v && typeof v === 'object' && !arr(v), HEX = /^#[0-9a-f]{6}([0-9a-f]{2})?$/i;
  const none = v => v == null || v === '' || arr(v) && !v.length || obj(v) && !Object.keys(v).length;
  const few = x => vi(x, Math.abs(x) >= 100 ? 1 : Math.abs(x) >= 1 ? 3 : 4), big = x => (+x).toLocaleString('vi-VN'), last = p => p.slice(p.lastIndexOf('.') + 1);
  const word = (k, p) => { const w = ((PATHS[p] || {}).words || {})[k] || WORDS[k]; return w ? esc(w) : /^[a-z_][\w$]*$/.test(k) ? `<code>${esc(k)}</code>` : link(k); };
  const when = s => `${s.slice(11, 16)} ngày ${s.slice(8, 10)}/${s.slice(5, 7)}`, mb = n => n > 1e6 ? `${vi(n / 1e6, 1)} MB` : `${big(Math.max(1, Math.round(n / 1e3)))} KB`;
  const SHOW = {}, ROWS = {};

  /* ---------- một giá trị ---------- */
  const link = v => part$[v] ? `<button class="lk" data-part="${esc(v)}">${esc(v)}</button>` : esc(v);
  const text = v => { if (v.length <= 280) return link(v); let i = v.lastIndexOf(' ', 200); if (i < 80) i = 200; return `${esc(v.slice(0, i))}<details class="more"><summary>đọc hết</summary>${esc(v.slice(i))}</details>`; };
  const swatch = c => `<span class="sw"><i style="background:${c}"></i>${c}</span>`;
  const code = v => { const s = JSON.stringify(v), t = `<code>${esc(s.length > 4000 ? s.slice(0, 4000) + ' …' : s)}</code>`; return s.length < 90 ? t : `<details class="more"><summary>${arr(v) ? `${big(v.length)} mục` : `${Object.keys(v).length} khóa`}</summary>${t}</details>`; };
  const runs = a => { const q = []; [...a].sort((x, y) => x - y).forEach(i => { const l = q[q.length - 1]; l && i <= l[1] + 1 ? l[1] = i : q.push([i, i]); }); return q; };
  const runText = a => runs(a).map(([x, y]) => x === y ? x : y === x + 1 ? `${x}, ${y}` : `${x} tới ${y}`).join(', ');
  const fold = (li, n) => { const ul = q => `<ul class="flat">${q.join('')}</ul>`; return li.length <= n + 1 ? ul(li) : `${ul(li.slice(0, n))}<details class="more"><summary>thêm ${li.length - n}</summary>${ul(li.slice(n))}</details>`; };
  const pair = v => arr(v) && v.length === 2, rises = v => v.every((q, i) => !i || q[0] >= v[i - 1][0]);
  const isRamp = v => v.length > 1 && v.every(q => pair(q) && num(q[0]) && str(q[1]) && HEX.test(q[1]));
  const rgb = c => arr(c) && c.length === 3 && c.every(num), isHdr = v => v.length > 1 && v.every(q => pair(q) && num(q[0]) && rgb(q[1]));
  const isHot = v => v.length > 0 && v.every(q => pair(q) && num(q[0]) && arr(q[1]) && q[1].length && q[1].every(rgb));
  const isCurve = v => v.length > 1 && v.every(q => pair(q) && q.every(num)) && rises(v);
  const isSpan = (v, k) => N > 1 && v.length === N && (k === 'boxes' || k === 'union');
  const lit = c => `rgb(${c.map(x => Math.round(255 * clamp(x, 0, 1) ** (1 / 2.2))).join()})`, top = c => Math.max(...c);
  const bar = stops => { const lo = stops[0][0], w = stops[stops.length - 1][0] - lo || 1; return `<span class="rampbar" style="background:linear-gradient(90deg,${stops.map(([t, c]) => `${c} ${((t - lo) / w * 100).toFixed(1)}%`).join()})"></span>`; };
  /* bảng màu theo tuổi: mỗi cột một tuổi, mỗi hàng một tông xám, tông sáng ở trên */
  const hot = v => { const n = Math.max(...v.map(q => q[1].length)), peak = Math.max(...v.flatMap(q => q[1].map(top))); return `<span class="hot" style="grid-template-columns:repeat(${v.length},1fr)">${Array.from({ length: n }, (_, j) => v.map(q => `<i style="background:${lit(q[1][Math.min(n - 1 - j, q[1].length - 1)])}"></i>`).join('')).join('')}</span><span class="dim">ngang là tuổi, dọc là tông, sáng tới ${few(peak)}</span>`; };
  const band = v => { const on = v.map((b, i) => b ? i : -1).filter(i => i >= 0); return on.length ? `<span class="pres">${runs(on).map(([a, b]) => `<i style="left:${(a / N * 100).toFixed(2)}%;width:${((b - a + 1) / N * 100).toFixed(2)}%"></i>`).join('')}</span><span class="dim">ảnh ${runText(on.map(i => i + 1))}</span>` : '<span class="dim">không có hộp</span>'; };

  /* ---------- đường theo thời gian: mỗi số đo một khung riêng, không chồng hai thang ---------- */
  function line(xs, ys, name, unit = '') {
    const ok = ys.filter(num); if (!ok.length) return ''; const hi = Math.max(...ok), lo = Math.min(...ok);
    if (ok.length < 2 || hi === lo) return `<p class="const">${name}: ${ok.length ? few(hi) : 'không đo được'}${ok.length > 1 ? ', không đổi' : ''}</p>`;
    const a = Math.min(0, lo), x0 = xs[0], w = xs[xs.length - 1] - x0 || 1, X = i => ((xs[i] - x0) / w * 300).toFixed(1), Y = v => (70 - (v - a) / (hi - a) * 64).toFixed(1), seg = [[]];
    ys.forEach((v, i) => num(v) ? seg[seg.length - 1].push(`${X(i)},${Y(v)}`) : seg[seg.length - 1].length && seg.push([]));
    return `<figure class="gr" data-x="${xs.map(x => +(+x).toFixed(4)).join()}" data-y="${ys.map(v => num(v) ? +v.toFixed(5) : '').join()}" data-u="${esc(unit)}"><svg viewBox="0 0 300 74" preserveAspectRatio="none" role="img" aria-label="${esc(String(name).replace(/<[^>]+>/g, ''))}: thấp nhất ${few(lo)}, cao nhất ${few(hi)}"><line class="base" x1="0" x2="300" y1="${Y(Math.max(a, 0))}" y2="${Y(Math.max(a, 0))}"/>${seg.filter(s => s.length).map(s => s.length > 1 ? `<polyline points="${s.join(' ')}"/>` : `<polyline points="${s[0]} ${s[0]}" stroke-linecap="round"/>`).join('')}<line class="now" x1="-9" x2="-9" y1="0" y2="74"/></svg><figcaption>${name} <span class="dim">từ ${few(lo)} tới ${few(hi)}</span></figcaption></figure>`;
  }
  const series = v => Object.entries(v).filter(([, a]) => arr(a) && a.length >= 12 && a.every(x => x == null || num(x)) && a.some(num));
  function charts(v, p) {
    const s = series(v), t = s.find(([k]) => k === 't' || k === 'time'), n = Math.max(0, ...s.map(q => q[1].length)), end = p.includes('.space.curves') && at('d3.space.end');
    const xs = t ? t[1] : Array.from({ length: n }, (_, i) => end ? end * i / (n - 1) : i + 1), unit = t && k01(xs) ? ' tuổi' : t || end ? ' s' : '';
    return `<div class="multi">${s.filter(q => q !== t && q[1].length === xs.length).map(([k, a]) => line(xs, a, word(k, p), unit)).join('')}</div>`;
  }
  const k01 = xs => xs[0] === 0 && xs[xs.length - 1] === 1;

  function cell(v, k = '', p = '', d = 0) {
    if (none(v)) return '<span class="dim">không có</span>'; if (v === true) return 'có'; if (v === false) return 'không';
    if (num(v)) return `<span class="num">${few(v)}</span>`;
    if (str(v)) return v.startsWith('data:image') ? `<img class="pic" loading="lazy" src="${v}" alt="">` : HEX.test(v) ? swatch(v) : text(v);
    return arr(v) ? list(v, k, p, d) : dict(v, p, d);
  }
  function list(v, k, p, d) {
    if (isSpan(v, k)) return band(v);
    if (k === 'members' && v.every(q => pair(q) && arr(q[1]) && q[1].every(num))) return fold(v.map(([i, a]) => `<li>${esc(i)} <span class="dim">ảnh ${runText(a.map(x => x + 1))}</span></li>`), 5);
    if (v.every(c => str(c) && HEX.test(c))) return v.map(swatch).join(' ');
    if (isRamp(v)) return `${bar(v)}<span class="dim">${v.map(([t, c]) => `${few(t)}: ${c}`).join(', ')}</span>`;
    if (isHot(v) && v[0][1].length > 0 && arr(v[0][1][0])) return hot(v);
    if (isHdr(v)) return `${bar(v.map(([t, c]) => [t, lit(c)]))}<span class="dim">${v.map(([t, c]) => `${few(t)}: ${c.map(few).join(' ')}`).join(', ')}</span>`;
    if (isCurve(v)) return `${line(v.map(q => q[0]), v.map(q => q[1]), '')}<span class="dim">${(v.length > 9 ? fewKeys(v, 8) : v).map(([t, x]) => `${few(t)} → ${few(x)}`).join(', ')}</span>`;
    if (v.every(num)) return v.length <= 14 ? `<span class="num">${v.map(few).join(' · ')}</span>` : line(v.map((_, i) => i + 1), v, `${v.length} số`);
    if (v.every(q => q == null || num(q) || str(q))) { const s = v.filter(q => q != null).map(q => num(q) ? few(q) : link(q)); return v.every(q => String(q).length < 26) ? (s.length > 24 ? `${s.slice(0, 20).join(', ')}<details class="more"><summary>thêm ${s.length - 20}</summary>${s.slice(20).join(', ')}</details>` : s.join(', ')) : fold(s.map(q => `<li>${q}</li>`), 4); }
    if (v.every(q => pair(q) && (str(q[0]) || num(q[0])) && !obj(q[1]) && !(arr(q[1]) && q[1].some(arr)))) return dl(v.map(([a, b]) => [k === 'split' && D.rules[a] ? esc(D.rules[a][0]) : num(a) ? few(a) : esc(a), cell(b, '', p, d + 1)]));
    if (v.every(obj) && d < 3) return fold(v.map(q => `<li>${dict(q, p, d + 1)}</li>`), 3);
    return code(v);
  }
  function dict(v, p, d) {
    if (series(v).length > 1) return charts(v, p); if (d > 3) return code(v);
    const e = Object.entries(v).filter(([, x]) => !none(x)), row = q => dl(q.map(([k, x]) => [word(k, p), cell(x, k, p, d + 1)]));
    return e.length <= 9 || !d ? row(e) : `${row(e.slice(0, 6))}<details class="more"><summary>thêm ${e.length - 6} khóa</summary>${row(e.slice(6))}</details>`;
  }

  /* ---------- bảng: vài cột chính, bấm để mở mọi khóa còn lại của một dòng ---------- */
  function thumb(q) {
    if (!D.bbox) return ''; let i = -1, b = null; const u = [q.union, q.boxes].find(a => arr(a) && a.length === N && a.some(Boolean));
    if (arr(q.box) && q.box.length >= 4 && (num(q.image) || num(q.ref))) { i = (num(q.image) ? q.image : q.ref) - 1; b = q.box; }
    else if (u) { i = u.reduce((s, x, j) => x && (s < 0 || x[2] * x[3] > u[s][2] * u[s][3]) ? j : s, -1); b = u[i]; }
    else if (part$[q.id]) { const o = best(part$[q.id]); return job({ step: 'ref', t: o.t, crop: o.crop, w: 184, h: 116 }, 'crop'); }
    if (!b || i < 0 || i >= N) return ''; const m = Math.max(12, .35 * Math.max(b[2], b[3]));
    return job({ step: 'ref', t: RT[i], crop: fit([b[0] - m, b[1] - m, b[0] + b[2] + m, b[1] + b[3] + m], 1, 1.6), w: 184, h: 116 }, 'crop');
  }
  const own = (q, id, p) => { const g = part$[id], has = a => arr(a) && a.includes(id); return q.id === id || q.part === id || q.source === id || q.Part === id || q['Lấy từ'] === id || q.id === g.group && p !== 'bbox.tracks' || has(q.parts) || has(q.layers) || arr(q.uses) && q.uses.some(u => u.part === id) || /^creator\.spec\.layers$/.test(p) && partOf(q.id) === id || /tracks$|issues$/.test(p) && g.members.some(m => m[0] === q.id); };
  function table(p, rows, note = '') {
    const P = PATHS[p] || {}, keys = [...new Set(rows.flatMap(q => Object.keys(q)))].filter(k => !HIDE.has(`${p}.${k}`) && rows.some(q => !none(q[k])));
    const main = P.main ? P.main.filter(k => keys.includes(k)) : keys.length <= 7 ? keys : keys.slice(0, 6), rest = keys.filter(k => !main.includes(k)); ROWS[p] = { rows, rest, note };
    let q = rows.map((r, i) => [r, i]), only = ''; if (A.part) { const f = q.filter(([r]) => own(r, A.part, p)); if (f.length && f.length < q.length) { q = f; only = ` Đang lọc theo ${esc(A.part)}: ${f.length} trên ${big(rows.length)} dòng, bỏ chọn part để xem hết.`; } }
    const n = Math.min(q.length, SHOW[p] || P.first || 10), pic = q.slice(0, 40).some(([r]) => thumb(r)), chart = (P.chart || []).filter(k => rows.length > 11 && rows.some(r => num(r[k])));
    return `${note || only ? `<p class="dim">${note}${only}</p>` : ''}${chart.length ? `<div class="multi">${chart.map(k => line(rows.map((_, i) => i + 1), rows.map(r => r[k]), word(k, p))).join('')}</div>` : ''}<div class="scroll"><table class="rec"><thead><tr>${pic ? '<th>Trên ref</th>' : ''}${main.map(k => `<th>${word(k, p)}</th>`).join('')}${rest.length ? '<th></th>' : ''}</tr></thead><tbody>${q.slice(0, n).map(([r, i]) => { const m = rest.filter(k => !none(r[k])).length; return `<tr>${pic ? `<td>${thumb(r)}</td>` : ''}${main.map(k => `<td>${none(r[k]) ? '' : cell(r[k], k, p, 1)}</td>`).join('')}${rest.length ? `<td>${m ? `<button data-rec="${esc(p)}|${i}" aria-expanded="false">thêm ${m} mục</button>` : ''}</td>` : ''}</tr>`; }).join('')}</tbody></table></div>${q.length > n ? `<p>${n + 40 < q.length ? `<button data-rows="${esc(p)}|${n + 40}">Thêm 40 dòng</button> ` : ''}<button data-rows="${esc(p)}|${q.length}">Hiện hết ${big(q.length)} dòng</button></p>` : ''}`;
  }
  function gallery(v, p) { const info = p === 'creator.textures' ? at('creator.texinfo') || {} : {}, L = Object.entries(v), ids = A.part && p === 'creator.textures' ? new Set(layersOf(A.part).flatMap(l => Object.values(l.tex || {}))) : null, q = ids ? L.filter(([k]) => ids.has(k)) : L, n = SHOW[p] || 24; return `<div class="gal">${q.slice(0, n).map(([k, s]) => `<figure><img loading="lazy" src="${s}" alt="${esc(k)}"><figcaption>${esc(k)}${info[k] ? `<br><span class="dim">${esc([info[k].grid && `lưới ${info[k].grid}`, info[k].wrap, info[k].grey === false && 'còn màu'].filter(Boolean).join(', '))}</span>` : ''}</figcaption></figure>`).join('')}</div>${q.length > n ? `<p><button data-rows="${p}|${q.length}">Hiện hết ${q.length} ảnh</button></p>` : ''}`; }

  /* một khối dữ liệu, tự chọn cách hiện theo dạng của nó */
  function body(p, v) {
    const P = PATHS[p] || {}, each = o => Object.values(o);
    if (obj(v)) {
      const e = Object.fromEntries(Object.entries(v).filter(([k, x]) => !none(x) && !HIDE.has(`${p}.${k}`) && !PATHS[`${p}.${k}`])), q = each(e); if (!q.length) return '';
      if (q.every(x => str(x) && x.startsWith('data:image'))) return gallery(e, p);
      if (q.length > 1 && q.every(x => obj(x) && series(x).length > 1)) return Object.entries(e).filter(([k]) => !A.part || !e[part$[A.part].group] || k === part$[A.part].group).map(([k, x]) => `<h4>${esc(k)}${(D.groups.find(g => g.id === k) || {}).name ? ` ${esc(D.groups.find(g => g.id === k).name)}` : ''}</h4>${charts(x, p)}`).join('');
      if (q.length > 1 && q.every(obj)) return table(p, Object.entries(e).map(([id, x]) => ({ id, ...x })), P.s ? esc(P.s) : '');
      return cell(e, last(p), p, 0);
    }
    if (arr(v) && v.every(obj)) return table(p, v, P.s ? esc(P.s) : '');
    if (arr(v) && P.cols && v.every(arr)) return table(p, v.map(q => Object.fromEntries(P.cols.map((c, i) => [c, q[i]]))), P.s ? esc(P.s) : '');
    return cell(v, last(p), p, 0);
  }
  const size = v => arr(v) ? v.length : obj(v) && Object.values(v).every(obj) ? Object.keys(v).length : 0;
  const box = (p, name, n, html, note) => html ? `<div class="blk" data-blk="${esc(p)}"><h4>${name}${n > 1 ? ` <span class="dim num">${big(n)}</span>` : ''}</h4>${note ? `<p class="dim">${note}</p>` : ''}${html}</div>` : '';
  function block(p) {
    if (p[0] === '@') return MADE[p] ? MADE[p]() : ''; const v = at(p); if (none(v)) return '';
    const P = PATHS[p] || {}, html = body(p, v), inTable = /<table class="rec"/.test(html) && !series(v).length;
    return box(p, P.n ? esc(P.n) : word(last(p)), v && !num(v[0]) ? size(v) : 0, html, P.s && !inTable ? esc(P.s) : '');
  }

  /* ---------- hình dựng riêng cho vài mục ---------- */
  const seconds = i => SECS ? `${vi(RT[i], 2)} s` : '';
  const members = () => { const p = part$[A.part]; return p ? new Set(p.members.map(m => m[0])) : null; };
  const MADE = {
    '@images': () => { if (!N || !D.bbox) return ''; const n = Math.min(N, SHOW['@images'] || 18); return box('@images', 'Bộ ảnh', N, `<div class="gal wide$">${D.files.slice(0, n).map((f, i) => `<figure>${job({ step: 'ref', t: RT[i], crop: FULL, w: 320, h: Math.round(320 / AR) })}<figcaption><button class="lk" data-img="${i}">Ảnh ${i + 1}</button> ${seconds(i)}<br><span class="dim">${esc(f.split('/').pop())}: ${lifeList(null, i).length} vật${i ? `, ${lifeList('new', i).length} mới, ${lifeList('lost', i).length} vừa mất` : ''}</span></figcaption></figure>`).join('')}</div>${N > n ? `<p><button data-rows="@images|${N}">Hiện hết ${N} ảnh</button></p>` : ''}`); },
    '@counts': () => { if (!D.bbox || N < 3) return ''; const x = D.files.map((_, i) => i + 1), g = k => D.files.map((_, i) => lifeList(k, i).length); return box('@counts', 'Số vật ở từng ảnh', 0, `<div class="multi">${line(x, g(null), 'Đang có')}${line(x, g('new'), 'Mới hiện')}${line(x, g('lost'), 'Vừa mất')}</div>`, 'Ngang là số thứ tự ảnh.'); },
    '@lives': () => { if (!D.bbox || N < 2) return ''; return box('@lives', 'Đời của từng ID', D.tracks.length, `<div class="key">${['base', 'new', 'old', 'again'].filter(lifeHas).map(k => `<span><i class="dot" style="--c:${LIFE[k][2]}"></i>${LIFE[k][0]}</span>`).join('')}</div><div class="mxbox"><canvas class="mx" data-mx="tracks"></canvas></div>`, 'Mỗi hàng một ID, mỗi cột một ảnh. Rê chuột để đọc tên. Hàng đứt giữa chừng là chỗ dễ nối nhầm.'); },
    '@clocks': () => { if (!PARTS.length || N < 2) return ''; return box('@clocks', 'Đồng hồ của từng part', PARTS.length, '<div class="mxbox"><canvas class="mx" data-mx="parts"></canvas></div>', 'Mỗi hàng một part, mỗi cột một ảnh. Hai part sáng cùng lúc, tắt cùng lúc thì hỏi lại vì sao tách; một part đứt đoạn thì hỏi lại vì sao gộp.'); },
    '@eyes': () => { const e = Object.entries(BOOK.eyes || {}).map(([id, q]) => ({ id, note: q.note })); return e.length ? box('@eyes', 'Lời soát bằng mắt', e.length, table('@eyes', e)) : ''; },
    '@inserts': () => { const v = at('motion.plan.inserts'); return arr(v) && v.length > 1 ? box('@inserts', 'Số khung bù giữa hai ảnh liền nhau', 0, `${line(v.map((_, i) => i + 1), v, 'Khung bù')}<p class="dim">Ngang là cặp ảnh. ${N} ảnh ref cộng ${big(v.reduce((a, b) => a + b, 0))} khung bù.</p>`) : ''; },
    '@spans': () => { if (!V || !LAYERS.length) return '<p class="dim">Giờ của từng lớp chỉ vẽ được khi trang có bản dựng và trình duyệt chạy được WebGL.</p>'; const q = LAYERS.filter(l => !A.part || partOf(l.id) === A.part).map(l => [l, ...V.span(l)]).sort((a, b) => a[1] - b[1] || a[2] - b[2]); return box('@spans', 'Giờ sinh và giờ tắt của từng lớp', q.length, `<div class="key">${Object.entries(PHASE).map(([k, c]) => `<span><i class="dot" style="--c:${c}"></i>${k}</span>`).join('')}</div><div class="mxbox">${q.map(([l, a, b]) => { const x = toX(clamp(a, T0, T1)), y = toX(clamp(b, T0, T1)); return `<button class="lane" data-part="${partOf(l.id) || ''}" title="${esc(l.name)}"><span>${esc(l.id)}</span><s><i style="--c:${PHASE[l.phase] || '#999'};left:${x * 100}%;width:${Math.max(.6, (y - x) * 100)}%"></i></s><span class="dim num">${vi(a)} tới ${vi(b)} s</span></button>`; }).join('')}</div>`); }
  };
  function matrix(c) { // hàng là ID hoặc part, cột là ảnh
    const byPart = c.dataset.mx === 'parts', on = members(), first = b => b.findIndex(Boolean);
    const rows = (byPart ? PARTS.filter(p => (p.union || []).some(Boolean)).map(p => ({ id: p.id, name: p.name, b: p.union, c: () => hue(p), dim: A.part && A.part !== p.id })) : D.tracks.filter(t => t.boxes.some(Boolean)).map(t => ({ id: t.id, name: t.name, b: t.boxes, c: i => LIFE[lifeOf(t, i)][2], dim: on && !on.has(t.id) }))).sort((a, b) => first(a.b) - first(b.b));
    const rh = byPart || rows.length < 60 ? 13 : rows.length < 160 ? 7 : 4, gut = rh > 9 ? 58 : 0, w = Math.max(320, c.parentNode.clientWidth - 14), cw = (w - gut) / N, r = Math.min(2, devicePixelRatio || 1); c.width = w * r; c.height = rows.length * rh * r; c.style.height = rows.length * rh + 'px';
    const g = c.getContext('2d'); g.scale(r, r); g.font = '11px "Segoe UI",sans-serif'; g.textBaseline = 'middle';
    rows.forEach((q, y) => { g.globalAlpha = q.dim ? .22 : 1; if (gut) { g.fillStyle = '#b4b4b4'; g.fillText(q.id, 0, (y + .5) * rh, gut - 6); } q.b.forEach((b, i) => { if (!b) return; g.fillStyle = q.c(i); g.fillRect(gut + i * cw, y * rh + .5, Math.max(1, cw - (cw > 5 ? 1 : 0)), rh - 1); }); }); g.globalAlpha = 1;
    c.mx = { rows, rh, gut, cw };
  }

  /* ---------- lệnh đã chạy ---------- */
  const logsOf = q => Object.keys(LOG).filter(k => q.some(x => k === x || k.startsWith(x + '.')));
  function oneRun(r, q) {
    const say = esc((r.out || '').trimEnd()).replace(/^(\s*)((?:BAD|HỎNG|Dừng|error|LỖI)[^\n]*)/gm, '$1<b class="no">$2</b>').replace(/^(\s*)((?:ĐẠT|QUA)[^\n]*)/gm, '$1<b class="yes">$2</b>');
    return `<div class="run"><p class="runhead"><code>${esc(q.script)} ${esc((r.args || []).join(' '))}</code> <span class="dim">${when(r.at)}, chạy ${vi(r.sec, 1)} s${r.n > 1 ? `, lần thứ ${r.n}` : ''}</span>${r.code ? ' <b class="no">kết thúc báo còn lỗi</b>' : ''}</p>${say ? `<pre>${say}</pre>` : '<p class="dim">Lệnh này không in gì.</p>'}${r.err ? `<pre class="err">${esc(r.err.trimEnd())}</pre>` : ''}${(r.pics || []).length ? `<div class="shots">${r.pics.map(p => `<figure>${p.src ? `<img loading="lazy" src="${p.src}" alt="${esc(p.name)}" data-big tabindex="0">` : '<div class="blank" style="height:90px"></div>'}<figcaption>${esc(p.name)}${p.w ? ` <span class="dim">${p.w} × ${p.h} px</span>` : ''}${p.src ? '' : ' <span class="dim">không nhúng được, chạy lại lệnh để xem</span>'}</figcaption></figure>`).join('')}</div>${r.more ? `<p class="dim">Còn ${r.more} ảnh nữa trong thư mục tạm.</p>` : ''}` : ''}${(r.files || []).length ? `<p class="dim">Tệp ghi ra: ${r.files.map(f => `${esc(f.name)} (${mb(f.size)})`).join(', ')}</p>` : ''}</div>`;
  }
  const runsOf = keys => keys.map(k => { const q = LOG[k], [a, ...old] = q.runs; return a ? oneRun(a, q) + (old.length ? `<details class="old"><summary>${old.length} lần chạy trước, khác tham số</summary>${old.map(r => oneRun(r, q)).join('')}</details>` : '') : ''; }).join('');

  /* ---------- cổng ---------- */
  const gateState = k => { const g = GATES[k], m = MADEAT[k]; if (!(D.gated || []).includes(k)) return ['không có cổng', '']; if (!g || !('ok' in g)) return ['chưa đo', 'no']; if (m && g.rev !== m.rev) return ['đã sửa sau lần đo, phải đo lại', 'no']; const bad = g.bad.filter(q => !q.why).length, why = g.bad.length - bad; return g.ok ? [`qua, đo ${big(g.n)} chỗ${why ? `, ${why} chỗ nhận kèm lý do` : ''}`, 'yes'] : [`còn ${bad} lỗi trên ${big(g.n)} chỗ đo`, 'no']; };
  function gate(F) {
    const c = F.check, k = F.gate; if (!c) return ''; const g = k && GATES[k], [say, cls] = k ? gateState(k) : ['không có cổng', ''], logs = k ? Object.keys(LOG).filter(q => q === `${k}.gate`) : [];
    const rows = g && (g.bad || []).length ? g.bad.slice().sort((a, b) => !!a.why - !!b.why).map(q => ({ ...q, at: arr(q.at) ? runText(q.at.filter(num)) : q.at })) : [];
    return `<section class="st" data-stage="gate" id="st-gate"><div class="do"><h3><span class="no$">✓</span>Cổng kiểm</h3><p>${esc(c.what)}</p><h4>Ngưỡng</h4><p>${esc(c.limit)}</p><h4>Không bắt được</h4><p>${esc(c.blind)}</p><h4>Hỏng thì sửa</h4><p>${esc(c.fix)}</p>${k ? `<h4>Lệnh</h4><pre>vfx-pipeline-visualization/scripts/gate.py ${esc(k)} INPUT_DIR --save</pre>` : ''}</div><div class="got">${k ? `<p class="verdict ${cls}"><b>${say[0].toUpperCase() + say.slice(1)}</b>${g && g.at ? ` <span class="dim">đo lúc ${when(g.at)}</span>` : ''}</p>${g && g.note ? `<p class="late">${esc(g.note)}</p>` : ''}${rows.length ? box('@gate', 'Mọi chỗ cổng báo', rows.length, table('@gate', rows)) : g && g.ok ? '<p class="dim">Không chỗ nào bị báo.</p>' : ''}${runsOf(logs)}` : '<p class="dim">Bước này không có cổng đo. Xem kết quả lệnh so sánh ở mục trên.</p>'}</div></section>`;
  }

  /* ---------- một bước ---------- */
  const claimed = new Set(Object.values(FLOW).flatMap(f => logsOf(f.stages.flatMap(s => s.log || [])))), placed = new Set(Object.values(FLOW).flatMap(f => f.stages.flatMap(s => s.show || []))), HOLDER = {};
  STEPS.forEach(s => ((FLOW[s.id] || {}).key || []).forEach(k => HOLDER[k] = s.id)); // nhiều bước trên trang cùng đọc một khối thì phần còn lại nằm ở bước cuối
  function spare(id) { // dữ liệu và lệnh chưa mục nào nhận
    const out = []; for (const k of (FLOW[id].key || []).filter(k => HOLDER[k] === id)) { const walk = (o, p) => { for (const q of Object.keys(o || {})) { const path = `${p}.${q}`; if (HIDE.has(path) || placed.has(path) || placed.has(path.replace(/^motion\.space/, 'd3.space')) || none(o[q])) continue; if (DEEP.has(path)) walk(o[q], path); else out.push(path); } }; walk(raw(k), k); }
    return { data: out, logs: Object.keys(LOG).filter(q => HOLDER[q.split('.')[0]] === id && !claimed.has(q) && q !== `${q.split('.')[0]}.gate`) };
  }
  function stage(s, i) {
    const keys = logsOf(s.log || []), data = (s.show || []).map(block).join('');
    return `<section class="st" data-stage="${i}" id="st-${i}"><div class="do"><h3><span class="no$">${i + 1}</span>${esc(s.n)}</h3><p>${esc(s.do || '')}</p>${s.chain ? `<h4>Script tính thế nào</h4><ol class="chain">${s.chain.map(x => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}${s.ok ? `<h4>Xong khi</h4><p>${esc(s.ok)}</p>` : ''}${s.cmd ? `<h4>Lệnh</h4>${s.cmd.map(x => `<pre>${esc(x)}</pre>`).join('')}` : ''}</div><div class="got">${keys.length ? `<h4>Script in ra gì</h4>${runsOf(keys)}` : ''}${data}${!keys.length && s.cmd ? '<p class="dim">Chưa giữ được kết quả lệnh nào của mục này. Lệnh chưa chạy, hoặc đã chạy trước khi bộ skill biết giữ nhật ký. Chạy lại thì kết quả hiện ở đây.</p>' : !keys.length && !data ? '<p class="dim">Mục này chưa có dữ liệu.</p>' : ''}</div></section>`;
  }
  function facts(F) {
    const k = F.key[0], m = MADEAT[k], n = Object.keys(LOG).filter(q => F.key.includes(q.split('.')[0])).reduce((a, q) => a + LOG[q].runs.length, 0);
    const from = m && Object.entries(m.from || {}).map(([q, r]) => `${NAME[q] || q} ${MADEAT[q] && MADEAT[q].rev === r ? 'khớp' : '<b class="no">đã đổi sau đó</b>'}`).join(', '), [g, cls] = gateState(k);
    return dl([['Đọc', esc(F.reads)], ['Ghi ra', esc(F.out)], ['Skill', esc((D.skills || {})[k] || '')], ['Ghi lúc', m ? when(m.at) : ''], ['Làm từ', from || ''], ['Dữ liệu', (D.sizes || {})[k] ? F.key.map(q => mb(D.sizes[q] || 0)).join(', ') : ''], ['Cổng', (D.gated || []).includes(k) ? `<b class="${cls}">${esc(g)}</b>` : 'bước này không có cổng'], ['Lệnh đã giữ', n ? `${n} lần chạy` : 'chưa có, chỉ lệnh chạy từ khi có nhật ký mới được giữ']]);
  }
  function step(s) {
    const F = FLOW[s.id]; if (!F) return ''; const x = spare(s.id), more = x.data.length || x.logs.length, chip = (go, t, c = '') => `<button class="chip ${c}" data-go="${go}">${t}</button>`;
    return `<h2>${esc(s.name)}: quy trình, kết quả script, phân tích</h2><p class="dim">Mọi thứ bước này đã làm, theo đúng thứ tự chạy. Chọn một part ở trên thì các bảng chỉ còn dòng của part đó.</p>${facts(F)}<nav class="pipe" aria-label="Các mục của bước">${F.stages.map((q, i) => chip(i, `<b>${i + 1}</b> ${esc(q.n)}`)).join('')}${F.check && F.gate ? chip('gate', `<b>✓</b> Cổng kiểm: ${esc(gateState(F.gate)[0])}`, gateState(F.gate)[1]) : ''}${more ? chip('more', 'Dữ liệu khác') : ''}</nav>${F.stages.map(stage).join('')}${gate(F)}${more ? `<section class="st" data-stage="more" id="st-more"><div class="do"><h3>Dữ liệu khác bước này đã ghi</h3><p>Phần không thuộc riêng mục nào ở trên, giữ nguyên để tra.</p></div><div class="got">${x.data.map(block).join('')}${runsOf(x.logs)}</div></section>` : ''}`;
  }

  /* ---------- toàn quy trình ---------- */
  const sum = id => { try { return esc(made[id]()); } catch (e) { return ''; } }; // bước dựng cần WebGL mới đếm được
  function all() {
    const order = Object.keys(D.skills || {}), rows = order.map((k, i) => { const m = MADEAT[k], s = STEPS.filter(q => ((FLOW[q.id] || {}).key || []).includes(k)), F = s.length ? FLOW[s[s.length - 1].id] : {}, [g, cls] = gateState(k), n = Object.keys(LOG).filter(q => q.split('.')[0] === k).length, l = LATE[k];
      return `<tr><td class="num">${i + 1}</td><td>${s.length && m ? s.map(q => `<button class="lk" data-step="${q.id}">${esc(q.name)}</button>`).join(', ') : esc(s.map(q => q.name).join(', ') || NAME[k])}<br><span class="dim">${esc(D.skills[k])}</span></td><td>${esc(((D.reads || {})[k] || []).map(q => NAME[q]).join(', ') || 'ảnh ref, video')}</td><td>${esc(F.out || 'Vì sao từng part dựng như vậy.')}</td><td>${m ? `${s.map(q => q.ok ? sum(q.id) : '').filter(Boolean).join('; ') || 'có'}<br><span class="dim">${when(m.at)}, ${mb((D.sizes || {})[k] || 0)}</span>` : '<b class="no">chưa chạy</b>'}${l ? `<br><b class="no">${l.hard ? 'khóa' : 'cũ hơn'}: ${esc(l.text)}</b>` : ''}</td><td>${(D.gated || []).includes(k) && m ? `<b class="${cls}">${esc(g)}</b>` : '<span class="dim">không có cổng</span>'}</td><td class="num">${n || '<span class="dim">0</span>'}</td></tr>`; }).join('');
    const loose = Object.keys(LOG).filter(k => { const q = k.split('.')[0]; return q === 'story' || !MADEAT[q]; });
    return `<h2>Quy trình và dữ liệu của mọi bước</h2><p class="dim">Mỗi bước đọc kết quả bước trước. Bước sau chỉ ghi được khi cổng của bước nó đọc đã qua. Bấm tên bước để xem đủ quy trình, kết quả script và phân tích.</p><div class="scroll"><table class="rec"><thead><tr><th></th><th>Bước</th><th>Đọc</th><th>Để lại cho bước sau</th><th>Đang có</th><th>Cổng</th><th>Lệnh đã giữ</th></tr></thead><tbody>${rows}</tbody></table></div>${loose.length ? `<h3>Lệnh chạy cho cả quy trình, và lệnh của bước chưa ghi vào trang</h3>${runsOf(loose)}` : ''}`;
  }

  /* ---------- gắn vào trang ---------- */
  const html = id => step$[id] ? step(step$[id]) : all();
  const after = root => { fill(root); root.querySelectorAll('canvas[data-mx]').forEach(matrix); };
  const words = id => { const d = document.createElement('div'); d.innerHTML = html(id); d.querySelectorAll('.run,pre').forEach(e => e.remove()); return d.textContent; };
  const logged = id => { const q = FLOW[id].stages.filter(s => s.cmd); return [q.filter(s => logsOf(s.log || []).length).length, q.length]; };
  document.addEventListener('click', e => {
    const f = $('flow'); if (e.target.closest('[data-down]')) return f.scrollIntoView({ behavior: calm ? 'auto' : 'smooth' }); if (!f.contains(e.target)) return;
    if (e.target.closest('[data-img]') && $('stage').getBoundingClientRect().bottom < 120) $('strip').scrollIntoView();
    const rec = e.target.closest('[data-rec]'), more = e.target.closest('[data-rows]'), go = e.target.closest('[data-go]'), pic = e.target.closest('[data-big]');
    if (go) { const t = $('st-' + go.dataset.go); if (t) t.scrollIntoView({ behavior: calm ? 'auto' : 'smooth' }); }
    if (pic) pic.closest('figure').classList.toggle('big');
    if (more) { const [p, n] = more.dataset.rows.split('|'), b = more.closest('.blk'); SHOW[p] = +n; const d = document.createElement('div'); d.innerHTML = p === '@gate' ? box(p, 'Mọi chỗ cổng báo', ROWS[p].rows.length, table(p, ROWS[p].rows)) : block(p); if (b && d.firstElementChild) { const q = d.firstElementChild; b.replaceWith(q); after(q); } }
    if (rec) { const [p, i] = rec.dataset.rec.split('|'), tr = rec.closest('tr'), open = tr.nextElementSibling && tr.nextElementSibling.classList.contains('full'); rec.setAttribute('aria-expanded', !open); if (open) return tr.nextElementSibling.remove(); const { rows, rest } = ROWS[p], q = document.createElement('tr'); q.className = 'full'; q.innerHTML = `<td colspan="${tr.children.length}"><div class="cols">${rest.filter(k => !none(rows[i][k])).map(k => `<div><h4>${word(k, p)}</h4>${cell(rows[i][k], k, p, 1)}</div>`).join('')}</div></td>`; tr.after(q); fill(q); }
  });
  document.addEventListener('pointermove', e => {
    if (!e.target.closest) return; const g = e.target.closest('.gr'), m = e.target.closest('canvas.mx');
    if (g) { const x = g.dataset.x.split(',').map(Number), y = g.dataset.y.split(','), s = g.querySelector('svg'), r = s.getBoundingClientRect(), w = x[x.length - 1] - x[0] || 1, at = x[0] + clamp((e.clientX - r.left) / r.width, 0, 1) * w; let i = 0; x.forEach((q, j) => { if (Math.abs(q - at) < Math.abs(x[i] - at)) i = j; }); const px = (x[i] - x[0]) / w * 300, l = s.querySelector('.now'); l.setAttribute('x1', px); l.setAttribute('x2', px); return tip(e, `${few(x[i])}${esc(g.dataset.u)}: <b>${y[i] === '' ? 'không đo được' : few(+y[i])}</b>`); }
    if (m && m.mx) { const r = m.getBoundingClientRect(), q = m.mx.rows[Math.floor((e.clientY - r.top) / m.mx.rh)], i = Math.floor((e.clientX - r.left - m.mx.gut) / m.mx.cw); if (q) tip(e, `<b>${esc(q.id)}</b> ${esc(q.name)}${i >= 0 && i < N ? `<br>ảnh ${i + 1}: ${q.b[i] ? 'có' : 'không'}` : ''}`); }
  });
  return { html, after, words, logged };
})();
function flow() { // giữ nguyên chỗ đang đọc khi lọc theo part
  const f = $('flow'), read = [...f.querySelectorAll('[data-stage]')].find(e => e.getBoundingClientRect().bottom > 80), id = read && f.dataset.at === A.step && f.getBoundingClientRect().top < 0 ? read.id : null, y = id ? read.getBoundingClientRect().top : 0;
  f.innerHTML = DOSSIER.html(A.step); f.dataset.at = A.step; DOSSIER.after(f); if (id && $(id)) scrollBy({ top: $(id).getBoundingClientRect().top - y, behavior: 'instant' });
}
