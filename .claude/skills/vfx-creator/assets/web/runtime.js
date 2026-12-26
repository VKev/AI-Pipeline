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
uniform vec3 uDark,uMid,uCore,uCam,uFire,uFirePos;uniform vec4 uCoreLight,uCoreHeat,uAsh;uniform vec2 uShade,uBands;uniform vec3 uCold[3],uRim;uniform float uTwo,uOpacity,uFade,uTone,uMorph,uBlend;uniform vec4 uFlow,uMelt,uMelt2,uEnds,uCap,uPaint;uniform vec4 uFres,uDusk;uniform vec2 uFront;uniform vec3 uFresCol;uniform vec3 uTint[2];in float vFa;uniform vec3 uRight;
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
#if defined(FAMILY_simple) || defined(FAMILY_energy)
// texture chỉ giữ hình; nhòe và quầng tính ở đây. uBlur: mức nhòe, thêm ở đuôi, vệt dọc, cỡ tấm nới ra. uHalo: tầm loang, độ đậm. Bán kính tính theo bề cao ô ảnh
uniform vec4 uBlur,uHalo,uHaloCol;uniform float uTube;uniform vec2 uHalf;uniform vec3 uAxP,uAxD;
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
  vec4 mt=texture(tMain,mainUV);float m=Cover(mt),e=texture(tErode,erodeUV).r,a=texture(tMask,PanUV(vUV,uMaskST,uPanErodeMask.zw,uTime)).r;
  float shape=ErosionShape(m,e,dp.x,uErosion.xy),edge=ErosionEdge(vUV.y,dp.y,uEdge.xy);
  float face=clamp(1.0-(gl_FrontFacing?uEdge.z:uEdge.w),0.0,1.0);
  vec3 rgb=hdr.rgb*SafePow(edge*shape,uGlow.x)*uGlow.y*face;
  O=vec4(rgb,clamp(SafePow(a,uMaskPower)*shape*face*hdr.a*soft,0.0,1.0));
  if(uRamp>0.5)O.rgb=GreyColour(mt.r,vMix.w,vMix.z,O.a)*edge*uGlow.y*face*hdr.rgb;
#elif defined(FAMILY_simple)
  vec4 T0=vec4(0.0);float halo=0.0;bool fx=uBlur.x+uBlur.y+uBlur.z+uHalo.y>0.0;
  if(uHalo.z>0.0){float q=length(vUV-0.5)*2.0,m=(exp(-q*q*uHalo.z)-exp(-uHalo.z))/(1.0-exp(-uHalo.z));m=max(m,0.0)*(1.0+0.05*(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-0.5));O=vec4(hdr.rgb,clamp(m*hdr.a,0.0,1.0)*soft);if(O.a<=0.0005)discard;return;}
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
  // vỏ trong: uFres (từ, tới, độ đục, lệch theo nét vẽ) làm băng dày lên ở rìa bóng dáng; uDusk là màng tối ở phía khuất sáng. Cả hai nằm dưới nét vẽ
  vec2 uv=PanUV(vUV,uMainST,uPanWarpMain.zw,uTime)+dp.z*uScroll.xy;
  float nz=texture(tWarp,PanUV(vUV,uWarpST,uPanWarpMain.xy,uTime)).r;uv=ErosionWarp(uv,nz,mix(dp.w,uWarp.x,uWarp.y),uWarp.z);
  if(uRamp>0.5){                                             // ruột cụm cuộn quanh tâm (dp.y), mép gợn theo nhiễu trôi: khối sống thay vì tấm ảnh phóng to
    vec2 c=vUV-0.5;float th=dp.y*(1.0-smoothstep(0.1,0.92,length(c)*2.0)),cs=cos(th),sn=sin(th);c=vec2(c.x*cs-c.y*sn,c.x*sn+c.y*cs);
    float ft=uFlow.w>0.0?floor(uTime*uFlow.w)/uFlow.w:uTime;vec2 nq=vUV*uFlow.y+vMix.y*7.0;
    uv=c+0.5+(vec2(texture(tWarp,nq+vec2(0.13,-1.0)*uFlow.z*ft).r,texture(tWarp,nq.yx*1.13+vec2(-0.7,0.31)*uFlow.z*ft+0.37).r)-0.5)*uFlow.x;
  }
  if(uRamp>0.5&&!grid)uv=uv*uMainST.xy+uMainST.zw+fract(uPanWarpMain.zw*uTime);
  vec2 cell=clamp(uv,0.004,0.996);if(grid)uv=FlipUV(cell,uGrid,vMix.x);
  vec4 px=texture(tMain,uv);
  if(uBlend>0.5&&grid)px=mix(px,texture(tMain,FlipUV(cell,uGrid,min(vMix.x+1.0,uBlend))),smoothstep(0.0,1.0,fract(vMix.x))); // hai ô liền nhau tan vào nhau, không nhảy hình
  if(uMorph>0.5&&dp.w<0.999){                                 // biến hình: hai dáng vẽ trộn như trường khoảng cách, mép đi từ dáng cũ sang dáng mới
    float k=smoothstep(0.0,1.0,dp.w),lod=3.6*4.0*k*(1.0-k);vec2 u0=FlipUV(cell,uGrid,dp.z);
    vec4 a=texture(tFrom,u0);float s0=textureLod(tFrom,u0,lod).a,s1=textureLod(tMain,uv,lod).a,s=mix(s0,s1,k),w=clamp(fwidth(s),0.02,0.25);
    float w0=a.a*(1.0-k)+1e-4,w1=px.a*k+1e-4;px=vec4(mix(a.r,px.r,w1/(w0+w1)),0.0,0.0,smoothstep(0.5-w,0.5+w,s));px.a=mix(px.a,mix(a.a,texture(tMain,uv).a,k),1.0-smoothstep(0.0,0.12,k*(1.0-k)*4.0));
  }
  float r=px.r,mk=texture(tMask,PanUV(vUV,uMaskST,uPanErodeMask.zw,uTime)).r;
  float er=texture(tErode,PanUV(vUV,uErodeST,uPanErodeMask.xy,uTime)+vMix.y).r;
  // sprite 2D giả khối: nhiệt theo khoảng cách tới lõi nổ trong thế giới 3D, trộn dải nóng với dải nguội
  vec3 q=(vW-uCoreLight.xyz)*vec3(1.0,1.0,0.5);float near=uCoreHeat.w>0.0?clamp(1.0-length(q)/uCoreHeat.w,0.0,1.0):0.0;
  float heat=vMix.z+uCoreHeat.x*near*(1.0-uCoreHeat.y*vMix.w);
  if(uRamp>0.5){                                             // texture vẽ tay: độ xám là vị trí trên dải màu, dải màu đổi theo tuổi
    float v=clamp(vMix.w,0.0,1.0)*0.484375+0.0078125;
    vec3 c=mix(texture(tRamp,vec2(r,v+0.5)).rgb,texture(tRamp,vec2(r,v)).rgb,clamp(heat,0.0,1.0));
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
    float al=clamp(hdr.a,0.0,1.0),fx0=mix(al,1.0,uFade)-(1.0-dp.x)*er*2.0,cut=smoothstep(0.02,0.04+uShade.x,fx0)*mix(1.0,al,uFade);if(uFront.x>0.0){float q=step(dp.x,0.9995)*(1.0-smoothstep(0.0,uFront.x,fx0));c*=1.0+uFront.y*q;px.a=mix(px.a,max(px.a,0.8),q*step(0.05,px.a));} // front: mép đang lan sáng hơn thân, [bề rộng theo ảnh thứ tự, sáng thêm mấy lần]
    if(uEnds.w>0.0)cut*=smoothstep(0.0,uEnds.w,vUV.y)*smoothstep(0.0,uEnds.w,1.0-vUV.y);
    O=vec4(c*(1.0+uShade.y*near*near)*hdr.rgb,px.a*cut*mk*soft*uOpacity);return;
  }
  float h=(r-(1.0-clamp(hdr.a,0.0,1.0)))-(1.0-dp.x)*er*2.0;
  heat=clamp(heat-uRim.x*mix(0.3,1.0,smoothstep(0.22,0.55,vMix.w))*smoothstep(uRim.y,uRim.z,length(vUV-0.5)*2.0+(r-0.5)*-0.35),0.0,1.0); // rìa cụm nguội trước: vành khói sẫm ôm lõi lửa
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
  vec4 T0=vec4(0.0);if(uHalo.z>0.0){float q=v*2.0-1.0;T0=vec4(1.0,1.0,1.0,max(0.0,(exp(-q*q*uHalo.z)-exp(-uHalo.z))/(1.0-exp(-uHalo.z))));fx=true;}else if(fx)T0=PaintTap(uUv>1.5?vec2(s,v):vec2(mu.x,v),uBlur.y*(1.0-s)*(1.0-s),dp.w,grid&&uUv>1.5,uUv<1.5,halo);else T0=texture(tMain,mu);float body=uPaint.x>0.5||uHalo.z>0.0?T0.a:T0.r; // uPaint: nét vẽ có alpha thật, độ đặc ở kênh a; có dải màu thì R là chỗ trên dải
  float f1=texture(tErode,vec2(sl*uErodeST.x+sd-uPanErodeMask.x*uTime,(v-0.5)*uErodeST.y+0.5+sd*0.37+uPanErodeMask.y*uTime)).r;
  float f2=texture(tWarp,vec2(sl*uWarpST.x+sd*0.61-uPanWarpMain.x*uTime,(v-0.5)*uWarpST.y+0.5+sd*0.73+uPanWarpMain.y*uTime)).r;
  float r=clamp(body*(uFlow.x+uFlow.y*f1+uFlow.z*f2),0.0,1.0);
  float ends=(dp.x>1.5?1.0:smoothstep(0.0,max(uEnds.x,1e-4),s-dp.y)*smoothstep(0.0,max(uEnds.y,1e-4),dp.x-s)*smoothstep(0.0,max(uCap.x,1e-4),sp)*smoothstep(0.0,max(uCap.y,1e-4),1.0-sp))*clamp(vFa,0.0,1.0)*(fx||uTube>0.5?1.0:smoothstep(0.0,0.03+1.6*fwidth(v),min(v,1.0-v)));
  if(uHalf.x!=0.0){vec3 q=vW-uAxP;q-=uAxD*dot(q,uAxD);ends*=smoothstep(-uHalf.y,uHalf.y,dot(q,normalize(uCam-vW+q))*uHalf.x);} // half: chỉ vẽ nửa dải nằm trước (1) hoặc sau (-1) trục, để dải quấn vắt qua trước rồi khuất sau thân
  float vy=clamp(vMix.w,0.0,1.0)*0.484375+0.0078125,rr=r*mix(1.0,ends,uEnds.z);
  vec3 c=mix(texture(tRamp,vec2(rr,vy+0.5)).rgb,texture(tRamp,vec2(rr,vy)).rgb,clamp(vMix.z,0.0,1.0));if(uPaint.x>0.5)c=(uRamp>0.5?GreyColour(T0.r*mix(1.0,ends,uEnds.z),vMix.w,vMix.z,T0.a*hdr.a):PaintColour(T0.rgb,T0.a*hdr.a)*mix(uTint[0],uTint[1],clamp(vMix.z,0.0,1.0)))*(1.0+uPaint.z*(f1-0.5));
  float ka=clamp(SafePow(r,uAlphaPower)*uGlow.x,0.0,1.0),ha=clamp(halo,0.0,1.0)*(1.0-ka);if(ha>0.0){c=(c*ka+uHaloCol.rgb*ha)/max(ka+ha,1e-4);ka+=ha;}
  O=vec4(c*hdr.rgb,ka*ends*clamp(hdr.a,0.0,1.0)*soft*uOpacity);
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
precision highp float;in vec3 vW;in vec4 vR;out vec4 O;uniform sampler2D tPlate;uniform int uMode;uniform vec4 uCrop;uniform vec3 uA,uB,uFog,uCam,uBlast,uBlastPos,uLC[4];uniform vec4 uLP[4];
vec3 lit(vec3 c){vec3 d=uBlastPos-vW,s=1.0+uBlast/(1.0+dot(d,d)*0.16);for(int i=0;i<4;i++){d=uLP[i].xyz-vW;s+=uLC[i]/(1.0+dot(d,d)*uLP[i].w);}return c*s;}
${TONE}
void main(){
  if(uMode==0){ // sàn trơn có lưới mét
    vec2 g=abs(fract(vW.xz-0.5)-0.5)/max(fwidth(vW.xz),1e-4);float l=1.0-min(min(g.x,g.y),1.0);
    float f=smoothstep(6.0,26.0,length(vW.xz));O=vec4(mix(lit(mix(uA,uB,l*0.55)),uFog,f),1.0);return;}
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
const OUT_FS = `#version 300 es
precision highp float;in vec2 uv;out vec4 O;uniform sampler2D t,b;uniform float uBloom,uGrey;uniform float uSeed;
${TONE}
void main(){vec3 c=texture(t,uv).rgb+texture(b,uv).rgb*uBloom;c=tone(max(c,vec3(0.0)));
  if(uGrey>0.5)c=vec3(dot(c,vec3(0.2126,0.7152,0.0722)));
  O=vec4(toSrgb(c)+(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-0.5)/255.0,1.0);}`;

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
function resample(P, N, sharp) {
  let q = P; if (!sharp && P.length > 2) { q = []; const n = P.length, g = i => i < 0 ? sub(mul(P[0], 2), P[1]) : i >= n ? sub(mul(P[n - 1], 2), P[n - 2]) : P[i]; for (let i = 0; i < n - 1; i++) for (let k = 0; k < 12; k++) { const t = k / 12, a = g(i - 1), b = g(i), c = g(i + 1), d = g(i + 2); q.push([0, 1, 2].map(j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t))); } q.push(P[n - 1]); }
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
    if (q.dir) p.dir = norm(q.dir); p.tumble = (q.tumble || 0) * RAD; // dir: hướng trục khi đã có track; tumble: độ lộn nhào quanh trục ngang cả đời
    if (q.path) { const N = L.segments || 40; p.path = resample(q.path, N, L.sharp); if (q.path2) p.path2 = resample(q.path2, N, false); }
    out.push(p);
  }
  return out;
}
function where(L, p, age, C) { // vị trí hạt ở tuổi age (giây)
  const M = L.move || {}, u = clamp(age / p.life, 0, 1);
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
  const pStage = program(STAGE_VS, STAGE_FS, 'stage'), pDown = program(QUAD_VS, DOWN_FS, 'down'), pUp = program(QUAD_VS, UP_FS, 'up'), pOut = program(QUAD_VS, OUT_FS, 'out'), pFuse = program(QUAD_VS, FUSE_FS, 'fuse');
  /* texture */
  const sampler = w => { const s = gl.createSampler(); gl.samplerParameteri(s, gl.TEXTURE_WRAP_S, w); gl.samplerParameteri(s, gl.TEXTURE_WRAP_T, w); gl.samplerParameteri(s, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.samplerParameteri(s, gl.TEXTURE_MAG_FILTER, gl.LINEAR); const e = gl.getExtension('EXT_texture_filter_anisotropic'); if (e) gl.samplerParameterf(s, e.TEXTURE_MAX_ANISOTROPY_EXT, 8); return s; };
  const S = { Repeat: sampler(gl.REPEAT), Clamp: sampler(gl.CLAMP_TO_EDGE), RepeatU: sampler(gl.REPEAT) }, tex = {}; gl.samplerParameteri(S.RepeatU, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  async function load(src, linear, flip) {
    const im = new Image(); im.src = src; await im.decode(); const t = gl.createTexture(); t.dim = [im.naturalWidth, im.naturalHeight]; gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, flip); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, linear ? gl.RGBA8 : gl.SRGB8_ALPHA8, gl.RGBA, gl.UNSIGNED_BYTE, im); gl.generateMipmap(gl.TEXTURE_2D); return t;
  }
  const solid = v => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([v, v, v, 255])); gl.generateMipmap(gl.TEXTURE_2D); return t; };
  tex.white = solid(255); tex.gray = solid(128);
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
  const groupAt = {}; for (const g of spec.groups || []) groupAt[g.id] = g.at || 0;
  /* buffer */
  let W = 0, H = 0, T = {};
  const target = (w, h, i, f, t) => { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, null); const lin = i !== gl.DEPTH_COMPONENT24; for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, p, lin ? gl.LINEAR : gl.NEAREST); for (const p of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, p, gl.CLAMP_TO_EDGE); return x; };
  const fbo = (c, d) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); if (c) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, c, 0); if (d) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, d, 0); return f; };
  function resize(w, h) {
    if (w === W && h === H) return; for (const x of T.t || []) gl.deleteTexture(x); for (const x of T.f || []) gl.deleteFramebuffer(x); for (const x of T.r || []) gl.deleteRenderbuffer(x);
    W = w; H = h; canvas.width = w; canvas.height = h; const col = target(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), d1 = target(w, h, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT), d2 = target(w, h, gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT), one = target(w, h, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT);
    T = { col, d1, d2, one, main: fbo(col, d1), copy: fbo(null, d2), fuse: fbo(one, d1), mips: [], t: [col, d1, d2, one], f: [] }; T.f.push(T.main, T.copy, T.fuse); T.r = [];
    /* khử răng cưa mép mesh và mép mảnh: cảnh vẽ vào buffer nhiều mẫu rồi gộp về T.col. spec.msaa: 0 là tắt */
    const ns = spec.layers.some(l => l.fuse) ? 0 : Math.min(spec.msaa == null ? 4 : spec.msaa, gl.getParameter(gl.MAX_SAMPLES)); T.flat = T.main;
    if (ns > 1) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); for (const [fmt, at] of [[gl.RGBA16F, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]]) { const b = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, b); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, ns, fmt, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, at, gl.RENDERBUFFER, b); T.r.push(b); } T.f.push(f); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) T.main = f; }
    for (let i = 0, a = w, b = h; i < 6; i++) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); const c = target(a, b, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT), f = fbo(c); T.mips.push({ c, f, w: a, h: b }); T.t.push(c); T.f.push(f); }
  }
  const stats = { layers: 0, particles: 0, draws: 0 };
  const inUse = new Float32Array(FLOATS * 2048);
  function put(o, n, X, Y, Z, P, dp, h, m) { o.set([X[0], X[1], X[2], P[0], Y[0], Y[1], Y[2], P[1], Z[0], Z[1], Z[2], P[2], dp[0], dp[1], dp[2], dp[3], h[0], h[1], h[2], h[3], m[0], m[1], m[2], m[3]], n * FLOATS); }
  /* trạng thái một hạt ở thời điểm t; null khi chưa sinh hoặc đã chết */
  function state(L, p, t) {
    const age = L.loop ? ((t - p.birth) % L.loop + L.loop) % L.loop : t - p.birth; /* loop: chu kỳ giây, hạt sinh lại đúng chỗ cũ nên điểm nối khít */ if (age < 0 || age >= p.life) return null; const u = age / p.life, K = C.at; if (L.show && (age < L.show[0] || age >= L.show[1])) return null; // show: chỉ hiện từ giây này tới giây kia, để nối hai dáng vẽ của cùng một khối
   
    let rgb = Array.isArray(L.hdr[0]) ? K(L.hdr, u) : L.hdr; const g = K(L.hdrCurve, u) * p.gain; rgb = mul(rgb, g);
    let a = K(L.alpha == null ? 1 : L.alpha, u) * K(L.alphaCurve, u); if (L.flicker) { const [w, d] = Array.isArray(L.flicker) ? L.flicker : [L.flicker, .45]; a *= 1 - d + d * Math.sin(p.phase + age * w); } // [rad/giây, biên độ]
    const f = L.frame; let fr = 0; if (f) fr = f.hold != null ? f.hold : f.run ? (p.frame % Math.floor(f.frames / f.run)) * f.run + Math.min(f.run - 1, Math.max(0, K(f.curve || 'linear', u) * (f.run - 1) + (p.early || 0))) : f.pick ? p.frame % f.frames : Math.min(f.frames - 1, (f.fps ? age * f.fps : K(f.curve || 'linear', u) * f.frames) + (f.start || 0));
    const m = L.morph && p.from ? clamp((age - L.morph[0]) / (L.morph[1] - L.morph[0]), 0, 1) : 1, mk = m * m * (3 - 2 * m); // morph: từ giây này tới giây kia dáng đầu biến thành dáng sau
    const D = [K(L.dpx, u), p.roll != null ? p.roll * RAD * K(L.rollCurve || L.spinCurve || 'spin-ease', u) : L.dpy == null ? 0 : K(L.dpy, u), L.dpz == null ? 0 : K(L.dpz, u), L.dpw == null ? L.family === 'simple' ? K(L.blurCurve, u) : 0 : K(L.dpw, u)]; if (L.morph) { D[2] = p.from ? p.from.frame : 0; D[3] = m; }
    return { u, age, pos: where(L, p, age, C), size: (p.from ? mix(p.from.size, p.size, mk) : p.size) * K(L.sizeCurve, u), turn: p.from ? (1 - mk) * (((p.from.rot - p.rot / RAD + 540) % 360 + 360) % 360 - 180) * RAD : 0, rgb, a, dp: D, frame: fr, heat: p.heat * K(L.heatCurve, u) + (L.heatAdd ? K(L.heatAdd, u) : 0) };
  }
  /* rig: cả khối vẽ tay xoay theo camera quanh một tâm, nên góc nào cũng thấy đúng mặt đã vẽ. Ở camera đầu tiên phép xoay bằng 0. */
  const front = Object.values(spec.cameras)[0].pos;
  function rig(L, cam) {
    if (typeof L.stick === 'string' && held[L.stick]) return held[L.stick]; // bám theo khối: khối lùi, nghiêng, nén thì lớp đi theo
    if (!L.rig) return null; const c = L.rig.at || [0, .6, 0], a = sub(front, c), b = sub(cam.pos, c), full = Math.atan2(b[0], b[2]) - Math.atan2(a[0], a[2]);
    const yaw = full - (L.rig.sway || 0) * RAD * Math.sin(full), lean = (Math.asin(clamp(b[1] / len(b), -1, 1)) - Math.asin(clamp(a[1] / len(a), -1, 1))) * (L.rig.tilt || 0), side = norm(cross([0, 1, 0], [b[0], 0, b[2] + 1e-6]));
    const up = (L.rig.lift || 0) * Math.max(0, a[1] / len(a) - b[1] / len(b)); const turn = v => spin(spin(v, [0, 1, 0], yaw), side, -lean); return { turn, move: P => add([c[0], c[1] + up, c[2]], turn(sub(P, c))) }; // lift: camera thấp hơn góc ref thì nhấc khối lên, sàn không cắt phẳng đáy
  }
  function instances(L, t, cam) {
    const list = [], K = C.at, G = rig(L, cam);
    for (const p of parts.get(L.id)) {
      const s = state(L, p, t); if (!s) continue; let X, Y, Z; const as = L.aspect || [1, 1], o = L.orient || 'billboard'; let a = p.rot + s.turn + p.spin * K(L.spinCurve || 'spin-ease', s.u), sx = s.size * as[0], sy = s.size * as[1], P = G ? G.move(s.pos) : s.pos;
      if (L.mirror && p.seed * 97 % 1 > .5) sx = -sx;
      if (L.aim) { const q = sub(P, G ? G.move(L.aim) : L.aim); a += Math.atan2(dot(q, cam.r), dot(q, cam.u) + .25); } // đỉnh ảnh luôn chỉ ra xa tâm nổ, ở mọi camera
      if (o === 'billboard') { X = cam.r; Y = cam.u; if (a) { X = spin(X, cam.f, a); Y = spin(Y, cam.f, a); } Z = mul(cam.f, -1); }
      else if (o === 'velocity' || o === 'radial') { // trục dài theo hướng bay; radial: chân đứng yên ở điểm chạm
        Y = G ? G.turn(p.dir) : p.dir; if (o === 'velocity' && (p.track || (L.move || {}).gravity)) { const q = where(L, p, Math.min(p.life, s.age + .012), C), d = sub(q, P); if (len(d) > 1e-5) Y = norm(d); }
        const v = norm(sub(cam.pos, P)); X = norm(cross(Y, v)); Z = cross(X, Y);
        const l = K(L.lenCurve, s.u), w = K(L.widCurve, s.u); if (p.len != null) { sy = p.len * (L.lenScale || 1) * l; sx = (p.wid != null ? p.wid : p.len * .2) * (L.widScale || 1) * w; } else { sy *= l; sx *= w; }
        if (L.stretch) { const e = .5 / 30, q = where(L, p, Math.max(0, s.age - e), C); sy += len(sub(P, q)) / e * L.stretch; }
      }
      else if (o === 'stand') { // mesh mọc theo hướng at → to: gốc đứng yên, dài theo len × lenCurve, bề ngang theo wid × widCurve, không quay theo camera
        Y = p.dir; if (p.tumble) Y = spin(Y, norm(cross(Y, p.ax)), p.tumble * K(L.tumbleCurve || 'linear', s.u)); X = norm(cross(Y, Math.abs(Y[1]) > .95 ? [1, 0, 0] : [0, 1, 0])); Z = cross(X, Y); if (a) { X = spin(X, Y, a); Z = spin(Z, Y, a); }
        const l = (p.len != null ? p.len : s.size) * K(L.lenCurve, s.u), w = (p.wid != null ? p.wid : s.size) * K(L.widCurve, s.u) * K(L.sizeCurve, s.u); sy = l; sx = w;
      }
      else if (o === 'ground') { X = [Math.cos(a), 0, Math.sin(a)]; Z = [-Math.sin(a), 0, Math.cos(a)]; Y = [0, 1, 0]; }
      else if (o === 'face') { Z = norm(L.axis); X = norm(cross([0, 1, 0], Z)); Y = cross(Z, X); if (a) { X = spin(X, Z, a); Y = spin(Y, Z, a); } } // tấm vuông góc với trục axis, xoay quanh chính trục đó
      else if (o === 'fixed') { X = [1, 0, 0]; Y = [0, 1, 0]; Z = [0, 0, 1]; const e = L.euler || [0, 0, 0]; for (const [k, q] of [[[0, 1, 0], e[1] * RAD + a], [[1, 0, 0], e[0] * RAD], [[0, 0, 1], e[2] * RAD]]) { X = spin(X, k, q); Y = spin(Y, k, q); Z = spin(Z, k, q); } }
      else if (o === 'upright') { const v = norm([cam.pos[0] - P[0], 0, cam.pos[2] - P[2]]); Y = [0, 1, 0]; X = norm(cross(Y, v)); Z = v; }
      else if (o === 'along') { Y = [0, 1, 0]; X = norm(L.axis || p.dir); Z = norm(cross(X, Y)); Y = cross(Z, X); if (a) { Y = spin(Y, X, a); Z = spin(Z, X, a); } }
      else { X = p.ax; Y = p.b1; Z = cross(X, Y); const q = L.move && L.move.type === 'fall' ? p.spin * Math.min(1, s.age / (p.T * 1.42)) + p.rot : a; Y = spin(Y, X, q); Z = spin(Z, X, q); }
      if (o === 'face') { const g = Math.abs(dot(Z, norm(sub(cam.pos, P)))), q = L.graze || [.12, .45], k = clamp((g - q[0]) / (q[1] - q[0]), 0, 1); s.a *= k * k * (3 - 2 * k); }
      const mesh = L.mesh !== 'quad'; let sz = mesh ? s.size : 1;
      if (L.scale3) { X = mul(X, s.size * L.scale3[0]); Y = mul(Y, s.size * L.scale3[1]); Z = mul(Z, s.size * L.scale3[2]); }
      else if (mesh && o !== 'velocity' && o !== 'radial' && o !== 'stand') { X = mul(X, sz); Y = mul(Y, sz * (p.flat || 1)); Z = mul(Z, sz); }
      else { X = mul(X, sx); Y = mul(Y, sy); Z = mul(Z, mesh ? sx : 1); }
      if (L.pivot) P = sub(P, add(mul(X, L.pivot[0] - .5), mul(Y, L.pivot[1] - .5)));
      if (!mesh && L.family === 'simple') { const e = room(L); if (e > 0) { X = mul(X, 1 + 2 * e / ratio(L)); Y = mul(Y, 1 + 2 * e); } } // nới tấm quanh tâm sau khi đã đặt chân
      if (L.lift) P = [P[0], P[1] + L.lift, P[2]];
      list.push({ X, Y, Z, P, s, p, d: L.sort ? dot(sub(G ? G.move(p.home) : p.home, cam.pos), cam.f) : 0 }); // thứ tự theo chỗ đứng cuối: hai cụm lướt qua nhau không đổi lớp giữa chừng
    }
    if (L.sort) list.sort((a, b) => b.d - a.d);
    list.forEach((q, i) => put(inUse, i, q.X, q.Y, q.Z, q.P, q.s.dp, [...q.s.rgb, q.s.a], [q.s.frame, q.p.seed, q.s.heat, q.s.u])); return list.length;
  }
  function ribbon(L, p, t, cam) { // dải: đầu ở vị trí hiện tại, đuôi ở vị trí trail giây trước
    const s = state(L, p, t); if (!s) return 0; const N = L.segments || 18, tr = L.trail || .15, d = [], ix = []; const w0 = (p.wid != null ? p.wid * (L.widScale || 1) : p.size);
    for (let i = 0; i <= N; i++) { const q = i / N, P = where(L, p, Math.max(0, L.anchored ? s.age * (1 - q) : s.age - q * tr), C), P2 = where(L, p, Math.max(0, (L.anchored ? s.age * (1 - q) : s.age - q * tr) - .008), C); let dir = sub(P, P2); if (len(dir) < 1e-5) dir = p.dir; const v = norm(sub(cam.pos, P)), n = mul(norm(cross(dir, v)), w0 * C.at(L.widCurve || 'ribbon-width', q) * C.at(L.sizeCurve, s.u) * .5); const wob = L.wobble ? Math.sin(q * 9 + p.phase) * L.wobble * q : 0, o = [P[0], P[1] + wob, P[2]]; d.push(...add(o, n), q, 1, 0, 1, 0, ...sub(o, n), q, 0, 0, 1, 0); if (i < N) { const k = i * 2; ix.push(k, k + 1, k + 2, k + 2, k + 1, k + 3); } }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], s.dp, [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  /* tấm nới ra bao nhiêu (phần ô ảnh) để nhòe và quầng có chỗ loang, hình bên trong giữ nguyên cỡ */
  const room = L => { const P = L.params || {}, b = [].concat(P.blur || 0); return (P.halo && P.halo[1] ? P.halo[0] : 0) + ((b[0] || 0) + (b[1] || 0)); };
  /* dài : rộng của một ô ảnh chính */
  const ratio = L => { const d = (tex[(L.tex || {}).main] || {}).dim || [1, 1], g = (L.frame || {}).grid || [1, 1]; return d[0] / g[0] / (d[1] / g[1]); };
  /* ảnh bị kéo mấy lần so với lúc vẽ: [dọc nhất, ngang nhất], 1 là đúng tỉ lệ; null khi lớp không mang hình (khối, mesh, ảnh trơn) */
  function stretch(L) {
    const id = (L.tex || {}).main; if (!id || id === 'white' || !(tex[id] || {}).dim || L.family === 'solid' || L.family === 'toon') return null; const K = C.at, A = (L.frame || {}).asp, a0 = ratio(L), P = L.params || {}, o = [];
    for (const p of parts.get(L.id)) {
      const a = A ? A[(p.frame || 0) % A.length] || a0 : a0; // ô ảnh giữ mảnh đã nén cho vừa ô: frame.asp là rộng : cao thật của từng ô
      if (L.mesh === 'path' && p.path) { if (L.uv === 'loop') { for (let i = 1; i < 10; i++) { const u = i / 10, k = p.path2 ? K(L.morphCurve || 'linear', u) : 0; o.push((p.path.L * (1 - k) + (p.path2 ? p.path2.L : 0) * k) / ((p.wid || .1) * Math.max(.05, K(L.widCurve, u) * K(L.sizeCurve, u)) * a * (L.turns || 1))); } continue; } /* vòng nở ra: đo suốt đời, không đo lúc mới sinh */ if (L.uv === 'even') { o.push(1 / ((P.mainUV || [1])[0] || 1)); continue; } if (L.uv === 'stroke') { for (let i = 1; i < 10; i++) o.push((p.len || (p.wid || .1) * a) / ((p.wid || .1) * a) * K(L.lenCurve, i / 10) / Math.max(.05, K(L.widCurve, i / 10))); continue; } let w = 0; for (let i = 0; i <= 20; i++) w = Math.max(w, K(L.profile, i / 20)); let b = 0; for (let i = 1; i < 10; i++) b = Math.max(b, K(L.widCurve, i / 10)); o.push(1 / ((P.mainUV || [1])[0] || 1) / ((p.wid || .1) * w * b * a)); }
      else if (L.mesh === 'quad' && !L.scale3) { const g = L.aspect || [1, 1], v = L.orient === 'velocity' || L.orient === 'radial'; for (let i = 1; i < 10; i++) { const l = v ? K(L.lenCurve, i / 10) : 1, w = v ? K(L.widCurve, i / 10) : 1; if (v && p.len != null) { if (l > .05 && w > .05) o.push(p.len * (L.lenScale || 1) * l / Math.abs((p.wid != null ? p.wid : p.len * .2) * (L.widScale || 1) * w) * a); } else if (l > .05 && w > .05) o.push(g[1] * l / (g[0] * w) * a); } }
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
    let turn = null; if (!lay && (one || U)) { const flat = (a, v) => sub(a, mul(v, dot(a, v))), x = []; for (let i = 0; i < m; i++) { if (!shut && (!i || i === m - 1)) { x.push([1, 1]); continue; } const b = R0[i], v = norm(sub(cam.pos, b)), e = flat(sub(b, R0[by(i - 1)]), v), h = flat(sub(R0[by(i + 1)], b), v), n = norm(side[i]), y = dot(sub(norm(h), norm(e)), n) * 2 / (len(e) + len(h) || 1e-6), w = wide * K(L.profile, G(i)) * .5 * (1 + 2 * room(L)), q = 1 / (1 + Math.pow(Math.abs(y) * w * 1.25, 4)) ** .25, z = mix(1, q, .55); x.push(y > 0 ? [q, z] : [z, q]); }
      let o = x; for (let k = 0; k < 2; k++) o = o.map((q, i) => [0, 1].map(d => Math.min(o[by(i - 1)][d], q[d], o[by(i + 1)][d]))); for (let k = 0; k < 4; k++) o = o.map((q, i) => [0, 1].map(d => .25 * (o[by(i - 1)][d] + 2 * q[d] + o[by(i + 1)][d]))); turn = i => o[i]; }
    const eo = L.edgeOn || [.03, .17]; // dải chạy thẳng vào mắt thì mờ dần: từ sin góc nào, trong khoảng bao nhiêu
    for (let i = 0; i < m; i++) { const a = R0[by(i - 1)], b = R0[i], c = R0[by(i + 1)], v = norm(sub(cam.pos, b)), sa = len(cross(norm(sub(c, a)), v)), fa = lay ? 0 : 1 - (x => x * x * (3 - 2 * x))(clamp((sa - eo[0]) / eo[1], 0, 1)); let o; if (L.sharp && i && i < m - 1) { const m1 = norm(cross(sub(b, a), v)), m2 = norm(cross(sub(c, b), v)), mm = norm(add(m1, m2)); o = mul(mm, Math.min(1.6, 1 / Math.max(.3, dot(mm, m1)))); } else o = side ? norm(side[i]) : norm(cross(sub(c, a), v)); o = mul(o, wide * K(L.profile, G(i)) * .5 * (1 + 2 * room(L)) * (lean && !one ? lean[i] : 1)); if (L.nose) { const h = K(L.head == null ? 1 : L.head, s.u); o = mul(o, h > 1 ? 1 : Math.pow(clamp((h - S[i]) / (L.nose / A.L), 0, 1), .55)); } { const hw = len(o), mn = 3.0 * cam.px * len(sub(cam.pos, b)); let f2 = fa; if (hw > 1e-6 && hw < mn) { o = mul(o, mn / hw); f2 = 1 - (1 - fa) * Math.pow(hw / mn, .8); } const g = G(i), z = U ? U[i] : 0; const [kp, kn] = turn ? turn(i) : [1, 1];
      /* bốn cột đỉnh: mép nào bị khúc cong thu ngắn thì mờ dần ở đó, không lộ cạnh cắt */
      for (const [k, e] of [[kp, kp], [kp * .66, 1], [-kn * .66, 1], [-kn, kn]]) d.push(...add(b, mul(o, k)), g, .5 + .5 * k, 1 - (1 - f2) * (1 - clamp((1 - e) / .12, 0, 1)), S[i], z); }
      if (i < m - 1) for (let c = 0; c < 3; c++) { const j = i * 4 + c; ix.push(j, j + 1, j + 4, j + 4, j + 1, j + 5); } }
    gl.bindVertexArray(dynVao.a); gl.bindBuffer(gl.ARRAY_BUFFER, dynVao.b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dynVao.e); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(ix), gl.DYNAMIC_DRAW); dynVao.n = ix.length;
    put(inUse, 0, [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 0], one ? [1, 0, A.L, K(L.blurCurve, s.u)] : [shut && K(L.head == null ? 1 : L.head, s.u) >= 1 && (L.tail == null || K(L.tail, s.u) <= 0) ? 2 : K(L.head == null ? 1 : L.head, s.u), L.tail == null ? 0 : K(L.tail, s.u), A.L, K(L.blurCurve, s.u)], [...s.rgb, s.a], [s.frame, p.seed, s.heat, s.u]); return 1;
  }
  const V4 = (a, d) => a ? [a[0] || 0, a[1] || 0, a[2] || 0, a[3] || 0] : d;
  function drawLayer(L, t, cam, over) {
    const { p, u } = fam[L.family], P = L.params || {}, TX = L.tex || {}, WR = L.wrap || {}; gl.useProgram(p);
    gl.uniformMatrix4fv(u.uVP, false, cam.VP); if (u.uCam) gl.uniform3fv(u.uCam, cam.pos); if (u.uFwd) gl.uniform3fv(u.uFwd, cam.f); gl.uniform1f(u.uBias, L.bias || 0);
    const slot = (i, n, id, d) => { if (!u[n]) return; const k = id && id !== 'white' ? id : d; gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex[k] || tex.white); gl.bindSampler(i, S[WR[n.slice(1).toLowerCase()] || (n === 'tMain' && L.family === 'energy' ? L.uv === 'stroke' ? 'Clamp' : L.tube ? 'Repeat' : 'RepeatU' : n === 'tMain' && L.frame ? 'Clamp' : 'Repeat')]); gl.uniform1i(u[n], i); };
    slot(0, 'tMain', TX.main, L.family === 'toon' ? 'gray' : 'white'); slot(1, 'tErode', TX.erode, 'white'); slot(2, 'tMask', TX.mask, 'white'); slot(3, 'tWarp', TX.warp, 'gray');
    if (u.tFrom) { gl.activeTexture(gl.TEXTURE6); gl.bindTexture(gl.TEXTURE_2D, tex[TX.from] || tex.white); gl.bindSampler(6, S.Clamp); gl.uniform1i(u.tFrom, 6); }
    if (u.uRight) gl.uniform3fv(u.uRight, cam.r); if (u.uMelt) gl.uniform4fv(u.uMelt, P.melt || [0, 1, 0, 0]); if (u.uEnds) gl.uniform4fv(u.uEnds, V4(P.ends, [0, 0, 0, 0])); if (u.uPaint) gl.uniform4fv(u.uPaint, P.paint ? V4([1, ...[].concat(P.paint === true ? .8 : P.paint)]) : [0, 0, 0, 0]); if (u['uTint[0]']) gl.uniform3fv(u['uTint[0]'], (P.tint || [[1, 1, 1], [1, 1, 1]]).flat()); if (u.uCap) gl.uniform4fv(u.uCap, V4(P.cap, [0, 0, 0, 0])); if (u.uMelt2) gl.uniform4f(u.uMelt2, 0, P.meltRise || 0, 0, 0);
    if (u.tRamp) { gl.activeTexture(gl.TEXTURE5); gl.bindTexture(gl.TEXTURE_2D, ramps.get(L.id) || tex.white); gl.bindSampler(5, S.Clamp); gl.uniform1i(u.tRamp, 5); }
    if (u.tDepth) { gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, T.d2); gl.bindSampler(4, null); gl.uniform1i(u.tDepth, 4); }
    const v4 = (n, v) => u[n] && gl.uniform4fv(u[n], v), f1 = (n, v) => u[n] && gl.uniform1f(u[n], v), v3 = (n, v) => u[n] && gl.uniform3fv(u[n], v);
    v4('uMainST', V4(P.mainUV, [1, 1, 0, 0])); v4('uErodeST', V4(P.erodeUV, [1, 1, 0, 0])); v4('uMaskST', V4(P.maskUV, [1, 1, 0, 0])); v4('uWarpST', V4(P.warpUV, [1, 1, 0, 0]));
    v4('uPanWarpMain', V4(P.panWarpMain, [0, 0, 0, 0])); v4('uPanErodeMask', V4(P.panErodeMask, [0, 0, 0, 0])); v4('uScroll', V4(P.scroll, [1, 0, 0, 0])); v4('uWarp', V4(P.warp, [0, 1, 1, 0])); v4('uErosion', V4(P.erosion, [0, 1, 1, 0])); v4('uEdge', V4(P.edge, [0, 1, 0, 0])); v4('uGlow', V4(P.glow, [1, 1, 0, 0])); v4('uToon', V4(P.toon, [2, 0, 2, 1])); v4('uCoreLight', V4(P.coreLight, [0, 0, 0, 0])); v4('uCoreHeat', V4(P.coreHeat, [0, 0, 1, 0])); v4('uAsh', V4(P.ash, [0, 0, 0, 1]));
    if (u.uShade) gl.uniform2fv(u.uShade, P.shade || (L.family === 'gradient' ? [.22, 0] : [0, 0])); if (u.uBands) gl.uniform2fv(u.uBands, P.bands || [.68, 0]); if (u['uCold[0]']) gl.uniform3fv(u['uCold[0]'], (P.cold || [[0, 0, 0], [0, 0, 0], [0, 0, 0]]).flat()); f1('uTwo', P.cold ? 1 : 0); v3('uRim', P.rim || [0, 0, 1]); f1('uOpacity', P.opacity == null ? 1 : P.opacity); f1('uRamp', !P.ramp ? 0 : ((pack.texinfo || {})[(L.tex || {}).main] || {}).flat && L.family !== 'gradient' && (L.family !== 'energy' || P.paint) ? 2 : 1); f1('uFade', P.fade ? 1 : 0); f1('uTone', P.tone || 0); f1('uMorph', L.morph && TX.from ? 1 : 0); f1('uBlend', L.frame && L.frame.blend ? L.frame.frames - 1 : 0); f1('uTube', L.tube ? 1 : 0); if (u.uHalf) { gl.uniform2fv(u.uHalf, P.half || [0, 1]); if (P.half) { v3('uAxP', L.axisAt); v3('uAxD', norm(L.axis)); } } f1('uUv', L.uv === 'stroke' ? 2 : L.uv === 'even' || L.uv === 'loop' ? 1 : 0); if (u.uFront) gl.uniform2fv(u.uFront, P.front || [0, 0]); v4('uFres', V4(P.fres, [0, 0, 0, 0])); v3('uFresCol', P.fresColor || [.4, .55, .65]); v4('uDusk', V4(P.dusk, [0, 0, 0, 0])); { const b = [].concat(P.blur || 0), h = P.halo || [0, 0]; v4('uBlur', [b[0] || 0, b[1] || 0, b[2] || 0, 1 + 2 * room(L)]); v4('uHalo', [h[0], h[1], P.fall || 0, 1 + 2 * room(L) / ratio(L)]); v4('uHaloCol', [...(P.haloColor || [.1, .35, .6]), 0]); } if (u.uFlow) gl.uniform4fv(u.uFlow, V4(P.flow, [0, 1, 0, 0])); f1('uMaskPower', P.maskPower || 1); f1('uSoft', P.soft || 0); f1('uTime', t + 7.3); f1('uAlphaPower', P.alphaPower == null ? (L.family === 'solid' || L.family === 'trail' ? 0 : 1) : P.alphaPower); f1('uAlphaBias', P.alphaBias || 0);
    v3('uDark', P.dark || [1, 1, 1]); v3('uMid', P.mid || (L.family === 'solid' ? [0, 0, 0] : [1, 1, 1])); v3('uCore', P.core || [1, 1, 1]); v3('uFire', over.fire); v3('uFirePos', over.firePos);
    if (u.uGrid) gl.uniform2fv(u.uGrid, L.frame ? L.frame.grid : [1, 1]); if (u.uProj) gl.uniform2f(u.uProj, 2 * cam.far * cam.near / (cam.near - cam.far), (cam.far + cam.near) / (cam.near - cam.far));
    const opaque = L.blend === 'opaque'; gl.depthMask(opaque); if (opaque) gl.disable(gl.BLEND); else { gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, L.blend === 'add' ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA, gl.ONE, over.fused ? gl.ONE_MINUS_SRC_ALPHA : gl.ONE); }
    if (L.ztest === false) gl.disable(gl.DEPTH_TEST); else gl.enable(gl.DEPTH_TEST); if (L.cull) { gl.enable(gl.CULL_FACE); gl.cullFace(L.cull === 'front' ? gl.FRONT : gl.BACK); } else gl.disable(gl.CULL_FACE);
    const go = (g, n) => { gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferData(gl.ARRAY_BUFFER, inUse.subarray(0, n * FLOATS), gl.DYNAMIC_DRAW); gl.bindVertexArray(g.a); gl.drawElementsInstanced(gl.TRIANGLES, g.n, gl.UNSIGNED_SHORT, 0, n); stats.draws++; stats.particles += n; };
    let n = 0;
    if (L.mesh === 'path') { for (const q of parts.get(L.id)) if (strip(L, q, t, cam)) { go(dynVao, 1); n++; } }
    else if (L.mesh === 'ribbon') { for (const q of parts.get(L.id)) if (ribbon(L, q, t, cam)) { go(dynVao, 1); n++; } }
    else { n = instances(L, t, cam); if (n) go(geo[L.mesh] || geo.quad, n); }
    if (n) stats.layers++; return n;
  }
  const BG = { dark: { a: [.012, .014, .02], b: [.05, .056, .07], fog: [.008, .009, .013] }, light: { a: [.62, .6, .56], b: [.45, .43, .4], fog: [.72, .72, .72] } };
  /* o: {cam, bg: 'stage'|'dark'|'light', grey, bloom, lit: false tắt ánh nổ hắt lên sân (dùng khi đo), show: id => bool, clocks: {group: giây}, person} */
  function draw(t, o) {
    const cam = camera(o.cam, W / H); cam.px = 2 * Math.tan((o.cam.vfov || 40) * RAD / 2) / H; const bg = (o.bg === 'stage' && !plate) ? 'dark' : (o.bg || 'stage'), show = o.show || (() => true); stats.layers = stats.particles = stats.draws = 0;
    const clock = L => { const g = L.group, c = o.clocks && o.clocks[g]; return c != null ? c : t - (groupAt[g] || 0); };
    gl.bindFramebuffer(gl.FRAMEBUFFER, T.main); gl.viewport(0, 0, W, H); gl.depthMask(true); const F = bg === 'stage' ? (st.fog || [.1, .11, .12]) : BG[bg].fog; gl.clearColor(F[0], F[1], F[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE);
    gl.useProgram(pStage.p); gl.uniformMatrix4fv(pStage.u.uVP, false, cam.VP); gl.uniformMatrix4fv(pStage.u.uRef, false, (refCam || cam).VP); gl.uniform3fv(pStage.u.uFog, F); gl.uniform1i(pStage.u.tPlate, 0); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, S.Clamp);
    const fl = spec.fire || {}, glow = fl.curve ? C.at(fl.curve, (t - (fl.delay || 0)) / (fl.life || 1)) * (t >= (fl.delay || 0) && t < (fl.delay || 0) + (fl.life || 1) ? 1 : 0) : 0, over = { fire: mul(fl.hdr || [0, 0, 0], glow), firePos: fl.at || [0, .6, 0] };
    gl.uniform3fv(pStage.u.uBlast, mul(fl.stage || [0, 0, 0], o.lit === false ? 0 : glow)); gl.uniform3fv(pStage.u.uBlastPos, over.firePos);
    const lc = new Float32Array(12), lp = new Float32Array(16); (spec.lights || []).slice(0, 4).forEach((q, i) => { const g = o.lit === false ? 0 : C.at(q.curve, t); lc.set(mul(q.hdr, g), i * 3); lp.set([...q.at, q.k || .16], i * 4); }); gl.uniform3fv(pStage.u['uLC[0]'], lc); gl.uniform4fv(pStage.u['uLP[0]'], lp);
    const sm = (m, mode) => { gl.uniform1i(pStage.u.uMode, mode); gl.bindVertexArray(m.a); gl.drawArrays(gl.TRIANGLES, 0, m.n); };
    if (bg === 'stage') { gl.bindTexture(gl.TEXTURE_2D, plate); sm(floor, 1); if (walls) { gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK); sm(walls, 1); gl.disable(gl.CULL_FACE); } }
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
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.main); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.copy); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.DEPTH_BUFFER_BIT, gl.NEAREST); gl.bindFramebuffer(gl.FRAMEBUFFER, T.main);
    let open = null, when = 0; const close = () => { // phủ khối đã gộp lên cảnh
      gl.bindFramebuffer(gl.FRAMEBUFFER, T.main); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.bindVertexArray(null); gl.useProgram(pFuse.p); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.bindTexture(gl.TEXTURE_2D, T.one); gl.uniform1i(pFuse.u.t, 0); gl.uniform1f(pFuse.u.k, C.at(((spec.fuse || {})[open] || {}).alpha, when)); gl.drawArrays(gl.TRIANGLES, 0, 3); open = null; over.fused = false;
    };
    for (const L of layers) { if (L.blend === 'opaque' || !show(L.id)) continue; const f = L.fuse || null;
      if (open && f !== open) close(); if (f && !open) { open = f; when = clock(L); over.fused = true; gl.bindFramebuffer(gl.FRAMEBUFFER, T.fuse); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
      drawLayer(L, clock(L), cam, over); }
    if (open) close();
    if (T.main !== T.flat) { gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.main); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.flat); gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT, gl.NEAREST); }
    /* bloom */
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); gl.disable(gl.BLEND); gl.bindVertexArray(null); gl.activeTexture(gl.TEXTURE0); gl.bindSampler(0, null); gl.useProgram(pDown.p); gl.uniform1i(pDown.u.t, 0);
    let src = T.col, w = W, h = H; T.mips.forEach((m, i) => { gl.bindFramebuffer(gl.FRAMEBUFFER, m.f); gl.viewport(0, 0, m.w, m.h); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform2f(pDown.u.px, 1 / w, 1 / h); gl.uniform1f(pDown.u.first, i ? 0 : 1); gl.drawArrays(gl.TRIANGLES, 0, 3); src = m.c; w = m.w; h = m.h; });
    gl.useProgram(pUp.p); gl.uniform1i(pUp.u.t, 0); gl.uniform1f(pUp.u.k, .82); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
    for (let i = T.mips.length - 1; i > 0; i--) { const a = T.mips[i], b = T.mips[i - 1]; gl.bindFramebuffer(gl.FRAMEBUFFER, b.f); gl.viewport(0, 0, b.w, b.h); gl.bindTexture(gl.TEXTURE_2D, a.c); gl.uniform2f(pUp.u.px, 1 / a.w, 1 / a.h); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    gl.disable(gl.BLEND); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.useProgram(pOut.p); gl.uniform1i(pOut.u.t, 0); gl.uniform1i(pOut.u.b, 1); gl.uniform1f(pOut.u.uBloom, o.bloom == null ? (spec.bloom == null ? .06 : spec.bloom) : o.bloom); gl.uniform1f(pOut.u.uGrey, o.grey ? 1 : 0);
    gl.bindTexture(gl.TEXTURE_2D, T.col); gl.activeTexture(gl.TEXTURE1); gl.bindSampler(1, null); gl.bindTexture(gl.TEXTURE_2D, T.mips[0].c); gl.drawArrays(gl.TRIANGLES, 0, 3); return stats;
  }
  function span(L) { if (L.loop) return [(groupAt[L.group] || 0), (groupAt[L.group] || 0) + L.loop]; const g = groupAt[L.group] || 0, p = parts.get(L.id); return [g + Math.min(...p.map(x => x.birth)), g + Math.max(...p.map(x => x.birth + x.life))]; }
  function sample(L, t) { const g = groupAt[L.group] || 0; for (const p of parts.get(L.id)) { const s = state(L, p, t - g); if (s) return s; } return null; }
  function cloud(L, t) { // chỗ đứng trong không gian của mọi hạt đang hiện, hoặc các điểm dọc dải: dùng để đo lớp có khối hay chỉ là một tấm
    const o = [], x = t - (groupAt[L.group] || 0); for (const p of parts.get(L.id)) { const s = state(L, p, x); if (!s || s.a <= .02) continue; if (!p.path) { o.push(s.pos); continue; } const k = p.path2 ? C.at(L.morphCurve || 'linear', s.u) : 0, Q = p.path.P; for (let i = 0; i < Q.length; i++) o.push(k && p.path2.P[i] ? add(mul(Q[i], 1 - k), mul(p.path2.P[i], k)) : Q[i]); }
    return o;
  }
  return { gl, resize, draw, span, sample, cloud, stretch, curves: C, layers, parts, stats, project(P, cam) { const c = camera(cam, W / H), v = c.VP, x = [0, 1, 3].map(r => v[r] * P[0] + v[4 + r] * P[1] + v[8 + r] * P[2] + v[12 + r]); return [(x[0] / x[2] * .5 + .5), (.5 - x[1] / x[2] * .5), x[2]]; }, size: () => [W, H] };
}
root.VFX = { create, camera, curves, math: { add, sub, mul, dot, cross, norm, len, mix, clamp } };
})(typeof window !== 'undefined' ? window : globalThis);
