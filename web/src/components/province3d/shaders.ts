import { SHADE as SHADE_GLSL } from "./shade";

/** Chương trình GLSL của cảnh 3D. Đơn vị mét cục bộ: x đông, y bắc, z lên. */

export const COMMON = /* glsl */ `
uniform vec3 uEye;
uniform vec3 uSun;
uniform vec3 uFog;
uniform float uFogFar;
vec3 haze(vec3 c, vec3 p) {
  float d = length(p - uEye);
  float f = 1.0 - exp(-pow(d / uFogFar, 1.6));
  vec3 v = normalize(p - uEye);
  float glow = pow(max(dot(v, uSun), 0.0), 6.0);
  return mix(c, mix(uFog, vec3(1.0, 0.92, 0.78), glow * 0.5), clamp(f, 0.0, 0.9));
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
`;

/** Độ sâu theo ngày, nước lên thêm giả định, và phép chiếu kéo nhẹ về phía mắt để không lẫn với mặt địa hình. */
export const DEPTH_VERT = /* glsl */ `
uniform float uTime;
uniform float uRise;
uniform float uFlood; // 0: không vẽ trận lũ 11/2025 (đang xem thiên tai hôm nay)
uniform vec3 uEye;
float atTime(vec3 d) { return uFlood * (uTime < 1.0 ? mix(d.x, d.y, uTime) : mix(d.y, d.z, uTime - 1.0)); }
float houseDepth(vec3 day, vec3 spare) {
  float d = atTime(day);
  if (uRise < 0.01) return d;
  return d > 0.04 ? d + uRise : max(atTime(spare) + uRise, 0.0);
}
vec4 clipPull(vec3 p) {
  vec3 to = uEye - p;
  float d = length(to);
  vec4 a = projectionMatrix * vec4(p, 1.0);
  vec4 b = projectionMatrix * vec4(p + to / d * min(0.8 + d * 0.0025, d * 0.2), 1.0);
  a.z = b.z / b.w * a.w;
  return a;
}
`;

/**
 * Nhà dựng từ một khối mẫu. `position`: x, y trong [-0.5, 0.5]; z: 0 chân tường, 1 đầu tường, 2 nóc.
 * `aPart`: 0 tường, 1 mái (đua ra ngoài tường), 2 đầu hồi.
 */
const HOUSE_VERT_HEAD = /* glsl */ `
${DEPTH_VERT}
attribute vec3 aFree;
uniform vec3 uNear; // vùng nhìn gần: tâm, bán kính
attribute float aPart;
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao tường, góc
attribute vec4 aDepth; // độ sâu ba ngày (m), hạt ngẫu nhiên
uniform float uGrow;
/** Trong vùng nhìn gần đã có nhà dựng chi tiết, khối gọn nhường chỗ. */
bool replaced() { return uNear.z > 1.0 && aDepth.w * 0.98 + 0.01 <= smoothstep(uNear.z, uNear.z * 0.68, distance(aPos.xy, uNear.xy)); }
float depthNow() { return houseDepth(aDepth.xyz, aFree); }
float roofRise() { return min(aSize.y * 0.30, 2.9) * (aSize.y > 13.0 ? 0.55 : 1.0); }
vec3 place(out vec3 local) {
  float over = aPart == 1.0 ? 0.45 : 0.0;
  float z = position.z < 0.5 ? -1.6 : aSize.z;
  if (position.z > 1.5) z = aSize.z + roofRise();
  if (aPart == 1.0 && position.z < 1.5) z -= over * 0.35;
  local = vec3(position.x * (aSize.x + over * 2.0), position.y * (aSize.y + over * 2.0), z);
  if (position.z > 1.5) local.y = 0.0;
  local.z *= uGrow;
  float c = cos(aSize.w), s = sin(aSize.w);
  return vec3(aPos.x + local.x * c - local.y * s, aPos.y + local.x * s + local.y * c, aPos.z + local.z);
}
`;

export const HOUSE_VERT = /* glsl */ `
${HOUSE_VERT_HEAD}
attribute float aId;
attribute float aWard;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vNormal2;
flat varying vec4 vInfo; // phần, độ sâu, hạt, thuộc phường
flat varying vec3 vDim;
flat varying float vSel;
flat varying float vNx;
uniform float uSelected;
uniform float uLift;
uniform vec4 uRoofNear;
uniform vec4 uRoofWide;
varying vec4 vTile; // tọa độ ô ảnh vệ tinh: mức gần, mức xa
void main() {
  vec3 p = place(vLocal);
  // Lấy ảnh theo đúng chân nhà, thụt vào một chút để mái không dính màu sân.
  vec2 foot = vec2(position.x * aSize.x, position.z > 1.5 ? 0.0 : position.y * aSize.y) * 0.92;
  float fc = cos(aSize.w), fs = sin(aSize.w);
  vec2 at = aPos.xy + vec2(foot.x * fc - foot.y * fs, foot.x * fs + foot.y * fc);
  vTile = vec4(uRoofNear.xy + vec2(at.x, -at.y) * uRoofNear.z, uRoofWide.xy + vec2(at.x, -at.y) * uRoofWide.z);
  // Nhìn từ cao, mặt nước được nâng để khỏi chìm vào địa hình: nâng nhà theo đúng bấy nhiêu.
  p.z += uLift - 0.3;
  vec3 n = normal;
  if (aPart == 1.0) n = normalize(vec3(0.0, normal.y * roofRise() / max(aSize.y * 0.5, 0.1), 1.0));
  float c = cos(aSize.w), s = sin(aSize.w);
  vNormal2 = vec3(n.x * c - n.y * s, n.x * s + n.y * c, n.z);
  // Xa thì tường và mái gần một sắc, hết lấp lánh khi máy quay chạy.
  vNormal2 = normalize(mix(vNormal2, vec3(-0.22, -0.16, 0.96), smoothstep(2500.0, 9000.0, length(uEye - p))));
  vWorld = p;
  vNx = normal.x;
  vInfo = vec4(aPart, depthNow(), aDepth.w, aWard);
  vDim = aSize.xyz;
  vSel = abs(aId - uSelected) < 0.5 ? 1.0 : 0.0;
  gl_Position = replaced() ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p);
}`;

export const HOUSE_FRAG = /* glsl */ `
precision highp float;
${COMMON}
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vNormal2;
flat varying vec4 vInfo;
flat varying vec3 vDim;
flat varying float vSel;
flat varying float vNx;
uniform vec3 uShallow;
uniform vec3 uMid;
uniform vec3 uDeep;
uniform sampler2D uRoofNearMap;
uniform sampler2D uRoofNearMask;
uniform sampler2D uRoofWideMap;
uniform sampler2D uRoofWideMask;
uniform vec4 uRoofNear;
uniform vec4 uRoofWide;
uniform vec2 uRoofNearAt;
uniform vec2 uRoofWideAt;
varying vec4 vTile;
// Ảnh mái tại một ô; w là phần đã có ảnh (0 khi ngoài vùng nạp hoặc ô chưa về).
vec4 roofAt(sampler2D map, sampler2D mask, vec2 tile, vec2 at, float radius) {
  float inside = smoothstep(radius - 0.75, radius - 1.75, length(tile - at));
  vec4 c = texture2D(map, tile / 16.0);
  return vec4(c.rgb, inside * texture2D(mask, (floor(tile) + 0.5) / 16.0).r);
}
float band(float x, float w, float aa) { return smoothstep(w + aa, w - aa, abs(x)); }
void main() {
  vec3 n = normalize(vNormal2);
  float dist = length(vWorld - uEye);
  float near = smoothstep(1500.0, 350.0, dist);
  float seed = vInfo.z;
  float wet = vInfo.y;
  // Ba sắc kem rất gần nhau để mái không đều tăm tắp; nhà ngập mới có màu.
  vec3 dry = mix(vec3(0.70, 0.66, 0.59), vec3(0.60, 0.58, 0.54), fract(seed * 7.31));
  if (fract(seed * 3.7) > 0.72) dry = vec3(0.62, 0.42, 0.33);
  vec3 tint = wet < 1.0 ? uShallow : (wet < 2.0 ? mix(uShallow, uMid, smoothstep(0.9, 1.4, wet)) : mix(uMid, uDeep, smoothstep(1.9, 2.8, wet)));
  float flooded = smoothstep(0.04, 0.22, wet);
  vec3 col;
  if (abs(vInfo.x - 1.0) < 0.5) {
    vec4 wideRoof = roofAt(uRoofWideMap, uRoofWideMask, vTile.zw, uRoofWideAt, uRoofWide.w);
    vec4 nearRoof = roofAt(uRoofNearMap, uRoofNearMask, vTile.xy, uRoofNearAt, uRoofNear.w);
    float photo = max(wideRoof.a, nearRoof.a);
    vec3 real = mix(wideRoof.rgb, nearRoof.rgb, nearRoof.a);
    // Ảnh đã có nắng sẵn: nâng sáng vừa đủ để mái tách khỏi mặt đất.
    real = min(real * 0.92 + 0.02, vec3(0.80));
    col = mix(dry, real, photo);
    // Nhà ngập: nhuộm màu mức nước lên mái thật, vẫn còn thấy ngói và tôn bên dưới.
    float shade = mix(1.0, 0.62 + 0.75 * dot(real, vec3(0.30, 0.59, 0.11)), photo);
    col = mix(col, tint * shade * (0.92 + 0.12 * fract(seed * 5.3)), flooded * mix(0.50, 0.44, photo));
    // Sóng tôn chạy theo chiều dốc, chỉ rõ khi ở gần.
    float f = fwidth(vLocal.x) * 1.5;
    float rib = 0.5 + 0.5 * sin(vLocal.x * 9.0);
    col *= 1.0 - 0.13 * rib * near * clamp(1.0 - f * 2.0, 0.0, 1.0);
    float ridge = smoothstep(0.26, 0.10, abs(vLocal.y));
    col = mix(col, col * 1.16, ridge * near);
  } else {
    col = mix(vec3(0.90, 0.86, 0.79), vec3(0.80, 0.77, 0.73), fract(seed * 11.0));
    col = mix(col, tint, flooded * 0.22);
    bool gable = abs(vNx) > 0.5;
    float along = gable ? vLocal.y : vLocal.x;
    float span = gable ? vDim.y : vDim.x;
    float cell = span / max(floor(span / 3.2), 1.0);
    float u = mod(along + span * 0.5, cell) - cell * 0.5;
    float aa = max(fwidth(along), 0.02);
    float aaz = max(fwidth(vLocal.z), 0.02);
    float idx = floor((along + span * 0.5) / cell);
    float door = step(abs(idx - floor(span / cell * 0.5)), 0.1) * (gable ? 0.0 : 1.0);
    float win = band(u, 0.55, aa) * band(vLocal.z - 1.65, 0.6, aaz) * (1.0 - door);
    float dr = band(u, 0.6, aa) * band(vLocal.z - 1.0, 1.1, aaz) * door;
    float lit = step(0.80, hash(vec2(idx, floor(seed * 255.0))));
    vec3 glass = mix(vec3(0.20, 0.22, 0.25), vec3(1.0, 0.78, 0.44), lit * (1.0 - flooded));
    float show = near * step(cell * 0.5, 4.0) * step(1.6, span);
    col = mix(col, glass, win * show * 0.92);
    col = mix(col, vec3(0.36, 0.27, 0.21), dr * show);
    col *= 0.72 + 0.28 * smoothstep(-0.3, 1.8, vLocal.z);
  }
  float sun = max(dot(n, uSun), 0.0);
  vec3 sky = mix(vec3(0.40, 0.37, 0.33), vec3(0.50, 0.57, 0.67), n.z * 0.5 + 0.5);
  vec3 lit = col * (sky + vec3(1.06, 0.94, 0.76) * sun);
  // Từ xa mỗi nhà chỉ còn vài điểm ảnh: hạ sáng về mức mái nhà trong ảnh vệ tinh, không thành đốm trắng.
  lit *= mix(1.0, 0.66, smoothstep(900.0, 4200.0, dist));
  // Ngoài phường trực: dịu đi để mắt ở lại phường.
  float outside = 1.0 - vInfo.w;
  float g = dot(lit, vec3(0.30, 0.59, 0.11));
  lit = mix(lit, mix(vec3(g), lit, 0.7) * 0.84, outside);
  if (vSel > 0.5) lit = mix(lit, vec3(1.0, 0.96, 0.86), 0.35) * 1.15;
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

/** Bóng đổ: cùng khối nhà, ép phẳng xuống đất (hoặc mặt nước) theo hướng nắng. */
export const SHADOW_VERT = /* glsl */ `
${HOUSE_VERT_HEAD}
uniform vec3 uSun;
varying vec3 vWorld;
varying float vDepth;
void main() {
  vec3 l;
  vec3 p = place(l);
  float d = depthNow();
  float base = aPos.z + d;
  float h = max(p.z - base, 0.0);
  p.xy -= uSun.xy / uSun.z * h;
  p.z = base + 0.12;
  vWorld = p;
  vDepth = d;
  gl_Position = replaced() ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p + normalize(uEye - p) * 0.2);
}`;

export const SHADOW_FRAG = /* glsl */ `
precision highp float;
uniform vec3 uEye;
varying vec3 vWorld;
varying float vDepth;
void main() {
  float a = 0.46 * smoothstep(3800.0, 1200.0, length(vWorld - uEye));
  gl_FragColor = vec4(0.07, 0.06, 0.09, a * (vDepth > 0.1 ? 0.6 : 1.0));
}`;

/** Mực dư trên lưới đất: khi giả định nước lên thêm, vùng trũng liền kề cũng ngập. */
const FREE = /* glsl */ `
uniform sampler2D uFree;
uniform vec4 uFreeMap; // cỡ ảnh nước, cỡ lưới
#ifndef RISE
#define RISE uRise
#endif
float raised(float w, vec2 at, float time) {
  if (RISE < 0.01) return w;
  vec2 g = ((at * uFreeMap.xy - 0.5) / (uFreeMap.x / uFreeMap.z) + 0.5) / uFreeMap.zw;
  vec3 f = texture2D(uFree, g).rgb;
  float spare = time < 1.0 ? mix(f.r, f.g, time) : mix(f.g, f.b, time - 1.0);
  return max(w + RISE * smoothstep(0.02, 0.2, w), spare + RISE);
}
`;

export const WATER_VERT = /* glsl */ `
${DEPTH_VERT}
${FREE}
uniform sampler2D uDepth;
uniform float uLift;
varying vec2 vUv2;
varying vec3 vWorld;
void main() {
  vUv2 = uv;
  float w = raised(atTime(texture2D(uDepth, uv).rgb * 5.1), uv, uTime);
  vec3 p = position;
  p.z += w + uLift;
  vWorld = p;
  gl_Position = clipPull(p);
}`;

/** Sóng gió và trời phản chiếu, dùng chung cho nước lũ và mặt biển. */
const WAVES = /* glsl */ `
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
// Độ dốc mặt sóng của một lớp sóng dài len mét; lớp nào nhỏ hơn vài điểm ảnh thì tắt dần để không nhiễu thành sọc.
vec2 ripple(vec2 p, float len, vec2 drift, float grain) {
  float keep = clamp(1.6 - grain * 3.2 / len, 0.0, 1.0);
  if (keep <= 0.0) return vec2(0.0);
  vec2 q = p / len + drift * uClock;
  float e = 0.12;
  float h = vnoise(q);
  return vec2(h - vnoise(q + vec2(e, 0.0)), h - vnoise(q + vec2(0.0, e))) / e * keep;
}
// Mây và trời xanh ở độ cao 1.400 m, nhìn qua tia phản chiếu: mặt nước có mảng sáng tối trôi chậm như ngoài thật.
vec3 skyAt(vec3 r, vec3 p) {
  float up = max(r.z, 0.05);
  vec2 c = (p.xy + r.xy / up * 1400.0) / 900.0 + uClock * vec2(0.006, 0.004);
  float m = vnoise(c) * 0.66 + vnoise(c * 2.3 + 7.1) * 0.34;
  vec3 blue = mix(vec3(0.72, 0.77, 0.80), vec3(0.33, 0.41, 0.48), smoothstep(0.0, 0.7, r.z));
  // Nhìn từ trên cao thì bỏ bóng mây: mảng sáng tối lớn dễ bị đọc nhầm thành chỗ nông chỗ sâu.
  float low = 1.0 - smoothstep(700.0, 2200.0, uEye.z);
  return mix(blue, vec3(0.84, 0.85, 0.84), mix(0.25, smoothstep(0.30, 0.85, m), low) * 0.7);
}
`;

export const WATER_FRAG = /* glsl */ `
precision highp float;
${COMMON}
uniform float uRise;
${FREE}
${SHADE_GLSL}
uniform sampler2D uDepth;
uniform float uTime;
uniform float uClock;
uniform float uWaterAlpha;
uniform sampler2D uSea;
uniform vec3 uSeaBox;
varying vec2 vUv2;
varying vec3 vWorld;
${WAVES}
void main() {
  vec3 d = texture2D(uDepth, vUv2).rgb * 5.1;
  float w = uTime < 1.0 ? mix(d.r, d.g, uTime) : mix(d.g, d.b, uTime - 1.0);
  w = raised(w, vUv2, uTime);
  vec2 mapped = texture2D(uSea, vec2(vWorld.x - uSeaBox.x, uSeaBox.y - vWorld.y) * uSeaBox.z).rg;
  // Bản đồ lũ bỏ trống lòng sông vì đó là nước thường ngày: vẽ mặt nước ở đó, nếu không sẽ lộ ảnh vệ tinh phóng to.
  w = max(w, 1.4 * smoothstep(0.3, 0.7, mapped.g));
  // Viền khung dữ liệu mờ dần, không cắt ngang thành đường thẳng.
  vec2 e = min(vUv2, 1.0 - vUv2);
  float frame = smoothstep(0.0, 0.03, min(e.x, e.y));
  vec3 v = normalize(uEye - vWorld);
  float dist = length(uEye - vWorld);
  float wide = smoothstep(800.0, 5000.0, dist);
  // Mép nước sắc nét: bẻ nhẹ theo nhiễu để hết bậc thang của lưới dữ liệu, chỉ làm mềm đúng một điểm ảnh.
  float edge = w + ((vnoise(vWorld.xy * 0.09) - 0.5) * 0.10 + (vnoise(vWorld.xy * 0.4) - 0.5) * 0.05) * (1.0 - wide);
  float soft = clamp(fwidth(w) * 1.2, 0.012, 0.12);
  float body = smoothstep(0.16 - soft, 0.16 + soft, edge) * frame;
  // Biển có mặt nước riêng: nước lũ dừng đúng ở đường bờ.
  body *= 1.0 - smoothstep(0.35, 0.6, mapped.r);
  if (body < 0.01) discard;
  vec2 q = vWorld.xy;
  float grain = max(length(dFdx(q)), length(dFdy(q)));
  mat2 turn = mat2(0.80, 0.60, -0.60, 0.80);
  // Vệt gió: có mảng gợn nhiều, có mảng phẳng như gương.
  float gust = smoothstep(0.30, 0.72, vnoise(turn * q / vec2(210.0, 70.0) + uClock * 0.012));
  // Sóng gió: ngọn sóng dài gấp ba bề ngang, nhiều lớp nhỏ. Lớp to mà mạnh thì mặt nước bệt thành mảng như bãi cát.
  vec2 g = turn * q * vec2(1.0, 0.34);
  vec2 g2 = turn * turn * q * vec2(1.0, 0.42);
  // Dồn sức vào sóng nhỏ: sóng dài hơn 4 m mà mạnh thì mặt nước loang thành đốm mờ.
  vec2 slope = ripple(turn * q, 46.0, vec2(0.03, 0.02), grain) * 0.004
             + ripple(g2, 11.0, vec2(0.10, 0.05), grain) * 0.009
             + ripple(g, 4.3, vec2(-0.16, 0.10), grain) * 0.017
             + ripple(g2, 1.9, vec2(0.34, -0.12), grain) * 0.036
             + ripple(g, 0.85, vec2(-0.5, -0.22), grain) * 0.046
             + ripple(g2, 0.36, vec2(0.8, 0.3), grain) * 0.040;
  slope *= mix(0.7 + 2.0 * gust, 0.55 + 0.85 * gust, wide);
  vec3 n = normalize(vec3(slope, 1.0));
  // Phù sa: chỗ nông ánh nâu, chỗ sâu sẫm hẳn. Nước luôn tối hơn đất khô để không lẫn với đất trống.
  // Dải nông chỉ hẹp sát bờ; trải rộng thì bờ nào cũng có quầng nhòe.
  float deep = 0.45 + 0.55 * smoothstep(0.3, 2.4, w) - 0.45 * (1.0 - smoothstep(0.16, 0.42, w));
  vec3 col = mix(mix(vec3(0.400, 0.310, 0.195), vec3(0.250, 0.195, 0.122), deep),
                 mix(vec3(0.520, 0.405, 0.255), vec3(0.385, 0.290, 0.172), deep), wide);
  col *= 0.90 + 0.20 * vnoise(q / 160.0);
  float sh = shade(vWorld + vec3(0.0, 0.0, 0.1));
  col *= mix(0.62, 1.0, sh);
  // Phản chiếu trời: nhìn xiên thì sáng như gương, nhìn thẳng xuống thì thấy màu phù sa.
  vec3 r = reflect(-v, n);
  // Nhìn gần thì giữ nguyên màu trời: phản chiếu cùng tông nâu với phù sa sẽ trông như bãi cát. Nhìn xa mới nhuộm ấm.
  vec3 sky = skyAt(r, vWorld) * mix(vec3(0.93, 0.97, 1.0), vec3(1.0, 0.945, 0.845), wide);
  float fres = 0.03 + 0.97 * pow(1.0 - max(dot(n, v), 0.0), 4.0);
  // Mức phản chiếu nền đủ cao để nhìn từ trên xuống vẫn ra mặt nước, không ra bùn.
  float mirror = clamp(mix(0.14, 0.25, wide) + fres * mix(1.6, 1.05, wide), 0.0, mix(0.92, 0.82, wide));
  col = mix(col, sky, mirror * mix(0.55, 1.0, sh));
  float glint = max(dot(r, uSun), 0.0);
  float spec = pow(glint, 420.0) * 1.6 + pow(glint, 40.0) * 0.22;
  // Nén vệt nắng: vẫn lấp lánh nhưng không cháy trắng thành mảng.
  col += vec3(1.0, 0.95, 0.84) * (1.0 - exp(-spec * 1.4)) * 0.34 * sh;
  // Mép nước sáng nhẹ để đọc được ranh ngập khi nhìn xa.
  float px = max(fwidth(edge), 1e-4);
  float rim = body * (1.0 - smoothstep(1.2, 2.4, (edge - 0.16) / px));
  col = mix(col, vec3(0.86, 0.85, 0.78), rim * 0.55);
  // Sóng vỗ mép ngập: vệt bọt đứt quãng trôi dần vào bờ. Chỉ vẽ khi đủ gần để không thành nhiễu.
  float shore = (edge - 0.16) / px * grain; // số mét tính từ mép nước
  float lap = 0.0;
  if (shore < 4.0 && grain < 0.6) {
    float crest = sin((shore / 1.5 + uClock * 0.32 + vnoise(q * 0.23) * 1.4) * 6.2832);
    lap = smoothstep(0.70, 0.98, crest) * smoothstep(4.0, 0.6, shore) * (0.30 + 0.70 * vnoise(q * 1.6 - uClock * 0.35)) * clamp(1.6 - grain * 2.7, 0.0, 1.0) * body;
    col = mix(col, vec3(0.90, 0.89, 0.83), lap * 0.65);
  }
  // Nước nông trong để còn thấy sân, đường, bờ ruộng bên dưới; càng sâu càng đặc.
  float a = body * max(mix(0.70, 0.97, smoothstep(0.2, 1.5, w)), max(max(rim * 0.6, lap * 0.55), clamp(fres, 0.0, 0.8)));
  gl_FragColor = vec4(haze(col, vWorld), a * uWaterAlpha);
}`;

/** Cột sáng ở nơi kêu cứu: hai tấm chéo nhau, sáng ở chân và tan dần lên trên. */
export const BEAM_VERT = /* glsl */ `
attribute vec3 aPos;
attribute vec4 aTone; // màu, mạnh yếu
uniform vec3 uEye;
uniform float uBeam;
varying vec2 vQ;
varying vec2 vM; // mét trên tấm, tính từ chân cột
varying vec2 vRing; // bán kính vòng sóng, độ dẹt theo góc nhìn
varying vec4 vTone;
void main() {
  vec3 dir = uEye - aPos;
  float d = length(dir);
  vec2 side = normalize(vec2(-dir.y, dir.x));
  float w = clamp(d * 0.020, 5.0, 190.0);
  float h = clamp(d * 0.34, 90.0, 2200.0) * uBeam;
  // Vòng sóng nằm ngang quanh chân cột, vẽ ngay trên tấm đứng: nới tấm xuống dưới và ra hai bên cho đủ chỗ.
  float ring = clamp(d * 0.035, 7.0, 140.0);
  float tilt = clamp(dir.z / max(length(dir.xy), 1.0), 0.2, 2.5);
  float half_ = max(w * 0.5, ring * 1.05);
  vM = vec2(position.x * 2.0 * half_, mix(-ring * tilt * 1.05, h, position.y));
  vec3 p = aPos + vec3(side * vM.x, vM.y);
  vQ = vec2(vM.x / (w * 0.5), vM.y / h);
  vRing = vec2(ring, tilt);
  vTone = aTone;
  gl_Position = projectionMatrix * vec4(p, 1.0);
  // Nửa dưới nằm chìm trong đất và nước: kéo độ sâu về phía mắt để vòng sóng không bị che.
  if (position.y < 0.5) {
    vec4 near_ = projectionMatrix * vec4(p + normalize(uEye - p) * (ring * 2.0 + 6.0), 1.0);
    gl_Position.z = near_.z / near_.w * gl_Position.w;
  }
}`;
export const BEAM_FRAG = /* glsl */ `
precision highp float;
uniform float uClock;
varying vec2 vQ;
varying vec2 vM;
varying vec2 vRing;
varying vec4 vTone;
void main() {
  float up = step(0.0, vQ.y) * step(abs(vQ.x), 1.0);
  float core = exp(-vQ.x * vQ.x * 90.0) * up;
  float halo = exp(-vQ.x * vQ.x * 7.0) * smoothstep(1.0, 0.6, abs(vQ.x)) * up;
  float fade = pow(1.0 - clamp(vQ.y, 0.0, 1.0), 1.5);
  vec3 c = mix(vTone.rgb, vec3(1.0, 0.93, 0.88), core * 0.55);
  // Hai vòng sóng lan ra lệch nhau nửa nhịp, tắt dần khi ra xa.
  float e = length(vec2(vM.x, vM.y / vRing.y)) / vRing.x;
  float wave = 0.0;
  for (int k = 0; k < 2; k++) {
    float ph = fract(uClock * 0.45 + float(k) * 0.5);
    wave = max(wave, smoothstep(0.10, 0.0, abs(e - ph)) * (1.0 - ph));
  }
  gl_FragColor = vec4(c, max((core * 0.95 + halo * 0.62) * fade, wave * 0.9) * vTone.a);
}`;

/** Tuyến cứu: dải nổi trên mặt nước, bề rộng theo khoảng cách để nhìn xa vẫn thấy, vẽ dần theo `uDraw`. */
export const ROUTE_VERT = /* glsl */ `
attribute vec2 aSide;
attribute float aAlong;
uniform vec3 uEye;
varying float vAlong;
varying float vEdge;
varying float vM;
varying float vMetre;
varying float vWidth;
uniform float uLength;
uniform float uWide; // phần dày thêm; lớp không đặt thì bằng 0
void main() {
  float d = length(uEye - position);
  float w = clamp(d * 0.0042, 2.6, 46.0) * (1.0 + uWide);
  vec3 p = position;
  p.xy += aSide * w;
  p.z += 0.8 + d * 0.0022;
  vAlong = aAlong;
  vM = aAlong * uLength / w;
  vMetre = aAlong * uLength;
  vWidth = w;
  vEdge = gl_VertexID % 2 == 0 ? -1.0 : 1.0;
  gl_Position = projectionMatrix * vec4(p, 1.0);
}`;
export const ROUTE_FRAG = /* glsl */ `
precision highp float;
uniform vec3 uTone;
uniform float uDraw;
uniform float uClock;
uniform float uDashed;
uniform float uWide;
varying float vAlong;
varying float vEdge;
varying float vM;
varying float vMetre;
varying float vWidth;
void main() {
  if (vAlong > uDraw) discard;
  float e = abs(vEdge);
  float core = smoothstep(0.52, 0.40, e);
  float glow = smoothstep(1.0, 0.35, e);
  if (uWide > 0.0) {
    // Tuyến điều động: nét dài theo mét, nhảy bậc gấp đôi theo khoảng nhìn. Chia theo bề rộng nội suy thì nét giãn ra và có
    // đoạn trông như nét liền, tức là như đã duyệt. 1: nét ngắn. 2: nét dài, đã duyệt mà đường chỉ là ước lượng.
    float period = exp2(floor(log2(vWidth * (uDashed > 1.5 ? 9.0 : 3.5)) + 0.5));
    if (uDashed > 0.5 && fract(vMetre / period) > (uDashed > 1.5 ? 0.8 : 0.5)) discard;
  } else if (uDashed > 0.5 && fract(vM * 0.16) > 0.55) discard;
  float flow = uDashed > 0.5 ? 0.0 : smoothstep(0.75, 1.0, fract(vM * 0.035 - uClock * 0.55));
  vec3 c = mix(uTone, vec3(1.0), core * (0.25 + flow * 0.6));
  gl_FragColor = vec4(c, max(core * 0.96, glow * 0.34) * (uDashed > 0.5 && uDashed < 1.5 ? 0.8 : 1.0));
}`;

/** Mặt biển: một tấm phẳng ở cao độ 0, cắt theo đường bờ của bản đồ. Che mây và vệt ghép ảnh có sẵn trong ảnh vệ tinh. */
export const SEA_VERT = /* glsl */ `
${DEPTH_VERT}
uniform float uLift;
varying vec3 vWorld;
void main() {
  vWorld = position + vec3(0.0, 0.0, uLift);
  gl_Position = clipPull(vWorld);
}`;

export const SEA_FRAG = /* glsl */ `
precision highp float;
${COMMON}
uniform sampler2D uSea;
uniform vec3 uSeaBox; // mép tây, mép bắc, 1 / cạnh
uniform sampler2D uSeaFar; // biển thô mà rộng, dùng ngoài khung uSea
uniform vec3 uSeaFarBox;
uniform float uClock;
varying vec3 vWorld;
${WAVES}
// Một điểm ảnh của uSeaFar rộng bằng chừng 10 điểm của uSea, nên đọc thấp hơn 3,4 mức cho mờ như nhau.
float seaAt(vec2 uv, vec2 wide, float inner, float lod) {
  return mix(textureLod(uSeaFar, wide, max(lod - 3.4, 0.0)).r, textureLod(uSea, uv, lod).r, inner);
}
void main() {
  vec2 q = vWorld.xy;
  vec2 uv = vec2(q.x - uSeaBox.x, uSeaBox.y - q.y) * uSeaBox.z;
  vec2 farUv = vec2(q.x - uSeaFarBox.x, uSeaFarBox.y - q.y) * uSeaFarBox.z;
  vec2 e = min(uv, 1.0 - uv);
  float inner = smoothstep(0.0, 0.04, min(e.x, e.y));
  float s = mix(texture2D(uSeaFar, farUv).r, texture2D(uSea, uv).r, inner) + (vnoise(q * 0.05) - 0.5) * 0.18;
  float soft = clamp(fwidth(s), 0.05, 0.4);
  float body = smoothstep(0.5 - soft, 0.5 + soft, s);
  // Hết khung xa thì tan vào ảnh nền; ở đó sương đã che gần kín.
  vec2 rim = min(farUv, 1.0 - farUv);
  body *= smoothstep(0.0, 0.10, min(rim.x, rim.y));
  if (body < 0.01) discard;
  vec3 v = normalize(uEye - vWorld);
  float dist = length(uEye - vWorld);
  float wide = smoothstep(800.0, 6000.0, dist);
  float grain = max(length(dFdx(q)), length(dFdy(q)));
  mat2 turn = mat2(0.80, 0.60, -0.60, 0.80);
  float gust = smoothstep(0.25, 0.75, vnoise(turn * q / vec2(520.0, 190.0) + uClock * 0.01));
  vec2 g = turn * q * vec2(1.0, 0.34);
  vec2 g2 = turn * turn * q * vec2(1.0, 0.42);
  vec2 slope = ripple(g, 64.0, vec2(0.05, 0.02), grain) * 0.030
             + ripple(g2, 21.0, vec2(0.09, 0.05), grain) * 0.034
             + ripple(g, 7.0, vec2(-0.14, 0.09), grain) * 0.040
             + ripple(g2, 2.4, vec2(0.30, -0.12), grain) * 0.044;
  vec3 n = normalize(vec3(slope * (0.7 + 0.8 * gust), 1.0));
  // Càng xa bờ càng sẫm: mức ảnh thu nhỏ của bản đồ biển cho biết gần hay xa bờ.
  float off = smoothstep(0.5, 1.0, seaAt(uv, farUv, inner, 6.0));
  float shore = smoothstep(0.5, 0.98, seaAt(uv, farUv, inner, 3.0));
  vec3 col = mix(vec3(0.33, 0.33, 0.25), vec3(0.115, 0.215, 0.225), shore);
  col = mix(col, vec3(0.045, 0.125, 0.155), off * 0.85);
  col *= 0.94 + 0.12 * vnoise(q / 420.0);
  vec3 r = reflect(-v, n);
  float fres = 0.02 + 0.98 * pow(1.0 - max(dot(n, v), 0.0), 5.0);
  col = mix(col, skyAt(r, vWorld), clamp(0.05 + fres * 0.95, 0.0, 0.8));
  float glint = max(dot(r, uSun), 0.0);
  float spec = pow(glint, 300.0) * 1.4 + pow(glint, 30.0) * 0.16;
  col += vec3(1.0, 0.95, 0.84) * (1.0 - exp(-spec * 1.3)) * 0.32;
  // Sóng bạc đầu chạy vào bờ.
  float near = 1.0 - smoothstep(0.55, 0.95, textureLod(uSea, uv, 2.0).r);
  float line = sin(textureLod(uSea, uv, 3.0).r * 34.0 + uClock * 0.7 + vnoise(q * 0.02) * 5.0) * 0.5 + 0.5;
  float foam = inner * near * smoothstep(0.62, 0.95, line * 0.75 + vnoise(q * 0.16 + uClock * 0.1) * 0.4);
  col = mix(col, vec3(0.86, 0.87, 0.84), foam * 0.75 * (1.0 - 0.5 * wide));
  gl_FragColor = vec4(haze(col, vWorld), body * 0.97);
}`;
