/** Nhà cả nước: một khối mẫu có mái dốc hoặc mái bằng, vẽ lặp theo từng ô. Đơn vị mét, x đông, y bắc, z lên. */
const HEAD = /* glsl */ `
attribute float aPart; // 0 tường, 1 mái, 2 đầu hồi
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao, góc
attribute vec4 aTint; // màu mái, hạt
uniform vec3 uEye;
uniform float uGrow;
uniform vec3 uNear; // vùng nhìn gần: tâm, bán kính
// Căn đã có bản chi tiết thì khối gọn nhường chỗ. Cùng công thức với nearness() của lớp nhìn gần.
bool replaced() {
  if (uNear.z < 1.0) return false;
  vec2 at = (modelMatrix * vec4(aPos, 1.0)).xy;
  return aTint.a * 0.98 + 0.01 <= smoothstep(uNear.z, uNear.z * 0.68, distance(at, uNear.xy));
}
float flatRoof() { return aSize.z > 6.4 || (aSize.y < 6.0 && aSize.x > aSize.y * 1.9 && aTint.a > 0.45) ? 1.0 : 0.0; }
float rise() { return flatRoof() > 0.5 ? 0.02 : clamp(aSize.y * 0.21, 0.5, 2.6); }
vec3 place(out vec3 l) {
  float over = aPart == 1.0 && flatRoof() < 0.5 ? 0.45 : 0.0;
  l = vec3(position.x * (aSize.x + over), position.y * (aSize.y + over * 2.0), 0.0);
  l.z = position.z < 0.5 ? -1.2 : aSize.z + (position.z > 1.5 ? rise() : -over * 0.3);
  float c = cos(aSize.w), s = sin(aSize.w);
  return vec3(aPos.xy + vec2(l.x * c - l.y * s, l.x * s + l.y * c), aPos.z + l.z * uGrow);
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
  gl_Position = replaced() ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p, 0.0);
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
    vec3 cream = vec3(0.86, 0.79, 0.65), white = vec3(0.84, 0.84, 0.81), sand = vec3(0.76, 0.66, 0.5), pale = vec3(0.64, 0.73, 0.75);
    float t = fract(seed * 7.31);
    base = t < 0.4 ? cream : t < 0.72 ? white : t < 0.9 ? sand : pale;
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
  float sun = max(dot(n, uSun), 0.0);
  vec3 light = vec3(1.0, 0.95, 0.86) * sun * 1.02 + mix(vec3(0.3, 0.29, 0.27), vec3(0.42, 0.47, 0.54), n.z * 0.5 + 0.5);
  vec3 col = base * light;
  col = mix(col, uFog, 1.0 - exp(-pow(dist / uFogFar, 1.6)));
  gl_FragColor = vec4(col, 1.0);
}`;

export const SHADOW_VERT = /* glsl */ `
${HEAD}
uniform vec3 uSun;
varying float vDist;
void main() {
  vec3 l;
  vec3 p = place(l);
  float h = max(l.z, 0.0) * uGrow;
  p = vec3(p.xy - uSun.xy / uSun.z * h, aPos.z + 0.25);
  p = (modelMatrix * vec4(p, 1.0)).xyz;
  vDist = length(uEye - p);
  gl_Position = replaced() ? vec4(2.0, 2.0, 2.0, 1.0) : clipPull(p, 0.2);
}`;

export const SHADOW_FRAG = /* glsl */ `
precision highp float;
varying float vDist;
void main() { gl_FragColor = vec4(0.07, 0.06, 0.09, 0.42 * smoothstep(5200.0, 2200.0, vDist)); }`;
