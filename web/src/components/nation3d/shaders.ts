import { TOWER_FOOT_M, TOWER_M } from "./towers-size";
import { GROUND_GLSL } from "./ground-map";

/** Nhà cả nước: một khối mẫu có mái dốc hoặc mái bằng, vẽ lặp theo từng ô. Đơn vị mét, x đông, y bắc, z lên. */
const HEAD = /* glsl */ `
#ifdef LEAN
const float aPart = 0.0; // khối gọn 10 đỉnh dùng chung cho mọi mặt
#else
attribute float aPart; // 0 tường, 1 mái, 2 đầu hồi
#endif
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao, góc
attribute vec4 aTint; // màu mái, hạt
uniform vec3 uEye;
uniform float uGrow;
uniform float uBorn; // tuổi của ô, 0–1
uniform float uReach; // vùng có cảnh 3D (m), tính từ tâm nhìn
uniform vec3 uNear; // vùng nhìn gần: tâm, bán kính
${GROUND_GLSL}
// Độ cao mặt đất đang vẽ tại một điểm của ô.
float groundHere(vec2 p) { return groundAt((modelMatrix * vec4(p, 0.0, 1.0)).xy, aPos.z); }
// Mỗi căn cao dần lên theo tuổi của ô, và thấp dần ở viền ngoài.
float rising() {
  vec2 at = (modelMatrix * vec4(aPos, 1.0)).xy;
  return uGrow * smoothstep(0.0, 0.4, uBorn * 1.4 - aTint.a) * smoothstep(uReach, uReach * 0.8, length(at));
}
// Căn đã có bản chi tiết thì khối gọn nhường chỗ. Cùng công thức với nearness() của lớp nhìn gần.
bool replaced() {
  if (uNear.z < 1.0) return false;
  vec2 at = (modelMatrix * vec4(aPos, 1.0)).xy;
  return aTint.a * 0.98 + 0.01 <= smoothstep(uNear.z, uNear.z * 0.68, distance(at, uNear.xy));
}
// Nhà cao tầng có khối vỏ riêng (towers.ts), ở đây chỉ còn bóng đổ.
bool tower() { return aSize.z >= ${TOWER_M}.0 && min(aSize.x, aSize.y) >= ${TOWER_FOOT_M}.0; }
float flatRoof() { return aSize.z > 6.4 || (aSize.y < 6.0 && aSize.x > aSize.y * 1.9 && aTint.a > 0.45) ? 1.0 : 0.0; }
float rise() { return flatRoof() > 0.5 ? 0.02 : clamp(aSize.y * 0.21, 0.5, 2.6); }
vec3 place(out vec3 l) {
  float over = aPart == 1.0 && flatRoof() < 0.5 ? 0.45 : 0.0;
  l = vec3(position.x * (aSize.x + over), position.y * (aSize.y + over * 2.0), 0.0);
  l.z = position.z < 0.5 ? -1.2 : aSize.z + (position.z > 1.5 ? rise() : -over * 0.3);
  float c = cos(aSize.w), s = sin(aSize.w);
  vec2 at = aPos.xy + vec2(l.x * c - l.y * s, l.x * s + l.y * c);
  float z = groundHere(aPos.xy) + l.z * rising();
  // Móng kéo xuống tới đất ở phía thấp của sườn, nên nhà trên dốc không hở chân.
  return vec3(at, position.z < 0.5 ? min(z, groundHere(at) - 0.3) : z);
}
// Kéo độ sâu nhẹ về phía mắt để chân nhà không chìm vào mặt đất đang vẽ thưa ở xa.
vec4 clipPull(vec3 p, float more) {
  vec3 to = uEye - p;
  float d = length(to);
  vec4 a = projectionMatrix * vec4(p, 1.0);
  vec4 b = projectionMatrix * vec4(p + to / d * min(0.8 + more + d * 0.0025, d * 0.2), 1.0);
  a.z = b.z / b.w * a.w;
  return a;
}`;

const WALL_GLSL = /* glsl */ `
vec3 wallBase(float seed) {
  float t = fract(seed * 7.31);
  return t < 0.4 ? vec3(0.86, 0.79, 0.65) : t < 0.72 ? vec3(0.84, 0.84, 0.81) : t < 0.9 ? vec3(0.76, 0.66, 0.5) : vec3(0.64, 0.73, 0.75);
}
vec3 lightOf(vec3 n, vec3 sun) { return vec3(1.0, 0.95, 0.86) * max(dot(n, sun), 0.0) * 1.02 + mix(vec3(0.3, 0.29, 0.27), vec3(0.42, 0.47, 0.54), n.z * 0.5 + 0.5); }
`;

export const HOUSE_VERT = /* glsl */ `
${HEAD}
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
flat varying vec4 vTint;
flat varying vec4 vInfo; // phần, cao, mái bằng, nửa bề tường
varying float vAlong;
void main() {
  vec3 p = (modelMatrix * vec4(place(vLocal), 1.0)).xyz;
  vec3 n = normal;
  if (aPart == 1.0) n = normalize(vec3(0.0, normal.y * rise() / max(aSize.y * 0.5, 0.1), 1.0));
  float c = cos(aSize.w), s = sin(aSize.w);
  vN = vec3(n.x * c - n.y * s, n.x * s + n.y * c, n.z);
  vWorld = p;
  vTint = aTint;
  bool side = abs(normal.x) > 0.5;
  vAlong = side ? vLocal.y : vLocal.x;
  vInfo = vec4(aPart, aSize.z, flatRoof(), (side ? aSize.y : aSize.x) * 0.5);
  gl_Position = tower() || replaced() || rising() < 0.01 ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p, 0.0);
}`;

export const HOUSE_FRAG = /* glsl */ `
precision highp float;
uniform vec3 uEye;
uniform vec3 uSun;
uniform vec3 uFog;
uniform float uFogFar;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
flat varying vec4 vTint;
flat varying vec4 vInfo;
varying float vAlong;
${WALL_GLSL}
float box(vec2 p, vec2 h, vec2 w) {
  vec2 d = smoothstep(h + w, h - w, abs(p));
  return d.x * d.y;
}
void main() {
  float dist = length(uEye - vWorld);
  float seed = vTint.a;
  bool roof = vInfo.x == 1.0;
  vec3 base;
  if (roof) {
    base = vTint.rgb;
    // Gợn tôn và hàng ngói: chỉ hiện khi đủ gần, tan dần để không lấp lánh.
    if (vInfo.z < 0.5) {
      float k = vLocal.x / 0.62;
      base *= 1.0 + 0.09 * sin(k * 6.2832) * smoothstep(0.5, 0.15, fwidth(k));
    } else {
      base = mix(base, vec3(0.62, 0.6, 0.56), 0.45);
    }
  } else {
    base = wallBase(seed);
    if (vInfo.x == 0.0) {
      float storey = max(vInfo.y / max(floor(vInfo.y / 3.2 + 0.35), 1.0), 2.4);
      float bays = max(floor(vInfo.w * 2.0 / 2.9), 1.0);
      float bay = vInfo.w * 2.0 / bays;
      vec2 q = vec2(mod(vAlong + vInfo.w, bay) - bay * 0.5, mod(max(vLocal.z, 0.0), storey) - storey * 0.56);
      vec2 w = max(vec2(fwidth(vAlong), fwidth(vLocal.z)), 0.01);
      float open = box(q, vec2(0.62, 0.62), w) * smoothstep(1100.0, 500.0, dist) * step(0.3, vLocal.z);
      base = mix(base, vec3(0.13, 0.17, 0.2), open * 0.82);
      base *= 1.0 - 0.16 * smoothstep(0.16, 0.02, mod(max(vLocal.z, 0.0), storey)) * smoothstep(500.0, 200.0, dist);
    }
    base *= mix(0.72, 1.0, smoothstep(0.0, 1.4, vLocal.z));
  }
  vec3 n = normalize(vN);
  vec3 col = base * lightOf(n, uSun);
  col = mix(col, uFog, 1.0 - exp(-pow(dist / uFogFar, 1.6)));
  gl_FragColor = vec4(col, 1.0);
}`;

/** Nhà ở ô xa: 10 đỉnh thay vì 42. Từ tầm đó cửa sổ và mái đua nhỏ hơn một điểm ảnh; mặt nào là mái thì đọc từ độ dốc của chính nó. */
export const HOUSE_LEAN_VERT = /* glsl */ `
${HEAD}
varying vec3 vLocal;
varying vec3 vWorld;
flat varying vec4 vTint;
flat varying float vFlat;
void main() {
  vec3 p = (modelMatrix * vec4(place(vLocal), 1.0)).xyz;
  vWorld = p;
  vTint = aTint;
  vFlat = flatRoof();
  gl_Position = tower() || replaced() || rising() < 0.01 ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p, 0.0);
}`;

export const HOUSE_LEAN_FRAG = /* glsl */ `
precision highp float;
uniform vec3 uEye;
uniform vec3 uSun;
uniform vec3 uFog;
uniform float uFogFar;
varying vec3 vLocal;
varying vec3 vWorld;
flat varying vec4 vTint;
flat varying float vFlat;
${WALL_GLSL}
void main() {
  vec3 n = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
  if (dot(n, uEye - vWorld) < 0.0) n = -n;
  float dist = length(uEye - vWorld);
  vec3 top = vFlat > 0.5 ? mix(vTint.rgb, vec3(0.62, 0.6, 0.56), 0.45) : vTint.rgb;
  // Khi bức tường chỉ còn một hai điểm ảnh, tường sáng cạnh mái sẫm thành hạt muối tiêu: xa dần thì tường ngả theo màu mái.
  vec3 wall = mix(wallBase(vTint.a), top, 0.7 * smoothstep(2500.0, 6500.0, dist)) * mix(0.72, 1.0, smoothstep(0.0, 1.4, vLocal.z));
  vec3 col = mix((n.z > 0.5 ? top : wall) * lightOf(n, uSun), uFog, 1.0 - exp(-pow(dist / uFogFar, 1.6)));
  gl_FragColor = vec4(col, 1.0);
}`;

export const SHADOW_VERT = /* glsl */ `
${HEAD}
uniform vec3 uSun;
varying float vDist;
void main() {
  vec3 l;
  vec3 p = place(l);
  float h = max(l.z, 0.0) * rising();
  p.xy -= uSun.xy / uSun.z * h;
  p.z = groundHere(p.xy) + 0.25;
  p = (modelMatrix * vec4(p, 1.0)).xyz;
  vDist = length(uEye - p);
  gl_Position = replaced() || rising() < 0.01 ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p, 0.2);
}`;

export const SHADOW_FRAG = /* glsl */ `
precision highp float;
varying float vDist;
void main() { gl_FragColor = vec4(0.07, 0.06, 0.09, 0.42 * smoothstep(5200.0, 2200.0, vDist)); }`;

/** Danh thắng: tọa độ mét quanh tâm công trình, màu và mã vật liệu theo đỉnh. */
const MARK_HEAD = /* glsl */ `
attribute vec4 aPaint; // màu, mã vật liệu
uniform vec3 uEye;
vec4 clipPull(vec3 p, float more) {
  vec3 to = uEye - p;
  float d = length(to);
  vec4 a = projectionMatrix * vec4(p, 1.0);
  vec4 b = projectionMatrix * vec4(p + to / d * min(more + d * 0.0012, d * 0.2), 1.0);
  a.z = b.z / b.w * a.w;
  return a;
}`;

export const LANDMARK_VERT = /* glsl */ `
${MARK_HEAD}
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
flat varying float vKind;
varying vec3 vCol;
void main() {
  vLocal = position;
  vN = normal;
  vCol = aPaint.rgb / 255.0;
  vKind = aPaint.a;
  vWorld = (modelMatrix * vec4(position, 1.0)).xyz;
  gl_Position = clipPull(vWorld, 0.4);
}`;

export const LANDMARK_FRAG = /* glsl */ `
precision highp float;
uniform vec3 uEye;
uniform vec3 uSun;
uniform vec3 uFog;
uniform float uFogFar;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
flat varying float vKind;
varying vec3 vCol;
bool is(float k) { return abs(vKind - k) < 0.5; }
// Sọc mảnh, tan dần khi nhỏ hơn một điểm ảnh để không lấp lánh.
float groove(float x, float gap, float w) {
  float f = fwidth(x);
  float q = abs(fract(x / gap) - 0.5) * gap;
  return smoothstep(w + f, w, q) * smoothstep(gap * 0.5, gap * 0.16, f);
}
float grain(vec3 p) { return fract(sin(dot(floor(p), vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
void main() {
  vec3 n = normalize(vN), v = normalize(uEye - vWorld);
  if (dot(n, v) < 0.0) n = -n;
  float dist = length(uEye - vWorld);
  vec3 col = vCol;
  vec2 across = normalize(vec2(-n.y, n.x) + 1e-4);
  float along = dot(vLocal.xy, across);
  float gloss = 0.05, tight = 40.0, mirror = 0.0;
  if (is(1.0)) {
    col *= 1.0 - 0.26 * groove(along, 0.34, 0.05) - 0.14 * groove(vLocal.z, 0.24, 0.03);
    gloss = 0.12;
  } else if (is(7.0)) col *= 1.0 - 0.2 * groove(vLocal.z, 0.22, 0.025) + 0.10 * (grain(vec3(along * 2.0, vLocal.z * 4.5, 1.0)) - 0.5) * smoothstep(400.0, 120.0, dist);
  else if (is(2.0) || is(9.0)) col *= 1.0 - 0.12 * groove(vLocal.z, 1.2, 0.02);
  else if (is(3.0)) col *= 1.0 - 0.18 * groove(along, 0.22, 0.02);
  else if (is(4.0)) { gloss = 0.5; tight = 60.0; mirror = 0.12; }
  else if (is(5.0)) { gloss = 0.9; tight = 160.0; mirror = 0.5; }
  else if (is(6.0)) col *= 0.82 + 0.36 * grain(vLocal * 1.4);
  else if (is(10.0)) { gloss = 0.9; tight = 36.0; mirror = 0.2; }
  else if (is(12.0)) { gloss = 0.45; tight = 80.0; mirror = 0.1; }
  float sun = max(dot(n, uSun), 0.0);
  vec3 lit = col * (vec3(1.0, 0.95, 0.86) * sun * 1.02 + mix(vec3(0.3, 0.29, 0.27), vec3(0.42, 0.47, 0.54), n.z * 0.5 + 0.5));
  lit *= mix(0.74, 1.0, smoothstep(0.0, 2.2, vLocal.z));
  vec3 r = reflect(-v, n);
  float rim = 0.25 + 0.75 * pow(1.0 - max(dot(n, v), 0.0), 3.0);
  lit = mix(lit, mix(vec3(0.72, 0.74, 0.74), vec3(0.42, 0.57, 0.76), clamp(r.z, 0.0, 1.0)), mirror * rim);
  lit += vec3(1.0, 0.93, 0.8) * gloss * pow(max(dot(r, uSun), 0.0), tight) * 0.7;
  gl_FragColor = vec4(mix(lit, uFog, 1.0 - exp(-pow(dist / uFogFar, 1.6))), 1.0);
}`;

export const LANDMARK_SHADOW_VERT = /* glsl */ `
${MARK_HEAD}
uniform vec3 uSun;
varying float vDist;
void main() {
  vec3 p = (modelMatrix * vec4(position.xy - uSun.xy / uSun.z * max(position.z, 0.0), 0.3, 1.0)).xyz;
  vDist = length(uEye - p);
  gl_Position = clipPull(p, 0.6);
}`;
