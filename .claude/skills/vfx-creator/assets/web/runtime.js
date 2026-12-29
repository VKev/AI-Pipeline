/* VFX runtime cho WebGL2. Không phụ thuộc thư viện ngoài.
   Mọi trạng thái là hàm của thời gian t (giây, 0 = lúc chạm): tua, lùi, dừng ở đâu cũng ra đúng một hình.
   Mọi công thức shader viết bằng GLSL ngay trong tệp này: COMMON là hàm dùng chung, FS là từng họ. */
(function (root) {
'use strict';
/* ---------- toán ---------- */
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = a => Math.hypot(a[0], a[1], a[2]), norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix = (a, b, k) => a + (b - a) * k, clamp = (x, a, b) => x < a ? a : x > b ? b : x, RAD = Math.PI / 180;
function spin(v, k, a) { const c = Math.cos(a), s = Math.sin(a), x = cross(k, v), d = dot(k, v) * (1 - c); return [v[0] * c + x[0] * s + k[0] * d, v[1] * c + x[1] * s + k[1] * d, v[2] * c + x[2] * s + k[2] * d]; }
function mat(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; }
function camera(c, aspect) {
  const f = norm(sub(c.target, c.pos)), r = norm(cross(f, [0, 1, 0])), u = cross(r, f), n = .08, z = 200, k = 1 / Math.tan(c.vfov * RAD / 2), p = c.pos;
  const V = new Float32Array([r[0], u[0], -f[0], 0, r[1], u[1], -f[1], 0, r[2], u[2], -f[2], 0, -dot(r, p), -dot(u, p), dot(f, p), 1]);
  const P = new Float32Array([k / aspect, 0, 0, 0, 0, k, 0, 0, 0, 0, (z + n) / (n - z), -1, 0, 0, 2 * z * n / (n - z), 0]);
  return { pos: p, f, r, u, V, P, VP: mat(P, V), near: n, far: z, vfov: c.vfov };
}
/* ngẫu nhiên có hạt giống: cùng effect luôn ra cùng một hình */
function rng(s) { let h = 2166136261; for (const ch of s) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; }

/* ---------- curve ---------- */
function curves(lib) {
  const eq = new Map();
  function table(name) {
    if (eq.has(name)) return eq.get(name);
    const [id, band] = name.split('@'), c = lib[id];
    let v; if (id === 'linear') v = [0, 1]; else if (!c) throw Error('Không có curve ' + name); else v = c[band || 'median'];
    eq.set(name, v); return v;
  }
  const even = (v, u) => { const x = clamp(u, 0, 1) * (v.length - 1), i = Math.min(Math.floor(x), v.length - 2); return mix(v[i], v[i + 1], x - i); };
  const slopes = new WeakMap();
  function slope(k) { // độ dốc tại từng mốc, bậc ba đơn điệu: chuyển động không gãy khúc ở mốc và không vọt quá giá trị đã đặt
    let m = slopes.get(k); if (m) return m; const n = k.length, d = []; for (let i = 0; i < n - 1; i++) d.push((k[i + 1][1] - k[i][1]) / (k[i + 1][0] - k[i][0] || 1e-6));
    m = k.map((_, i) => { if (!i) return d[0]; if (i === n - 1) return d[n - 2]; const a = d[i - 1], b = d[i]; if (a * b <= 0) return 0; const h = k[i][0] - k[i - 1][0], g = k[i + 1][0] - k[i][0], w = 2 * g + h, v = g + 2 * h; return (w + v) / (w / a + v / b); }); slopes.set(k, m); return m;
  }
  function keys(k, u) {
    if (u <= k[0][0]) return k[0][1]; const n = k.length - 1; if (u >= k[n][0]) return k[n][1];
    let i = 0; while (u > k[i + 1][0]) i++; const a = k[i], b = k[i + 1], h = b[0] - a[0] || 1e-6, q = (u - a[0]) / h;
    if (Array.isArray(a[1])) return a[1].map((x, j) => mix(x, b[1][j], q)); if (n < 2) return mix(a[1], b[1], q);
    const m = slope(k), q2 = q * q, q3 = q2 * q; return a[1] * (2 * q3 - 3 * q2 + 1) + b[1] * (3 * q2 - 2 * q3) + h * (m[i] * (q3 - 2 * q2 + q) + m[i + 1] * (q3 - q2));
  }
  /* c: số | "tên" | "tên@p25" | [[tuổi, giá trị]...] | {c, k: nhân, add: cộng, from, to: chỉ chạy trong đoạn tuổi} */
  function at(c, u) {
    if (c == null) return 1; if (typeof c === 'number') return c;
    if (typeof c === 'string') return even(table(c), u); if (Array.isArray(c)) return keys(c, u);
    const a = c.from || 0, b = c.to == null ? 1 : c.to; return at(c.c, clamp((u - a) / (b - a), 0, 1)) * (c.k == null ? 1 : c.k) + (c.add || 0);
  }
  /* quãng đường chuẩn hóa: tích phân của curve tốc độ, 0 -> 1 */
  const tr = new Map();
  function travel(c, u) {
    const id = JSON.stringify(c); let s = tr.get(id);
    if (!s) { s = [0]; for (let i = 0; i < 512; i++) s.push(s[i] + at(c, (i + .5) / 512)); const e = s[512]; s = s.map(x => x / e); tr.set(id, s); }
    return even(s, u);
  }
  return { at, travel, table };
}

/* ---------- gió xoáy: một trường gió cho cả ống lốc ----------
   Cùng công thức với vfx-3d/scripts/cyclone.py. spec.winds: [{id, at, height, profile, keys, slow, eye, sway, calm, tilt, ref, dish}].
   Mọi mặt phễu (mesh "wind") và dải (point.gust) lấy góc quay, bán kính, độ cao ở đây nên không thứ gì quay ngược thứ bên cạnh. */
function whirl(q, C) {
  const K = q.keys, a = K[0][0], b = K[K.length - 1][0], h = 1 / 240, n = Math.ceil((b - a) / h) + 1, A = q.at, slow = q.slow == null ? .6 : q.slow, eye = q.eye == null ? .35 : q.eye, calm = q.calm || 0, sway = q.sway || 0, T0 = q.ref == null ? a : q.ref;
  const [deg, way] = q.tilt || [0, [0, 0, 1]], lean = deg * RAD, k = norm(cross([0, 1, 0], norm(way))), T = [], I = [0], col = j => K.map(x => [x[0], x[j]]), c1 = col(1), c2 = col(2), c3 = col(3);
  for (let i = 0; i < n; i++) { const s = a + i * h, x = [C.at(c1, s), C.at(c2, s), C.at(c3, s)]; T.push(x); if (i) I.push(I[i - 1] + h * .5 * RAD * (x[2] * Math.pow(x[0], -slow) + T[i - 1][2] * Math.pow(T[i - 1][0], -slow))); }
  const seat = s => { const x = clamp((s - a) / h, 0, n - 1 - 1e-6), i = Math.floor(x); return [i, x - i]; };
  const now = s => { const [i, f] = seat(s), x = T[i], y = T[i + 1]; return [mix(x[0], y[0], f), mix(x[1], y[1], f), mix(x[2], y[2], f)]; };
  const turned = (s, r) => { const [i, f] = seat(s); return Math.pow(Math.max(r, eye), -slow) * mix(I[i], I[i + 1], f); }; // góc đã quay (radian) của vòng có bán kính r trong ảnh ref
  const line = (P, f, c) => { if (f <= P[0][0]) return P[0][c]; let i = 0; while (i < P.length - 2 && f > P[i + 1][0]) i++; return P[i][c] + (P[i + 1][c] - P[i][c]) * (f - P[i][0]) / (P[i + 1][0] - P[i][0]); };
  /* một vòng ngang ở độ cao f: tâm và hai trục đã nghiêng, để tính cả vòng chỉ bằng phép cộng */
  function ring(f, s) {
    const x = now(s), g = clamp(f, 0, 1), sw = sway * Math.pow(g, .8) * (1 - calm * g * g) * Math.min(1, x[1]), w = 2 * Math.PI * (.75 * g - .4 * s), e = lean * Math.pow(Math.min(1.1, Math.max(0, f)), 2);
    return { c: [A[0] + sw * Math.sin(w), A[1] + q.height * x[1] * (f <= 1 ? f : 1 + .25 * (f - 1)), A[2] + .6 * sw * Math.cos(w)], x: e ? spin([1, 0, 0], k, e) : [1, 0, 0], z: e ? spin([0, 0, 1], k, e) : [0, 0, 1], s: x[0] };
  }
  const on = (R, r, w) => { const u = r * Math.sin(w), v = r * Math.cos(w); return [R.c[0] + R.x[0] * u + R.z[0] * v, R.c[1] + R.x[1] * u + R.z[1] * v, R.c[2] + R.x[2] * u + R.z[2] * v]; };
  /* mặt: "wall" là vách ngoài, "dish" là lòng miệng. Trả về [độ cao, bán kính] trong ảnh ref */
  const face = (kind, f) => kind === 'dish' ? [line(q.dish, f, 1), line(q.dish, f, 2)] : [f, line(q.profile, f, 1)];
  return { q, at0: A, T0, now, turned, ring, on, face, height: q.height };
}
/* dải bám gió. Ba số [đầu, thêm tới cuối, độ cong giữa] cho góc a (độ), bán kính r hoặc độ rời mặt off, độ cao y (m) hoặc vị trí trên mặt f.
   on: free | wall | dish | floor. tp: giây mà dải nằm đúng các số ấy. grip: ăn theo gió bao nhiêu. climb: leo (phần chiều cao mỗi giây). pull: bán kính nhân theo tuổi */
function gust(W, g, p, C) {
  const three = v => Array.isArray(v) ? [v[0], v[1] || 0, v[2] || 0] : [v || 0, 0, 0], at = (v, s) => v[0] + v[1] * s + v[2] * 4 * s * (1 - s), a = three(g.a), r = three(g.r), y = three(g.y), f = three(g.f), off = three(g.off), n = g.n || 26, kind = g.on || 'free', tp = g.tp == null ? W.T0 : g.tp, grip = g.grip == null ? 1 : g.grip;
  const mid = kind === 'wall' || kind === 'dish' ? W.face(kind, at(f, .5))[1] + at(off, .5) : at(r, .5), base = W.turned(tp, mid), low = g.low == null ? .02 : g.low;
  return t => {
    const rot = grip * (W.turned(t, mid) - base), up = (g.climb || 0) * (t - tp), k = g.pull ? C.at(g.pull, clamp((t - p.birth) / p.life, 0, 1)) : 1, P = [], S = []; let L = 0;
    for (let i = 0; i <= n; i++) {
      const s = i / n, w = at(a, s) * RAD + rot; let h, m; if (kind === 'wall' || kind === 'dish') { [h, m] = W.face(kind, at(f, s) + up); m += at(off, s); } else { h = at(y, s) / W.height + up; m = at(r, s); }
      let q; if (kind === 'floor') { const c = W.q.at, e = m * k * Math.pow(W.now(t)[0], g.widen == null ? .5 : g.widen); q = [c[0] + e * Math.sin(w), c[1] + at(y, s) * (g.tall ? C.at(g.tall, clamp((t - p.birth) / p.life, 0, 1)) : 1) + up * W.height, c[2] + e * Math.cos(w)]; }
      else { const R = W.ring(h, t); q = W.on(R, Math.max(.02, m * k * R.s), w); }
      if (q[1] < low) q[1] = low; if (i) L += len(sub(q, P[i - 1])); P.push(q); S.push(s);
    }
    return { P, S, L: L || 1e-6 };
  };
}

/* ---------- shader ---------- */
const COMMON = `
float SafePow(float x,float p){return x<=0.0?0.0:pow(max(x,1e-6),p);}
vec2 PanUV(vec2 uv,vec4 st,vec2 pan,float time){return uv*st.xy+st.zw+fract(pan*time);}
float SoftFade(float sceneEyeDepth,float pixelEyeDepth,float perMeter){return clamp((sceneEyeDepth-pixelEyeDepth)*perMeter,0.0,1.0);}
vec2 FlipUV(vec2 uv,vec2 grid,float frame){float i=clamp(floor(frame+1e-3),0.0,grid.x*grid.y-1.0);vec2 c=vec2(mod(i,grid.x),floor(i/grid.x));return vec2((uv.x+c.x)/grid.x,(uv.y+grid.y-1.0-c.y)/grid.y);}
vec3 Ramp3(float h,vec3 dark,vec3 mid,vec3 core){h=clamp(h,0.0,1.0);return h<0.5?mix(dark,mid,h*2.0):mix(mid,core,h*2.0-1.0);}
float ErosionShape(float m,float t,float dpx,vec2 p){float e=dpx-1.0;t=max(t,1e-3);float s=smoothstep(0.0,1.0,(t+e)/t);return mix(clamp(m+e,0.0,1.0),m*min(1.0,p.x<=0.0?(s>0.0?1.0:0.0):SafePow(s,p.x)),p.y);}
float ErosionEdge(float v,float dpy,vec2 p){float e=clamp((1.0+dpy-p.x)*p.y+v-dpy,0.0,1.0);return e*e;}
vec2 ErosionWarp(vec2 uv,float n,float k,float shift){vec2 scaled=0.5+(uv-0.5)*(1.0+k*(n-0.5));return mix(scaled,uv-vec2(0.0,k*n),shift);}
vec3 ToonBlastColour(vec3 n,vec3 nTS,vec3 L,float noise,float heat,vec3 smoke,vec3 warm,vec3 hot,float bandSharp){
  float l=dot(normalize(n*nTS+1e-5),L);float x=clamp(bandSharp*(noise*l-0.5+1.333*heat),0.0,1.0);x=x*x*(3.0-2.0*x);
  vec3 c=smoke*clamp(floor(10.0*l),0.5,1.0);c+=warm*step(0.2,x);c+=hot*step(0.5,x);return c;}
float ToonBlastClip(float noise,float alpha){return noise+1.333*alpha-0.8333;}
// loose: ô nhiễu lát nhiều lần mà không thấy lặp. Mặt phẳng chia tam giác, mỗi đỉnh đọc ô ở một chỗ lệch riêng, ba lần đọc trộn theo khoảng cách tới đỉnh; chia lại độ lệch chuẩn nên chỗ trộn không bị nhạt
vec2 Toss(vec2 v){return fract(sin(vec2(dot(v,vec2(127.1,311.7)),dot(v,vec2(269.5,183.3))))*437.58);}
vec4 Loose(sampler2D t,vec2 uv){vec2 gx=dFdx(uv),gy=dFdy(uv),s=vec2(uv.x-0.57735*uv.y,1.1547*uv.y)*1.3,b=floor(s),f=s-b;float k=1.0-f.x-f.y;bool up=k>0.0;
  vec3 w=up?vec3(k,f.y,f.x):vec3(-k,1.0-f.y,1.0-f.x);w=w*w*w;w/=w.x+w.y+w.z;vec2 p=up?b:b+1.0,q=up?b+vec2(0.0,1.0):b+vec2(1.0,0.0),r=up?b+vec2(1.0,0.0):b+vec2(0.0,1.0);
  return clamp(0.5+(textureGrad(t,uv+Toss(p),gx,gy)*w.x+textureGrad(t,uv+Toss(q),gx,gy)*w.y+textureGrad(t,uv+Toss(r),gx,gy)*w.z-0.5)/length(w),0.0,1.0);}
// curl: hướng chảy vuông góc với sườn dốc của nhiễu, nên chỉ xoáy, không chỗ nào dồn lại hay thưa ra. Đọc bản mờ của ô, vì vân nhỏ làm hình rách vụn. Dài tối đa 1
vec2 Whirl(sampler2D t,vec2 p){const float e=0.05;vec2 g=vec2(textureLod(t,p+vec2(0.0,e),4.0).r-textureLod(t,p-vec2(0.0,e),4.0).r,textureLod(t,p-vec2(e,0.0),4.0).r-textureLod(t,p+vec2(e,0.0),4.0).r)*4.0;return g/(1.0+length(g));}
`;
const VS = `#version 300 es
precision highp float;
layout(location=0) in vec3 aPos;layout(location=1) in vec2 aUV;layout(location=2) in vec3 aN;
layout(location=3) in vec4 iX;layout(location=4) in vec4 iY;layout(location=5) in vec4 iZ;
layout(location=6) in vec4 iDP;layout(location=7) in vec4 iHDR;layout(location=8) in vec4 iMix;
uniform mat4 uVP;uniform vec3 uCam,uFwd;uniform float uBias;
out vec2 vUV,vS;out vec3 vN,vW;out float vEye,vFa;out vec4 vDP,vHDR,vMix;
void main(){vFa=1.0-aN.x;vS=aN.yz;
  vec3 p=vec3(iX.w,iY.w,iZ.w),w=p+iX.xyz*aPos.x+iY.xyz*aPos.y+iZ.xyz*aPos.z;
  vec3 v=normalize(uCam-w);w+=v*uBias;                       // kéo lớp về phía camera mà không đổi bóng dáng nhiều
  vec3 a=iX.xyz,b=iY.xyz,c=iZ.xyz;
  vN=normalize(cross(b,c)*aN.x+cross(c,a)*aN.y+cross(a,b)*aN.z+1e-9);
  if(dot(cross(a,b),c)<0.0)vN=-vN;
  vUV=aUV;vW=w;vEye=dot(w-uCam,uFwd);vDP=iDP;vHDR=iHDR;vMix=iMix;gl_Position=uVP*vec4(w,1.0);
}`;
const FS = fam => `#version 300 es
precision highp float;
#define FAMILY_${fam}
in vec2 vUV,vS;in vec3 vN,vW;in float vEye;in vec4 vDP,vHDR,vMix;uniform float uUv;
out vec4 O;
uniform sampler2D tMain,tErode,tMask,tWarp,tDepth,tRamp,tFrom;
uniform vec4 uMainST,uErodeST,uMaskST,uWarpST,uPanWarpMain,uPanErodeMask,uScroll,uWarp,uErosion,uEdge,uGlow,uToon;
uniform vec2 uGrid,uProj;uniform float uRamp,uMaskPower,uSoft,uTime,uAlphaPower,uAlphaBias,uClipAlpha;
uniform vec3 uDark,uMid,uCore,uCam,uFire,uFirePos;uniform vec4 uCoreLight,uCoreHeat,uAsh;uniform vec2 uShade,uBands;uniform vec3 uCold[3],uRim;uniform float uTwo,uOpacity,uFade,uTone,uMorph,uBlend;uniform vec4 uFlow,uMelt,uMelt2,uEnds,uCap,uPaint;uniform vec4 uFres,uDusk;uniform vec2 uFront;uniform vec3 uFresCol;uniform vec3 uTint[2];in float vFa;uniform vec3 uRight;uniform float uLoose;uniform vec4 uCurl,uLit;uniform vec3 uLitDir;
#if defined(FAMILY_gradient)
uniform float uSoftEdge; // softEdge: mép mềm ra đúng độ đậm đã vẽ; tắt thì chỗ bán trong suốt của màu sáng bị cháy thành mảng đặc
uniform vec4 uSr[16],uSrG,uSrX; // uSrG: số đường, số mũ của nét, tầm và độ đậm của quầng. uSrX: tấm rộng mấy lần bán kính, biên độ, tần số, tốc độ rung
uniform vec4 uBlur,uHalo,uHaloCol;
uniform vec4 uHeart[8],uHeatK; // tâm và bán kính (m); bật, đoạn đầu giữ nóng, nâng ở tâm, hạ ở rìa
float HeatTone(float r,vec3 w,vec3 cam){if(uHeatK.x<0.5)return r;float d=1e3;for(int i=0;i<8;i++)if(uHeart[i].w>0.0){vec3 q=w-uHeart[i].xyz,e=normalize(w-cam);q-=dot(q,e)*e;d=min(d,length(q)/uHeart[i].w);}return clamp(r+uHeatK.z*(1.0-smoothstep(0.0,max(uHeatK.y,1e-3),d))-uHeatK.w*smoothstep(uHeatK.y,1.1,d),0.0,1.0);}
#endif
${COMMON}
${TONE}
// màu vẽ trên texture ra đúng màu ấy trên màn hình; uPaint.y đẩy riêng phần sáng lên HDR để bloom bắt được
// chỗ bán trong suốt: nghịch đảo tonemap theo phần màu thật sự góp vào (k*a), nếu không kênh lam bị đẩy gắt và mép ngả tím
vec3 PaintColour(vec3 k,float a){k=toLin(k);a=clamp(a,0.02,1.0);float l=dot(k,vec3(0.3,0.59,0.11));return vec3(inv1(k.r*a),inv1(k.g*a),inv1(k.b*a))/a*(1.0+uPaint.y*smoothstep(0.35,0.95,l));}
// texture xám: màu lấy ở dải màu theo độ xám và tuổi, rồi qua đúng phép trên để chỗ bán trong suốt không ngả tím
vec3 GreyColour(float r,float age,float warm,float a){float v=clamp(age,0.0,1.0)*0.484375+0.0078125;vec3 c=mix(texture(tRamp,vec2(r,v+0.5)).rgb,texture(tRamp,vec2(r,v)).rgb,clamp(warm,0.0,1.0));a=clamp(a,0.02,1.0);vec3 k=tone(c);float l=dot(k,vec3(0.3,0.59,0.11));return max(vec3(inv1(k.r*a),inv1(k.g*a),inv1(k.b*a))/a,c*step(0.86,k)*smoothstep(0.6,1.0,a))*(1.0+uPaint.y*smoothstep(0.35,0.95,l));}
// độ phủ của texture xám: ở A khi ảnh có alpha (uRamp 1), ở R khi ảnh trong kho chỉ có một kênh (uRamp 2)
float Cover(vec4 t){return uRamp>0.5&&uRamp<1.5?t.a:t.r;}
float eye(float d){return uProj.x/(d*2.0-1.0+uProj.y);}
vec4 Tear(vec2 uv){return uLoose>0.5?Loose(tErode,uv):texture(tErode,uv);}
// noise: hình là nhiễu cắt trong mask. Có hình ở chỗ nhiễu > 1 - mask*level, nhiễu trải đều 0..1 nên mask chính là xác suất có hình (đo bằng noisefit.py của vfx-texture).
// uNzA: số ô nhiễu theo u v, trôi ô/s. uNzB: ô uốn lặp mấy lần, trượt thêm ô/s. uNzC: uốn bao nhiêu, bề mềm mép, 1 là mỗi hạt một chỗ lấy nhiễu, bề sâu để đi hết dải màu (0 là tắt cả luật)
uniform vec4 uNzA,uNzB,uNzC;uniform float uBurn;
vec2 NoiseCut(vec2 p,float mask,float level){
  float m=clamp(mask*level,0.0,1.0);if(m<0.02)return vec2(0.0);p-=uNzA.zw*uTime;float sd=vMix.y*uNzC.z;vec2 w=p*uNzB.xy-fract(uNzB.zw*uTime)+sd*vec2(1.7,0.6);
  vec2 b=(vec2(textureLod(tWarp,w,1.0).r,textureLod(tWarp,w+vec2(0.37,0.71),1.0).r)-0.5)*uNzC.x;float d=textureLod(tErode,p*uNzA.xy+sd*vec2(1.0,0.37)+b,0.0).r-(1.0-m);
  float aa=max(uNzC.y,fwidth(d)*0.75);return vec2(smoothstep(-aa*0.5,aa*0.5,d)*smoothstep(0.05,0.12,m),clamp(d/uNzC.w,0.0,1.0));}
// cut + colour: hai nhiễu làm hai việc. tErode cắt lỗ ở một ngưỡng (uNzE.x), mép lỗ có nét sáng bề rộng tính theo khoảng cách thật; tMask tô màu (chỗ sáng, chỗ sẫm) và trôi theo nhịp riêng; tMain là mặt nạ giữ dáng, bị ô uốn bẻ. Mép của mặt nạ không có nét sáng
// uNzT: ô nhiễu màu lặp mấy lần, trôi mấy lần ô/s. uNzD: độ gắt của màu, tông giữa, bề nét mép (phần chiều v), mặt nạ bị bẻ bao xa (phần chiều v). uNzE: ngưỡng cắt (0 là tắt chế độ này), bề mềm của mặt nạ, tông của nét mép, uốn theo v
uniform vec4 uNzT,uNzD,uNzE,uNzM,uNzF; // uNzF: mép mềm theo độ sáng. x: tông cao nhất ngay ở mép ngoài, y: tăng thêm bao nhiêu khi vào hẳn trong mặt nạ (0 là tắt, mép cứng mọi nơi), z: nét kem mềm thêm về phía lỗ (phần chiều v), w: quầng sáng theo chỗ nóng (0..1)
// uNzM: mặt nạ lặp mấy lần, trôi mấy lần ô/s
vec2 NoiseCutColour(vec2 p,float level,float fade){
  float sd=vMix.y*uNzC.z;vec2 q=p+sd*vec2(1.7,0.6),w=q*uNzB.xy+fract(uNzB.zw*uTime);vec2 b=vec2(textureLod(tWarp,w,0.0).r,textureLod(tWarp,w+vec2(0.37,0.71),0.0).r)-0.5;
  vec2 k=q+b*vec2(uNzC.x,uNzE.w);float a=textureLod(tErode,k*uNzA.xy-fract(uNzA.zw*uNzA.xy*uTime),0.0).r,c=textureLod(tMask,k*uNzT.xy-fract(uNzT.zw*uNzT.xy*uTime)+sd*0.37,0.0).r;
  vec2 mu=vec2(p.x*uNzM.x-fract(uNzM.z*uNzM.x*uTime),clamp(p.y*uNzM.y+b.y*uNzD.w,0.004,0.996));vec4 mt=textureLod(tMain,mu,0.0);float m=(uRamp>1.5?mt.r:mt.a)-0.5+(level-1.0)*0.5;
  float x=a-uNzE.x-(1.0-fade)*(1.0-uNzE.x),g=max(length(vec2(dFdx(x),dFdy(x))),1e-4),px=length(vec2(dFdx(p.y),dFdy(p.y))),far=x/g;
  float dv=uNzC.y<0.0?-x*uNzC.y:far*px;if(uNzC.y<0.0)far=dv/max(px,1e-5);           // uNzC.y âm: ô cắt là trường khoảng cách, một đơn vị xám bằng mấy phần chiều v
  float dvo=uNzC.y<0.0?-(x)*uNzC.y:0.0,cov=(uNzF.z>0.0?smoothstep(-uNzF.z,max(uNzF.z*0.35,0.5*px),dvo):clamp(far+0.5,0.0,1.0))*smoothstep(0.0,max(uNzE.y,fwidth(m)),m),lw=max(uNzD.z,1.6*px),line=max(1.0-smoothstep(lw*0.55,lw*1.25,dv),0.62*exp(-dv*dv/(lw*lw*5.0)));
  float to=clamp((c-0.5)*uNzD.x+uNzD.y,0.0,1.0);if(uNzF.y>0.0)to=min(to,uNzF.x+uNzF.y*clamp((m)*2.0,0.0,1.0)); // chỗ nóng nguội dần khi ra tới mép ngoài: mép sáng thì mềm, mép sẫm thì cứng
  return vec2(cov,max(to,line*uNzE.z*(uNzF.y>0.0?smoothstep(0.0,0.35,m):1.0)));}
// quầng của lửa: đọc mặt nạ và nhiễu màu ở mức nhòe, chỗ nóng tỏa mạnh, chỗ sẫm gần như không
float NoiseGlow(vec2 p,float hr){vec2 mu=vec2(p.x*uNzM.x-fract(uNzM.z*uNzM.x*uTime),clamp(p.y*uNzM.y,0.004,0.996)),q=p*uNzT.xy-fract(uNzT.zw*uNzT.xy*uTime);float a=0.0,h=0.0,w=0.0;
  for(int i=0;i<13;i++){float r=sqrt((float(i)+0.5)/13.0),an=float(i)*2.39996,g=exp(-1.6*r*r);vec2 d=vec2(cos(an)*0.31,sin(an))*r*hr,m2=mu+d;float in_=step(0.0,m2.y)*step(m2.y,1.0);vec4 mt=textureLod(tMain,vec2(m2.x,clamp(m2.y,0.004,0.996)),3.0);float mk=smoothstep(0.35,0.65,uRamp>1.5?mt.r:mt.a)*in_;a+=mk*g;h+=mk*g*textureLod(tMask,q+d,3.0).r;w+=g;}
  return clamp((a*(1.0-uNzF.w)+h*uNzF.w*2.2)/w,0.0,1.0)*smoothstep(0.0,0.12,p.y)*smoothstep(0.0,0.12,1.0-p.y);}
#if defined(FAMILY_simple) || defined(FAMILY_energy)
// texture chỉ giữ hình; nhòe và quầng tính ở đây. uBlur: mức nhòe, thêm ở đuôi, vệt dọc, cỡ tấm nới ra. uHalo: tầm loang, độ đậm. Bán kính tính theo bề cao ô ảnh
uniform vec4 uBlur,uHalo,uHaloCol,uTear;uniform float uTube,uBand;uniform vec2 uHalf;uniform vec3 uAxP,uAxD;
vec4 CellTap(vec2 c,float lod,bool grid,bool wrap){float in_=step(0.0,c.y)*step(c.y,1.0)*(wrap?1.0:step(0.0,c.x)*step(c.x,1.0));vec2 q=vec2(wrap?c.x:clamp(c.x,0.004,0.996),clamp(c.y,0.004,0.996));vec4 t=textureLod(tMain,grid?FlipUV(q,uGrid,vMix.x):q,lod);if(uRamp>1.5)t.a=t.r;t.a*=in_;return t;}
vec4 BlurCell(vec2 c,vec2 rad,bool grid,bool wrap){
  vec2 px=vec2(textureSize(tMain,0))/uGrid;float lod=clamp(log2(max(1.0,max(rad.x*px.x,rad.y*px.y)*0.5)),0.0,5.5),w=0.0;vec4 s=vec4(0.0);
  for(int i=0;i<13;i++){float r=sqrt((float(i)+0.5)/13.0),a=float(i)*2.39996,g=exp(-2.0*r*r);vec4 t=CellTap(c+vec2(cos(a),sin(a))*r*rad,lod,grid,wrap);s+=vec4(t.rgb*t.a,t.a)*g;w+=g;}
  return vec4(s.rgb/max(s.a,1e-4),s.a/w);}
vec4 PaintTap(vec2 c,float extra,float k,bool grid,bool wrap,out float halo){
  vec2 px=vec2(textureSize(tMain,0))/uGrid;float ar=px.y/px.x,b=uBlur.x*k+extra;vec2 rad=vec2(b*ar+uBlur.z,b);
  vec4 t=CellTap(c,0.0,grid,wrap);t=texture(tMain,grid?FlipUV(clamp(c,0.004,0.996),uGrid,vMix.x):c);if(uRamp>1.5)t.a=t.r;t.a*=step(0.0,c.y)*step(c.y,1.0)*(wrap?1.0:step(0.0,c.x)*step(c.x,1.0));
  if(max(b,uBlur.z)>0.0005){vec4 q=BlurCell(c,rad,grid,wrap);float m=smoothstep(0.0,0.012,max(b,uBlur.z));t=vec4(mix(t.rgb*t.a,q.rgb*q.a,m)/max(mix(t.a,q.a,m),1e-4),mix(t.a,q.a,m));}
  halo=uHalo.y>0.0?BlurCell(c,vec2(uHalo.x*ar,uHalo.x),grid,wrap).a*uHalo.y:0.0;return t;}
#endif
#if defined(FAMILY_water)
// uBody: tầm trường khoảng cách (m), độ đặc của màng, bề mềm mép (m), độ tương phản sợi. uWave: cỡ gợn (m), gợn dọc (m), gợn ngang (m), lớp sợi hai chạy nhanh gấp mấy
// uTile: một ô sợi dài, rộng (m), một ô bọt dài, rộng (m). uWear: giây mọc, giây tan, mòn từ mép (m), sợi ăn sâu (m). uLip: viền sáng rộng (m), độ sáng, giây từ lúc nước tới đến lúc nóng trắng, độ bọt
// uBack: khúc xạ lệch mấy px, bao nhiêu phần nền qua nước, cuối đường loãng dần từ chỗ nào tới chỗ nào (phần đường, 0 là tắt). uAura: quầng loang ra ngoài (m), độ đậm, loang vào lòng (m), đỉnh sóng cách mép ngoài tấm (m)
// uLamp: màu ánh sáng khúc nước vừa bị quét hắt ra quanh nó, uLampT: giây nguội còn 1/e, phần còn lại lúc nguội, tông sáng từ đâu mới phát, 1 khi đang vẽ lượt đèn. Lượt đèn vẽ vào ảnh riêng, làm nhòe rồi mới cộng vào cảnh: thân nước giữ nguyên màu và vân, quầng tròn đều theo màn hình
// uVeil: màng trong dần từ, tới (m tính từ đỉnh sóng), còn đặc bao nhiêu, mép trong rách sâu thêm mấy lần
// uClip: mask cắt. Giây từ lúc nước tới đến lúc lỗ đầu tiên mở, lỗ cuối mở trễ hơn mấy giây, nửa bề dây nước còn giữa hai lỗ (m), màng mỏng còn lại trong lỗ (0 thủng hẳn)
// uCut: một ô mask dài, rộng (m), chạy nhanh bằng mấy phần sợi, giây một lỗ mở hết. uRelief: bóng nổi theo sợi, theo mép dòng, đốm bóng, bề lấy mẫu (m)
uniform sampler2D tFoam,tBack,tClip;uniform vec4 uBody,uWave,uTile,uWear,uLip,uBack,uAura,uVeil,uClip,uCut,uRelief;uniform vec3 uLamp;uniform vec4 uLampT;uniform vec2 uTrace;uniform vec3 uBackCol,uAuraCol; // uTrace: khuôn kéo thẳng từ ref đậm nhạt gấp mấy lần, trượt mấy mét giữa hai khung ref
#endif
#if defined(FAMILY_splash)
// uBody: tầm trường khoảng cách trong ô, độ đặc giữa mảng, bề mềm mép, độ tương phản. uWave: nhiễu méo (phần ô), mòn thêm lúc già, bề viền, độ trắng viền. uTile: cỡ nhiễu dọc, ngang, tốc độ trôi. uBack: khúc xạ px, phần nền qua nước
uniform sampler2D tBack;uniform vec4 uBody,uWave,uTile,uBack,uAura;uniform vec3 uBackCol,uAuraCol;uniform vec2 uDrift; // uDrift: kênh G B là hướng trôi tới bước sau, trọn thang bằng mấy phần ô (0 là tắt); sợi rời nhau thì mảnh dần trong tầm bao nhiêu. uBack.z: mòn đều từ mép (1) hay ăn theo sợi (0). uAura: quầng loang ra (cùng đơn vị với uBody.x), độ đậm, dồn về gốc tấm bao nhiêu, gốc trong hơn bao nhiêu
#endif
void main(){
  float soft=1.0;
#if !defined(FAMILY_toon) && !defined(FAMILY_solid)
  if(uSoft>0.0){soft=SoftFade(eye(texelFetch(tDepth,ivec2(gl_FragCoord.xy),0).r),vEye,uSoft);}
  soft*=smoothstep(0.35,1.5,distance(vW,uCam));               // sát camera thì mờ: dải và tấm to không bị cắt ngang thành mép thẳng
#endif
  vec4 dp=vDP,hdr=vHDR;
  bool grid=uGrid.x*uGrid.y>1.5;
#if defined(FAMILY_erosion)
  float n=texture(tWarp,PanUV(vUV,uWarpST,uPanWarpMain.xy,uTime)).r;
  float k=mix(dp.w,uWarp.x,uWarp.y);
  vec2 mainUV=PanUV(vUV,uMainST,uPanWarpMain.zw,uTime)+dp.z*uScroll.xy;
  mainUV=ErosionWarp(mainUV,n,k,uWarp.z);
  if(grid)mainUV=FlipUV(clamp(mainUV,0.004,0.996),uGrid,vMix.x);
  vec2 erodeUV=PanUV(uErosion.w>0.5?vUV.yx:vUV,uErodeST,uPanErodeMask.xy,uTime)-vec2(0.0,k*n*uWarp.z)+vec2(vMix.y*uErosion.z,vMix.y*1.7*uErosion.z);
  vec4 mt=texture(tMain,mainUV);float m=Cover(mt),e=Tear(erodeUV).r,a=texture(tMask,PanUV(vUV,uMaskST,uPanErodeMask.zw,uTime)).r;
  float shape=ErosionShape(m,e,dp.x,uErosion.xy),edge=ErosionEdge(vUV.y,dp.y,uEdge.xy);
  float face=clamp(1.0-(gl_FrontFacing?uEdge.z:uEdge.w),0.0,1.0);
  vec3 rgb=hdr.rgb*SafePow(edge*shape,uGlow.x)*uGlow.y*face;
  O=vec4(rgb,clamp(SafePow(a,uMaskPower)*shape*face*hdr.a*soft,0.0,1.0));
  if(uRamp>0.5)O.rgb=GreyColour(mt.r,vMix.w,vMix.z,O.a)*edge*uGlow.y*face*hdr.rgb;
#elif defined(FAMILY_simple)
  vec4 T0=vec4(0.0);float halo=0.0;bool fx=uBlur.x+uBlur.y+uBlur.z+uHalo.y>0.0;
  if(uHalo.z>0.0){float q=length(vUV-0.5)*2.0,m;if(uHaloCol.w>0.0){float z=uHaloCol.w,e1=exp(-uHalo.z*(sqrt(1.0+z*z)-z));m=(exp(-uHalo.z*(sqrt(q*q+z*z)-z))-e1)/(1.0-e1);}else m=(exp(-q*q*uHalo.z)-exp(-uHalo.z))/(1.0-exp(-uHalo.z));m=max(m,0.0)*(1.0+0.05*(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-0.5));O=vec4(hdr.rgb,clamp(m*hdr.a,0.0,1.0)*soft);if(O.a<=0.0005)discard;return;}
  if(fx)T0=PaintTap((vUV-0.5)*vec2(uHalo.w,uBlur.w)+0.5,0.0,dp.w,grid,false,halo);else T0=texture(tMain,grid?FlipUV(clamp(vUV,0.004,0.996),uGrid,vMix.x):vUV*uMainST.xy+uMainST.zw);float r=T0.r;if(uRamp>1.5&&!fx)T0.a=r;
  if(uPaint.x>0.5||uRamp>0.5){vec3 kc=uRamp>0.5?GreyColour(T0.r,vMix.w,vMix.z,T0.a*hdr.a):PaintColour(T0.rgb,T0.a*hdr.a)*mix(uTint[0],uTint[1],clamp(vMix.z,0.0,1.0));float ka=clamp(SafePow(T0.a,uAlphaPower)+uAlphaBias,0.0,1.0),ha=clamp(halo,0.0,1.0)*(1.0-ka);O=vec4((kc*ka+uHaloCol.rgb*ha)/max(ka+ha,1e-4)*hdr.rgb,clamp((ka+ha)*hdr.a,0.0,1.0)*soft);if(O.a<=0.0005)discard;return;}
  O=vec4(hdr.rgb*r,clamp((SafePow(r,uAlphaPower)+uAlphaBias)*hdr.a,0.0,1.0)*soft);
#elif defined(FAMILY_flipbook)
  float nz=texture(tWarp,PanUV(vUV,uWarpST,uPanWarpMain.xy,uTime)).r;
  vec2 uv=clamp(vUV+(nz-0.5)*uWarp.x,0.004,0.996);
  vec4 mt=texture(tMain,FlipUV(uv,uGrid,vMix.x));float r=Cover(mt);
  O=vec4(hdr.rgb*uGlow.y*SafePow(r,max(uGlow.x-1.0,0.0001)),clamp(SafePow(r,uAlphaPower)*hdr.a,0.0,1.0)*soft);
  if(uRamp>0.5)O.rgb=GreyColour(mt.r,vMix.w,vMix.z,O.a)*uGlow.y*hdr.rgb;
#elif defined(FAMILY_gradient)
  if(uSrG.x<-0.5){                                           // rays: vầng sáng bung ra ngoài vòng, chia thành tia bằng tổng sin theo góc, đổi chậm theo giờ; mép tia mềm hoàn toàn
    vec2 q=(vUV-0.5)*2.0*uSrX.x;q.y=-q.y;float rd=length(q),th=atan(q.y,q.x)-uTime*uSrX.w+vMix.y*6.2832,t=uTime+vMix.y*31.0;
    float I=uSrG.y*exp(-max(rd-1.0,0.0)/uSrG.z),W=max(rd-1.0,0.0);
    for(int i=0;i<10;i++){float n=float(i),h1=fract(sin(n*12.9898+vMix.y*78.2)*43758.5),h2=fract(h1*91.7+0.13),h3=fract(h2*57.3+0.71),c=t*(1.1+0.8*h2)+h3,ep=floor(c),pu=sin(3.1416*fract(c)),an=6.2832*fract(h1+ep*0.381)+0.25*(fract(c)-0.5),L=0.45+1.15*h3*h3+0.35*fract(ep*0.71+h2),lg=clamp(1.0-W/L,0.0,1.0);
      float al=cos(th-an)*rd,dp_=abs(sin(th-an))*rd,w=uSrG.w*(0.6+0.8*h2)*(0.25+0.75*lg);if(al>0.0)I+=pu*pu*(0.35+0.65*h2)*lg*lg*exp(-dp_*dp_/(w*w))*uSrX.y;}  // mỗi tia vót nhọn về phía ngoài: bề ngang nhỏ dần theo chiều dài, không xòe theo góc
    I*=smoothstep(0.62,1.02,rd)*smoothstep(1.0,0.7,rd/uSrX.x);O=vec4(hdr.rgb,clamp(I*hdr.a,0.0,1.0)*uOpacity*soft);if(O.a<=0.0008)discard;return;}
  if(uSrG.x>0.5){                                            // rings: dpx là độ sáng, dpy là ngưỡng (nét yếu tắt trước, nét mạnh mảnh lại), dpz là độ đứt đoạn
    vec2 q=(vUV-0.5)*2.0*uSrX.x;q.y=-q.y;float rd=length(q),th=atan(q.y,q.x),E=0.0;vec4 h1=vec4(cos(th),sin(th),cos(2.0*th),sin(2.0*th)),h2=vec4(cos(3.0*th),sin(3.0*th),0.0,0.0);
    for(int i=0;i<4;i++){if(float(i)>=uSrG.x)break;vec4 a=uSr[i*4],b=uSr[i*4+1],c=uSr[i*4+2],d=uSr[i*4+3];
      float ri=a.x+dot(vec4(a.yzw,b.x),h1)+dot(b.yz,h2.xy)+uSrX.y*sin(th*uSrX.z+float(i)*2.1+uTime*uSrX.w),g=exp(clamp(c.x+dot(vec4(c.yzw,d.x),h1),-6.0,2.5)),ds=abs(rd-ri);
      float nb=0.5+0.5*sin(th*2.0+0.94+float(i)*1.9)+0.12*sin(th*7.0-float(i)*2.3);g=mix(g,(i==0?1.5:0.8)*smoothstep(0.62,1.0,nb),clamp(dp.z,0.0,1.0));
      E+=g*(pow(d.y/(ds+d.y),uSrG.y)+uSrG.w*exp(-ds/uSrG.z));}
    E=max(E*dp.x-dp.y,0.0)*smoothstep(1.0,0.86,rd/uSrX.x);float lt=1.0-exp(-E),kd=1.0-pow(1.0-min(E/0.6,1.0),1.5),ka=(pow(0.18+0.82*kd,2.2)-0.023)/0.977;ka*=hdr.a*uOpacity*soft;if(ka<=0.0015)discard;O=vec4(GreyColour(lt,vMix.w,vMix.z,ka)*hdr.rgb,ka);return;}
  vec2 gUV=uHalo.y>0.0?(vUV-0.5)*vec2(uHalo.w,uBlur.w)+0.5:vUV; // halo: tấm nới ra cho quầng, hình vẽ giữ nguyên cỡ
  // vỏ trong: uFres (từ, tới, độ đục, lệch theo nét vẽ) làm băng dày lên ở rìa bóng dáng; uDusk là màng tối ở phía khuất sáng. Cả hai nằm dưới nét vẽ
  vec2 uv=PanUV(gUV,uMainST,uPanWarpMain.zw,uTime)+dp.z*uScroll.xy;
  float nz=texture(tWarp,PanUV(gUV,uWarpST,uPanWarpMain.xy,uTime)).r;uv=ErosionWarp(uv,nz,mix(dp.w,uWarp.x,uWarp.y),uWarp.z);
  if(uRamp>0.5){                                             // ruột cụm cuộn quanh tâm (dp.y), mép gợn theo nhiễu trôi: khối sống thay vì tấm ảnh phóng to
    vec2 c=gUV-0.5;float th=dp.y*(1.0-smoothstep(0.1,0.92,length(c)*2.0)),cs=cos(th),sn=sin(th);c=vec2(c.x*cs-c.y*sn,c.x*sn+c.y*cs);
    float ft=uFlow.w>0.0?floor(uTime*uFlow.w)/uFlow.w:uTime;vec2 nq=gUV*uFlow.y+vMix.y*7.0;
    uv=c+0.5+(vec2(texture(tWarp,nq+vec2(0.13,-1.0)*uFlow.z*ft).r,texture(tWarp,nq.yx*1.13+vec2(-0.7,0.31)*uFlow.z*ft+0.37).r)-0.5)*uFlow.x;
  }
  vec2 run=uMorph>0.5?vec2(0.0):vec2(dp.z);if(uRamp>0.5&&!grid)uv=uv*uMainST.xy+uMainST.zw+fract(uPanWarpMain.zw*uTime)+run*uScroll.xy; // dp.z: nét chạy dọc dải; scroll.zw: lỗ tan chạy cùng nét
  vec2 cell=clamp(uv,0.004,0.996);if(grid)uv=FlipUV(cell,uGrid,vMix.x);
  vec4 px=texture(tMain,uv);
  if(uBlend>0.5&&grid){float f0=floor(vMix.x+0.002);px=mix(texture(tMain,FlipUV(cell,uGrid,f0+0.5)),texture(tMain,FlipUV(cell,uGrid,min(f0+1.0,uBlend)+0.5)),smoothstep(0.0,1.0,max(0.0,vMix.x-f0)));} // hai ô liền nhau tan vào nhau, không nhảy hình. Số ô bị nội suy thành 4,9999995: phải chốt ô trước khi cộng 1, nếu không sẽ lòi ô đầu của họ kế tiếp
  if(uMorph>0.5&&dp.w<0.999){                                 // biến hình: hai dáng vẽ trộn như trường khoảng cách, mép đi từ dáng cũ sang dáng mới
    float k=smoothstep(0.0,1.0,dp.w),lod=3.6*4.0*k*(1.0-k);vec2 u0=FlipUV(cell,uGrid,dp.z);
    vec4 a=texture(tFrom,u0);float s0=textureLod(tFrom,u0,lod).a,s1=textureLod(tMain,uv,lod).a,s=mix(s0,s1,k),w=clamp(fwidth(s),0.02,0.25);
    float w0=a.a*(1.0-k)+1e-4,w1=px.a*k+1e-4;px=vec4(mix(a.r,px.r,w1/(w0+w1)),0.0,0.0,smoothstep(0.5-w,0.5+w,s));px.a=mix(px.a,mix(a.a,texture(tMain,uv).a,k),1.0-smoothstep(0.0,0.12,k*(1.0-k)*4.0));
  }
  if(uCurl.x>0.0&&uMorph<0.5){                               // curl: hình trôi theo xoáy, hai bản lệch nửa nhịp thay nhau nên trôi mãi mà không giãn. Rìa ô đứng yên để không lộ mép
    vec2 w=Whirl(tWarp,gUV*uCurl.y+vMix.y*7.0-vec2(0.0,uCurl.w*uTime))*uCurl.x*(1.0-smoothstep(0.55,1.0,length(gUV-0.5)*2.0));float p=fract(uTime/max(uCurl.z,0.05)+vMix.y),q=fract(p+0.5);
    vec2 a=clamp(cell-w*(p-0.5),0.004,0.996),b=clamp(cell-w*(q-0.5),0.004,0.996);px=mix(texture(tMain,grid?FlipUV(a,uGrid,vMix.x):a),texture(tMain,grid?FlipUV(b,uGrid,vMix.x):b),abs(1.0-2.0*p));
  }
  if(uNzE.x>0.0){vec2 q=NoiseCutColour(gUV,1.0,dp.x);px=vec4(vec3(q.y),q.x);}
  else if(uNzC.w>0.0){vec2 q=NoiseCut(gUV,px.a,dp.x);px=vec4(vec3(px.r*q.y),q.x);}
  if(uHalo.y>0.0)px.a*=step(0.0,gUV.x)*step(gUV.x,1.0)*step(0.0,gUV.y)*step(gUV.y,1.0);
  float r=px.r,mk=uNzE.x>0.0?1.0:texture(tMask,PanUV(gUV,uMaskST,uPanErodeMask.zw,uTime)).r;
  if(uLit.x>0.0){                                            // lit: đèn tính theo hướng thật trên màn hình, nên sprite xoay, lật hay dùng lại ở phía kia thì mặt sáng vẫn quay về nguồn
    vec3 up=normalize(cross(uRight,normalize(vW-uCam)));vec2 d=dFdx(cell)*dot(uLitDir,uRight)+dFdy(cell)*dot(uLitDir,up);d*=uLit.z/max(length(d),1e-6);
    vec2 a=clamp(cell-d,0.004,0.996),b=clamp(cell+d,0.004,0.996);if(grid){a=FlipUV(a,uGrid,vMix.x);b=FlipUV(b,uGrid,vMix.x);}
    float dome=textureLod(tMain,a,4.0).a-textureLod(tMain,b,4.0).a,fine=textureLod(tMain,a,1.5).r-textureLod(tMain,b,1.5).r,s=clamp(uLit.x*mix(dome,fine,uLit.y),-0.6,0.6);
    r=clamp(r+uLit.w*(0.5-textureLod(tMain,uv,5.0).r)+s,0.0,1.0);px.rgb*=1.0+s; // uLit.w: gỡ bớt bóng đã vẽ sẵn, còn lại nét nhỏ
  }
  float er=uNzC.w>0.0?0.0:Tear(PanUV(gUV,uErodeST,uPanErodeMask.xy,uTime)+vMix.y+run*uScroll.zw).r;
  if(uBurn>0.0)er=texture(tErode,uv).r;                      // burn: tErode là bản đồ cháy cùng lưới với tMain, chỗ sáng cháy sau cùng; dpx là 1 - ngưỡng
  // sprite 2D giả khối: nhiệt theo khoảng cách tới lõi nổ trong thế giới 3D, trộn dải nóng với dải nguội
  vec3 q=(vW-uCoreLight.xyz)*vec3(1.0,1.0,0.5);float near=uCoreHeat.w>0.0?clamp(1.0-length(q)/uCoreHeat.w,0.0,1.0):0.0;
  float heat=vMix.z+uCoreHeat.x*near*(1.0-uCoreHeat.y*vMix.w);
  if(uRamp>0.5){                                             // texture vẽ tay: độ xám là vị trí trên dải màu, dải màu đổi theo tuổi
    float v=clamp(vMix.w,0.0,1.0)*0.484375+0.0078125;
    float rh=HeatTone(r,vW,uCam);vec3 c=mix(texture(tRamp,vec2(rh,v+0.5)).rgb,texture(tRamp,vec2(rh,v)).rgb,clamp(heat,0.0,1.0));
    if(uPaint.x>0.5)c=PaintColour(px.rgb,px.a*hdr.a);
    if(uFres.z+uDusk.w>0.0){vec3 n=normalize(vN),e=normalize(uCam-vW);float l=dot(px.rgb,vec3(0.3,0.59,0.11)),f=1.0-abs(dot(n,e)),k=uFres.z*smoothstep(uFres.x,uFres.y,f+(l-0.5)*uFres.w),d=uDusk.w*smoothstep(-0.1,0.95,dot(n,uRight)*0.9-n.y*0.45);
      c=mix(c,c*vec3(0.62,0.78,0.88),d);vec3 b=mix(uDusk.rgb,uFresCol*(0.72+0.5*l),k);float ba=d+k-d*k,oa=px.a+ba*(1.0-px.a);c=(c*px.a+b*ba*(1.0-px.a))/max(oa,1e-4);c=mix(c,uFresCol*(0.62+0.7*l),k*k*0.6);px.a=oa;}
    er=mix(er,clamp(1.0-r*1.05,0.0,1.0),uTone);                // tone: lòng tối tan trước, mảng sáng viền ngoài ở lại sau cùng
    if(uMelt.x>0.0){                                         // tan chậm: ngưỡng quét đều nên diện tích mất đều, mép mềm dần, khoét từ rìa vào và theo nhiễu chung của cả khối
      float g=clamp(1.0-dp.x,0.0,1.0),lo=textureLod(tMain,uv,4.6).a,al=clamp(hdr.a,0.0,1.0);vec2 wq=vec2(dot(vW,uRight),vW.y-uMelt2.y*uTime)*uMelt.y;
      float nz2=texture(tWarp,wq+0.13).r*0.65+texture(tWarp,wq.yx*2.1+0.4).r*0.35,q=mix(er,nz2,uMelt.z);q=clamp((q-0.22)/0.56,0.0,1.0);
      q=clamp(q*(1.0-uMelt.w)+uMelt.w*clamp(2.0-2.0*lo,0.0,1.0),0.0,1.0);float wd=mix(0.03,uMelt.x,smoothstep(0.0,0.5,g)),cut=1.0-smoothstep(1.0,1.0+wd,q+g*(1.0+wd));
      O=vec4(c*hdr.rgb,px.a*cut*mix(1.0,al,uFade)*mk*soft*uOpacity);return;
    }
    float al=clamp(hdr.a,0.0,1.0),fx0=uBurn>0.0?(er-(1.0-dp.x)+uBurn*0.5)/uBurn:mix(al,1.0,uFade)-(1.0-dp.x)*er*2.0,cut=uBurn>0.0?clamp(fx0,0.0,1.0)*mix(1.0,al,uFade):smoothstep(0.02,0.04+uShade.x,fx0)*mix(1.0,al,uFade);if(uFront.x>0.0){float q=step(dp.x,0.9995)*(1.0-smoothstep(0.0,uFront.x,fx0));c*=1.0+uFront.y*q;px.a=mix(px.a,max(px.a,0.8),q*step(0.05,px.a));} // front: mép đang lan sáng hơn thân, [bề rộng theo ảnh thứ tự, sáng thêm mấy lần]
    if(uEnds.w>0.0)cut*=smoothstep(0.0,uEnds.w,gUV.y)*smoothstep(0.0,uEnds.w,1.0-gUV.y);
    if(uHalo.y>0.0){                                       // quầng bám theo phần hình còn lại: mỗi điểm lấy mẫu cũng bị khoét bằng đúng ngưỡng tan, nên mảnh nào mất thì quầng của nó mất theo
      vec2 tp=vec2(textureSize(tMain,0))/uGrid,rad=vec2(uHalo.x*tp.y/tp.x,uHalo.x);float lod=clamp(log2(max(1.0,uHalo.x*tp.y*0.5)),0.0,5.5),hs=0.0,hw=0.0;
      if(uNzE.x>0.0){hs=NoiseGlow(gUV,uHalo.x)*dp.x;hw=1.0;}else for(int i=0;i<13;i++){float q=sqrt((float(i)+0.5)/13.0),an=float(i)*2.39996,w=exp(-2.0*q*q);vec2 dl=vec2(cos(an),sin(an))*q*rad,cc=(grid?cell:uv)+dl;float in_=step(0.0,gUV.x+dl.x)*step(gUV.x+dl.x,1.0)*step(0.0,gUV.y+dl.y)*step(gUV.y+dl.y,1.0);cc=clamp(cc,0.004,0.996);
        vec2 cu=grid?FlipUV(cc,uGrid,vMix.x):cc;float ma=textureLod(tMain,cu,lod).a;
        if(uNzC.w>0.0)hs+=in_*w*NoiseCut(gUV+dl,ma,dp.x).x;
        else if(uBurn>0.0)hs+=in_*w*ma*smoothstep(-0.08,0.08,textureLod(tErode,cu,lod*0.6).r-(1.0-dp.x));
        else{float ea=textureLod(tErode,PanUV(gUV+dl,uErodeST,uPanErodeMask.xy,uTime)+vMix.y+run*uScroll.zw,2.0).r;hs+=in_*w*ma*smoothstep(-0.12,0.16,mix(al,1.0,uFade)-(1.0-dp.x)*ea*2.0);}hw+=w;}
      float ka=clamp(px.a*cut*mk,0.0,1.0),ha=clamp(hs/hw*uHalo.y,0.0,1.0)*mix(1.0,al,uFade);if(uNzE.x>0.0)ha=(pow(0.18+0.82*0.72*(1.0-exp(-ha*1.5)),2.2)-0.023)/0.977;ha*=1.0-ka;O=vec4((c*(1.0+uShade.y*near*near)*ka+uHaloCol.rgb*ha)/max(ka+ha,1e-4)*hdr.rgb,(ka+ha)*soft*uOpacity);if(uSoftEdge>0.5){float a_=clamp(O.a,0.02,1.0);vec3 k_=tone(O.rgb)*a_;O.rgb=vec3(inv1(k_.r),inv1(k_.g),inv1(k_.b))/a_;}if(O.a<=0.0005)discard;return;
    }
    O=vec4(c*(1.0+uShade.y*near*near)*hdr.rgb,px.a*cut*mk*soft*uOpacity);if(uSoftEdge>0.5){float a_=clamp(O.a,0.02,1.0);vec3 k_=tone(O.rgb)*a_;O.rgb=vec3(inv1(k_.r),inv1(k_.g),inv1(k_.b))/a_;}return;
  }
  float h=(r-(1.0-clamp(hdr.a,0.0,1.0)))-(1.0-dp.x)*er*2.0;
  heat=clamp(heat-uRim.x*mix(0.3,1.0,smoothstep(0.22,0.55,vMix.w))*smoothstep(uRim.y,uRim.z,length(gUV-0.5)*2.0+(r-0.5)*-0.35),0.0,1.0); // rìa cụm nguội trước: vành khói sẫm ôm lõi lửa
  float lift=h+uCoreHeat.z*(heat-0.5);                      // nóng hơn thì ngưỡng sáng rộng ra
  vec3 hot=uBands.y>0.0?mix(mix(uDark,uMid,smoothstep(0.34-uBands.y,0.34+uBands.y,lift)),uCore,smoothstep(uBands.x-uBands.y,uBands.x+uBands.y,lift)):Ramp3(lift,uDark,uMid,uCore);
  if(uTwo>0.5){vec3 cold=mix(mix(uCold[0],uCold[1],smoothstep(0.34-uBands.y,0.34+uBands.y,h)),uCold[2],smoothstep(uBands.x-uBands.y,uBands.x+uBands.y,h));hot=mix(cold,hot,smoothstep(0.0,0.5,heat));}
  hot*=1.0+uShade.y*near*near*heat;
  O=vec4(hot*hdr.rgb,smoothstep(0.02,0.04+uShade.x,h)*mk*soft*uOpacity);
#elif defined(FAMILY_energy)
  // thân dải: ảnh mặt cắt x hai lớp vân chạy khác tốc độ, tô bằng dải màu; dp.x đầu, dp.y đuôi, dp.z độ dài mét
  // uUv 0: lát theo mét; 1: lát theo tỉ lệ ảnh, vS.y cộng dồn theo bề ngang nên nét vẽ không dẹt; 2: một ảnh là một nét trọn, đi cùng dải, vS.x là chỗ trên đường
  float s=vUV.x,v=vUV.y,sl=s*dp.z,sd=vMix.y*13.7,sp=uUv>1.5?vS.x:s;
  vec2 mu=vec2((uUv>0.5?vS.y:sl)*uMainST.x+sd-uPanWarpMain.z*uTime,v);if(uUv>1.5)mu=grid?FlipUV(vec2(clamp(s,0.004,0.996),v),uGrid,vMix.x):vec2(s,v);
  float halo=0.0;bool fx=uBlur.x+uBlur.y+uBlur.z+uHalo.y>0.0;if(fx)v=(v-0.5)*uBlur.w+0.5;
  vec4 T0=vec4(0.0);if(uHalo.z>0.0){float q=v*2.0-1.0;T0=vec4(1.0,1.0,1.0,max(0.0,(exp(-q*q*uHalo.z)-exp(-uHalo.z))/(1.0-exp(-uHalo.z))));fx=true;}else if(fx)T0=PaintTap(uUv>1.5?vec2(s,v):vec2(mu.x,v),uBlur.y*(1.0-s)*(1.0-s),dp.w,grid&&uUv>1.5,uUv<1.5,halo);else T0=texture(tMain,mu);
  float body=uPaint.x>0.5||uHalo.z>0.0?T0.a:T0.r; // uPaint: nét vẽ có alpha thật, độ đặc ở kênh a; có dải màu thì R là chỗ trên dải
  float f1=texture(tErode,vec2(sl*uErodeST.x+sd-uPanErodeMask.x*uTime,(v-0.5)*uErodeST.y+0.5+sd*0.37+uPanErodeMask.y*uTime)).r;
  float f2=texture(tWarp,vec2(sl*uWarpST.x+sd*0.61-uPanWarpMain.x*uTime,(v-0.5)*uWarpST.y+0.5+sd*0.73+uPanWarpMain.y*uTime)).r;
  float r=clamp(body*(uFlow.x+uFlow.y*f1+uFlow.z*f2),0.0,1.0);
  float ends=(dp.x>1.5?1.0:smoothstep(0.0,max(uEnds.x,1e-4),s-dp.y)*smoothstep(0.0,max(uEnds.y,1e-4),dp.x-s)*smoothstep(0.0,max(uCap.x,1e-4),sp)*smoothstep(0.0,max(uCap.y,1e-4),1.0-sp))*clamp(vFa,0.0,1.0)*(fx||uTube>0.5?1.0:smoothstep(0.0,0.03+1.6*fwidth(v),min(v,1.0-v)));
  if(uNzC.w>0.0){vec2 q=NoiseCut(vec2(uUv>1.5?vS.x:uUv>0.5?vS.y:s,v),T0.a,clamp(hdr.a,0.0,1.0)*ends);halo*=ends*hdr.a;T0=vec4(vec3(T0.r*q.y),q.x);body=r=T0.a;hdr.a=1.0;ends=1.0;} // nhiễu gắn vào đường, mask đi cùng dải: đầu dải lao đi mà lỗ thủng ở lại chỗ cũ
  if(uHalf.x!=0.0){vec3 q=vW-uAxP;q-=uAxD*dot(q,uAxD);ends*=smoothstep(-uHalf.y,uHalf.y,dot(q,normalize(uCam-vW+q))*uHalf.x);} // half: chỉ vẽ nửa dải nằm trước (1) hoặc sau (-1) trục, để dải quấn vắt qua trước rồi khuất sau thân
  float al=hdr.a;if(uTear.x>0.0){float nq=clamp((texture(tErode,vec2(s*uTear.z+sd,v*uTear.w+sd*0.37)).r-0.22)/0.56,0.0,1.0),a0=clamp(hdr.a,0.0,1.0);al=mix(a0,smoothstep(0.0,uTear.y,nq+uTear.y-(1.0-a0)*(1.0+uTear.y)),uTear.x);} // tear: mờ đi bằng cách rách theo thớ, không nhạt đều
  float vy=clamp(vMix.w,0.0,1.0)*0.484375+0.0078125,rr=r*mix(1.0,ends,uEnds.z);
  vec3 c=mix(texture(tRamp,vec2(rr,vy+0.5)).rgb,texture(tRamp,vec2(rr,vy)).rgb,clamp(vMix.z,0.0,1.0));if(uPaint.x>0.5)c=(uRamp>0.5?GreyColour(T0.r*mix(1.0,ends,uEnds.z),vMix.w,vMix.z,T0.a*al):PaintColour(T0.rgb,T0.a*hdr.a)*mix(uTint[0],uTint[1],clamp(vMix.z,0.0,1.0)))*(1.0+uPaint.z*(f1-0.5));
  if(uBand>0.0)c*=1.0-uBand*(1.0-clamp(vS.y,0.0,1.0)); // band: mặt ngửa sáng, mặt úp tối, nên dải có bề dày
  float ka=clamp(SafePow(r,uAlphaPower)*uGlow.x,0.0,1.0),ha=clamp(halo,0.0,1.0)*(1.0-ka);if(ha>0.0){c=(c*ka+uHaloCol.rgb*ha)/max(ka+ha,1e-4);ka+=ha;}
  O=vec4(c*hdr.rgb,ka*ends*clamp(al,0.0,1.0)*soft*uOpacity);
#elif defined(FAMILY_water)
  // dải nước: hình (tMain, mỗi khung ref một hàng: A là khoảng cách tới mép, R là chỗ trắng) làm mask cho sợi nước đang trượt. dp: bề ngang (m), đời (s), độ dài (m), quãng nước đã trượt (m)
  // vS: giây từ lúc nước tới, giây còn lại tới lúc đuôi rút qua; tính ở đỉnh lưới nên mịn, ảnh 8 bit sẽ gãy bậc khi đầu nước chạy nhanh
  float X=vUV.x*dp.z,v=clamp(vUV.y,0.0,1.0),run=dp.w,sd=vMix.y*7.3,born=vS.x,left=vS.y,heat=clamp(vMix.z,0.0,1.0)*smoothstep(0.0,max(uLip.z,1e-4),born);vec2 P=vec2(X,v*dp.x);
  vec2 wq=(P-vec2(run*0.45,0.0))/uWave.x+sd,w=vec2(texture(tWarp,wq).r,texture(tWarp,wq.yx*1.37+0.31).r)-0.5;
  // chỗ dải gập lại nhìn gần như cạnh, một điểm ảnh ăn cả đoạn dài: bớt méo ở đó, nếu không gợn bị nén thành răng cưa
  float turn=1.0/(1.0+dot(fwidth(X)/0.014,fwidth(X)/0.014));w*=turn;vec2 Q=P+w*uWave.yz;
  // hai lớp sợi khác cỡ, khác tốc, lớp hai đặt chéo vài độ, nhân nhau: sợi bắt chéo, đứt nối và luôn đổi dáng chứ không trôi như tấm dán
  float a=texture(tMask,vec2((Q.x-run)/uTile.x,Q.y/uTile.y)+sd).r,b=texture(tMask,vec2((Q.x-run*uWave.w)/(uTile.x*0.53)+0.37,(Q.y+(Q.x-run*uWave.w)*0.07)/(uTile.y*1.6)+0.21)+sd).r,n=clamp(a*b*2.0,0.0,1.0);
  float fm=texture(tFoam,vec2((Q.x-run*0.8)/uTile.z,Q.y/uTile.w)+sd).r;
  // mảng loang: nhiễu to trôi theo dòng làm mask cho cả sợi lẫn chỗ trắng. Không có nó thì mọi sợi song song đều nhau như tóc chải
  float pt=texture(tWarp,vec2((Q.x-run*1.15)/(uTile.x*0.38)+sd,(Q.y-(Q.x-run)*0.05)/(uTile.y*0.7)+sd*0.6)).r,ps=smoothstep(0.32,0.68,pt);
  vec2 mu=clamp(vec2(vUV.x,v)+w*vec2(uWave.y/dp.z,uWave.z/dp.x)*0.6,0.004,0.996);
  float f0=floor(vMix.x+0.002),fk=clamp(vMix.x-f0,0.0,1.0);vec2 go=vec2(uTrace.y/dp.z,0.0);vec4 m=grid?mix(texture(tMain,FlipUV(clamp(mu-go*fk,0.004,0.996),uGrid,f0+0.5)),texture(tMain,FlipUV(clamp(mu+go*(1.0-fk),0.004,0.996),uGrid,min(f0+1.0,uBlend)+0.5)),fk):texture(tMain,mu); // hai khung ref cùng trượt theo dòng rồi mới trộn: mảng bọt đi, không hiện bóng đôi
  m.g=clamp(0.44+(m.g-0.44)*uTrace.x,0.0,1.0);
  // sát giờ tới và giờ tan thì mép mòn vào nên đầu và đuôi nhọn; sợi mỏng đứt trước, chỗ trắng còn lại sau cùng
  float k0=smoothstep(0.0,max(uWear.x,1e-4),born),k1=smoothstep(0.0,max(uWear.y,1e-4),left),si=(1.0-v)*dp.x-uAura.w,deep=smoothstep(uVeil.x,uVeil.y,si),raw=(m.a-0.5)*2.0*uBody.x;
  // một điểm ảnh ăn mấy mét bề ngang dải. Không dùng fwidth(e): ngay đỉnh một dòng mảnh nó gần bằng 0, điểm ảnh bật sáng lẻ tẻ thành hàng chấm
  float foot=min(length(vec2(dFdx(v),dFdy(v)))*dp.x,0.02)*1.15;
  float dist=raw-uWear.z*(2.0-k0-k1),e=dist-uWear.w*(1.0-n)*(1.0-0.9*m.r)*(0.45+0.55*(1.0-k1)+uVeil.w*deep)*(uBack.w>0.0?1.0-0.75*smoothstep(uBack.z-0.1,uBack.w,vUV.x):1.0),sw=uBody.z*(1.0+2.0*heat*heat+1.5*deep+(uBack.w>0.0?5.0*smoothstep(uBack.z-0.12,uBack.w,vUV.x)*(0.22+0.78*smoothstep(0.0,0.08,si)):0.0))+foot,cov=smoothstep(0.0,sw,e)*step(1e-4,k0*k1);
  // cắt: trong hình có phần nước dày (kênh B, kéo thẳng từ ref) và phần màng mỏng. Mask ô dài chạy cùng dòng khoét thêm lỗ, mỗi ô một giờ: thủng ở giữa, lan ra, còn vách làm dây nối, rồi dây đứt
  vec4 cl=texture(tClip,vec2((Q.x-run*uCut.z)/uCut.x+sd*0.3,(Q.y+(Q.x-run*uCut.z)*0.03)/uCut.y+sd));float open=smoothstep(0.0,uCut.w,born-uClip.x-uClip.y*(cl.g*0.75+0.25*(1.0-ps)))*smoothstep(-0.01,0.035,si+0.03*smoothstep(uClip.x+uClip.y,uClip.x+uClip.y*2.0,born));
  float hole=mix(0.06,uClip.z*(0.35+1.3*pt),open)-cl.r*uCut.y*0.09375,thin=(m.b-0.5)*2.0*uBody.x-uWear.z*(2.0-k0-k1),bite=uWear.w*0.55*(1.0-n)*(1.0-0.8*m.r)*(uBack.w>0.0?1.0-0.7*smoothstep(uBack.z-0.16,uBack.w,vUV.x):1.0),et=min(min(thin-bite,hole-bite*0.2),e+0.004),fat=smoothstep(0.0,sw*0.8+foot,et);
  // nổi: lấy độ cao ở điểm lệch ra ngoài một chút, bên hứng sáng trắng lên, bên khuất xuống lam đậm. Nhờ vậy mỗi dòng tròn như ống nước chứ không phải vạch trên tấm phẳng
  float up=uRelief.w,aU=texture(tMask,vec2((Q.x-run)/uTile.x,(Q.y+up)/uTile.y)+sd).r,mU=(texture(tMain,FlipUV(clamp(mu+vec2(0.0,up*1.6/dp.x),0.004,0.996),uGrid,f0+0.5)).b-texture(tMain,FlipUV(mu,uGrid,f0+0.5)).b)*2.0*uBody.x/(up*1.6),cU=(texture(tClip,vec2((Q.x-run*uCut.z)/uCut.x+sd*0.3,(Q.y+up*1.6+(Q.x-run*uCut.z)*0.03)/uCut.y+sd)).r-cl.r)*uCut.y*0.09375/(up*1.6);
  float rise=clamp(((a-aU)*uRelief.x*2.2-mix(cU*-1.0*open,mU,smoothstep(-0.008,0.008,hole-thin))*uRelief.y*(1.0-smoothstep(0.0,0.035,et)))*turn,-1.0,1.0),shine=smoothstep(0.45,0.95,rise+(b-0.5)*0.5)*uRelief.z;
  // tông đi liền từ lam sang trắng: chỗ trắng của hình, viền ở mọi mép kể cả mép lỗ, sống sợi, bọt. Không cắt ngưỡng nên không ra vạch sơn
  float lip=(1.0-smoothstep(0.0,uLip.x,min(e,et)))*fat*(0.62+0.38*rise)*(1.0-0.35*open),foam=smoothstep(0.62,0.9,fm)*smoothstep(0.2,0.8,m.r+(1.0-k1)*0.6)*uLip.w,line=smoothstep(0.86,1.0,a)*b;
  // tông lớn lấy thẳng từ kênh G (khuôn ref đã kéo thẳng), sợi và bóng nổi chỉ cộng trừ quanh nó nên bố cục trắng, lam không bị loãng
  float calm=uBack.w>0.0?1.0-0.65*smoothstep(uBack.z-0.16,uBack.w,vUV.x):1.0,t=m.g*0.94+((a-0.5)*0.42*calm+(b-0.5)*0.46*calm+(pt-0.5)*0.46)*uBody.w*mix(1.0,0.6,smoothstep(0.7,1.0,m.g))*(0.4+0.6*turn)+rise*0.17+shine*0.38+lip*uLip.y*(0.4+0.6*ps)*(1.0-0.5*deep)+foam*0.4+line*0.2*uBody.w+heat*(0.08+0.45*m.r);
  t=clamp(t<0.6?t:0.6+(t-0.6)*mix(0.45,1.0,clamp(max(heat,max(m.r*1.4,lip*0.6)),0.0,1.0)),0.0,1.0);t=t<0.3?0.3-(0.3-t)*0.55:t; // nén nửa trên: trắng thật chỉ còn ở lúc nóng, ở chỗ trắng của hình và ở viền
  float film=mix(uClip.w*(0.45+0.7*n+0.5*m.g)*(0.4+0.6*k1),mix(uBody.y*mix(1.0,uVeil.z*(0.3+0.7*n+0.8*ps),deep),1.0,smoothstep(0.40,0.80,t)),fat),tip=uBack.w>0.0?1.0-smoothstep(uBack.z,uBack.w,vUV.x+(0.5-pt)*(uBack.w-uBack.z)*0.45):1.0,base=clamp(hdr.a,0.0,1.0)*clamp(vFa,0.0,1.0)*soft*uOpacity;
  if(uBack.w>0.0)tip=mix(tip,1.0,0.72*(1.0-smoothstep(0.0,0.05,si))*(1.0-smoothstep(uBack.w,uBack.w+0.02,vUV.x))); // đuôi chỉ loãng phần loang vào lòng, đỉnh sóng vẫn đặc tới tận mút
  if(uLampT.w>0.5){if(eye(texelFetch(tDepth,ivec2(gl_FragCoord.xy),0).r)<vEye-0.03)discard;O=vec4(uLamp*hdr.a*(mix(uLampT.y,1.0,exp(-born/uLampT.x))*smoothstep(uLampT.z,uLampT.z+0.4,t)*cov*film*tip*k0*k1*(0.6+0.8*pt)),cov*film*tip*base);return;}
  // nền phía sau cong theo nước; vật đứng trước nước thì không lấy
  ivec2 sz=textureSize(tBack,0),px=clamp(ivec2(gl_FragCoord.xy)+ivec2((vec2(n,fm)-0.45)*uBack.x),ivec2(0),sz-1);if(eye(texelFetch(tDepth,px,0).r)<vEye)px=ivec2(gl_FragCoord.xy);
  float kb=(1.0-film)*uBack.y*(1.0-0.75*deep)*mix(0.35,1.0,fat),ka=film+kb;vec3 c=(GreyColour(t,vMix.w,1.0,cov*film*base)*hdr.rgb*(1.0+(1.6*heat+0.55*m.r*clamp(heat*7.0,0.0,1.0))*smoothstep(0.8,1.0,t))*film+texelFetch(tBack,px,0).rgb*uBackCol*kb)/max(ka,1e-4);
  // quầng bám theo hình nước (kênh A), không theo mép tấm: chỗ nào hết nước thì hết quầng, đuôi và đầu dải tự có quầng tròn. Hết hẳn trước khi trường khoảng cách chạm đáy
  float og=max(0.0,uWear.z*(2.0-k0-k1)*0.8-raw)/uAura.x,ow=uBody.x/uAura.x,near=max(0.0,exp(-1.5*og)-exp(-1.5*ow))/(1.0-exp(-1.5*ow)),inn=si<0.0?1.0:exp(-si/uAura.z),fall=near*mix(0.55,1.0,inn);
  float glow=uAura.y*max(smoothstep(0.06,0.5,heat),0.07+0.20*m.r)*fall*(0.75+0.35*b*(0.6+0.4*a))*smoothstep(0.0,0.10,v)*smoothstep(1.0,0.93,v)*k0*k1*(1.0-cov);
  // nửa phủ nửa cộng: chỉ cộng thì trên nền cát vàng quầng lam ngả kem, chỉ phủ thì thành sương xám
  float oa=cov*ka*tip,ga=glow*0.62*tip;glow*=tip;float butt=smoothstep(0.0,0.06,vUV.x)*smoothstep(1.0,0.94,vUV.x);vec3 fn=cross(dFdx(vW),dFdy(vW));butt*=smoothstep(0.05,0.55,abs(dot(fn,normalize(vW-uCam)))/max(length(fn),1e-9)); // khúc dải quành qua mắt: quầng tan trước khi tới nếp gập, nếu không hiện cạnh cứng
  ga*=butt;glow*=butt;O=vec4((c*oa+mix(uAuraCol,vec3(1.0),fall*fall*0.22*heat)*glow)/max(oa+ga,1e-4),clamp((oa+ga)*base,0.0,1.0));
#elif defined(FAMILY_splash)
  // mảng nước bay: mỗi ô là khoảng cách tới mép, trộn hai ô liền nhau rồi mới cắt nên dây đứt và co lại liên tục, không có bóng đôi. dp.x: mòn (phần ô)
  float sd=vMix.y*5.7;vec2 nq=vUV*uTile.xy+sd-vec2(0.0,uTile.z*vMix.w);float n1=texture(tWarp,nq).r,n2=texture(tMask,vUV.yx*uTile.yx*vec2(0.7,1.6)+sd).r;
  vec2 cell=clamp(vUV+(vec2(n1,texture(tWarp,nq.yx+0.4).r)-0.5)*uWave.x,0.004,0.996);float f0=floor(vMix.x+0.002),fk=smoothstep(0.0,1.0,max(0.0,vMix.x-f0));
  float f1=(uBlend>0.5?min(f0+1.0,uBlend):f0)+0.5;vec4 m,mb;float e0;
  if(uDrift.x>0.0){ // hình cũ trôi tới, hình mới trôi lui, gặp nhau đúng chỗ. Sợi nào chỉ có ở một bên thì mảnh dần thay vì tắt ngay
    fk=clamp(vMix.x-f0,0.0,1.0);vec2 g=(texture(tMain,FlipUV(cell,uGrid,f0+0.5)).gb-0.5)*2.0*uDrift.x;g*=step(0.012,length(g));
    m=texture(tMain,FlipUV(clamp(cell-g*fk,0.004,0.996),uGrid,f0+0.5));mb=texture(tMain,FlipUV(clamp(cell+g*(1.0-fk),0.004,0.996),uGrid,f1));
    float ea=(m.a-0.5)*2.0*uBody.x,eb=(mb.a-0.5)*2.0*uBody.x,kp=uDrift.y;e0=max(mix(ea,eb,fk),max(min(ea,kp)-1.25*kp*fk,min(eb,kp)-1.25*kp*(1.0-fk)));m=mix(m,mb,fk);
  }else{m=mix(texture(tMain,FlipUV(cell,uGrid,f0+0.5)),texture(tMain,FlipUV(cell,uGrid,f1)),fk);e0=(m.a-0.5)*2.0*uBody.x;}
  float e1=e0-dp.x*uWave.y*mix(0.55+0.9*n2,1.0,uBack.z),aa=fwidth(e1)*0.8,sw=uDrift.x>0.0?min(uBody.z,aa*2.5):uBody.z,e=e1+(uDrift.x>0.0?sw*0.38:0.0),cov=smoothstep(-aa,aa+sw,e), /* mép mềm tối đa hai điểm ảnh màn hình: camera lại gần thì mép vẫn sắc */
    lip=1.0-smoothstep(uWave.z,uWave.z*2.4,e);
  // sáng ở viền và ở lưng mảng, tối nhẹ ở bụng: mảng có bề dày chứ không phải giấy cắt
  float t=clamp(0.52+(m.r-0.5)*uBody.w+(n2-0.5)*uBody.w*(uTile.w>0.0?uTile.w:0.7),0.0,1.0);t=max(t,lip*uWave.w);float film=mix(uBody.y,1.0,smoothstep(0.35,0.85,t)),base=clamp(hdr.a,0.0,1.0)*clamp(vFa,0.0,1.0)*soft*uOpacity;
  ivec2 sz=textureSize(tBack,0),px=clamp(ivec2(gl_FragCoord.xy)+ivec2((vec2(m.r,n1)-0.5)*uBack.x),ivec2(0),sz-1);if(eye(texelFetch(tDepth,px,0).r)<vEye)px=ivec2(gl_FragCoord.xy);
  float kb=(1.0-film)*uBack.y,ka=film+kb;ka*=1.0-uAura.w*(1.0-smoothstep(0.0,0.5,vUV.y));vec3 col=(GreyColour(t,vMix.w,1.0,cov*film*base)*hdr.rgb*film+texelFetch(tBack,px,0).rgb*uBackCol*kb)/max(film+kb,1e-4);
  // quầng nước mỏng quanh mảng: hết hẳn trước khi trường khoảng cách chạm đáy nên không lộ mép ô
  float og=max(0.0,-e)/max(uAura.x,1e-4),ow=uBody.x/max(uAura.x,1e-4),halo=uAura.y*max(0.0,exp(-og*og)-exp(-ow*ow))/(1.0-exp(-ow*ow))*mix(1.0,1.0-smoothstep(0.05,0.8,vUV.y),uAura.z)*(1.0-dp.x)*smoothstep(0.0,0.05,vUV.x)*smoothstep(1.0,0.95,vUV.x)*smoothstep(0.0,0.05,vUV.y)*smoothstep(1.0,0.95,vUV.y);
  float oa=cov*ka,ga=halo*(1.0-oa);O=vec4((col*oa+uAuraCol*ga)/max(oa+ga,1e-4),clamp((oa+ga)*base,0.0,1.0));
#elif defined(FAMILY_wind)
  // mặt phễu: texture xám quay cùng lưới và cuộn thêm theo dp.z, méo nhẹ, tan bằng cách rách theo thớ gió. vS.x: chỗ dọc mặt, vS.y: 1 là nhìn thẳng, 0 là nhìn nghiêng
  float nz=texture(tWarp,PanUV(vUV,uWarpST,uPanWarpMain.xy,uTime)).r-0.5;
  vec2 uv=PanUV(vUV,uMainST,uPanWarpMain.zw,uTime)+dp.z*uScroll.xy+nz*uWarp.xy;
  vec4 mt=texture(tMain,uv);float m=Cover(mt),w=max(uMelt.x,0.02),q=clamp((texture(tErode,PanUV(vUV,uErodeST,uPanErodeMask.xy,uTime)).r-0.22)/0.56,0.0,1.0);
  q=mix(q,1.0-mt.r,uTone);float d=1.0-clamp(dp.x,0.0,1.0)*clamp(vFa,0.0,1.0),cut=smoothstep(0.0,w,q+w-d*(1.0+w)),side=1.0-vS.y,a=clamp(m*cut*clamp(hdr.a,0.0,1.0)*uOpacity*soft,0.0,1.0);
  a*=mix(1.0,smoothstep(0.0,max(uEdge.x,1e-3),vS.y),step(1e-3,uEdge.x));if(a<uClipAlpha)discard;
  vec3 c=GreyColour(mt.r,vMix.w,vMix.z,a)*hdr.rgb*mix(uTint[0],uTint[1],vS.x)*(1.0-uShade.x*smoothstep(0.3,1.0,side));
  c+=uFresCol*uFres.z*smoothstep(uFres.x,uFres.y,side);c*=1.0+uFront.y*4.0*cut*(1.0-cut)*step(1e-3,d);
  O=vec4(c,a);
#elif defined(FAMILY_trail)
  vec4 mt=texture(tMain,PanUV(vUV,uMainST,uPanWarpMain.zw,uTime)+vec2(vMix.y,0.0));float ma=Cover(mt),mb=texture(tMask,vUV).r;
  float m=SafePow(ma*mb,uGlow.x),u=vUV.x;float tail=clamp(clamp(1.0-u,0.0,1.0)+uAlphaBias,0.0,1.0);tail=tail*tail*tail*tail*tail;tail=mix(tail,1.0-u,uAlphaPower);
  float er=smoothstep(0.0,0.35,dp.x*1.35-texture(tErode,vUV*uErodeST.xy+vMix.y).r);
  O=vec4(mix(uDark,uCore,clamp(m-uErosion.x,0.0,1.0))*hdr.rgb,clamp(m*tail*er*hdr.a,0.0,1.0)*soft);
  if(uRamp>0.5)O.rgb=GreyColour(mt.r,vMix.w,vMix.z,O.a)*hdr.rgb;
#elif defined(FAMILY_toon)
  vec3 n=normalize(vN),v=normalize(uCam-vW);if(dot(n,v)<0.0)n=-n;
  vec2 uv=vUV*uMainST.xy+vMix.y;
  vec3 nTS=texture(tMain,uv).rgb*2.0-1.0;float nz=texture(tErode,vUV*uErodeST.xy+vMix.y*1.3+uPanErodeMask.xy*uTime).r;
  if(ToonBlastClip(nz,hdr.a)<0.0)discard;
  float rim=pow(1.0-clamp(dot(n,v),0.0,1.0),uToon.z);
  float heat=vMix.z-uToon.y*rim;                             // mép khối nguội trước: ra viền sẫm quanh lõi nóng
  float near=uCoreHeat.w>0.0?clamp(1.0-length((vW-uCoreLight.xyz)*vec3(1.0,1.0,0.6))/uCoreHeat.w,0.0,1.0)*(1.0-uCoreHeat.y*vMix.w):0.0;
  heat+=uCoreHeat.x*near;
  vec3 nl=mix(vec3(1.0),nTS,uToon.w),k=vec3(0.57735);
  vec3 L=normalize(mix(k,normalize(v+normalize(uCoreLight.xyz-vW+1e-4)*0.75),uCoreLight.w)); // đèn giả: cố định, hoặc rọi từ lõi nổ
  float ash=uAsh.y>0.0?smoothstep(uAsh.z,uAsh.w,vMix.w):0.0;   // lửa tắt: đèn chuyển lên trời, khói tách hai tông
  L=normalize(mix(L,vec3(-0.3,0.9,0.32),ash));
  vec3 c=ToonBlastColour(n,nl,L,mix(1.0,nz,uCoreHeat.z),heat,hdr.rgb,uMid,uCore*(1.0+uShade.y*near*near),uToon.x);
  c*=1.0+uShade.x*(clamp(dot(n,L),0.0,1.0)-0.55);           // chuyển sắc nhẹ trong từng bậc
  c*=mix(1.0,mix(1.0,uAsh.y,step(uAsh.x,dot(n,L)+(nz-0.5)*0.35)),ash);
  O=vec4(c,1.0);
#elif defined(FAMILY_solid)
  vec3 n=normalize(vN);if(!gl_FrontFacing)n=-n;
  float l=dot(n,normalize(vec3(-0.35,0.8,0.45)));float s=l>0.55?1.35:l>0.05?0.8:0.42;
  float band=texture(tMain,vUV*uMainST.xy+uMainST.zw).r;
  vec3 c=hdr.rgb*mix(1.0,band*1.4,uAlphaPower)*s;
  vec3 d=uFirePos-vW;float fl=max(dot(n,normalize(d)),0.0)/(1.0+dot(d,d)*0.6);c+=uFire*fl*hdr.rgb+uMid*step(0.5,1.0-abs(vUV.y*2.0-1.0-uGlow.x))*uGlow.y;
  if(hdr.a<0.999&&fract(sin(dot(floor(gl_FragCoord.xy),vec2(12.9898,78.233)))*43758.5453)>hdr.a)discard;
  O=vec4(c,1.0);
#endif
  if(O.a<=0.0005)discard;
}`;
const STAGE_VS = `#version 300 es
precision highp float;layout(location=0) in vec3 aPos;uniform mat4 uVP,uRef;out vec3 vW;out vec4 vR;void main(){vW=aPos;vR=uRef*vec4(aPos,1.0);gl_Position=uVP*vec4(aPos,1.0);}`;
/* tông: giữ nguyên tới .75 rồi nén log, trắng ở 60. Nền ảnh dùng hàm ngược để ra đúng màu gốc */
const TONE = `const float TK=0.75,TW=60.0,TS=30.0;
float tone1(float x){return x<TK?x:min(1.0,TK+(1.0-TK)*log(1.0+(x-TK)*TS)/log(1.0+(TW-TK)*TS));}
vec3 tone(vec3 c){return vec3(tone1(c.r),tone1(c.g),tone1(c.b));}
float inv1(float y){y=min(y,0.86);return y<TK?y:TK+(exp((y-TK)/(1.0-TK)*log(1.0+(TW-TK)*TS))-1.0)/TS;}
vec3 toLin(vec3 c){return mix(c/12.92,pow((c+0.055)/1.055,vec3(2.4)),step(0.04045,c));}
vec3 toSrgb(vec3 c){c=clamp(c,0.0,1.0);return mix(c*12.92,1.055*pow(c,vec3(1.0/2.4))-0.055,step(0.0031308,c));}`;
const STAGE_FS = `#version 300 es
precision highp float;in vec3 vW;in vec4 vR;out vec4 O;uniform sampler2D tPlate;uniform int uMode;uniform vec4 uCrop;uniform vec3 uA,uB,uFog,uCam,uBlast,uBlastPos,uLC[4],uG1,uG2,uVig;uniform vec4 uLP[4];
vec3 lit(vec3 c){vec3 d=uBlastPos-vW,s=1.0+uBlast/(1.0+dot(d,d)*0.16);for(int i=0;i<4;i++){d=uLP[i].xyz-vW;s+=uLC[i]/(1.0+dot(d,d)*uLP[i].w);}return c*s;}
${TONE}
void main(){
  if(uMode==0){ // sàn trơn có lưới mét
    vec2 g=abs(fract(vW.xz-0.5)-0.5)/max(fwidth(vW.xz),1e-4);float l=1.0-min(min(g.x,g.y),1.0);
    float f=smoothstep(6.0,26.0,length(vW.xz));O=vec4(mix(lit(mix(uA,uB,l*0.55)),uFog,f),1.0);return;}
  if(uMode==3){ // sàn ca rô một mét: uG1, uG2 đưa x, z thế giới về số ô
    vec2 q=vec2(dot(uG1,vec3(vW.xz,1.0)),dot(uG2,vec3(vW.xz,1.0))),w=max(fwidth(q),1e-4),i=2.0*(abs(fract((q-0.5*w)*0.5)-0.5)-abs(fract((q+0.5*w)*0.5)-0.5))/w;
    float k=0.5-0.5*i.x*i.y,d=length(vW-uCam),f=smoothstep(12.0,34.0,d);vec2 r=(gl_FragCoord.xy/uVig.xy-0.5)*2.0;
    O=vec4(mix(lit(mix(uA,uB,k)),uFog,f)*(1.0-uVig.z*min(dot(r,r)*0.5,1.0)),1.0);return;}
  vec2 uv=vR.xy/vR.w*0.5+0.5;uv.y=1.0-uv.y;
  if(uMode==2){vec2 q=(uv-uCrop.xy)/uCrop.zw;if(vR.w<0.0||q.x<0.0||q.y<0.0||q.x>1.0||q.y>1.0)discard;vec4 t=texture(tPlate,q);if(t.a<0.5)discard;vec3 c=lit(toLin(t.rgb));O=vec4(inv1(c.r),inv1(c.g),inv1(c.b),1.0);return;}
  vec2 o=max(vec2(0.0),max(-uv,uv-1.0));float far=vR.w<0.0?1.0:clamp(max(o.x,o.y)*0.9-0.2,0.0,1.0);
  vec2 m=1.0-abs(1.0-mod(uv+2.0,2.0));                       // ngoài khung ref: soi gương rồi mờ dần
  vec3 c=lit(toLin(texture(tPlate,vR.w<0.0?vec2(0.5,0.9):m).rgb));c=vec3(inv1(c.r),inv1(c.g),inv1(c.b));
  O=vec4(mix(c,uFog,far),1.0);
}`;
/* nhân vật cắt từ ảnh: tấm lưới có hai dáng, đổi dáng bằng cách trộn đỉnh rồi hòa hai ảnh */
const ACTOR_VS = `#version 300 es
precision highp float;layout(location=0) in vec3 aA;layout(location=1) in vec3 aB;layout(location=2) in vec2 aU;layout(location=3) in vec2 aV;
uniform mat4 uVP;uniform float uK;uniform vec3 uMove,uPivot;uniform vec2 uYaw;out vec2 vU,vV;out vec3 vW;
void main(){vec3 q=mix(aA,aB,uK)-uPivot;vec3 p=uPivot+uMove+vec3(q.x*uYaw.x+q.z*uYaw.y,q.y,q.z*uYaw.x-q.x*uYaw.y);vU=aU;vV=aV;vW=p;gl_Position=uVP*vec4(p,1.0);}`;
const ACTOR_FS = `#version 300 es
precision highp float;in vec2 vU,vV;in vec3 vW;out vec4 O;uniform sampler2D tA,tB;uniform float uMix;uniform vec3 uLC[4];uniform vec4 uLP[4];
${TONE}
void main(){vec4 a=texture(tA,vU),b=texture(tB,vV);if(vU.x<0.0||vU.y<0.0||vU.x>1.0||vU.y>1.0)a.a=0.0;if(vV.x<0.0||vV.y<0.0||vV.x>1.0||vV.y>1.0)b.a=0.0;
  float al=mix(a.a,b.a,uMix);if(al<0.04)discard;vec3 c=toLin((a.rgb*a.a*(1.0-uMix)+b.rgb*b.a*uMix)/al),s=vec3(1.0);
  for(int i=0;i<4;i++){vec3 d=uLP[i].xyz-vW;s+=uLC[i]/(1.0+dot(d,d)*uLP[i].w);}c*=s;O=vec4(inv1(c.r),inv1(c.g),inv1(c.b),al);}`;
/* nhân vật là khối đơn giản (capsule, trụ, cầu, hộp) kèm que: khối đặc có sáng tối, nhận ánh của effect */
const BLOCK_VS = `#version 300 es
precision highp float;layout(location=0) in vec3 aPos;layout(location=1) in vec3 aNor;uniform mat4 uVP;uniform mat3 uR;uniform vec3 uO;uniform float uWide;out vec3 vW,vN;
void main(){vW=uO+uR*aPos*uWide;vN=uR*aNor;gl_Position=uVP*vec4(vW,1.0);}`;
const BLOCK_FS = `#version 300 es
precision highp float;in vec3 vW,vN;out vec4 O;uniform vec3 uColor,uCam,uBlast,uBlastPos,uLC[4];uniform vec4 uLP[4];uniform float uShadow;
${TONE}
void main(){if(uShadow>0.0){float d=length(vN);O=vec4(0.0,0.0,0.0,uShadow*(1.0-smoothstep(0.3,1.0,d)));return;}
  vec3 n=normalize(vN),v=normalize(uCam-vW),d=uBlastPos-vW,s=vec3(0.42+0.16*n.y+0.5*max(dot(n,vec3(0.42,0.80,0.42)),0.0)+0.22*pow(1.0-max(dot(n,v),0.0),3.0));
  s+=uBlast*(0.2+0.8*max(dot(n,normalize(d)),0.0))/(1.0+dot(d,d)*0.16);
  for(int i=0;i<4;i++){d=uLP[i].xyz-vW;s+=uLC[i]*(0.2+0.8*max(dot(n,normalize(d)),0.0))/(1.0+dot(d,d)*uLP[i].w);}
  vec3 c=toLin(uColor)*s;O=vec4(inv1(c.r),inv1(c.g),inv1(c.b),1.0);}`;
/* lưới của một khối, gốc ở chân, x phải, y lên, z trước mặt */
function blockMesh(A) {
  const d = [], ix = [], R = A.radius, H = A.height, N = 32;
  const lathe = (rows, T) => { const at = d.length / 6; for (const [r, y, nr, ny] of rows) for (let i = 0; i <= N; i++) { const a = i / N * 2 * Math.PI, c = Math.cos(a), s = Math.sin(a); d.push(...T([r * c, y, r * s], 1), ...T([nr * c, ny, nr * s], 0)); } for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < N; i++) { const k = at + j * (N + 1) + i; ix.push(k, k + N + 1, k + 1, k + 1, k + N + 1, k + N + 2); } };
  const pill = (r, h) => { const q = [], b = Math.min(r, h / 2); for (let i = 0; i <= 8; i++) { const a = i / 8 * Math.PI / 2; q.push([r * Math.sin(a), b - b * Math.cos(a), Math.sin(a), -Math.cos(a)]); } for (let i = 0; i <= 8; i++) { const a = i / 8 * Math.PI / 2; q.push([r * Math.cos(a), h - b + b * Math.sin(a), Math.cos(a), Math.sin(a)]); } return q; };
  const same = v => v;
  if (A.shape === 'box') { const w = R, z = (A.depth || 2 * R) / 2; for (const [n, u, v, a, b, c] of [[[1, 0, 0], [0, 1, 0], [0, 0, 1], w, H / 2, z], [[-1, 0, 0], [0, 1, 0], [0, 0, 1], w, H / 2, z], [[0, 1, 0], [1, 0, 0], [0, 0, 1], H / 2, w, z], [[0, -1, 0], [1, 0, 0], [0, 0, 1], H / 2, w, z], [[0, 0, 1], [1, 0, 0], [0, 1, 0], z, w, H / 2], [[0, 0, -1], [1, 0, 0], [0, 1, 0], z, w, H / 2]]) { const at = d.length / 6; for (const [i, j] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) d.push(...add([0, H / 2, 0], add(mul(n, a), add(mul(u, i * b), mul(v, j * c)))), ...n); ix.push(at, at + 1, at + 2, at + 2, at + 1, at + 3); } }
  else if (A.shape === 'cylinder') lathe([[0, 0, 0, -1], [R, 0, 0, -1], [R, 0, 1, 0], [R, H, 1, 0], [R, H, 0, 1], [0, H, 0, 1]], same);
  else if (A.shape === 'sphere') lathe(pill(R, 2 * R), same);
  else lathe(pill(R, H), same);
  const cut = ix.length, tint = [];
  for (const q of A.parts || []) { const L = sub(q.to, q.from), y = norm(L), x = norm(cross(y, Math.abs(y[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), z = cross(x, y), from = ix.length; lathe(pill(q.radius, len(L)), (v, p) => add(p ? q.from : [0, 0, 0], add(mul(x, v[0]), add(mul(y, v[1]), mul(z, v[2]))))); tint.push([from, ix.length - from, q.color]); }
  return { d: new Float32Array(d), ix: new Uint16Array(ix), cut, tint };
}
const QUAD_VS = `#version 300 es
out vec2 uv;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);uv=p;gl_Position=vec4(p*2.0-1.0,0.0,1.0);}`;
const DOWN_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t;uniform vec2 px;uniform float first;
vec3 s(vec2 o){vec3 c=texture(t,uv+o*px).rgb;if(first>0.5){float m=max(c.r,max(c.g,c.b));c*=max(0.0,m-1.6)/max(m,1e-4);c=min(c,vec3(24.0));}return c;}
void main(){O=vec4((s(vec2(-1,-1))+s(vec2(1,-1))+s(vec2(-1,1))+s(vec2(1,1)))*0.2+s(vec2(0))*0.2,1.0);}`;
const UP_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t;uniform vec2 px;uniform float k;
void main(){vec3 c=vec3(0.0);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)c+=texture(t,uv+vec2(x,y)*px).rgb*float((2-abs(x))*(2-abs(y)));O=vec4(c/16.0*k,1.0);}`;
const FUSE_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t;uniform float k;void main(){O=texture(t,uv)*k;}`;
const LAMP_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t,b;uniform vec3 k; // k: độ mạnh, chừa thân nước bao nhiêu, trần sáng
float on(vec2 o){return clamp(texture(b,uv+o).a,0.0,1.0);}
void main(){vec3 c=texture(t,uv).rgb*k.x;float m=max(c.r,max(c.g,c.b));c*=1.0/(1.0+m/k.z);
  // khe giữa hai dòng: nhìn về hai phía ngược nhau đều gặp nước. Chừa cả khe, nếu không quầng lấp hết khe và nhiều dòng lại thành một tấm
  float w=on(vec2(0.0));vec2 px=vec2(1.0/float(textureSize(b,0).x),1.0/float(textureSize(b,0).y))*float(textureSize(b,0).y)/792.0;
  float g=0.0;for(int i=0;i<8;i++){float a=float(i)*0.3927;vec2 d=vec2(cos(a),sin(a))*px;float h=0.0;for(int j=0;j<3;j++){vec2 o=d*(4.0+4.0*float(j));h=max(h,min(max(on(o),on(o*0.5)),max(on(-o),on(-o*0.5))));}g+=h;}
  w=max(w,smoothstep(0.30,0.85,g/8.0)); // đếm theo nhiều hướng, gặp nước ở đa số hướng mới là khe; hai dải cắt chéo thì chỉ vài hướng, không để lại mảng cắt cứng
  O=vec4(c*(1.0-k.y*w),0.0);}`;
const OUT_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t,b;uniform float uBloom,uGrey;uniform float uSeed;
${TONE}
void main(){vec3 c=texture(t,uv).rgb+texture(b,uv).rgb*uBloom;c=tone(max(c,vec3(0.0)));
  if(uGrey>0.5)c=vec3(dot(c,vec3(0.2126,0.7152,0.0722)));
  O=vec4(toSrgb(c)+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-0.5)/255.0,1.0);}`;

/* ==HAUKY== hậu kỳ màn hình: một shader chạy sau tông màu, dùng chung cho effect và cho bước Màn hình của trang phân tích (book.py cắt từ đây).
   spec.post = [{id, kind, curve: [[giây, 0..1], …], hold: true nếu nhảy bậc, at: [x,y,z] mét hoặc center: [ngang, dọc] 0..1 tính từ góc trên trái, …số của từng kind}] */
const HAUKY = (() => {
  const KIND = { chroma: 1, radial: 1, smear: 1, blur: 1, shock: 1, edge: 1, grade: 1, twotone: 1, invert: 1, flash: 1, vignette: 1, lines: 1, grain: 1, warp: 1 };
  const BEND = `uniform vec4 uWarpA[6],uWarpB[6]; // tâm, bán kính (phần bề cao), độ dời lớn nhất (phần bề cao) | số hạt nhiễu trên một bề cao, phần đẩy tỏa tâm, -, giờ riêng
float bh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float bn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(bh(i),bh(i+vec2(1,0)),f.x),mix(bh(i+vec2(0,1)),bh(i+vec2(1,1)),f.x),f.y);}
vec2 bend(vec2 uv,vec2 asp){vec2 o=vec2(0.0);for(int i=0;i<6;i++){vec4 A=uWarpA[i],B=uWarpB[i];if(A.w<=0.0)continue;vec2 d=(uv-A.xy)*asp;float r=length(d),m=1.0-smoothstep(0.35,1.0,r/A.z);if(m<=0.0)continue;vec2 q=d*B.x+float(i)*13.7;vec2 n=vec2(bn(q+vec2(0.0,B.w)),bn(q+vec2(31.7,-B.w)))*2.0-1.0;o-=(n*(1.0-B.y)+d/max(r,1e-4)*B.y)*A.w*m/asp;}return o;}
`;
  const WARP_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t;uniform vec2 uRes;${BEND}void main(){vec2 o=bend(uv,vec2(uRes.x/uRes.y,1.0));if(dot(o,o)<1e-9)discard;O=texture(t,clamp(uv+o,0.0,1.0));}`;
  const FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t;uniform vec2 uRes;uniform float uT;
uniform vec4 uChroma,uRadial,uShock,uShockC,uEdge,uEdgeC,uEdgeD,uGrade,uTint,uTwo,uFlash,uVig,uLines,uInv,uInvC;uniform vec3 uTwoA,uTwoB,uVigC,uLinesC,uInvA,uInvB,uEdgeA,uEdgeB;uniform vec2 uLinesP,uSoft,uSmear;${BEND}uniform sampler2D tFilm;uniform vec4 uFilm;
// phim nhiễu rìa: ô xám, nửa đầu là màu A, nửa sau là màu B. uFilm: cột, hàng, khung lẻ, số khung (0 là không có phim)
float cell(float i,vec2 q){vec2 g=uFilm.xy,h=0.5*g/vec2(textureSize(tFilm,0));q=clamp(q,h,1.0-h);return texture(tFilm,(vec2(mod(i,g.x),g.y-1.0-floor(i/g.x))+q)/g).r;}
float film(float a,vec2 q){float i=floor(uFilm.z);return mix(cell(a+i,q),cell(a+min(i+1.0,uFilm.w-1.0),q),uFilm.z-i);}
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return vn(p)*0.55+vn(p*2.1+7.3)*0.3+vn(p*4.3+1.7)*0.15;}
// vân của nhiễu rìa tại d (tính từ tâm), đẩy ra ngoài một đoạn off: polar 0 là mảng loang, 1 là vòng và tia quanh tâm; ridge 1 là gân mảnh
float edgePat(vec2 d,float off,float k){float l=max(length(d),1e-4),r=l-off,s=uEdge.y;vec2 e=d/l;float n=fbm(e*r*s+vec2(k,11.3-k*0.6));
  float m=mix(smoothstep(0.38,0.75,n),smoothstep(0.74,1.0,1.0-abs(2.0*n-1.0)),uEdgeD.y);if(uEdgeC.w<=0.0)return m;float a=fbm(e*s*0.6+vec2(k*0.4,5.1)),g=0.5+0.5*sin(6.2832*(r*s*0.8+(a-0.5)*0.8)-k*2.0),f=fbm(vec2(r*s*0.8+3.3,a*3.0+k)),q=(0.3+0.7*smoothstep(0.36,0.62,a))*g*smoothstep(0.25,0.75,f);return mix(m,mix(q,smoothstep(0.05,1.0,q),0.5),uEdgeC.w);}
vec3 px3(vec2 p,vec2 r,vec2 g,vec2 b){return vec3(texture(t,clamp(p+r,0.0,1.0)).r,texture(t,clamp(p+g,0.0,1.0)).g,texture(t,clamp(p+b,0.0,1.0)).b);}
void main(){vec2 asp=vec2(uRes.x/uRes.y,1.0),p=uv;float corner=length(asp*0.5);
  if(uShock.x!=0.0){vec2 d=(p-uShockC.xy)*asp;float r=length(d),s=(r-uShock.y)/max(uShock.z,0.001);p-=(d/max(r,1e-4))*exp(-s*s)*uShock.x/asp;}
  p+=bend(uv,asp);vec2 r0=vec2(0.0),g0=vec2(0.0),b0=vec2(0.0);
  if(uChroma.x!=0.0){vec2 d=(p-uChroma.zw)*asp;float r=length(d)/corner;vec2 o=(d/max(length(d),1e-4))*uChroma.x*pow(r,uChroma.y)/asp;r0=o;b0=-o;}
  float we=0.0;vec2 en=vec2(0.0);if(uEdge.x!=0.0||uEdgeC.z!=0.0){vec2 d=(uv-uEdgeC.xy)*asp;float k=uT*uEdge.w,l=length(d)/corner;we=smoothstep(uEdge.z,1.0,l);
    if(uFilm.w>0.0){we=1.0;en=vec2(film(0.0,uv),film(uFilm.w,uv));}else en=vec2(edgePat(d,0.0,k),edgePat(d,uEdgeD.x*l,k+uEdgeD.z));vec2 o=(d/max(length(d),1e-4))*(en.x+en.y-0.6)*uEdge.x*we/asp;r0-=o;b0+=o;}
  vec3 c=vec3(0.0);float n=1.0;
  if(uRadial.x!=0.0||uSoft.x>0.0||dot(uSmear,uSmear)>0.0){n=16.0;float j=h1(gl_FragCoord.xy+uT)-0.5;vec2 d=p-uRadial.zw;for(int i=0;i<16;i++){float f=(float(i)+0.5+j)/16.0,a=float(i)*2.39996;c+=px3(p-d*uRadial.x*f+uSmear*(f-0.5)+vec2(cos(a),sin(a))*sqrt(f)*uSoft.x/asp,r0,g0,b0);}c/=n;}
  else c=px3(p,r0,g0,b0);
  c+=(en.x*uEdgeA+en.y*uEdgeB)*we*uEdgeC.z;c=max(c,0.0);
  if(uGrade.w>0.0){vec3 g=c*uGrade.x*uTint.rgb;g=(g-0.5)*uGrade.y+0.5;float l=dot(g,vec3(0.2126,0.7152,0.0722));g=mix(vec3(l),g,uGrade.z);c=mix(c,max(g,0.0),uGrade.w);}
  if(uTwo.x>0.0){float l=dot(c,vec3(0.2126,0.7152,0.0722));c=mix(c,mix(uTwoA,uTwoB,smoothstep(uTwo.y-uTwo.z,uTwo.y+uTwo.z,l)),uTwo.x);}
  if(uInv.x>0.0){vec3 a=clamp(c,0.0,1.0);float l=dot(a,vec3(0.2126,0.7152,0.0722)),m=min(1.0,mix(l,max(a.r,max(a.g,a.b)),0.15)*1.25),r=length((uv-uInvC.xy)*asp)/corner;vec3 v=mix(1.0-a,vec3(1.0-m),uInv.w)*uInv.y*mix(uInvA,uInvB,smoothstep(uInvC.z,uInvC.w,r));c=mix(c,mix(v,max(v,a),uInv.z*smoothstep(0.14,0.45,l)),uInv.x);}
  c=mix(c,uFlash.rgb,uFlash.a);
  if(uVig.x>0.0){float r=length((uv-0.5)*asp)/corner;c=mix(c,uVigC,uVig.x*smoothstep(uVig.y,uVig.y+uVig.z,r));}
  if(uLines.x>0.0){vec2 d=(uv-uLinesP)*asp;float r=length(d)/corner,a=atan(d.y,d.x)*uLines.y/6.28318,s=floor(uLines.w);float w=vn(vec2(a,s*17.0))*0.65+vn(vec2(a*2.7,s*31.0+5.0))*0.35;c=mix(c,uLinesC,uLines.x*smoothstep(0.62,0.7,w)*smoothstep(uLines.z,uLines.z+0.35,r+(w-0.7)*0.4));}
  if(uSoft.y>0.0)c+=(h1(gl_FragCoord.xy*0.5+fract(uT*7.13)*97.0)-0.5)*uSoft.y;
  O=vec4(clamp(c,0.0,1.0),1.0);}`;
  const NAMES = ['t', 'uRes', 'uT', 'uChroma', 'uRadial', 'uShock', 'uShockC', 'uEdge', 'uEdgeC', 'uEdgeA', 'uEdgeB', 'uEdgeD', 'uGrade', 'uTint', 'uTwo', 'uTwoA', 'uTwoB', 'uFlash', 'uVig', 'uVigC', 'uLines', 'uLinesC', 'uLinesP', 'uInv', 'uInvA', 'uInvB', 'uInvC', 'uSoft', 'uSmear', 'tFilm', 'uFilm', 'uWarpA[0]', 'uWarpB[0]'];
  const hex = (c, d) => { if (Array.isArray(c)) return c; const s = String(c || d); return [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16) / 255); };
  function at(q, t) { // độ mạnh 0..1 ở giây t, ngoài hai đầu curve là 0
    const k = q.curve || []; if (!k.length || t < k[0][0] - 1e-6 || t > k[k.length - 1][0] + 1e-6) return 0; let i = 0; while (i < k.length - 1 && k[i + 1][0] <= t + 1e-6) i++;
    if (q.hold || i === k.length - 1) return k[i][1]; const [a, x] = k[i], [b, y] = k[i + 1]; return x + (y - x) * (t - a) / (b - a);
  }
  /* mỗi loại một kết quả: cùng loại đang chạy cùng lúc thì lấy cái mạnh hơn. calm: người xem chọn giảm chuyển động, bỏ chớp, âm bản, hai tông và rung */
  function live(list, t, o = {}) {
    const m = {}; for (const q of list || []) { if (!KIND[q.kind] || (o.skip && o.skip[q.id]) || (o.calm && ['flash', 'invert', 'twotone', 'lines'].includes(q.kind))) continue; const k = at(q, t); if (q.kind === 'warp') { if (k > .001) { m.warp = m.warp || { q, k: 1, all: [] }; m.warp.all.push({ q: q.params ? { ...q, ...q.params } : q, k }); } continue; } if (k > .001 && (!m[q.kind] || k > m[q.kind].k)) m[q.kind] = { q: q.params ? { ...q, ...q.params } : q, k }; } /* thông số nằm thẳng trong mục hoặc trong params đều được */ return m;
  }
  function bendAt(f4, m, t, mid) { const A = new Float32Array(24), B = new Float32Array(24); (m.warp ? m.warp.all : []).slice(0, 6).forEach((w, i) => { const Q = w.q; A.set([...mid(Q), Q.radius || .28, w.k * (Q.amount == null ? .006 : Q.amount)], i * 4); B.set([Q.scale || 18, Q.push || 0, 0, (t - Q.curve[0][0]) * (Q.speed == null ? 3 : Q.speed) + i * 5], i * 4); }); f4('uWarpA[0]', A); f4('uWarpB[0]', B); }
  function putBend(gl, u, m, t, w, h, spot) { gl.uniform1i(u.t, 0); gl.uniform2fv(u.uRes, [w, h]); bendAt((n, a) => u[n] && gl.uniform4fv(u[n], a), m, t, q => { const c = q && (q.at && spot ? spot(q.at) : q.center) || [.5, .5]; return [c[0], 1 - c[1]]; }); }
  function put(gl, u, m, t, w, h, spot, film) { // spot([x,y,z]) → [ngang, dọc] 0..1 từ góc trên trái
    const f4 = (n, a) => u[n] && gl.uniform4fv(u[n], a), f3 = (n, a) => u[n] && gl.uniform3fv(u[n], a), f2 = (n, a) => u[n] && gl.uniform2fv(u[n], a);
    const mid = q => { const c = q && (q.at && spot ? spot(q.at) : q.center) || [.5, .5]; return [c[0], 1 - c[1]]; }, k = n => m[n] ? m[n].k : 0, v = (n, x, d) => m[n] && m[n].q[x] != null ? m[n].q[x] : d, q = n => m[n] && m[n].q;
    gl.uniform1i(u.t, 0); f2('uRes', [w, h]); gl.uniform1f(u.uT, t);
    f4('uChroma', [k('chroma') * v('chroma', 'amount', .01), v('chroma', 'power', 1.5), ...mid(q('chroma'))]); f4('uRadial', [k('radial') * v('radial', 'amount', .12), 0, ...mid(q('radial'))]);
    const s = q('shock'), c = s && s.curve, life = s ? Math.min(1, Math.max(0, (t - c[0][0]) / (c[c.length - 1][0] - c[0][0] || 1))) : 0, [r0, r1] = s && s.radius || [.05, .7]; f4('uShock', [k('shock') * v('shock', 'amount', .03), r0 + (r1 - r0) * (1 - (1 - life) ** 2), v('shock', 'width', .08), 0]); f4('uShockC', [...mid(s), 0, 0]);
    f4('uEdge', [k('edge') * v('edge', 'amount', .03), v('edge', 'scale', 5), v('edge', 'inner', .45), v('edge', 'speed', 1.5)]); f4('uEdgeC', [...mid(q('edge')), k('edge') * v('edge', 'ink', .5), v('edge', 'polar', 0)]); f4('uEdgeD', [v('edge', 'split', 0), v('edge', 'ridge', 0), v('edge', 'apart', 4), 0]); f3('uEdgeA', hex(v('edge', 'colorA'), '#a01020')); f3('uEdgeB', hex(v('edge', 'colorB'), '#1828a0'));
    f4('uGrade', [2 ** v('grade', 'exposure', 0), v('grade', 'contrast', 1), v('grade', 'saturation', 1), k('grade')]); f4('uTint', [...hex(v('grade', 'tint'), '#ffffff'), 1]);
    f4('uTwo', [k('twotone'), v('twotone', 'threshold', .4), Math.max(.002, v('twotone', 'soft', .03)), 0]); f3('uTwoA', hex(v('twotone', 'dark'), '#000000')); f3('uTwoB', hex(v('twotone', 'light'), '#ffffff'));
    f4('uInv', [k('invert'), v('invert', 'gain', 1), v('invert', 'keep', 0), v('invert', 'mono', 0)]); f3('uInvA', hex(v('invert', 'colorIn'), '#ffffff')); f3('uInvB', hex(v('invert', 'colorOut'), '#ffffff')); f4('uInvC', [...mid(q('invert')), ...v('invert', 'spread', [.15, .9])]); f4('uFlash', [...hex(v('flash', 'color'), '#ffffff'), k('flash') * v('flash', 'amount', .8)]);
    f4('uVig', [k('vignette') * v('vignette', 'amount', .6), v('vignette', 'inner', .45), Math.max(.01, v('vignette', 'soft', .55)), 0]); f3('uVigC', hex(v('vignette', 'color'), '#000000'));
    f4('uLines', [k('lines') * v('lines', 'amount', .8), v('lines', 'count', 90), v('lines', 'inner', .45), t * v('lines', 'rate', 15)]); f3('uLinesC', hex(v('lines', 'color'), '#ffffff')); f2('uLinesP', mid(q('lines')));
    const g = film && m.edge && m.edge.q.tex && m.edge.q.grid, nf = g ? m.edge.q.frames || Math.floor(g[0] * g[1] / 2) : 0; f4('uFilm', g ? [g[0], g[1], Math.min(nf - 1, Math.max(0, (t - (m.edge.q.t0 || 0)) * (m.edge.q.fps || 10))), nf] : [1, 1, 0, 0]);
    bendAt(f4, m, t, mid);
    const sm = k('smear') * v('smear', 'amount', .02), sa = v('smear', 'angle', 0) * Math.PI / 180; f2('uSmear', [sm * Math.cos(sa) * h / w, -sm * Math.sin(sa)]); // nhòe một hướng: góc 0 là ngang, dương là nghiêng xuống phải, đúng như detail.py smear in ra
    f2('uSoft', [k('blur') * v('blur', 'amount', .012), k('grain') * v('grain', 'amount', .06)]);
  }
  return { KIND, FS, WARP_FS, NAMES, at, live, put, putBend };
})();
/* ==/HAUKY== */

/* ---------- OBJ ---------- */
function parseObj(src) {
  const v = [], t = [], key = new Map(), P = [], U = [], src_ = [], I = [];
  for (const line of src.split('\n')) {
    const a = line.trim().split(/\s+/);
    if (a[0] === 'v') v.push([+a[1], +a[2], +a[3]]); else if (a[0] === 'vt') t.push([+a[1], +a[2]]);
    else if (a[0] === 'f') {
      const f = a.slice(1).map(q => { if (!key.has(q)) { const [i, j] = q.split('/').map(Number); key.set(q, P.length); P.push(v[i - 1]); U.push(t[(j || 1) - 1] || [0, 0]); src_.push(v[i - 1]); } return key.get(q); });
      for (let i = 2; i < f.length; i++) I.push(f[0], f[i - 1], f[i]);
    }
  }
  return { P, U, I };
}
function build(m, unit) {
  const N = new Map(), k = p => p.map(x => Math.round(x * 1e4)).join();
  for (let i = 0; i < m.I.length; i += 3) { const [a, b, c] = [0, 1, 2].map(j => m.P[m.I[i + j]]), n = cross(sub(b, a), sub(c, a)); for (const p of [a, b, c]) { const q = k(p); N.set(q, add(N.get(q) || [0, 0, 0], n)); } }
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const p of m.P) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], p[i]); hi[i] = Math.max(hi[i], p[i]); }
  /* cỡ 1 = đường kính lớn nhất trên mặt đất (hoặc cạnh dài nhất nếu mesh đứng) */
  const s = unit || 1 / Math.max(hi[0] - lo[0], hi[2] - lo[2], (hi[0] - lo[0] < 1e-3 || hi[2] - lo[2] < 1e-3) ? hi[1] - lo[1] : 0);
  const d = new Float32Array(m.P.length * 8); m.P.forEach((p, i) => { const n = norm(N.get(k(p))); d.set([p[0] * s, p[1] * s, p[2] * s, m.U[i][0], m.U[i][1], ...n], i * 8); });
  return { data: d, index: new Uint16Array(m.I), size: sub(hi, lo).map(x => x * s) };
}
const QUAD = { P: [[-.5, -.5, 0], [.5, -.5, 0], [-.5, .5, 0], [.5, .5, 0]], U: [[0, 0], [1, 0], [0, 1], [1, 1]], I: [0, 1, 2, 2, 1, 3] };

/* ---------- đường cong 3D: Catmull-Rom chia đều theo độ dài; sharp giữ nguyên góc gãy cho tia sét ---------- */
function woven(P, knot, per = 16) { // knot .5: mốc theo căn khoảng cách, điểm thưa dày lệch nhau vẫn không lố, không thắt nút
  const n = P.length, q = [], G = [sub(mul(P[0], 2), P[1]), ...P, sub(mul(P[n - 1], 2), P[n - 2])], w = (a, b, x, s, e) => a.map((v, j) => mix(v, b[j], (x - s) / (e - s)));
  for (let i = 1; i < n; i++) { const [a, b, c, d] = G.slice(i - 1, i + 3), t = [0]; [[a, b], [b, c], [c, d]].forEach(([u, v]) => t.push(t[t.length - 1] + Math.max(Math.pow(len(sub(v, u)), knot), 1e-5)));
    for (let k = 0; k < per; k++) { const x = mix(t[1], t[2], k / per), A = w(a, b, x, t[0], t[1]), B = w(b, c, x, t[1], t[2]), D = w(c, d, x, t[2], t[3]); q.push(w(w(A, B, x, t[0], t[2]), w(B, D, x, t[1], t[3]), x, t[1], t[2])); } }
  q.push(P[n - 1]); return q;
}
function resample(P, N, sharp, knot) {
  let q = P; if (!sharp && knot && P.length > 2) q = woven(P, knot); else if (!sharp && P.length > 2) { q = []; const n = P.length, g = i => i < 0 ? sub(mul(P[0], 2), P[1]) : i >= n ? sub(mul(P[n - 1], 2), P[n - 2]) : P[i]; for (let i = 0; i < n - 1; i++) for (let k = 0; k < 12; k++) { const t = k / 12, a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2); q.push([0, 1, 2].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); } q.push(P[n - 1]); }
  const D = [0]; for (let i = 1; i < q.length; i++) D.push(D[i - 1] + len(sub(q[i], q[i - 1]))); const L = D[D.length - 1] || 1e-6; if (sharp) return { P: q, S: D.map(x => x / L), L };
  const o = [], S = []; let j = 0; for (let i = 0; i <= N; i++) { const x = L * i / N; while (j < D.length - 2 && D[j + 1] < x) j++; const k = (x - D[j]) / (D[j + 1] - D[j] || 1e-6); o.push(add(q[j], mul(sub(q[j + 1], q[j]), clamp(k, 0, 1)))); S.push(i / N); } return { P: o, S, L };
}

/* ---------- mô phỏng ---------- */
const FLOATS = 24, R = (r, v, d) => v == null ? d : Array.isArray(v) ? mix(v[0], v[1], r()) : v;
function prepare(L, C) {
  const r = rng(L.id + '#' + (L.seed || 0)), E = L.emit || {}, M = L.move || {}, pts = E.points, n = pts ? pts.length : (L.count || 1), out = [];
  for (let i = 0; i < n; i++) {
    const q = pts ? pts[i] : {}, p = { i, seed: r(), birth: (q.delay != null ? q.delay : (L.delay || 0)) + (L.stagger || 0) * (E.order ? i / Math.max(1, n - 1) : r()), life: q.life || R(r, L.life, .5) };
    p.life *= q.lifeScale || 1; p.size = q.size != null ? q.size * (L.sizeScale || 1) : R(r, L.size, 1); p.len = q.len; p.wid = q.wid; p.flat = q.flat; p.rot = R(r, q.rot != null ? q.rot : L.rot, 0) * RAD; p.from = q.from; p.drift = q.drift; p.roll = q.roll; p.spin = R(r, q.spin != null ? q.spin : L.spin, 0) * RAD * (L.spinBoth && r() < .5 ? -1 : 1);
    p.frame = Math.floor(r() * 97); if (q.frame != null) p.frame = q.frame; p.early = q.early || 0; p.heat = q.heat != null ? q.heat : R(r, L.heat, 1); p.gain = R(r, L.gain, 1);
    const at = q.at || E.at || [0, 0, 0]; let d;
    if (q.to) { d = sub(q.to, at); p.dist = M.type ? len(d) : 0; d = norm(d); if (q.reach && M.type) p.dist /= C.travel(M.speed || 'burst-speed', clamp((q.reach - p.birth) / (M.over || p.life), .02, 1)); }
    else {
      const a = (E.arc ? mix(E.arc[0], E.arc[1], E.order ? i / n : r()) * RAD : r() * Math.PI * 2), y = (Array.isArray(E.pitch) ? mix(E.pitch[0], E.pitch[1], Math.pow(r(), E.low || 1)) : (E.pitch || 0)) * RAD; d = [Math.cos(y) * Math.cos(a), Math.sin(y), Math.cos(y) * Math.sin(a)];
      if (M.dir) { const s = (M.spread || 0) * RAD, b = norm(M.dir), k = norm(cross(b, Math.abs(b[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), w = r() * Math.PI * 2; d = spin(spin(b, k, s * Math.sqrt(r())), b, w); }
      p.dist = R(r, M.dist, 0); if (M.stretch) { d = [d[0] * M.stretch[0], d[1] * M.stretch[1], d[2] * M.stretch[2]]; p.dist *= len(d); d = norm(d); }
    }
    const rad = R(r, E.r, 0) * (E.fill ? Math.sqrt(r()) : 1), flat = E.flat == null ? 1 : E.flat;
    p.dir = d; p.at = add(at, [d[0] * rad, d[1] * rad * flat, d[2] * rad]);
    p.home = q.to || p.at; p.ax = norm([r() - .5, r() - .5, r() - .5]); p.b1 = norm(cross(p.ax, [.3, .9, .2])); p.phase = r() * 6.283; if (q.phase != null) p.phase = q.phase * RAD; p.wave = q.wave; if (q.seed != null) p.seed = q.seed; // seed: 0 là không lệch ngẫu nhiên, để hoa văn khớp với vật khác
    if (M.type === 'fall') { p.rest = q.rest || add(p.at, mul([d[0], 0, d[2]], p.dist)); p.T = R(r, M.time, .4); p.apex = R(r, M.apex, .5) * (q.apex || 1); }
    if (q.track) { const k = p.track = q.track, n = k.length; p.at = k[0][1]; if (n > 1) p.dir = norm(sub(k[n - 1][1], k[n - 2][1])); } // quỹ đạo có sẵn: [[giây từ lúc sinh, [x,y,z]], …]
    if (q.pose) { p.pose = q.pose; p.at = p.home = q.pose[0][1].slice(0, 3); } // vật cầm tay: [[giây từ lúc sinh, [gốc xyz, hướng dọc xyz, hướng lưỡi xyz]], …]
    if (q.dir) p.dir = norm(q.dir); if (q.up) p.up = norm(q.up); if (q.nrm) p.nrm = norm(q.nrm); if (q.film) p.film = q.film; /* film: [[phần đời, bước thứ mấy]…], mỗi mảng có giờ flipbook riêng */ /* up: trục dài của tấm đứng yên trong thế giới dù hạt bay hướng khác, cho mảng vẽ sẵn dáng */ p.tumble = (q.tumble || 0) * RAD; // dir: hướng trục khi đã có track; tumble: độ lộn nhào quanh trục ngang cả đời
    if (q.gust) p.gust = q.gust;
    if (q.path) { const N = L.segments || 40; p.path = resample(q.path, N, L.sharp, L.knot); if (q.path2) p.path2 = resample(q.path2, N, false, L.knot); }
    out.push(p);
  }
  return out;
}
function where(L, p, age, C) { // vị trí hạt ở tuổi age (giây)
  const M = L.move || {}, u = clamp(age / p.life, 0, 1);
  if (p.pose) return C.at(p.pose, age).slice(0, 3);
  if (p.track) return C.at(p.track, age);
  if (M.type === 'orbit') { const c = M.at, a = (M.turn || 0) * RAD * (.7 + .6 * p.seed) * C.at(M.turnCurve || 'linear', u); return add(c, mul(spin(sub(p.at, c), norm(M.axis), a), C.at(M.radius, u))); } // xoắn quanh tâm, bán kính theo curve
  if (M.type === 'fly') { const q = clamp(age / (M.time || p.life), 0, 1), b = M.via; return b ? add(add(mul(M.from, (1 - q) * (1 - q)), mul(b, 2 * q * (1 - q))), mul(M.to, q * q)) : add(M.from, mul(sub(M.to, M.from), q)); }
  if (M.type === 'fall') { // cung rơi, một cú nảy thấp, rồi nằm yên
    const a = p.at, b = p.rest, T = p.T, h = p.apex, T2 = T * .42, x = age / T, y = (age - T) / T2, k = .86;
    const lerp3 = q => [mix(a[0], b[0], q), 0, mix(a[2], b[2], q)];
    if (x < 1) { const o = lerp3(x * k); o[1] = mix(a[1], b[1], x) + 4 * h * x * (1 - x); return o; }
    if (y < 1) { const o = lerp3(mix(k, 1, y)); o[1] = b[1] + 4 * h * .11 * y * (1 - y); return o; }
    return b;
  }
  const uo = M.over ? clamp(age / M.over, 0, 1) : u; // over: đường bay tính theo số giây này, không theo đời hạt
  let o = p.dist ? add(p.at, mul(p.dir, p.dist * C.travel(M.speed || 'burst-speed', uo))) : p.at;
  if (p.drift) o = add(o, mul(p.drift, C.at(M.driftCurve || 'linear', uo)));
  if (M.out) { const c = M.out.from || [0, 0, 0]; o = add(c, mul(sub(o, c), C.at(M.out.curve, u))); } // chỗ bám dạt ra theo khối đang nở
  if (M.gravity) o = add(o, [0, -.5 * M.gravity * age * age, 0]);
  if (M.drift) o = add(o, mul(M.drift, age));
  if (M.rise) o = add(o, [0, M.rise * C.travel(M.riseCurve || [[0, 1], [1, .35]], u), 0]);
  if (M.swirl) { const w = M.swirl * Math.min(1, u * (M.swirlRate || 1)), f = M.freq || 3; o = add(o, [Math.sin(p.phase + age * f) * w, 0, Math.cos(p.phase * 1.7 + age * f * .8) * w]); }
  if (o[1] < (M.floor == null ? -9 : M.floor)) o[1] = M.floor;
  return o;
}

/* ---------- renderer ---------- */
async function create(canvas, pack) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  if (!gl) throw Error('Trình duyệt không có WebGL2.');
  if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw Error('Card đồ họa không vẽ được buffer HDR.');
  gl.getExtension('OES_texture_float_linear');
  const spec = pack.spec, C = curves(pack.curves);
  function program(v, f, name) {
    const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(name + ': ' + gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(name + ': ' + gl.getProgramInfoLog(p));
    const u = {}; for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); } return { p, u };
  }
  const fam = {}; for (const f of new Set(spec.layers.map(l => l.family))) fam[f] = program(VS, FS(f), f);
  const pStage = program(STAGE_VS, STAGE_FS, 'stage'), pDown = program(QUAD_VS, DOWN_FS, 'down'), pUp = program(QUAD_VS, UP_FS, 'up'), pLamp = program(QUAD_VS, LAMP_FS, 'lamp'), pOut = program(QUAD_VS, OUT_FS, 'out'), pFuse = program(QUAD_VS, FUSE_FS, 'fuse'), pPost = (spec.post || []).some(q => HAUKY.KIND[q.kind]) ? program(QUAD_VS, HAUKY.FS, 'post') : null, bends = (spec.post || []).filter(q => q.kind === 'warp'), pBend = bends.length ? program(QUAD_VS, HAUKY.WARP_FS, 'warp') : null;
  /* texture */
  const sampler = w => { const s = gl.createSampler(); gl.samplerParameteri(s, gl.TEXTURE_WRAP_S, w); gl.samplerParameteri(s, gl.TEXTURE_WRAP_T, w); gl.samplerParameteri(s, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.samplerParameteri(s, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.samplerParameterf(s, e.TEXTURE_MAX_ANISOTROPY_EXT, 8); return s; };
  const S = { Repeat: sampler(gl.REPEAT), Clamp: sampler(gl.CLAMP_TO_EDGE), RepeatU: sampler(gl.REPEAT) }, tex = {}; gl.samplerParameteri(S.RepeatU, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  async function load(src, linear, flip) {
    const im = new Image(); im.src = src; await im.decode(); const t = gl.createTexture(); t.dim = [im.naturalWidth, im.naturalHeight]; gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, flip); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, linear ? gl.RGBA8 : gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D); return t;
  }
  const solid = v => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([v, v, v, 255])); gl.generateMipmap(gl.TEXTURE_2D); return t; };
  tex.white = solid(255); tex.gray = solid(128); tex.black = solid(0);
  await Promise.all(Object.entries(pack.textures).map(async ([id, src]) => { tex[id] = await load(src, /^(normal|puff|real)/.test(id) || !!((pack.texinfo || {})[id] || {}).own, true); }));
  /* dải màu theo tuổi: ngang là độ xám của texture, dọc là tuổi; nửa dưới dải nóng, nửa trên dải nguội */
  const ramps = new Map();
  for (const L of spec.layers) {
    const r = (L.params || {}).ramp; if (!r) continue; const W = 256, H = 64, d = new Float32Array(W * H * 2 * 4), root = k => k.map(([u, c]) => [u, c.flat().map(x => Math.pow(x, 1 / 2.4))]);
    [r.hot, r.cool || r.hot].map(root).forEach((k, n) => { for (let y = 0; y < H; y++) { const c = C.at(k, y / (H - 1)), stops = r.pos.map((p, i) => [p, c.slice(i * 3, i * 3 + 3)]); for (let x = 0; x < W; x++) d.set([...C.at(stops, x / (W - 1)).map(v => Math.pow(v, 2.4)), 1], ((n * H + y) * W + x) * 4); } });
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, W, H * 2, 0, gl.RGBA, gl.FLOAT, d); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 0); ramps.set(L.id, t);
  }
  const st = spec.stage || {}, plate = pack.plate && await load(pack.plate, true, false), stand = pack.standee && await load(pack.standee, true, false);
  /* mesh */
  const inst = gl.createBuffer(), geo = {};
  function vao(g, dyn) {
    const a = gl.createVertexArray(), b = gl.createBuffer(), e = gl.createBuffer(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, g.data, dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    for (const [i, n, o] of [[0, 3, 0], [1, 2, 12], [2, 3, 20]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, 32, o); }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.index, dyn ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, inst); for (let i = 0; i < 6; i++) { gl.enableVertexAttribArray(3 + i); gl.vertexAttribPointer(3 + i, 4, gl.FLOAT, false, FLOATS * 4, i * 16); gl.vertexAttribDivisor(3 + i, 1); }
    return { a, b, e, n: g.index.length, size: g.size };
  }
  geo.quad = vao(build(QUAD, 1)); for (const [id, s] of Object.entries(pack.meshes)) geo[id] = vao(build(parseObj(s)));
  const dynVao = vao({ data: new Float32Array(8), index: new Uint16Array(3) }, true);
  /* sân khấu */
  const blocks = [], held = {}; let pBlock = null;
  function block(A) { // chân, mặt trước, rồi lưới; que khai theo hệ của khối nên đi theo khi khối nghiêng hay lùi
    const g = blockMesh(A), a = gl.createVertexArray(), b = gl.createBuffer(), e = gl.createBuffer(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, g.d, gl.STATIC_DRAW); for (const j of [0, 1]) { gl.enableVertexAttribArray(j); gl.vertexAttribPointer(j, 3, gl.FLOAT, false, 24, j * 12); } gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.ix, gl.STATIC_DRAW);
    const s = gl.createVertexArray(), sb = gl.createBuffer(), v = []; for (let i = 0; i < 32; i++) { const p = [i, i + 1].map(k => [Math.cos(k / 16 * Math.PI), Math.sin(k / 16 * Math.PI)]); v.push(0, 0, 0, 0, 0, 0); for (const [x, z] of p) v.push(x, 0, z, x, 0, z); } gl.bindVertexArray(s); gl.bindBuffer(gl.ARRAY_BUFFER, sb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); for (const j of [0, 1]) { gl.enableVertexAttribArray(j); gl.vertexAttribPointer(j, 3, gl.FLOAT, false, 24, j * 12); } gl.bindVertexArray(null);
    pBlock = pBlock || program(BLOCK_VS, BLOCK_FS, 'block'); blocks.push({ A, a, s, cut: g.cut, tint: g.tint });
  }
  /* dáng của khối ở giây t: nghiêng quanh chân (dương là ngả ra sau), nén dọc, dời, rung */
  function poseBlock(A, t) {
    const f = norm([(A.face || [0, 0, 1])[0], 0, (A.face || [0, 0, 1])[2]]), r = cross(f, [0, 1, 0]), k = A.lean ? C.at(A.lean, t) * RAD : 0, q = A.squash ? C.at(A.squash, t) : 1, w = 1 / Math.sqrt(q), J = A.jitter, jk = J ? C.at(J.curve, t) * J.amp : 0;
    const y = [-f[0] * Math.sin(k), Math.cos(k), -f[2] * Math.sin(k)], z = add(mul(f, Math.cos(k)), [0, Math.sin(k), 0]), m = add(A.move ? C.at(A.move, t) : [0, 0, 0], J ? [Math.sin(t * J.freq) * jk, 0, Math.sin(t * J.freq * 1.31 + 2) * jk] : [0, 0, 0]), o = add(A.foot, m), X = mul(r, w), Y = mul(y, q), Z = mul(z, w), g = v => sub(v, A.foot);
    const turn = v => { const a = dot(v, r), b = v[1], c = dot(v, f); return add(mul(X, a), add(mul(Y, b), mul(Z, c))); };
    return { o, R: [...X, ...Y, ...Z], turn: v => norm(turn(v)), move: P => add(o, turn(g(P))) };
  }
  function stageMesh(tris) { const a = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(tris.flat()), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 12, 0); return { a, n: tris.length }; }
  const G = 40, floor = stageMesh([[-G, 0, G], [G, 0, G], [-G, 0, -G], [-G, 0, -G], [G, 0, G], [G, 0, -G]]);
  let walls = null, person = null;
  if (plate && st.walls) { const h = st.wallHeight || 16, t = []; for (let i = 1; i < st.walls.length; i++) { const a = st.walls[i - 1], b = st.walls[i]; t.push([a[0], 0, a[1]], [b[0], 0, b[1]], [a[0], h, a[1]], [a[0], h, a[1]], [b[0], 0, b[1]], [b[0], h, b[1]]); } walls = stageMesh(t); }
  if (stand && st.standee) { const q = st.standee, x = q.foot[0], z = q.foot[2], w = 2.4, h = 2.6; person = stageMesh([[x - w, -.05, z], [x + w, -.05, z], [x - w, h, z], [x - w, h, z], [x + w, -.05, z], [x + w, h, z]]); }
  const actors = []; for (const [i, A] of (st.actors || []).entries()) {
    if (A.shape) { block(A); continue; }
    const g = A.grid, n = g.A.length / 3, d = new Float32Array(n * 10); for (let k = 0; k < n; k++) d.set([g.A[k * 3], g.A[k * 3 + 1], g.A[k * 3 + 2], g.B[k * 3], g.B[k * 3 + 1], g.B[k * 3 + 2], g.U[k * 2], g.U[k * 2 + 1], g.V[k * 2], g.V[k * 2 + 1]], k * 10);
    const ix = [], [nx, ny] = g.n; for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const k = y * (nx + 1) + x; ix.push(k, k + 1, k + nx + 1, k + nx + 1, k + 1, k + nx + 2); }
    const a = gl.createVertexArray(), b = gl.createBuffer(), e = gl.createBuffer(); gl.bindVertexArray(a); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); for (const [j, c, o] of [[0, 3, 0], [1, 3, 12], [2, 2, 24], [3, 2, 32]]) { gl.enableVertexAttribArray(j); gl.vertexAttribPointer(j, c, gl.FLOAT, false, 40, o); }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.STATIC_DRAW); gl.bindVertexArray(null);
    const im = []; for (const s of pack.actors[i]) im.push(await load(s, true, false)); actors.push({ A, a, n: ix.length, im });
  }
  const pActor = actors.length ? program(ACTOR_VS, ACTOR_FS, 'actor') : null;
  const refCam = st.camera ? camera(st.camera, st.camera.aspect || 16 / 9) : null;
  /* lớp */
  const layers = spec.layers.slice().sort((a, b) => a.order - b.order), parts = new Map(layers.map(l => [l.id, prepare(l, C)]));
  const winds = Object.fromEntries((spec.winds || []).map(q => [q.id, whirl(q, C)])), blow = L => winds[L.wind] || Object.values(winds)[0];
  for (const L of layers) for (const p of parts.get(L.id)) if (p.gust) { p.blown = gust(blow(L), p.gust, p, C); p.path = p.blown(p.birth + p.life * .5); p.reach = p.len || 1; p.len = p.path.L * p.reach; } // len của dải bám gió là phần đường nó phủ, 1 là phủ kín
  const groupAt = {}; for (const g of spec.groups || []) groupAt[g.id] = g.at || 0;
  /* buffer */
  let W = 0, H = 0, T = {};
  const target = (w, h, i, f, t) => { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, null); const lin = i !== gl.DEPTH_COMPONENT24; for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, p, lin ? gl.LINEAR : gl.NEAREST); for (const p of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, p, gl.CLAMP_TO_EDGE); return x; };
  const fbo = (c, d) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); if (c) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); if (d) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, d, 0); return f; };
  const wet = spec.layers.some(l => l.family === 'water' || l.family === 'splash') || (spec.post || []).some(q => q.kind === 'warp'), lamps = spec.layers.filter(l => l.family === 'water' && (l.params || {}).lamp);
  function resize(w, h) {
    if (w === W && h === H) return; for (const x of T.t || []) gl.deleteTexture(x); for (const x of T.f || []) gl.deleteFramebuffer(x); for (const x of T.r || []) gl.deleteRenderbuffer(x);
    W = w; H = h; canvas.width = w; canvas.height = h; const col = target(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), d1 = target(w, h, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT), d2 = target(w, h, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT), one = target(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), back = wet ? target(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT) : null; // back: cảnh chụp trước khi vẽ lớp trong suốt, cho nước khúc xạ
    T = { col, d1, d2, one, back, main: fbo(col, d1), copy: fbo(null, d2), fuse: fbo(one, d1), mips: [], t: [col, d1, d2, one], f: [] }; if (back) { T.back = back; T.t.push(back); T.snap = fbo(back); T.f.push(T.snap); } T.f.push(T.main, T.copy, T.fuse); if (lamps.length) { T.lamp = fbo(one); T.f.push(T.lamp); } T.r = [];
    /* khử răng cưa mép mesh và mép mảnh: cảnh vẽ vào buffer nhiều mẫu rồi gộp về T.col. spec.msaa: 0 là tắt */
    const ns = spec.layers.some(l => l.fuse) ? 0 : Math.min(spec.msaa == null ? 4 : spec.msaa, gl.getParameter(gl.MAX_SAMPLES)); T.flat = T.main;
    if (ns > 1) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); for (const [fmt, at] of [[gl.RGBA16F, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { const b = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, ns, fmt, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, b); T.r.push(b); } T.f.push(f); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) T.main = f; }
    if (pPost) { T.shot = target(w, h, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE); T.post = fbo(T.shot); T.t.push(T.shot); T.f.push(T.post); }
    for (let i = 0, a = w, b = h; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); const c = target(a, b, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), f = fbo(c); T.mips.push({ c, f, w: a, h: b }); T.t.push(c); T.f.push(f); }
  }
  const stats = { layers: 0, particles: 0, draws: 0 };
  const inUse = new Float32Array(FLOATS * 2048);
  function put(o, n, X, Y, Z, P, dp, h, m) { o.set([X[0], X[1], X[2], P[0], Y[0], Y[1], Y[2], P[1], Z[0], Z[1], Z[2], P[2], dp[0], dp[1], dp[2], dp[3], h[0], h[1], h[2], h[3], m[0], m[1], m[2], m[3]], n * FLOATS); }
  /* trạng thái một hạt ở thời điểm t; null khi chưa sinh hoặc đã chết */
  function state(L, p, t) {
    const age = L.loop ? ((t - p.birth) % L.loop + L.loop) % L.loop : t - p.birth; /* loop: chu kỳ giây, hạt sinh lại đúng chỗ cũ nên điểm nối khít */ if (age < 0 || age >= p.life) return null; const u = age / p.life, K = C.at; if (L.show && (age < L.show[0] || age >= L.show[1])) return null; // show: chỉ hiện từ giây này tới giây kia, để nối hai dáng vẽ của cùng một khối
   
    if (p.blown) { p.path = p.blown(t); p.len = p.path.L * p.reach; } // đường đi theo gió tính lại ở đúng lúc này
    let rgb = Array.isArray(L.hdr[0]) ? K(L.hdr, u) : L.hdr; const g = K(L.hdrCurve, u) * p.gain; rgb = mul(rgb, g);
    let a = K(L.alpha == null ? 1 : L.alpha, u) * K(L.alphaCurve, u) * seen; if (L.flicker) { const [w, d] = Array.isArray(L.flicker) ? L.flicker : [L.flicker, .45]; a *= 1 - d + d * Math.sin(p.phase + age * w); } // [rad/giây, biên độ]
    const f = L.frame; let fr = 0; if (f) fr = f.hold != null ? f.hold : f.run ? (p.frame % Math.floor(f.frames / f.run)) * f.run + Math.min(f.run - 1, Math.max(0, p.film ? K(p.film, u) : K(f.curve || 'linear', u) * (f.run - 1) + (p.early || 0))) : f.pick ? p.frame % f.frames : Math.min(f.frames - 1, (f.fps ? age * f.fps : K(f.curve || 'linear', u) * f.frames) + (f.start || 0));
    const m = L.morph && p.from ? clamp((age - L.morph[0]) / (L.morph[1] - L.morph[0]), 0, 1) : 1, mk = m * m * (3 - 2 * m); // morph: từ giây này tới giây kia dáng đầu biến thành dáng sau
    const D = [L.dpx == null && L.family === 'splash' ? 0 : K(L.dpx, u), p.roll != null ? p.roll * RAD * K(L.rollCurve || L.spinCurve || 'spin-ease', u) : L.dpy == null ? 0 : K(L.dpy, u), L.dpz == null ? 0 : K(L.dpz, u), L.dpw == null ? L.family === 'simple' ? K(L.blurCurve, u) : 0 : K(L.dpw, u)]; if (L.morph) { D[2] = p.from ? p.from.frame : 0; D[3] = m; }
    return { u, age, pos: where(L, p, age, C), size: (p.from ? mix(p.from.size, p.size, mk) : p.size) * K(L.sizeCurve, u), turn: p.from ? (1 - mk) * (((p.from.rot - p.rot / RAD + 540) % 360 + 360) % 360 - 180) * RAD : 0, rgb, a, dp: D, frame: fr, heat: p.heat * K(L.heatCurve, u) + (L.heatAdd ? K(L.heatAdd, u) : 0) };
  }
  /* rig: cả khối vẽ tay xoay theo camera quanh một tâm, nên góc nào cũng thấy đúng mặt đã vẽ. Ở camera đầu tiên phép xoay bằng 0. */
  let front = Object.values(spec.cameras)[0].pos;
  function rig(L, cam) {
    if (typeof L.stick === 'string' && held[L.stick]) return held[L.stick]; // bám theo khối: khối lùi, nghiêng, nén thì lớp đi theo
    if (!L.rig) return null; const c = L.rig.at || [0, .6, 0], a = sub(front, c), b = sub(cam.pos, c), full = Math.atan2(b[0], b[2]) - Math.atan2(a[0], a[2]);
    const yaw = full - (L.rig.sway || 0) * RAD * Math.sin(full), lean = (Math.asin(clamp(b[1] / len(b), -1, 1)) - Math.asin(clamp(a[1] / len(a), -1, 1))) * (Array.isArray(L.rig.tilt) ? L.rig.tilt[b[1] / len(b) > a[1] / len(a) ? 0 : 1] : L.rig.tilt || 0), side = norm(cross([0, 1, 0], [b[0], 0, b[2] + 1e-6]));
    const up = (L.rig.lift || 0) * Math.max(0, a[1] / len(a) - b[1] / len(b)); const turn = v => spin(spin(v, [0, 1, 0], yaw), side, -lean); return { turn, move: P => add([c[0], c[1] + up, c[2]], turn(sub(P, c))) }; // lift: camera thấp hơn góc ref thì nhấc khối lên, sàn không cắt phẳng đáy
  }
  /* sight: lớp đậm nhạt theo góc nhìn. near [a, b]: đủ khi camera lệch góc ref dưới a độ, tắt hẳn từ b độ. away [a, b]: ngược lại. up [a, b]: chỉ hiện khi camera cao hơn, từ a tới b độ. flat [a, b]: chỉ hiện khi camera thấp hơn. Dùng để chuyển giữa bản tách từ một góc ref và bản đủ 360° của CÙNG một hình */
  let seen = 1;
  function sight(L, cam) {
    const q = L.sight; if (!q) return 1; const c = q.at || [0, .6, 0], a = norm(sub(front, c)), b = norm(sub(cam.pos, c)), g = Math.acos(clamp(dot(a, b), -1, 1)) / RAD, e = Math.asin(clamp(b[1], -1, 1)) / RAD, up = (x, [m, n]) => { const k = clamp((x - m) / (n - m), 0, 1); return k * k * (3 - 2 * k); };
    return (q.near ? 1 - up(g, q.near) : 1) * (q.away ? up(g, q.away) : 1) * (q.up ? up(e, q.up) : 1) * (q.flat ? 1 - up(e, q.flat) : 1);
  }
  function placed(L, t, cam) { // chỗ đứng, ba trục đã nhân cỡ và trạng thái của từng hạt đang sống
    const list = [], K = C.at, G = rig(L, cam);
    for (const p of parts.get(L.id)) {
      const s = state(L, p, t); if (!s) continue; let X, Y, Z; const as = L.aspect || [1, 1], o = L.orient || 'billboard'; let a = p.rot + s.turn + p.spin * K(L.spinCurve || 'spin-ease', s.u), sx = s.size * as[0], sy = s.size * as[1], P = G ? G.move(s.pos) : s.pos;
      if (L.mirror && p.seed * 97 % 1 > .5) sx = -sx;
      if (L.aim) { const q = sub(P, G ? G.move(L.aim) : L.aim); a += Math.atan2(dot(q, cam.r), dot(q, cam.u) + .25); } // đỉnh ảnh luôn chỉ ra xa tâm nổ, ở mọi camera
      if (o === 'billboard') { X = cam.r; Y = cam.u; if (a) { X = spin(X, cam.f, a); Y = spin(Y, cam.f, a); } Z = mul(cam.f, -1); }
      else if (o === 'velocity' || o === 'radial') { // trục dài theo hướng bay; radial: chân đứng yên ở điểm chạm
        const H = p.pose && C.at(p.pose, s.age); Y = H ? norm(H.slice(3, 6)) : p.up ? p.up : G ? G.turn(p.dir) : p.dir; if (!H && !p.up && o === 'velocity' && (p.track || (L.move || {}).gravity)) { const q = where(L, p, Math.min(p.life, s.age + .012), C), d = sub(q, P); if (len(d) > 1e-5) Y = norm(d); }
        const v = p.nrm || norm(sub(cam.pos, P)); X = norm(cross(Y, v)); Z = cross(X, Y); // nrm: mảng nằm yên trong mặt vuông góc với nó, không quay về camera
        const l = K(L.lenCurve, s.u), w = K(L.widCurve, s.u); if (p.len != null) { sy = p.len * (L.lenScale || 1) * l; sx = (p.wid != null ? p.wid : p.len * .2) * (L.widScale || 1) * w; } else { sy *= l; sx *= w; }
        if (L.stretch) { const e = .5 / 30, q = where(L, p, Math.max(0, s.age - e), C); sy += len(sub(P, q)) / e * L.stretch; }
      }
      else if (o === 'stand') { // mesh mọc theo hướng at → to: gốc đứng yên, dài theo len × lenCurve, bề ngang theo wid × widCurve, không quay theo camera
        Y = p.dir; if (p.tumble) Y = spin(Y, norm(cross(Y, p.ax)), p.tumble * K(L.tumbleCurve || 'linear', s.u)); X = norm(cross(Y, Math.abs(Y[1]) > .95 ? [1, 0, 0] : [0, 1, 0])); Z = cross(X, Y); if (a) { X = spin(X, Y, a); Z = spin(Z, Y, a); }
        const l = (p.len != null ? p.len : s.size) * K(L.lenCurve, s.u), w = (p.wid != null ? p.wid : s.size) * K(L.widCurve, s.u) * K(L.sizeCurve, s.u); sy = l; sx = w;
      }
      else if (o === 'held') { const H = C.at(p.pose, s.age), e = H.slice(6, 9); Y = norm(H.slice(3, 6)); X = L.mesh === 'quad' ? norm(cross(Y, norm(sub(cam.pos, P)))) : norm(sub(e, mul(Y, dot(e, Y)))); Z = cross(X, Y); if (L.mesh === 'quad' && p.len != null) { sy = p.len * K(L.lenCurve, s.u); sx = (p.wid != null ? p.wid : p.len * .2) * K(L.widCurve, s.u); } } // tấm cầm tay (mesh quad): trục dài đứng yên trong thế giới, mặt quay về mắt // mesh cầm tay: trục y của mesh theo hướng dọc, trục x theo hướng lưỡi
      else if (o === 'ground') { X = [Math.cos(a), 0, Math.sin(a)]; Z = [-Math.sin(a), 0, Math.cos(a)]; Y = [0, 1, 0]; }
      else if (o === 'face') { Z = norm(L.axis); X = norm(cross([0, 1, 0], Z)); Y = cross(Z, X); if (a) { X = spin(X, Z, a); Y = spin(Y, Z, a); } } // tấm vuông góc với trục axis, xoay quanh chính trục đó
      else if (o === 'fixed') { X = [1, 0, 0]; Y = [0, 1, 0]; Z = [0, 0, 1]; const e = L.euler || [0, 0, 0]; for (const [k, q] of [[[0, 1, 0], e[1] * RAD + a], [[1, 0, 0], e[0] * RAD], [[0, 0, 1], e[2] * RAD]]) { X = spin(X, k, q); Y = spin(Y, k, q); Z = spin(Z, k, q); } if (G && L.rig) { X = G.turn(X); Y = G.turn(Y); Z = G.turn(Z); } }
      else if (o === 'upright') { const v = norm([cam.pos[0] - P[0], 0, cam.pos[2] - P[2]]); Y = [0, 1, 0]; X = norm(cross(Y, v)); Z = v; }
      else if (o === 'along') { Y = [0, 1, 0]; X = norm(L.axis || p.dir); Z = norm(cross(X, Y)); Y = cross(Z, X); if (a) { Y = spin(Y, X, a); Z = spin(Z, X, a); } }
      else { X = p.ax; Y = p.b1; Z = cross(X, Y); const q = L.move && L.move.type === 'fall' ? p.spin * Math.min(1, s.age / (p.T * 1.42)) + p.rot : a; Y = spin(Y, X, q); Z = spin(Z, X, q); }
      if (o === 'face') { const g = Math.abs(dot(Z, norm(sub(cam.pos, P)))), q = L.graze || [.12, .45], k = clamp((g - q[0]) / (q[1] - q[0]), 0, 1); s.a *= k * k * (3 - 2 * k); }
      const mesh = L.mesh !== 'quad'; let sz = mesh ? s.size : 1;
      if (L.scale3) { X = mul(X, s.size * L.scale3[0]); Y = mul(Y, s.size * L.scale3[1]); Z = mul(Z, s.size * L.scale3[2]); }
      else if (mesh && o !== 'velocity' && o !== 'radial' && o !== 'stand') { X = mul(X, sz); Y = mul(Y, sz * (p.flat || 1)); Z = mul(Z, sz); }
      else { X = mul(X, sx); Y = mul(Y, sy); Z = mul(Z, mesh ? sx : 1); }
      if (L.pivot) P = sub(P, add(mul(X, L.pivot[0] - .5), mul(Y, L.pivot[1] - .5)));
      if (!mesh && (L.family === 'simple' || L.family === 'gradient' && (L.params || {}).halo)) { const e = room(L); if (e > 0) { X = mul(X, 1 + 2 * e / ratio(L)); Y = mul(Y, 1 + 2 * e); } } // nới tấm quanh tâm sau khi đã đặt chân
      if (L.lift) P = [P[0], P[1] + L.lift, P[2]];
      list.push({ X, Y, Z, P, s, p, d: L.sort ? dot(sub(G ? G.move(p.home) : p.home, cam.pos), cam.f) : 0 }); // thứ tự theo chỗ đứng cuối: hai cụm lướt qua nhau không đổi lớp giữa chừng
    }
    if (L.sort) list.sort((a, b) => b.d - a.d); return list;
  }
  function instances(L, t, cam) {
    const list = placed(L, t, cam); list.forEach((q, i) => put(inUse, i, q.X, q.Y, q.Z, q.P, q.s.dp, [...q.s.rgb, q.s.a], [q.s.frame, q.p.seed, q.s.heat, q.s.u])); return list.length;
  }
  function ribbon(L, p, t, cam) { // dải: đầu ở vị trí hiện tại, đuôi ở vị trí trail giây trước
    const s = state(L, p, t); if (!s) return 0; const N = L.segments || 18, tr = L.trail || .15, d = [], ix = []; const w0 = (p.wid != null ? p.wid * (L.widScale || 1) : p.size);
    for (let i = 0; i <= N; i++) { const q = i / N, P = where(L, p, Math.max(0, L.anchored ? s.age * (1 - q) : s.age - q * tr), C), P2 = where(L, p, Math.max(0, (L.anchored ? s.age * (1 - q) : s.age - q * tr) - .008), C); let dir = sub(P, P2); if (len(dir) < 1e-5) dir = p.dir; const v = norm(sub(cam.pos, P)), n = mul(norm(cross(dir, v)), w0 * C.at(L.widCurve || 'ribbon-width', q) * C.at(L.sizeCurve, s.u) * .5); const wob = L.wobble ? Math.sin(q * 9 + p.phase) * L.wobble * q : 0, o = [P[0], P[1] + wob, P[2]]; d.push(...add(o, n), q, 1, 0, 1, 0, ...sub(o, n), q, 0, 0, 1, 0); if (i < N) { const k = i * 2; ix.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], s.dp, [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  /* tấm nới ra bao nhiêu (phần ô ảnh) để nhòe và quầng có chỗ loang, hình bên trong giữ nguyên cỡ */
  const room = L => { const P = L.params || {}, b = [].concat(P.blur || 0); if (P.noise && P.noise.colour) return 0; /* mask tự chừa chỗ cho quầng, không nới UV */ return (P.halo && P.halo[1] ? P.halo[0] : 0) + ((b[0] || 0) + (b[1] || 0)); };
  /* dài : rộng của một ô ảnh chính */
  const ratio = L => { const d = (tex[(L.tex || {}).main] || {}).dim || [1, 1], g = (L.frame || {}).grid || [1, 1]; return d[0] / g[0] / (d[1] / g[1]); };
  /* ảnh bị kéo mấy lần so với lúc vẽ: [dọc nhất, ngang nhất], 1 là đúng tỉ lệ; null khi lớp không mang hình (khối, mesh, ảnh trơn) */
  function stretch(L) {
    const id = (L.tex || {}).main; if (!id || id === 'white' || !(tex[id] || {}).dim || L.family === 'solid' || L.family === 'toon') return null; const K = C.at, A = (L.frame || {}).asp, a0 = ratio(L), P = L.params || {}, o = [];
    for (const p of parts.get(L.id)) {
      const a = A ? A[(p.frame || 0) % A.length] || a0 : a0; // ô ảnh giữ mảnh đã nén cho vừa ô: frame.asp là rộng : cao thật của từng ô
      if (L.mesh === 'path' && p.path) { if (L.uv === 'loop') { for (let i = 1; i < 10; i++) { const u = i / 10, k = p.path2 ? K(L.morphCurve || 'linear', u) : 0; o.push((p.path.L * (1 - k) + (p.path2 ? p.path2.L : 0) * k) / ((p.wid || .1) * Math.max(.05, K(L.widCurve, u) * K(L.sizeCurve, u)) * a * (L.turns || 1))); } continue; } /* vòng nở ra: đo suốt đời, không đo lúc mới sinh */ if (L.uv === 'even') { o.push(1 / ((P.mainUV || [1])[0] || 1)); continue; } if (L.uv === 'stroke') { for (let i = 1; i < 10; i++) o.push((p.len || (p.wid || .1) * a) / ((p.wid || .1) * a) * K(L.lenCurve, i / 10) / Math.max(.05, K(L.widCurve, i / 10))); continue; } let w = 0; for (let i = 0; i <= 20; i++) w = Math.max(w, K(L.profile, i / 20)); let b = 0; for (let i = 1; i < 10; i++) b = Math.max(b, K(L.widCurve, i / 10)); o.push(1 / ((P.mainUV || [1])[0] || 1) / ((p.wid || .1) * w * b * a)); }
      else if (L.mesh === 'quad' && !L.scale3) { const g = L.aspect || [1, 1], v = L.orient === 'velocity' || L.orient === 'radial' || L.orient === 'held'; for (let i = 1; i < 10; i++) { const l = v ? K(L.lenCurve, i / 10) : 1, w = v ? K(L.widCurve, i / 10) : 1; if (v && p.len != null) { if (l > .05 && w > .05) o.push(p.len * (L.lenScale || 1) * l / Math.abs((p.wid != null ? p.wid : p.len * .2) * (L.widScale || 1) * w) * a); } else if (l > .05 && w > .05) o.push(g[1] * l / (g[0] * w) * a); } }
    }
    if (!o.length) return null; o.sort((x, y) => x - y); return [o[Math.floor(o.length * .9)], o[Math.floor(o.length * .1)]];
  }
  /* ống 3D: mesh path có "tube" là số cạnh. u dọc ống, v quanh thân; bán kính = nửa bề rộng × profile. rim: mép ống mờ theo góc nhìn quanh trục, nên nhìn dọc trục vẫn thấy lòng tròn; rough: [biên độ, số gợn mỗi mét, tốc độ] cho mép không trơn như nhựa */
  function pipe(L, p, s, Q, wide, cam) {
    const K = C.at, A = p.path, n = Q.length, m = L.tube, d = [], ix = [], [r0, r1] = L.rim || [.02, .42], J = L.rough || [0, 2, 1], hd = K(L.head == null ? 1 : L.head, s.u), rep = L.around || 1, tile = i => (p.wid || .1) * Math.max(.25, K(L.profile, A.S[i])) * Math.PI * ratio(L) / rep, ax = norm(sub(Q[n - 1], Q[0]));
    let N1 = norm(cross(ax, Math.abs(ax[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), U = 0;
    for (let i = 0; i < n; i++) {
      const T = norm(sub(Q[Math.min(n - 1, i + 1)], Q[Math.max(0, i - 1)])), S = A.S[i], v = sub(cam.pos, Q[i]), e = sub(v, mul(T, dot(v, T))), el = len(e); N1 = norm(sub(N1, mul(T, dot(N1, T)))); const N2 = cross(T, N1);
      let r = wide * K(L.profile, S) * .5; if (L.nose) r *= hd > 1 ? 1 : Math.pow(clamp((hd - S) / (L.nose / A.L), 0, 1), .55); if (i) U += (S - A.S[i - 1]) * A.L / (.5 * (tile(i) + tile(i - 1)));
      for (let j = 0; j <= m; j++) { const a = 6.283185 * j / m, b = add(mul(N1, Math.cos(a)), mul(N2, Math.sin(a))), x = S * A.L * J[1] * 6.283, w = s.age * J[2] * 6.283, k = 1 + J[0] * (Math.sin(2 * a + x - w) + .6 * Math.sin(3 * a - 1.7 * x - 1.4 * w + 1)), g = el > 1e-3 ? clamp((Math.abs(dot(b, e)) / el - r0) / (r1 - r0), 0, 1) : 1; d.push(...add(Q[i], mul(b, r * k)), S, j / m * rep + (L.twist || 0) * S, 1 - g * g * (3 - 2 * g), S, U); }
      if (i < n - 1) for (let j = 0; j < m; j++) { const k = i * (m + 1) + j; ix.push(k, k + 1, k + m + 1, k + m + 1, k + 1, k + m + 2); }
    }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], [hd, L.tail == null ? 0 : K(L.tail, s.u), A.L, 0], [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  function strip(L, p, t, cam) { // dải dọc đường cong, mặt luôn quay về camera; hai mép theo profile, lượn sóng theo wave, đổi dáng theo morphCurve
    const s = state(L, p, t); if (!s || !p.path) return 0; const K = C.at, k = p.path2 ? K(L.morphCurve || 'linear', s.u) : 0, A = p.path, n = A.P.length, Q = [], W = L.wave && p.wave ? { ...L.wave, ...p.wave } : L.wave, d = [], ix = [], wide = (p.wid || .1) * K(L.widCurve, s.u) * K(L.sizeCurve, s.u);
    for (let i = 0; i < n; i++) { let q = A.P[i]; if (k) q = add(mul(q, 1 - k), mul(p.path2.P[i], k)); if (L.lay && (p.rot || p.spin)) { const c = L.layAt || [0, 0, 0]; q = add(c, spin(sub(q, c), norm(L.lay), p.rot + p.spin * K(L.spinCurve || 'linear', s.u))); } if (p.drift) q = add(q, mul(p.drift, K(L.driftCurve || 'linear', s.u))); Q.push(q); }
    if (typeof L.stick === 'string' && held[L.stick]) for (let i = 0; i < n; i++) Q[i] = held[L.stick].move(Q[i]);
    if (W) { const ax = norm(sub(Q[n - 1], Q[0])), n1 = norm(cross(ax, Math.abs(ax[1]) > .9 ? [1, 0, 0] : [0, 1, 0])), n2 = cross(ax, n1), am = W.amp * K(W.ampCurve, s.u); for (let i = 0; i < n; i++) { const x = A.S[i], wb = W.wob == null ? .35 : W.wob, e = am * K(W.env || [[0, 0], [.15, 1], [.85, 1], [1, 0]], x), a = 6.2832 * (W.freq * x - (W.speed || 0) * s.age) + p.phase, b = 6.2832 * (W.freq * 2.3 * x + (W.speed || 0) * .6 * s.age) + p.phase * 1.7; Q[i] = add(Q[i], add(mul(n1, e * (Math.sin(a) + wb * Math.sin(b))), mul(n2, e * (W.helix == null ? .5 : W.helix) * (Math.cos(a) + wb * .86 * Math.cos(b))))); } }
    if (L.tube) return pipe(L, p, s, Q, wide, cam);
    /* fold: dải bản dẹt quấn quanh trục. Đoạn vắt trước, sau thì bản rộng, đoạn quành ở hai bên thì chỉ còn thấy cạnh */
    const lean = L.fold == null ? null : Q.map((q, i) => { const T = norm(sub(A.P[Math.min(n - 1, i + 1)], A.P[Math.max(0, i - 1)])), o = sub(q, A.P[i]), v = sub(cam.pos, q), e = sub(v, mul(T, dot(v, T))), a = len(o), b = len(e); if (a < 1e-4 || b < 1e-3) return 1; const g = Math.abs(dot(o, e)) / (a * b); return mix(1, mix(L.fold, 1, g * g * (3 - 2 * g)), clamp(a / (wide * .5 || 1e-6), 0, 1)); });
    /* uv: 'stroke' dựng đúng đoạn nét đang nằm trên đường: dài = rộng × tỉ lệ ô ảnh, nên nét đi bao xa cũng không bị kéo giãn */
    const asp = ratio(L), one = L.uv === 'stroke'; let S = A.S, R0 = Q, m = n, hd = 1, ln = 1, U = null;
    if (one) { hd = K(L.head == null ? 1 : L.head, s.u); ln = (p.len || (p.wid || .1) * K(L.sizeCurve, s.u) * asp) * K(L.lenCurve, s.u) / A.L; const a = Math.max(0, hd - ln), b = Math.min(1, hd); if (b - a < 1e-3) return 0;
      const N = Math.max(6, Math.ceil((L.segments || 40) * clamp((b - a) / Math.max(ln, 1e-3), .2, 1))); S = []; R0 = []; m = N + 1; for (let i = 0; i <= N; i++) { const x = mix(a, b, i / N), f = x * (n - 1), j = Math.min(n - 2, Math.floor(f)), t = f - j, g = k => k < 0 ? sub(mul(Q[0], 2), Q[1]) : k >= n ? sub(mul(Q[n - 1], 2), Q[n - 2]) : Q[k], P0 = g(j - 1), P1 = g(j), P2 = g(j + 1), P3 = g(j + 2); S.push(x); R0.push([0, 1, 2].map(k => .5 * (2 * P1[k] + (P2[k] - P0[k]) * t + (2 * P0[k] - 5 * P1[k] + 4 * P2[k] - P3[k]) * t * t + (3 * P1[k] - P0[k] - 3 * P2[k] + P3[k]) * t * t * t))); } }
    else if (L.uv === 'loop') U = Array.from(S, x => x * (L.turns || 1)); // vòng khép kín: số lần lặp nguyên nên không lộ chỗ nối
    else if (L.uv === 'even') { U = [0]; const w = i => Math.max(.25, K(L.profile, S[i])) * (p.wid || .1) * asp; for (let i = 1; i < n; i++) U.push(U[i - 1] + (S[i] - S[i - 1]) * A.L / (.5 * (w(i) + w(i - 1)))); }
    const G = i => one ? (S[i] - hd + ln) / ln : S[i];
    /* khúc cong gắt hơn nửa bề ngang: mép trong dừng trước tâm cong, mép ngoài thu theo, dải không gấp chồng lên chính nó */
    const shut = L.uv === 'loop', by = k => shut ? (k + m - 1) % (m - 1) : Math.max(0, Math.min(m - 1, k)); // vòng kín: đầu và cuối dùng chung hàng xóm nên không hở
    if (shut) R0[m - 1] = R0[0]; // vòng kín: đỉnh cuối trùng hẳn đỉnh đầu, không hở khe
    /* hướng bề ngang: chưa chuẩn hoá thì đoạn lao vào mắt có trọng số gần 0; vuốt vài lượt rồi mới chuẩn hoá để mép không xòe thành răng lược ở khúc quành */
    /* lay: dải nằm phẳng trong mặt vuông góc với trục này (vòng phép, cung quét, vòng xung kích), không quay về camera; v = 1 là mép xa tâm */
    const lay = L.lay && norm(L.lay); let side = null; if (lay) side = R0.slice(0, m).map((b, i) => norm(cross(norm(sub(R0[by(i + 1)], R0[by(i - 1)])), lay))); else if (one || U) { side = R0.slice(0, m).map((b, i) => cross(norm(sub(R0[by(i + 1)], R0[by(i - 1)])), norm(sub(cam.pos, b)))); for (let k = 0; k < 4; k++) side = side.map((b, i) => mul(add(add(side[by(i - 1)], side[by(i + 1)]), mul(b, 2)), .25)); }
    /* bề rộng mỗi bên: độ cong đo trên mặt vuông góc với hướng nhìn, vì dải chúi vào mắt thì trên màn hình cong gắt hơn trong 3D nhiều; lấy mức hẹp nhất quanh đó rồi vuốt, nên hai khúc liền nhau không gập chồng */
    let turn = null; if (!lay && !L.band && (one || U)) { const flat = (a, v) => sub(a, mul(v, dot(a, v))), x = []; for (let i = 0; i < m; i++) { if (!shut && (!i || i === m - 1)) { x.push([1, 1]); continue; } const b = R0[i], v = norm(sub(cam.pos, b)), e = flat(sub(b, R0[by(i - 1)]), v), h = flat(sub(R0[by(i + 1)], b), v), n = norm(side[i]), y = dot(sub(norm(h), norm(e)), n) * 2 / (len(e) + len(h) || 1e-6), w = wide * K(L.profile, G(i)) * .5 * (1 + 2 * room(L)), q = 1 / (1 + Math.pow(Math.abs(y) * w * 1.25, 4)) ** .25, z = mix(1, q, .55); x.push(y > 0 ? [q, z] : [z, q]); }
      let o = x; for (let k = 0; k < 2; k++) o = o.map((q, i) => [0, 1].map(d => Math.min(o[by(i - 1)][d], q[d], o[by(i + 1)][d]))); for (let k = 0; k < 4; k++) o = o.map((q, i) => [0, 1].map(d => .25 * (o[by(i - 1)][d] + 2 * q[d] + o[by(i + 1)][d]))); turn = i => o[i]; }
    if (L.band) { /* band: dải là một tấm có mặt cắt cong, đứng yên trong không gian, không quay về camera. lean 0 nằm ngang, 90 dựng đứng, mép ngoài thấp hơn mép trong; curl là độ khum của mặt cắt */
      const B = L.band, ax = norm(B.axis || [0, 1, 0]), at = B.at || (blow(L) || {}).at0 || [0, 0, 0], cols = B.cols || 8, gz = B.graze || [.02, .2], le0 = ((p.lean == null ? B.lean || 0 : p.lean)) * RAD, cu = Math.max(1e-3, (p.curl == null ? B.curl == null ? 60 : B.curl : p.curl) * RAD), row = [], face = [], pad = 1 + 2 * room(L), key = norm(B.key || [-.35, 1, .25]);
      for (let i = 0; i < m; i++) { const a = R0[by(i - 1)], b = R0[i], c = R0[by(i + 1)], T = norm(sub(c, a)); let O = norm(cross(T, ax)); const N = cross(O, T), h0 = Math.max(1e-4, wide * K(L.profile, G(i)) * .5), r = 2 * h0 / cu, out = [], w = dot(O, sub(b, at)) < 0 ? -le0 : le0, D = sub(mul(O, Math.cos(w)), mul(N, Math.sin(w))), Mm = add(mul(O, Math.sin(w)), mul(N, Math.cos(w))), v = norm(sub(cam.pos, b)), wet = L.family === 'water' ? [s.age - (L.born ? K(L.born, S[i]) : 0), (L.gone ? K(L.gone, S[i]) : p.life) - s.age] : null;
        for (let j = 0; j <= cols; j++) { const k = 1 - 2 * j / cols, th = k * h0 * pad / r, q = add(b, add(mul(D, r * Math.sin(th)), mul(Mm, r * (Math.cos(th) - .5 - .5 * Math.cos(cu / 2))))); let n = add(mul(Mm, Math.cos(th)), mul(D, Math.sin(th))); const f = dot(n, v); face.push(dot(n, sub(cam.pos, q))); if (f < 0) n = mul(n, -1); const x = clamp((Math.abs(f) - gz[0]) / (gz[1] - gz[0]), 0, 1); d.push(...q, G(i), .5 + .5 * k, 1 - x * x * (3 - 2 * x), wet ? wet[0] : S[i], wet ? wet[1] : .5 + .5 * dot(n, key)); out.push(q); } row.push(out); }
      /* mặt úp vẽ trước, mặt ngửa vẽ sau, cho cả dải: vẽ lần lượt từng khúc thì hai bên vòm chen nhau thành răng lược */
      const back = []; for (let i = 0; i < m - 1; i++) { const e = q => { const z = sub(cam.pos, q); return dot(z, z); }, flip = e(row[i][0]) < e(row[i][cols]); for (let c = 0; c < cols; c++) { const j = flip ? cols - 1 - c : c, x = i * (cols + 1) + j; (face[x] + face[x + 1] + face[x + cols + 1] + face[x + cols + 2] < 0 ? back : ix).push(x, x + 1, x + cols + 1, x + cols + 1, x + 1, x + cols + 2); } } ix.unshift(...back); }
    const eo = L.edgeOn || [.03, .17]; // dải chạy thẳng vào mắt thì mờ dần: từ sin góc nào, trong khoảng bao nhiêu
    for (let i = 0; !L.band && i < m; i++) { const a = R0[by(i - 1)], b = R0[i], c = R0[by(i + 1)], v = norm(sub(cam.pos, b)), sa = len(cross(norm(sub(c, a)), v)), fa = lay ? 0 : 1 - (x => x * x * (3 - 2 * x))(clamp((sa - eo[0]) / eo[1], 0, 1)); let o; if (L.sharp && i && i < m - 1) { const m1 = norm(cross(sub(b, a), v)), m2 = norm(cross(sub(c, b), v)), mm = norm(add(m1, m2)); o = mul(mm, Math.min(1.6, 1 / Math.max(.3, dot(mm, m1)))); } else o = side ? norm(side[i]) : norm(cross(sub(c, a), v)); o = mul(o, wide * K(L.profile, G(i)) * .5 * (1 + 2 * room(L)) * (lean && !one ? lean[i] : 1)); if (L.nose) { const h = K(L.head == null ? 1 : L.head, s.u); o = mul(o, h > 1 ? 1 : Math.pow(clamp((h - S[i]) / (L.nose / A.L), 0, 1), .55)); } { const hw = len(o), mn = 3.0 * cam.px * len(sub(cam.pos, b)); let f2 = fa; if (hw > 1e-6 && hw < mn) { o = mul(o, mn / hw); f2 = 1 - (1 - fa) * Math.pow(hw / mn, .8); } const g = G(i), z = U ? U[i] : 0; const [kp, kn] = turn ? turn(i) : [1, 1];
      /* bốn cột đỉnh: mép nào bị khúc cong thu ngắn thì mờ dần ở đó, không lộ cạnh cắt */
      for (const [k, e] of [[kp, kp], [kp * .66, 1], [-kn * .66, 1], [-kn, kn]]) d.push(...add(b, mul(o, k)), g, .5 + .5 * k, 1 - (1 - f2) * (1 - clamp((1 - e) / .12, 0, 1)), S[i], z); }
      if (i < m - 1) for (let c = 0; c < 3; c++) { const j = i * 4 + c; ix.push(j, j + 1, j + 4, j + 4, j + 1, j + 5); } }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], L.family === 'water' ? [p.wid || .1, p.life, A.L, K(L.flowCurve == null ? 0 : L.flowCurve, s.u)] : one ? [1, 0, A.L, K(L.blurCurve, s.u)] : [shut && K(L.head == null ? 1 : L.head, s.u) >= 1 && (L.tail == null || K(L.tail, s.u) <= 0) ? 2 : K(L.head == null ? 1 : L.head, s.u), L.tail == null ? 0 : K(L.tail, s.u), A.L, K(L.blurCurve, s.u)], [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  /* mặt phễu: lưới dựng lại mỗi khung trên trường gió. shell: {on: wall|dish, f: [từ, tới], r: bán kính lấy tốc độ quay, off, uv: [số lần quanh trục, số lần dọc mặt], ends: [mờ đầu, mờ cuối], grid: [quanh, dọc], turn: độ lệch, lift: phồng ra bao nhiêu phần bán kính, grip: lưới ăn theo gió, flow: texture ăn theo gió, climb: texture leo, rib: [độ nổi, số vòng ren dọc mặt, số đầu ren]} */
  const lip = x => { x -= Math.floor(x); return x < .8 ? Math.pow(x / .8, 1.7) : 1 - (y => y * y * (3 - 2 * y))((x - .8) / .2); }; // gờ ren: nở dần rồi thụt nhanh, ra mép như dải gió chồng lên nhau
  function shell(L, p, t) {
    const s = state(L, p, t); if (!s) return null; const W = blow(L), q = L.shell || {}, kind = q.on || 'wall', [n, m] = q.grid || [96, 24], [f0, f1] = q.f || [0, 1], uv = q.uv || [1, 1], e = q.ends || [0, 0], rot = (q.grip == null ? 1 : q.grip) * (W.turned(t, q.r || 1) - W.turned(W.T0, q.r || 1)) + (q.turn || 0) * RAD, grow = C.at(L.sizeCurve, s.u), B = q.rib, P = [], U = [];
    for (let j = 0; j <= m; j++) { const v = j / m, [h, r] = q.path ? C.at(q.path, v) : W.face(kind, mix(f0, f1, v)), R = W.ring(h, t), rr = Math.max(.01, (r + (q.off || 0)) * R.s * grow * (1 + (q.lift || 0))), row = []; for (let i = 0; i <= n; i++) row.push(W.on(R, B ? rr * (1 + B[0] * (lip(B[1] * v - (B[2] || 1) * i / n) - .55)) : rr, i / n * 2 * Math.PI + rot)); P.push(row); U.push((e[0] ? clamp(v / e[0], 0, 1) : 1) * (e[1] ? clamp((1 - v) / e[1], 0, 1) : 1)); }
    /* flow: texture quay nhanh gấp mấy lần gió, không kể lưới quay bao nhiêu (grip); nhiều lớp cùng lưới, khác flow là các lọn trượt qua nhau. climb: texture leo mấy ô mỗi giây */
    const g0 = q.grip == null ? 1 : q.grip, slide = q.flow == null ? 0 : -(q.flow - g0) * (W.turned(t, q.r || 1) - W.turned(W.T0, q.r || 1)) / (2 * Math.PI) * uv[0], rise = -(q.climb || 0) * (t - W.T0);
    return { s, P, U, n, m, uv, du: slide - Math.floor(slide), dv: rise - Math.floor(rise) };
  }
  function funnel(L, p, t, cam) {
    const G = shell(L, p, t); if (!G) return 0; const { s, P, U, n, m, uv, du, dv } = G, d = new Float32Array((n + 1) * (m + 1) * 8), ix = new Uint16Array(n * m * 6); let o = 0, k = 0;
    for (let j = 0; j <= m; j++) for (let i = 0; i <= n; i++) { const a = P[j][i], N = norm(cross(sub(P[j][i === n ? 1 : i + 1], P[j][i ? i - 1 : n - 1]), sub(P[Math.min(m, j + 1)][i], P[Math.max(0, j - 1)][i]))); d[o++] = a[0]; d[o++] = a[1]; d[o++] = a[2]; d[o++] = i / n * uv[0] + du; d[o++] = j / m * uv[1] + dv; d[o++] = 1 - U[j]; d[o++] = j / m; d[o++] = Math.abs(dot(N, norm(sub(cam.pos, a)))); }
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const a = j * (n + 1) + i; ix[k++] = a; ix[k++] = a + 1; ix[k++] = a + n + 1; ix[k++] = a + n + 1; ix[k++] = a + 1; ix[k++] = a + n + 2; }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, ix, gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], s.dp, [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  const V4 = (a, d) => a ? [a[0] || 0, a[1] || 0, a[2] || 0, a[3] || 0] : d;
  function drawLayer(L, t, cam, over, pre) { // pre: chỉ ghi depth, cho mặt phễu che đúng nửa sau của chính nó
    seen = sight(L, cam); if (seen < .004) { seen = 1; return 0; } try { return paintLayer(L, t, cam, over, pre); } finally { seen = 1; }
  }
  function paintLayer(L, t, cam, over, pre) {
    const { p, u } = fam[L.family], P = L.params || {}, TX = L.tex || {}, WR = L.wrap || {}; gl.useProgram(p);
    gl.uniformMatrix4fv(u.uVP, false, cam.VP); if (u.uCam) gl.uniform3fv(u.uCam, cam.pos); if (u.uFwd) gl.uniform3fv(u.uFwd, cam.f); gl.uniform1f(u.uBias, L.bias || 0);
    const slot = (i, n, id, d) => { if (!u[n]) return; const k = id && id !== 'white' ? id : d; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex[k] || tex.white); gl.bindSampler(i, S[WR[n.slice(1).toLowerCase()] || (n === 'tMain' && L.family === 'energy' ? L.uv === 'stroke' ? 'Clamp' : L.tube ? 'Repeat' : 'RepeatU' : n === 'tMain' && L.frame ? 'Clamp' : 'Repeat')]); gl.uniform1i(u[n], i); };
    slot(0, 'tMain', TX.main, L.family === 'toon' ? 'gray' : 'white'); slot(1, 'tErode', TX.erode, 'white'); slot(2, 'tMask', TX.mask, 'white'); slot(3, 'tWarp', TX.warp, 'gray');
    if (u.tFrom) { gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, tex[TX.from] || tex.white); gl.bindSampler(6, S.Clamp); gl.uniform1i(u.tFrom, 6); }
    if (u.uRight) gl.uniform3fv(u.uRight, cam.r); if (u.uMelt) gl.uniform4fv(u.uMelt, P.melt || [0, 1, 0, 0]); if (u.uEnds) gl.uniform4fv(u.uEnds, V4(P.ends, [0, 0, 0, 0])); if (u.uPaint) gl.uniform4fv(u.uPaint, P.paint ? V4([1, ...[].concat(P.paint === true ? .8 : P.paint)]) : [0, 0, 0, 0]); if (u['uTint[0]']) gl.uniform3fv(u['uTint[0]'], (P.tint || [[1, 1, 1], [1, 1, 1]]).flat()); if (u.uCap) gl.uniform4fv(u.uCap, V4(P.cap, [0, 0, 0, 0])); if (u.uMelt2) gl.uniform4f(u.uMelt2, 0, P.meltRise || 0, 0, 0);
    if (L.family === 'water') {
      [['tFoam', TX.foam, 'Repeat', 8], ['tClip', TX.clip, 'Repeat', 10]].forEach(([n, id, w, i]) => { if (!u[n]) return; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, id && id !== 'white' ? tex[id] : tex.black); gl.bindSampler(i, S[w]); gl.uniform1i(u[n], i); });
      gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, T.back); gl.bindSampler(9, null); gl.uniform1i(u.tBack, 9);
      for (const [n, k, d] of [['uBody', 'body', [.1, .78, .008, .7]], ['uWave', 'wave', [.6, .10, .010, 1.6]], ['uTile', 'tile', [2, .6, .6, .4]], ['uWear', 'wear', [.02, .05, .05, .04]], ['uLip', 'lip', [.016, .38, .03, .7]], ['uBack', 'back', [14, .8, 0, 0]], ['uAura', 'aura', [.05, .5, .14, .12]], ['uVeil', 'veil', [.03, .30, .4, 1.4]], ['uClip', 'clip', [99, 0, .01, .3]], ['uCut', 'cut', [1.6, .5, .9, .12]], ['uRelief', 'relief', [.6, .5, .6, .006]]]) gl.uniform4fv(u[n], V4(P[k], d));
      gl.uniform2fv(u.uTrace, P.trace || [1, 0]); gl.uniform3fv(u.uLamp, P.lamp || [0, 0, 0]); gl.uniform4fv(u.uLampT, [...(P.lampTime || [.06, .1, .45]), over.lamp ? 1 : 0]);
      gl.uniform3fv(u.uBackCol, P.backColor || [.42, .72, 1.35]); gl.uniform3fv(u.uAuraCol, P.auraColor || [.9, 1.05, 1.2]);
    }
    if (L.family === 'splash') {
      gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, T.back); gl.bindSampler(9, null); gl.uniform1i(u.tBack, 9);
      for (const [n, k, d] of [['uBody', 'body', [.06, .6, .004, .7]], ['uWave', 'wave', [.03, .05, .004, 1]], ['uTile', 'tile', [.8, 1.2, .3, 0]], ['uBack', 'back', [10, .7, 0, 0]], ['uAura', 'aura', [.03, 0, 0, 0]]]) gl.uniform4fv(u[n], V4(P[k], d));
      gl.uniform2fv(u.uDrift, P.drift || [0, .02]); gl.uniform3fv(u.uBackCol, P.backColor || [.8, .92, 1]); gl.uniform3fv(u.uAuraCol, P.auraColor || [.9, .98, 1.1]);
    }
    if (u.tRamp) { gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, ramps.get(L.id) || tex.white); gl.bindSampler(5, S.Clamp); gl.uniform1i(u.tRamp, 5); }
    if (u.tDepth) { gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, T.d2); gl.bindSampler(4, null); gl.uniform1i(u.tDepth, 4); }
    const v4 = (n, v) => u[n] && gl.uniform4fv(u[n], v), f1 = (n, v) => u[n] && gl.uniform1f(u[n], v), v3 = (n, v) => u[n] && gl.uniform3fv(u[n], v);
    v4('uMainST', V4(P.mainUV, [1, 1, 0, 0])); v4('uErodeST', V4(P.erodeUV, [1, 1, 0, 0])); v4('uMaskST', V4(P.maskUV, [1, 1, 0, 0])); v4('uWarpST', V4(P.warpUV, [1, 1, 0, 0]));
    v4('uPanWarpMain', V4(P.panWarpMain, [0, 0, 0, 0])); v4('uPanErodeMask', V4(P.panErodeMask, [0, 0, 0, 0])); v4('uScroll', V4(P.scroll, [1, 0, 0, 0])); v4('uWarp', V4(P.warp, L.family === 'wind' ? [0, 0, 0, 0] : [0, 1, 1, 0])); v4('uErosion', V4(P.erosion, [0, 1, 1, 0])); v4('uEdge', V4(P.edge, [0, 1, 0, 0])); v4('uGlow', V4(P.glow, [1, 1, 0, 0])); v4('uToon', V4(P.toon, [2, 0, 2, 1])); v4('uCoreLight', V4(P.coreLight, [0, 0, 0, 0])); v4('uCoreHeat', V4(P.coreHeat, [0, 0, 1, 0])); v4('uAsh', V4(P.ash, [0, 0, 0, 1]));
    if (u.uShade) gl.uniform2fv(u.uShade, P.shade || (L.family === 'gradient' ? [.22, 0] : [0, 0])); if (u.uBands) gl.uniform2fv(u.uBands, P.bands || [.68, 0]); if (u['uCold[0]']) gl.uniform3fv(u['uCold[0]'], (P.cold || [[0, 0, 0], [0, 0, 0], [0, 0, 0]]).flat()); f1('uTwo', P.cold ? 1 : 0); v3('uRim', P.rim || [0, 0, 1]); f1('uOpacity', P.opacity == null ? 1 : P.opacity); f1('uRamp', !P.ramp ? 0 : ((pack.texinfo || {})[(L.tex || {}).main] || {}).flat && L.family !== 'gradient' && L.family !== 'wind' && (L.family !== 'energy' || P.paint) ? 2 : 1); f1('uFade', P.fade ? 1 : 0); f1('uTone', P.tone || 0); f1('uMorph', L.morph && TX.from ? 1 : 0); f1('uBlend', L.frame && L.frame.blend ? L.frame.frames - 1 : 0); f1('uTube', L.tube || L.band ? 1 : 0); f1('uBand', L.band ? (L.band.shade == null ? .35 : L.band.shade) : 0); if (u.uHalf) { gl.uniform2fv(u.uHalf, P.half || [0, 1]); if (P.half) { v3('uAxP', L.axisAt); v3('uAxD', norm(L.axis)); } } f1('uUv', L.uv === 'stroke' ? 2 : L.uv === 'even' || L.uv === 'loop' ? 1 : 0); if (u.uFront) gl.uniform2fv(u.uFront, P.front || [0, 0]); v4('uFres', V4(P.fres, [0, 0, 0, 0])); v3('uFresCol', !P.fresColor ? [.4, .55, .65] : Array.isArray(P.fresColor[0]) ? C.at(P.fresColor, clamp((t - (L.delay || 0)) / (L.life || 1), 0, 1)) : P.fresColor); /* fresColor nhận cả curve theo tuổi của lớp */ v4('uDusk', V4(P.dusk, [0, 0, 0, 0])); { const b = [].concat(P.blur || 0), h = P.halo || [0, 0]; v4('uBlur', [b[0] || 0, b[1] || 0, b[2] || 0, 1 + 2 * room(L)]); v4('uHalo', [h[0], h[1], P.fall || 0, 1 + 2 * room(L) / ratio(L)]); v4('uTear', P.tear || [0, 1, 1, 1]); f1('uClipAlpha', pre ? .5 : 0); v4('uHaloCol', [...(P.haloColor || [.1, .35, .6]), P.fallCore || 0]); } if (u.uFlow) gl.uniform4fv(u.uFlow, V4(P.flow, [0, 1, 0, 0])); f1('uMaskPower', P.maskPower || 1); f1('uSoft', P.soft || 0); f1('uTime', t + 7.3); f1('uAlphaPower', P.alphaPower == null ? (L.family === 'solid' || L.family === 'trail' ? 0 : 1) : P.alphaPower); f1('uAlphaBias', P.alphaBias || 0);
    const NZ = P.noise; v4('uNzA', NZ ? [...(NZ.scale || [1, 1]), ...(NZ.pan || [0, 0])] : [1, 1, 0, 0]); v4('uNzB', NZ ? [...(NZ.bendScale || [1, 1]), ...(NZ.bendPan || [0, 0])] : [1, 1, 0, 0]); v4('uNzC', NZ ? [NZ.bend || 0, NZ.soft || .05, NZ.clock === 'world' ? 0 : 1, NZ.deep || .35] : [0, .05, 0, 0]); f1('uSoftEdge', P.softEdge ? 1 : 0); if (u.uHeatK) { v4('uHeatK', P.heat ? [1, P.heat.from == null ? .4 : P.heat.from, P.heat.up || 0, P.heat.down == null ? .5 : P.heat.down] : [0, 0, 0, 0]); if (P.heat && u['uHeart[0]']) { const F = new Float32Array(32); (spec.hearts || []).filter(h => t >= h.from && t <= h.to).slice(0, 8).forEach((h, i) => F.set([...h.at, h.r], i * 4)); gl.uniform4fv(u['uHeart[0]'], F); } } { const SR = P.rings; if (u['uSr[0]'] || u.uSrG) { v4('uSrG', SR ? [SR.lines.length, SR.sharp || 1.7, SR.glow ? SR.glow[0] : .15, SR.glow ? SR.glow[1] : .1] : [0, 0, 1, 0]); v4('uSrX', SR ? [SR.room || 1.6, ...(SR.wobble || [0, 5, 2])] : [1, 0, 0, 0]); if (P.rays) { v4('uSrG', [-1, P.rays.base, P.rays.fall, P.rays.width || .07]); v4('uSrX', [P.rays.room, P.rays.gain, 0, P.rays.turn || 0]); } if (SR && u['uSr[0]']) { const F = new Float32Array(64); SR.lines.forEach((l, i) => { F.set(l.r.slice(0, 7), i * 16); F.set(l.light.slice(0, 5), i * 16 + 8); F[i * 16 + 13] = l.width; }); gl.uniform4fv(u['uSr[0]'], F); } } } { const Q = NZ && NZ.colour; if (Q && NZ.dist) v4('uNzC', [NZ.bend || 0, -NZ.dist, NZ.clock === 'world' ? 0 : 1, NZ.deep || .35]); v4('uNzT', Q ? [...(Q.scale || [1, 1]), ...(Q.pan || [0, 0])] : [1, 1, 0, 0]); { const M = (NZ && NZ.maskMove) || {}; v4('uNzM', [...(M.scale || [1, 1]), ...(M.pan || [0, 0])]); } v4('uNzD', Q ? [Q.gain == null ? 1.2 : Q.gain, Q.mid == null ? .5 : Q.mid, NZ.line == null ? .03 : NZ.line, NZ.maskBend || 0] : [1, .5, 0, 0]); { const E = NZ && NZ.edge; v4('uNzF', E ? [E.tone == null ? .55 : E.tone, E.rise == null ? .45 : E.rise, E.soft || 0, E.hot == null ? .6 : E.hot] : [1, 0, 0, 0]); } v4('uNzE', Q ? [NZ.cut || .45, NZ.maskSoft || .2, NZ.lineTone == null ? 1 : NZ.lineTone, NZ.bendV == null ? (NZ.bend || 0) : NZ.bendV] : [0, .2, 1, 0]); } f1('uBurn', P.burn === true ? .05 : P.burn || 0);
    f1('uLoose', P.loose ? 1 : 0); v4('uCurl', V4(P.curl, [0, 1, 2, 0])); v4('uLit', V4(P.lit, [0, 0, .04, 0])); v3('uLitDir', norm(P.litDir || [-.4, .85, .35]));
    v3('uDark', P.dark || [1, 1, 1]); v3('uMid', P.mid || (L.family === 'solid' ? [0, 0, 0] : [1, 1, 1])); v3('uCore', P.core || [1, 1, 1]); v3('uFire', over.fire); v3('uFirePos', over.firePos);
    if (u.uGrid) gl.uniform2fv(u.uGrid, L.frame ? L.frame.grid : [1, 1]); if (u.uProj) gl.uniform2f(u.uProj, 2 * cam.far * cam.near / (cam.near - cam.far), (cam.far + cam.near) / (cam.near - cam.far));
    const opaque = L.blend === 'opaque'; gl.depthMask(opaque); if (opaque) gl.disable(gl.BLEND); else { gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, L.blend === 'add' ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA, gl.ONE, over.fused ? gl.ONE_MINUS_SRC_ALPHA : gl.ONE); }
    if (over.lamp) gl.blendFunc(gl.ONE, gl.ONE);
    if (pre) { gl.disable(gl.BLEND); gl.depthMask(true); gl.colorMask(false, false, false, false); gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE); } /* mép rách che theo độ đặc, không ra răng cưa */ gl.depthFunc(L.depth ? gl.LEQUAL : gl.LESS);
    if (L.ztest === false || over.lamp) gl.disable(gl.DEPTH_TEST); else gl.enable(gl.DEPTH_TEST); if (L.cull) { gl.enable(gl.CULL_FACE); gl.cullFace(L.cull === 'front' ? gl.FRONT : gl.BACK); } else gl.disable(gl.CULL_FACE);
    const go = (g, n) => { gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferData(gl.ARRAY_BUFFER, inUse.subarray(0, n * FLOATS), gl.DYNAMIC_DRAW); gl.bindVertexArray(g.a); gl.drawElementsInstanced(gl.TRIANGLES, g.n, gl.UNSIGNED_SHORT, 0, n); stats.draws++; stats.particles += n; };
    let n = 0;
    if (L.mesh === 'path') { for (const q of parts.get(L.id)) if (strip(L, q, t, cam)) { go(dynVao, 1); n++; } }
    else if (L.mesh === 'ribbon') { for (const q of parts.get(L.id)) if (ribbon(L, q, t, cam)) { go(dynVao, 1); n++; } }
    else if (L.mesh === 'wind') { for (const q of parts.get(L.id)) if (funnel(L, q, t, cam)) { go(dynVao, 1); n++; } }
    else { n = instances(L, t, cam); if (n) go(geo[L.mesh] || geo.quad, n); }
    if (pre) { gl.colorMask(true, true, true, true); gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE); } gl.depthFunc(gl.LESS); if (n && !pre) stats.layers++; return n;
  }
  const BG = { dark: { a: [.012, .014, .02], b: [.05, .056, .07], fog: [.008, .009, .013] }, light: { a: [.62, .6, .56], b: [.45, .43, .4], fog: [.72, .72, .72] } };
  /* o: {cam, bg: 'stage'|'dark'|'light', grey, bloom, lit: false tắt ánh nổ hắt lên sân (dùng khi đo), show: id => bool, clocks: {group: giây}, person} */
  function draw(t, o) {
    if (o.cam.rel) o = { ...o, cam: view(o.cam, t) }; if (spec.shots) front = shotAt(t).pos;
    const cam = camera(o.cam, W / H); cam.px = 2 * Math.tan((o.cam.vfov || 40) * RAD / 2) / H; const bg = (o.bg === 'stage' && !plate && !st.floor) ? 'dark' : (o.bg || 'stage'), show = o.show || (() => true); stats.layers = stats.particles = stats.draws = 0;
    const clock = L => { const g = L.group, c = o.clocks && o.clocks[g]; return c != null ? c : t - (groupAt[g] || 0); };
    gl.bindFramebuffer(gl.FRAMEBUFFER, T.main); gl.viewport(0, 0, W, H); gl.depthMask(true); const F = bg === 'stage' ? (st.fog || [.1, .11, .12]) : BG[bg].fog; gl.clearColor(F[0], F[1], F[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
    gl.useProgram(pStage.p); gl.uniformMatrix4fv(pStage.u.uVP, false, cam.VP); gl.uniformMatrix4fv(pStage.u.uRef, false, (refCam || cam).VP); gl.uniform3fv(pStage.u.uFog, F); gl.uniform1i(pStage.u.tPlate, 0); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, S.Clamp);
    const fl = spec.fire || {}, glow = fl.curve ? C.at(fl.curve, (t - (fl.delay || 0)) / (fl.life || 1)) * (t >= (fl.delay || 0) && t < (fl.delay || 0) + (fl.life || 1) ? 1 : 0) : 0, over = { fire: mul(fl.hdr || [0, 0, 0], glow), firePos: fl.at || [0, .6, 0] };
    gl.uniform3fv(pStage.u.uBlast, mul(fl.stage || [0, 0, 0], o.lit === false ? 0 : glow)); gl.uniform3fv(pStage.u.uBlastPos, over.firePos);
    const lc = new Float32Array(12), lp = new Float32Array(16); (spec.lights || []).slice(0, 4).forEach((q, i) => { const g = o.lit === false ? 0 : C.at(q.curve, t); lc.set(mul(q.hdr, g), i * 3); lp.set([...q.at, q.k || .16], i * 4); }); gl.uniform3fv(pStage.u['uLC[0]'], lc); gl.uniform4fv(pStage.u['uLP[0]'], lp);
    const sm = (m, mode) => { gl.uniform1i(pStage.u.uMode, mode); gl.bindVertexArray(m.a); gl.drawArrays(gl.TRIANGLES, 0, m.n); };
    if (bg === 'stage' && !plate) { const q = st.floor, g = (spec.shots ? shotAt(t).grid : null) || q.grid || [[1, 0, 0], [0, 1, 0]]; gl.uniform3fv(pStage.u.uCam, cam.pos); gl.uniform3fv(pStage.u.uA, q.a); gl.uniform3fv(pStage.u.uB, q.b); gl.uniform3fv(pStage.u.uG1, g[0]); gl.uniform3fv(pStage.u.uG2, g[1]); gl.uniform3f(pStage.u.uVig, W, H, q.vignette || 0); sm(floor, 3); }
    else if (bg === 'stage') { gl.bindTexture(gl.TEXTURE_2D, plate); sm(floor, 1); if (walls) { gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK); sm(walls, 1); gl.disable(gl.CULL_FACE); } }
    else { gl.uniform3fv(pStage.u.uA, BG[bg].a); gl.uniform3fv(pStage.u.uB, BG[bg].b); sm(floor, 0); }
    if (person && o.person !== false) { gl.bindTexture(gl.TEXTURE_2D, stand); gl.uniform4fv(pStage.u.uCrop, st.standee.crop); sm(person, 2); }
    for (const q of blocks) held[q.A.id] = poseBlock(q.A, t);
    if (blocks.length && o.person !== false) {
      const u = pBlock.u; gl.useProgram(pBlock.p); gl.uniformMatrix4fv(u.uVP, false, cam.VP); gl.uniform3fv(u.uCam, cam.pos); gl.uniform3fv(u['uLC[0]'], lc); gl.uniform4fv(u['uLP[0]'], lp); gl.uniform3fv(u.uBlast, mul(fl.stage || [0, 0, 0], o.lit === false ? 0 : glow)); gl.uniform3fv(u.uBlastPos, over.firePos);
      gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); gl.depthMask(false); for (const q of blocks) { const h = held[q.A.id], r = q.A.radius * 1.9; gl.uniform1f(u.uShadow, .55); gl.uniformMatrix3fv(u.uR, false, [1, 0, 0, 0, 1, 0, 0, 0, 1]); gl.uniform3fv(u.uO, [h.o[0], .012, h.o[2]]); gl.bindVertexArray(q.s); gl.uniform1f(u.uWide, r); gl.drawArrays(gl.TRIANGLES, 0, 96); }
      gl.disable(gl.BLEND); gl.depthMask(true); gl.uniform1f(u.uShadow, 0); gl.uniform1f(u.uWide, 1); for (const q of blocks) { const h = held[q.A.id], c = q.A.color || [.42, .45, .52]; gl.uniformMatrix3fv(u.uR, false, h.R); gl.uniform3fv(u.uO, h.o); gl.bindVertexArray(q.a); gl.uniform3fv(u.uColor, c); gl.drawElements(gl.TRIANGLES, q.cut, gl.UNSIGNED_SHORT, 0); for (const [at, n, k] of q.tint) { gl.uniform3fv(u.uColor, k || c); gl.drawElements(gl.TRIANGLES, n, gl.UNSIGNED_SHORT, at * 2); } }
    }
    if (actors.length && o.person !== false) {
      const u = pActor.u; gl.useProgram(pActor.p); gl.uniformMatrix4fv(u.uVP, false, cam.VP); gl.uniform3fv(u['uLC[0]'], lc); gl.uniform4fv(u['uLP[0]'], lp); gl.uniform1i(u.tA, 0); gl.uniform1i(u.tB, 1); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE); gl.bindSampler(1, S.Clamp);
      const far = q => { const e = sub(cam.pos, q.A.pivot); return dot(e, e); };
      for (const q of actors.slice().sort((a, b) => far(b) - far(a))) { const A = q.A, c = A.pivot, a = sub(front, c), b = sub(cam.pos, c), full = Math.atan2(b[0], b[2]) - Math.atan2(a[0], a[2]), y = A.turn ? full * A.turn : (A.sway || 0) * RAD * Math.sin(full), jk = C.at(A.jitter ? A.jitter.curve : 0, t), j = A.jitter ? [Math.sin(t * A.jitter.freq) * .7 + Math.sin(t * A.jitter.freq * 1.7 + 1) * .3, Math.sin(t * A.jitter.freq * 1.31 + 2) * .4, 0].map(x => x * A.jitter.amp * jk) : [0, 0, 0];
        gl.uniform3fv(u.uPivot, c); gl.uniform2f(u.uYaw, Math.cos(y), Math.sin(y)); gl.uniform3fv(u.uMove, add(C.at(A.move || [[0, [0, 0, 0]], [1, [0, 0, 0]]], t), j)); gl.uniform1f(u.uK, A.k ? C.at(A.k, t) : 0); gl.uniform1f(u.uMix, A.mix ? C.at(A.mix, t) : 0);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, q.im[1] || q.im[0]); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, q.im[0]); gl.bindSampler(0, S.Clamp); gl.bindVertexArray(q.a); gl.drawElements(gl.TRIANGLES, q.n, gl.UNSIGNED_SHORT, 0); }
      gl.disable(gl.BLEND);
    }
    for (const L of layers) if (L.blend === 'opaque' && show(L.id)) drawLayer(L, clock(L), cam, over);
    for (const L of layers) if (L.depth && L.blend !== 'opaque' && show(L.id)) drawLayer(L, clock(L), cam, over, true);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.main); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.copy); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.DEPTH_BUFFER_BIT, gl.NEAREST); if (wet) { gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.snap); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); } gl.bindFramebuffer(gl.FRAMEBUFFER, T.main);
    let open = null, when = 0; const close = () => { // phủ khối đã gộp lên cảnh
      gl.bindFramebuffer(gl.FRAMEBUFFER, T.main); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(null); gl.useProgram(pFuse.p); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.bindTexture(gl.TEXTURE_2D, T.one); gl.uniform1i(pFuse.u.t, 0); gl.uniform1f(pFuse.u.k, C.at(((spec.fuse || {})[open] || {}).alpha, when)); gl.drawArrays(gl.TRIANGLES, 0, 3); open = null; over.fused = false;
    };
    const spot = P => { const v = cam.VP, x = [0, 1, 3].map(r => v[r] * P[0] + v[4 + r] * P[1] + v[8 + r] * P[2] + v[12 + r]); return [x[0] / x[2] * .5 + .5, .5 - x[1] / x[2] * .5]; };
    const air = pBend && !o.grey && (o.post == null ? bg === 'stage' && o.bloom !== 0 : o.post) ? HAUKY.live(bends, t, o) : {}, bent = !!air.warp;
    if (bent) { // nền, người và lớp under bị bẻ trước, các lớp còn lại vẽ đè lên sau nên giữ nguyên nét
      for (const L of layers) if (L.under && L.blend !== 'opaque' && show(L.id)) drawLayer(L, clock(L), cam, over);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.main); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.snap); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, T.main);
      gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.depthMask(false); gl.bindVertexArray(null); gl.useProgram(pBend.p); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.bindTexture(gl.TEXTURE_2D, T.back); HAUKY.putBend(gl, pBend.u, air, t, W, H, spot); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.enable(gl.DEPTH_TEST);
    }
    for (const L of layers) { if (L.blend === 'opaque' || !show(L.id) || (bent && L.under)) continue; const f = L.fuse || null;
      if (open && f !== open) close(); if (f && !open) { open = f; when = clock(L); over.fused = true; gl.bindFramebuffer(gl.FRAMEBUFFER, T.fuse); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
      drawLayer(L, clock(L), cam, over); }
    if (open) close();
    if (T.main !== T.flat) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.main); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.flat); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
    /* melt: ảnh → sáu bậc nhỏ dần → cộng ngược lên, ra vệt nhòe rộng nằm ở mips[0]. keep: mỗi bậc rộng hơn giữ bao nhiêu, cao thì quầng xa hơn */
    const melt = (src, first, keep) => {
      gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); gl.disable(gl.BLEND); gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.useProgram(pDown.p); gl.uniform1i(pDown.u.t, 0);
      let w = W, h = H; T.mips.forEach((m, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, m.f); gl.viewport(0, 0, m.w, m.h); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform2f(pDown.u.px, 1 / w, 1 / h); gl.uniform1f(pDown.u.first, i ? 0 : first); gl.drawArrays(gl.TRIANGLES, 0, 3); src = m.c; w = m.w; h = m.h; });
      gl.useProgram(pUp.p); gl.uniform1i(pUp.u.t, 0); gl.uniform1f(pUp.u.k, keep); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      for (let i = T.mips.length - 1; i > 0; i--) { const a = T.mips[i], b = T.mips[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.viewport(0, 0, b.w, b.h); gl.bindTexture(gl.TEXTURE_2D, a.c); gl.uniform2f(pUp.u.px, 1 / a.w, 1 / a.h); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    };
    /* đèn: nước vừa bị quét hắt sáng ra xung quanh. Vẽ riêng phần phát sáng, nhòe, cộng vào cảnh */
    const lit = lamps.filter(L => show(L.id)); if (lit.length) {
      gl.bindFramebuffer(gl.FRAMEBUFFER, T.lamp); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); over.lamp = true; const keep = { ...stats }; let any = 0; for (const L of lit) any += drawLayer(L, clock(L), cam, over); over.lamp = false; Object.assign(stats, keep);
      if (any) { const q = spec.lamp || {}; melt(T.one, 0, q.keep == null ? .95 : q.keep); gl.bindFramebuffer(gl.FRAMEBUFFER, T.flat); gl.viewport(0, 0, W, H); gl.useProgram(pLamp.p); gl.activeTexture(gl.TEXTURE1); gl.bindSampler(1, null); gl.bindTexture(gl.TEXTURE_2D, T.one); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, T.mips[0].c); gl.uniform1i(pLamp.u.t, 0); gl.uniform1i(pLamp.u.b, 1); gl.uniform3f(pLamp.u.k, q.k == null ? .1 : q.k, q.keepOff == null ? .7 : q.keepOff, q.top || 1.2); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    }
    /* bloom */
    melt(T.col, 1, .82);
    /* hậu kỳ (spec.post): chỉ trên sân, đủ màu, và chỉ khi có hiệu ứng đang bật; soi riêng part, ảnh xám, nền phẳng thì không. o.post: true ép chạy, false tắt; o.calm: người xem chọn giảm chuyển động */
    const fx = pPost && !o.grey && (o.post == null ? (o.bg || 'stage') === 'stage' && o.bloom !== 0 : o.post) ? HAUKY.live(bends.length ? spec.post.filter(q => q.kind !== 'warp') : spec.post, t, o) : null, late = fx && Object.keys(fx).length > 0;
    gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, late ? T.post : null); gl.viewport(0, 0, W, H); gl.useProgram(pOut.p); gl.uniform1i(pOut.u.t, 0); gl.uniform1i(pOut.u.b, 1); gl.uniform1f(pOut.u.uBloom, o.bloom == null ? (spec.bloom == null ? .06 : spec.bloom) : o.bloom); gl.uniform1f(pOut.u.uGrey, o.grey ? 1 : 0);
    gl.bindTexture(gl.TEXTURE_2D, T.col); gl.activeTexture(gl.TEXTURE1); gl.bindSampler(1, null); gl.bindTexture(gl.TEXTURE_2D, T.mips[0].c); gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (late) { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.useProgram(pPost.p); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.bindTexture(gl.TEXTURE_2D, T.shot); const v = cam.VP; HAUKY.put(gl, pPost.u, fx, t, W, H, P => { const x = [0, 1, 3].map(r => v[r] * P[0] + v[4 + r] * P[1] + v[8 + r] * P[2] + v[12 + r]); return [x[0] / x[2] * .5 + .5, .5 - x[1] / x[2] * .5]; }, !!(fx.edge && tex[fx.edge.q.tex])); if (pPost.u.tFilm) { gl.uniform1i(pPost.u.tFilm, 2); gl.activeTexture(gl.TEXTURE2); gl.bindSampler(2, S.Clamp); gl.bindTexture(gl.TEXTURE_2D, tex[(fx.edge || { q: {} }).q.tex] || tex.white); } gl.drawArrays(gl.TRIANGLES, 0, 3); }
    return stats;
  }
  function span(L) { if (L.loop) return [(groupAt[L.group] || 0), (groupAt[L.group] || 0) + L.loop]; const g = groupAt[L.group] || 0, p = parts.get(L.id); return [g + Math.min(...p.map(x => x.birth)), g + Math.max(...p.map(x => x.birth + x.life))]; }
  function sample(L, t) { const g = groupAt[L.group] || 0; for (const p of parts.get(L.id)) { const s = state(L, p, t - g); if (s) return s; } return null; }
  function cloud(L, t) { // chỗ đứng trong không gian của mọi hạt đang hiện, hoặc các điểm dọc dải: dùng để đo lớp có khối hay chỉ là một tấm
    const o = [], x = t - (groupAt[L.group] || 0); for (const p of parts.get(L.id)) { if (L.mesh === 'wind') { const G = shell(L, p, x); if (G) for (let j = 0; j <= G.m; j += 4) for (let i = 0; i < G.n; i += 8) o.push(G.P[j][i]); continue; } const s = state(L, p, x); if (!s || s.a <= .02) continue; if (!p.path) { o.push(s.pos); continue; } const k = p.path2 ? C.at(L.morphCurve || 'linear', s.u) : 0, Q = p.path.P; for (let i = 0; i < Q.length; i++) o.push(k && p.path2.P[i] ? add(mul(Q[i], 1 - k), mul(p.path2.P[i], k)) : Q[i]); }
    return o;
  }
  /* bones: khung xương của một lớp ở giây t, theo mét: mỗi hạt là {P, X, Y, Z, a, path?}. X, Y, Z là cả bề dài của tấm, không phải nửa. Dùng để đo chỗ đứng, độ sâu, trục mà không cần vẽ */
  function bones(L, t, cam) {
    const x = t - (groupAt[L.group] || 0), K = C.at, o = [], along = L.mesh === 'path' || L.mesh === 'ribbon' || L.mesh === 'wind'; if (!along) return placed(L, x, camera(cam, 16 / 9)).filter(q => q.s.a > .02).map(q => ({ P: q.P, X: q.X, Y: q.Y, Z: q.Z, a: q.s.a }));
    for (const p of parts.get(L.id)) {
      if (L.mesh === 'wind') { const G = shell(L, p, x); if (G) o.push({ a: G.s.a, path: G.P.flatMap((r, j) => j % 4 ? [] : r.filter((_, i) => i % 8 === 0)) }); continue; }
      const s = state(L, p, x); if (!s || s.a <= .02) continue; if (!p.path) { o.push({ P: s.pos, a: s.a }); continue; }
      const k = p.path2 ? K(L.morphCurve || 'linear', s.u) : 0, Q = p.path.P; o.push({ a: s.a, wid: (p.wid || .1) * K(L.widCurve, s.u), path: Q.map((v, i) => k && p.path2.P[i] ? add(mul(v, 1 - k), mul(p.path2.P[i], k)) : v) });
    }
    return o;
  }
  /* view: máy quay của cảnh. spec.view = [[giây, [lùi mét, quay ngang độ, quay dọc độ]], …] so với camera đang xem, nên xoay góc nào cũng có cùng cú lao. Khớp look() trong steady.py */
  /* shots: nhiều góc máy nối nhau theo giây. shots[] = {id, name, time:[từ, đến], pos, target, vfov, grid}. Giữa hai góc, máy bay êm. Camera game và các camera khai trong effect có rel: chỉ mang độ lệch so với camera đầu tiên */
  if (spec.shots) for (const c of Object.values(spec.cameras)) c.rel = true;
  function shotAt(t) {
    const Q = spec.shots; let i = 0; while (i < Q.length - 1 && t >= Q[i + 1].time[0]) i++; const a = Q[i], b = Q[i + 1]; if (!b || t <= a.time[1]) return a;
    let k = clamp((t - a.time[1]) / (b.time[0] - a.time[1]), 0, 1); k = k * k * (3 - 2 * k); const m = (x, y) => x.map((v, j) => mix(v, y[j], k)); return { ...(k < .5 ? a : b), pos: m(a.pos, b.pos), target: m(a.target, b.target), vfov: mix(a.vfov, b.vfov, k) };
  }
  const polar = c => { const d = sub(c.pos, c.target), D = len(d); return [Math.atan2(d[0], d[2]), Math.asin(clamp(d[1] / D, -1, 1)), D]; };
  function onShot(c, t) {
    if (c.shot) return c; const G = Object.values(spec.cameras)[0], g = polar(G), q = polar(c), s = shotAt(t), h = polar(s), y = h[0] + q[0] - g[0], up = clamp(h[1] + q[1] - g[1], -1.5, 1.5), D = h[2] * q[2] / g[2];
    let e = sub(c.target, G.target); const w = h[0] - g[0]; e = [e[0] * Math.cos(w) + e[2] * Math.sin(w), e[1], e[2] * Math.cos(w) - e[0] * Math.sin(w)]; const T = add(s.target, e), p = add(T, [Math.sin(y) * Math.cos(up) * D, Math.sin(up) * D, Math.cos(y) * Math.cos(up) * D]);
    if (p[1] < .12) p[1] = .12; return { ...c, rel: false, shot: s.id, pos: p, target: T, vfov: (c.vfov || 40) * s.vfov / (G.vfov || 40) };
  }
  const track = [0, 1, 2].map(j => (spec.view || []).map(q => [q[0], q[1][j]]));
  function view(c, t) {
    if (spec.shots) return onShot(c, t); if (!spec.view) return c; const k = [0, 1, 2].map(j => C.at(track[j], t)), e = sub(c.target, c.pos), D = len(e), f0 = norm(e), p = sub(c.pos, mul(f0, k[0])), y = k[1] * RAD, q = k[2] * RAD, f1 = [f0[0] * Math.cos(y) - f0[2] * Math.sin(y), f0[1], f0[0] * Math.sin(y) + f0[2] * Math.cos(y)], r = norm(cross(f1, [0, 1, 0]));
    if (p[1] < .12) p[1] = .12; return { ...c, pos: p, target: add(p, mul(add(mul(f1, Math.cos(q)), mul(cross(r, f1), Math.sin(q))), D)) };
  }
  return { gl, resize, draw, view, shotAt: spec.shots ? shotAt : null, span, sample, cloud, bones, shell, stretch, curves: C, layers, parts, stats, project(P, cam) { const c = camera(cam, W / H), v = c.VP, x = [0, 1, 3].map(r => v[r] * P[0] + v[4 + r] * P[1] + v[8 + r] * P[2] + v[12 + r]); return [(x[0] / x[2] * .5 + .5), (.5 - x[1] / x[2] * .5), x[2]]; }, size: () => [W, H] };
}
root.VFX = { create, camera, curves, math: { add, sub, mul, dot, cross, norm, len, mix, clamp } };
})(typeof window !== 'undefined' ? window : globalThis);
