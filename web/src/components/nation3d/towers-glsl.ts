/**
 * GLSL của nhà cao tầng. `facade()` vẽ mặt tiền ở mọi tầm bằng tỉ lệ phủ trong một điểm ảnh, nên càng xa càng mịn chứ không lấp lánh.
 * Số đo ô cửa trùng với mẫu dựng trong data/tools/blender_nha_cao_3d.py: tới gần thì mẫu thay vào đúng chỗ, đúng màu.
 */
import { NEAR, PROJECT } from "@/components/province3d/detail-shaders";
import { SHADE } from "@/components/province3d/shade";
import { COMMON, DEPTH_VERT } from "@/components/province3d/shaders";

/** Khi ghép phiếu A (mặt đất đang vẽ): bỏ hằng này, đổi thành `import { GROUND_GLSL } from "./ground-map"`. Uniform đã có sẵn trong `u`. */
const GROUND_GLSL = "float groundAt(vec2 p, float z) { return z; }\n";

/** Chia một mặt thành ô cửa: bề rộng ô mong muốn theo kiểu 0 chung cư, 1 khách sạn, 2 vách kính, 3 băng ngang. */
export const BAY_M = [4.2, 3.9, 3, 3.6] as const;
const BAYS = `float baysOf(float span, float style) { return max(floor(span / (style < 0.5 ? ${BAY_M[0].toFixed(1)} : style < 1.5 ? ${BAY_M[1].toFixed(1)} : style < 2.5 ? ${BAY_M[2].toFixed(1)} : ${BAY_M[3].toFixed(1)}) + 0.5), 1.0); }`;

const TONES = /* glsl */ `
float mixed(float id, float k) { return fract(sin(id * 12.9898 + k * 78.233) * 43758.5453); }
vec3 wallTone(float id, float style) {
  float k = mixed(id, 1.0);
  if (style < 0.5) return k < 0.28 ? vec3(0.83, 0.77, 0.65) : k < 0.55 ? vec3(0.84, 0.84, 0.81) : k < 0.75 ? vec3(0.70, 0.67, 0.62) : k < 0.9 ? vec3(0.80, 0.70, 0.53) : vec3(0.68, 0.74, 0.72);
  if (style < 1.5) return k < 0.4 ? vec3(0.85, 0.84, 0.80) : k < 0.7 ? vec3(0.77, 0.69, 0.57) : vec3(0.62, 0.61, 0.59);
  if (style < 2.5) return k < 0.5 ? vec3(0.58, 0.61, 0.63) : vec3(0.34, 0.36, 0.38);
  return k < 0.6 ? vec3(0.83, 0.83, 0.81) : k < 0.85 ? vec3(0.66, 0.65, 0.62) : vec3(0.76, 0.71, 0.62);
}
vec3 accentTone(float id) {
  float k = mixed(id, 2.0);
  return k < 0.3 ? vec3(0.46, 0.36, 0.29) : k < 0.6 ? vec3(0.38, 0.43, 0.47) : k < 0.8 ? vec3(0.33, 0.34, 0.35) : vec3(0.55, 0.50, 0.42);
}
vec3 glassTone(float id) {
  float k = mixed(id, 3.0);
  return k < 0.45 ? vec3(0.13, 0.19, 0.24) : k < 0.75 ? vec3(0.12, 0.19, 0.19) : vec3(0.16, 0.18, 0.20);
}
vec3 stoneTone(float id) { return mixed(id, 4.0) < 0.5 ? vec3(0.50, 0.47, 0.43) : vec3(0.36, 0.35, 0.34); }
const vec3 TRIM = vec3(0.80, 0.79, 0.75);
const vec3 FRAME = vec3(0.50, 0.53, 0.55);
const vec3 RAIL = vec3(0.30, 0.31, 0.32);
const vec3 SLAB = vec3(0.62, 0.60, 0.57);
/** Chung cư xen cột ban công với cột cửa sổ, đối xứng hai nửa mặt nhà; beat: cứ mấy cột có một cột cửa sổ, lệch mấy cột. */
float windowBay(float i, float n, vec2 beat, float side) { return mod(side, 2.0) > 0.5 || mod(min(i, n - 1.0 - i) + beat.y, beat.x) < 0.5 ? 1.0 : 0.0; }
vec3 bayWall(float id, float style, float isWindow) { return style < 0.5 && isWindow > 0.5 && mixed(id, 7.0) < 0.55 ? mix(wallTone(id, style), accentTone(id), 0.8) : wallTone(id, style); }
float drapes(float style) { return style > 1.5 && style < 2.5 ? 0.22 : 1.0; }
/** Sau kính: phần lớn tối, một số ô kéo rèm. */
vec3 paneTone(float id, float style, vec3 cell) {
  float k = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719)) + id) * 43758.5453);
  return mix(glassTone(id), vec3(0.50, 0.47, 0.41), (k > 0.74 ? 0.42 : k * 0.12) * drapes(style));
}
vec3 paneMean(float id, float style) { return mix(glassTone(id), vec3(0.50, 0.47, 0.41), 0.142 * drapes(style)); }
float grain2(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
/** Trời và nền phố mờ soi trong kính. */
vec3 mirrored(vec3 r, float id) {
  vec3 sky = mix(vec3(0.76, 0.80, 0.82), vec3(0.38, 0.53, 0.72), clamp(r.z * 1.4, 0.0, 1.0));
  float line = 0.03 + 0.10 * grain2(vec2(atan(r.y, r.x) * 7.0, id));
  vec3 city = vec3(0.36, 0.41, 0.44) * (0.72 + 0.56 * grain2(r.xy * 9.0 + id));
  return mix(city, sky, smoothstep(line - 0.05, line + 0.05, r.z));
}
vec3 glazed(vec3 lit, vec3 n, vec3 v, vec3 cell, float id, float amount, float fine) {
  // Mỗi tấm kính lắp lệch nhau một chút nên phản chiếu vỡ thành từng ô.
  vec2 off = vec2(hash(cell.xy + cell.z), hash(cell.yx + 7.0 + cell.z)) - 0.5;
  vec3 r = reflect(-v, normalize(n + vec3(-n.y * off.x, n.x * off.x, off.y) * 0.06 * fine));
  float f = 0.34 + 0.58 * pow(1.0 - max(dot(n, v), 0.0), 3.0);
  lit = mix(lit, mirrored(r, id) * (1.0 + 0.16 * off.x * fine), amount * f);
  return lit + vec3(1.0, 0.92, 0.76) * amount * pow(max(dot(r, uSun), 0.0), 90.0) * 0.7;
}
/** Nắng hắt lại từ mái và đường phố quanh nhà, để mặt khuất nắng không tối đen. */
vec3 bounced(vec3 col, vec3 n, float open) { return col * vec3(0.20, 0.19, 0.17) * (1.0 - abs(n.z)) * open; }
float speckle(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;

const DETAILED = /* glsl */ `
/** Phần đã nhường cho mẫu dựng, theo khoảng cách từ mắt tới tòa nhà. */
float detailed(vec3 eye, vec3 at, float high, float reach) {
  return reach < 1.0 ? 0.0 : smoothstep(reach, reach * 0.76, length(vec3(eye.xy - at.xy, max(eye.z - at.z - high, 0.0))));
}
`;

const FACADE = /* glsl */ `
/** Phần của đoạn rộng w quanh x nằm trong [a, c], lặp lại mỗi p mét. */
float rep(float x, float p, float a, float c, float w) {
  float d = clamp((c - a) / p, 0.0, 1.0), l = (x - a - w * 0.5) / p, r = (x - a + w * 0.5) / p;
  return clamp((floor(r) * d + min(fract(r), d) - floor(l) * d - min(fract(l), d)) * p / w, 0.0, 1.0);
}
struct Face { vec3 col; float glass; float dark; vec3 cell; float fine; };
/** p: dọc mặt tường tính từ giữa, cao tính từ đất. k: kiểu, cao tầng, cao đế, cao mái chính. w: cỡ điểm ảnh trên tường (m). drop: bóng của 1 m nhô ra dài bao nhiêu mét. */
Face facade(vec2 p, float span, vec4 k, vec2 beat, float side, float id, vec2 w, float drop) {
  w = max(w, 0.006);
  Face o;
  float n = baysOf(span, k.x), b = span / n, x = p.x + span * 0.5;
  float i = clamp(floor(x / b), 0.0, n - 1.0), fine = smoothstep(0.9, 0.25, w.x / b);
  float u = x - b * 0.5; // ô thứ nhất có giữa ô ở u = 0
  vec3 wall = wallTone(id, k.x);
  o.dark = 0.0;
  o.fine = fine;
  if (p.y < k.z) {
    // Tầng đế: trụ ốp đá, kính cao, dải tường và gờ trên cùng.
    float top = k.z - 1.1;
    float pier = 1.0 - rep(x, b, 0.32, b - 0.32, w.x);
    float open = smoothstep(top + w.y, top - w.y, p.y) * smoothstep(0.2 - w.y, 0.2 + w.y, p.y) * (1.0 - pier);
    float bars = max(rep(u, b, -0.18 * b - 0.035, -0.18 * b + 0.035, w.x) + rep(u, b, 0.18 * b - 0.035, 0.18 * b + 0.035, w.x), smoothstep(0.04 + w.y, 0.04, abs(p.y - 2.94)) * 0.08 / max(w.y, 0.08));
    o.cell = vec3(i, -1.0, side);
    vec3 low = mix(stoneTone(id), wall, smoothstep(top - w.y, top + w.y, p.y));
    low = mix(low, TRIM, smoothstep(k.z - 0.2 - w.y, k.z - 0.2 + w.y, p.y));
    o.col = mix(low, mix(mix(paneMean(id, k.x), paneTone(id, k.x, o.cell), fine), FRAME, clamp(bars, 0.0, 1.0)), open);
    o.glass = open * (1.0 - clamp(bars, 0.0, 1.0));
    o.dark = smoothstep(top - 0.3 * drop - w.y, top - 0.3 * drop + w.y, p.y) * open * 0.7;
    return o;
  }
  if (p.y > k.w) {
    o.col = mix(wall, TRIM, smoothstep(0.92 - w.y, 0.92 + w.y, p.y - k.w));
    o.glass = 0.0;
    o.cell = vec3(0.0);
    return o;
  }
  float s = k.y, z = p.y - k.z, fl = floor(z / s);
  o.cell = vec3(i, fl, side);
  vec3 pane = mix(paneMean(id, k.x), paneTone(id, k.x, o.cell), fine * smoothstep(0.9, 0.25, w.y / s));
  if (k.x < 0.5) {
    float isWin = windowBay(i, n, beat, side);
    vec3 skin = bayWall(id, 0.0, isWin);
    // Cột ban công.
    float gx = rep(u, b, -1.45, 1.45, w.x), g = gx * rep(z, s, 0.1, 2.45, w.y);
    float mul = rep(u, b, -0.755, -0.685, w.x) + rep(u, b, -0.035, 0.035, w.x) + rep(u, b, 0.685, 0.755, w.x);
    float deck = rep(x, b, 0.12, b - 0.12, w.x), slab = deck * rep(z, s, -0.15, 0.1, w.y), low = deck * rep(z, s, 0.1, 0.42, w.y);
    float bars = deck * clamp(rep(z, s, 0.42, 1.02, w.y) * 0.24 + rep(z, s, 1.02, 1.09, w.y), 0.0, 1.0);
    vec3 a = mix(mix(skin, mix(pane, FRAME, mul), g), RAIL, bars);
    a = mix(mix(a, SLAB, slab), TRIM, low);
    float ga = g * (1.0 - mul) * (1.0 - bars) * (1.0 - low) * (1.0 - slab);
    float shut = deck * rep(z, s, s - 0.15 - min(drop * 1.05, s * 0.7), s - 0.15, w.y) * (1.0 - low) * (1.0 - slab);
    // Cột cửa sổ, cục nóng.
    float e = rep(u, b, -1.15, 0.45, w.x) * rep(z, s, 0.95, 2.4, w.y);
    float rim = e - rep(u, b, -1.08, 0.38, w.x) * rep(z, s, 1.02, 2.33, w.y) + rep(u, b, -0.38, -0.32, w.x) * rep(z, s, 1.02, 2.33, w.y);
    vec3 c = mix(skin, mix(pane, TRIM, clamp(rim / max(e, 0.01), 0.0, 1.0)), e);
    float ledge = max(rep(z, s, 0.0, 0.12, w.y), rep(u, b, -1.3, 0.6, w.x) * rep(z, s, 2.5, 2.58, w.y));
    c = mix(c, TRIM, max(ledge, rep(u, b, 0.72, 1.52, w.x) * rep(z, s, 0.55, 1.1, w.y)));
    float gc = clamp(e - rim, 0.0, 1.0);
    // Xa tới mức hai loại cột lẫn vào một điểm ảnh thì hòa về trung bình.
    float mean = mod(side, 2.0) > 0.5 ? 1.0 : 1.0 / beat.x;
    float take = mix(mean, isWin, fine);
    o.col = mix(a, c, take);
    o.glass = mix(ga, gc, take);
    o.dark = shut * (1.0 - take);
  } else if (k.x < 1.5) {
    float g = rep(u, b, -1.3, 1.3, w.x) * rep(z, s, 0.4, 2.8, w.y);
    float rim = g - rep(u, b, -1.23, 1.23, w.x) * rep(z, s, 0.47, 2.73, w.y) + rep(u, b, 0.36, 0.42, w.x) * rep(z, s, 0.47, 2.73, w.y);
    float box = rep(u, b, -1.48, 1.48, w.x) * rep(z, s, 0.22, 2.98, w.y) - g;
    o.col = mix(mix(wall, TRIM, max(box, rep(z, s, 0.0, 0.14, w.y))), mix(pane, FRAME, clamp(rim / max(g, 0.01), 0.0, 1.0)), g);
    float fin = 1.0 - rep(x, b, 0.11, b - 0.11, w.x);
    o.col = mix(o.col, accentTone(id), fin);
    o.glass = clamp(g - rim, 0.0, 1.0);
    o.dark = g * rep(z, s, 2.8 - min(drop * 0.45, 1.6), 2.8, w.y);
  } else if (k.x < 2.5) {
    float sp = rep(z, s, 0.0, 0.8, w.y);
    float line = clamp(1.0 - rep(x, b, 0.05, b - 0.05, w.x) + rep(u, b, -0.025, 0.025, w.x) + rep(z, s, 0.76, 0.84, w.y) + rep(z, s, -0.03, 0.05, w.y), 0.0, 1.0);
    o.col = mix(mix(pane, mix(glassTone(id) * 2.0, wall, 0.35), sp), wall, line);
    o.glass = (1.0 - line) * mix(1.0, 0.75, sp);
  } else {
    float g = rep(z, s, 0.95, 2.95, w.y);
    float bar = clamp(1.0 - rep(x, b, 0.06, b - 0.06, w.x) + rep(u, b, -0.04, 0.04, w.x) + rep(z, s, 0.95, 1.02, w.y), 0.0, 1.0);
    o.col = mix(wall, mix(pane, FRAME, bar), g);
    o.col = mix(mix(o.col, TRIM, rep(z, s, 2.97, 3.07, w.y)), accentTone(id), rep(z, s, 0.05, 0.17, w.y));
    o.glass = g * (1.0 - bar);
    o.dark = rep(z, s, 2.97 - min(drop * 0.7, 1.9), 2.97, w.y);
  }
  return o;
}
`;

/** Tum giữ cỡ thật trên tòa nhà dài: neo trong khoảng ±0,23 quanh giữa mái co lại, còn tối đa 12 x 9 m. */
const HUDDLE = /* glsl */ `
vec2 huddled(vec2 hold, vec2 size) { return hold * size * (max(abs(hold.x), abs(hold.y)) > 0.23 ? vec2(1.0) : min(vec2(1.0), vec2(6.0, 4.5) / (vec2(0.22, 0.2) * size))); }
`;

/** Vỏ nhà: thân, tường chắn mái, tum, máy trên mái, mái sảnh. `aHold`: neo theo dài, rộng, và mốc cao 0 đất, 1 mái chính, 2 đỉnh tum, 3 đỉnh đế. */
const SHELL_HEAD = /* glsl */ `
${HUDDLE}
attribute vec3 aHold;
attribute float aPart; // 0 tường, 1 sàn mái, 2 tường chắn mái phía trong và mặt trên, 3 tum, 4 máy, 5 mái sảnh
attribute float aSide;
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao, góc
attribute vec4 aTint; // màu mái, hạt
attribute vec4 aTower; // kiểu + 8 x (nhịp cột cửa sổ x 4 + lệch nhịp), cao tầng, cao đế, cao tum
flat varying vec4 vK;
flat varying vec2 vBeat;
flat varying vec4 vWho; // phần, mặt, bề ngang mặt, số hiệu
flat varying vec3 vRoof;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
vec3 local() {
  float top = aHold.z < 0.5 ? 0.0 : aHold.z < 1.5 ? aSize.z - aTower.w : aHold.z < 2.5 ? aSize.z : aTower.z;
  return vec3(aPart > 2.5 && aPart < 3.5 ? huddled(aHold.xy, aSize.xy) : aHold.xy * aSize.xy, top) + position;
}
vec3 turned(vec3 l) {
  float c = cos(aSize.w), s = sin(aSize.w);
  return vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z);
}
void hand(vec3 l) {
  float beat = floor(aTower.x / 8.0);
  vK = vec4(aTower.x - beat * 8.0, aTower.yz, aSize.z - aTower.w);
  vBeat = vec2(floor(beat / 4.0), mod(beat, 4.0));
  vWho = vec4(aPart, aSide, mod(aSide, 2.0) > 0.5 ? aSize.y : aSize.x, floor(aTint.a * 255.0 + 0.5));
  vRoof = aTint.rgb;
  vLocal = l;
  vN = turned(normal);
}
`;

/** Tô vỏ nhà; `sh`, `open`: nắng và độ thoáng, tầm xa coi như 1. */
const SHELL_LIT = /* glsl */ `
float alongOf(vec3 l, float side) { return side < 0.5 ? l.x : side < 1.5 ? l.y : side < 2.5 ? -l.x : -l.y; }
vec3 shellLit(float sh, float open) {
  float part = vWho.x, id = vWho.w;
  vec3 n = normalize(vN), v = normalize(uEye - vWorld);
  vec3 col;
  if (part < 0.5) {
    float at = alongOf(vLocal, vWho.y);
    vec2 w = vec2(length(vec2(dFdx(at), dFdy(at))), length(vec2(dFdx(vLocal.z), dFdy(vLocal.z))));
    float sun = max(dot(n, uSun), 0.0);
    Face f = facade(vec2(at, vLocal.z), vWho.z, vK, vBeat, vWho.y, id, w, uSun.z / max(sun, 0.25));
    f.col *= 0.95 + 0.07 * grain2(vec2(at, vLocal.z) * 0.35 + id);
    vec3 lit = sunlit(f.col, n, sh * (1.0 - 0.85 * f.dark), open * (1.0 - 0.25 * f.dark)) + bounced(f.col, n, open * (1.0 - 0.4 * f.dark));
    lit *= 0.80 + 0.20 * smoothstep(-0.2, 2.4, vLocal.z);
    return glazed(lit, n, v, f.cell, id, f.glass, f.fine);
  }
  if (part < 1.5) {
    col = mix(vRoof, vec3(0.56, 0.55, 0.52), 0.6) * (0.88 + 0.16 * grain2(vLocal.xy * 0.4 + id));
  } else if (part < 2.5) col = n.z > 0.5 ? TRIM : wallTone(id, vK.x) * 0.92;
  else if (part < 3.5) col = n.z > 0.5 ? SLAB : vK.x > 0.5 ? accentTone(id) : wallTone(id, vK.x);
  else if (part < 4.5) col = vec3(0.66, 0.67, 0.66);
  else col = n.z < -0.5 ? SLAB : TRIM;
  return sunlit(col, n, sh, open) + bounced(col, n, open);
}
`;

export const TOWER_FAR_VERT = /* glsl */ `
uniform vec3 uEye;
uniform float uGrow;
uniform float uBorn;
uniform float uReach;
uniform vec3 uNear;
${GROUND_GLSL}
${SHELL_HEAD}
void main() {
  vec3 l = local();
  hand(l);
  vec3 at = (modelMatrix * vec4(aPos, 1.0)).xyz;
  // Cùng nhịp hiện dần và nhường chỗ với khối nhà gọn (HEAD trong shaders.ts).
  float up = uGrow * smoothstep(0.0, 0.4, uBorn * 1.4 - aTint.a) * smoothstep(uReach, uReach * 0.8, length(at.xy));
  bool gone = up < 0.01 || (uNear.z >= 1.0 && aTint.a * 0.98 + 0.01 <= smoothstep(uNear.z, uNear.z * 0.68, distance(at.xy, uNear.xy)));
  float foot = groundAt(at.xy, at.z);
  vec3 p = (modelMatrix * vec4(aPos.xy + turned(l).xy, 0.0, 1.0)).xyz;
  p.z = foot + l.z * up;
  if (l.z < -0.05) p.z = min(p.z, groundAt(p.xy, p.z) - 0.3);
  vWorld = p;
  vec3 to = uEye - p;
  float d = length(to);
  vec4 a = projectionMatrix * vec4(p, 1.0), b = projectionMatrix * vec4(p + to / d * min(0.8 + d * 0.0025, d * 0.2), 1.0);
  a.z = b.z / b.w * a.w;
  gl_Position = gone ? vec4(2.0, 2.0, 2.0, 1.0) : a;
}`;

export const TOWER_FAR_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${SHADE}
${BAYS}
${TONES}
${FACADE}
flat varying vec4 vK;
flat varying vec2 vBeat;
flat varying vec4 vWho;
flat varying vec3 vRoof;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
${SHELL_LIT}
void main() { gl_FragColor = vec4(haze(shellLit(1.0, 1.0), vWorld), 1.0); }`;

export const TOWER_NEAR_VERT = /* glsl */ `
${DEPTH_VERT}
${NEAR}
${PROJECT}
${GROUND_GLSL}
uniform float uLift;
uniform float uDetail; // trong tầm này (m) có mẫu dựng
attribute float aOpen; // các mặt đã có mẫu: bit 0-3, mái: bit 4
flat varying float vGone; // phần đã nhường cho mẫu
${DETAILED}
${SHELL_HEAD}
void main() {
  vec3 l = local();
  hand(l);
  float foot = groundAt(aPos.xy, aPos.z);
  float bit = aPart < 0.5 ? aSide : aPart > 2.5 && aPart < 4.5 ? 4.0 : 5.0;
  vGone = mod(floor(aOpen / exp2(bit)), 2.0) * detailed(uEye, vec3(aPos.xy, foot), aSize.z, uDetail);
  vWorld = vec3(aPos.xy, foot + uLift - 0.05) + turned(l);
  if (l.z < -0.05) vWorld.z = min(vWorld.z, groundAt(vWorld.xy, vWorld.z) - 0.3);
  gl_Position = PROJECT(vWorld);
#ifdef SHADOW_PASS
  if (vGone > 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#else
  if (aTint.a * 0.98 + 0.01 > nearness(aPos.xy)) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#endif
}`;

export const TOWER_NEAR_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${SHADE}
${BAYS}
${TONES}
${FACADE}
flat varying float vGone;
flat varying vec4 vK;
flat varying vec2 vBeat;
flat varying vec4 vWho;
flat varying vec3 vRoof;
varying vec3 vLocal;
varying vec3 vWorld;
varying vec3 vN;
${SHELL_LIT}
void main() {
  bool keep = vWho.x < 0.5 && (vLocal.z < 0.0 || vLocal.z > vK.w);
  if (!keep && speckle(gl_FragCoord.xy) < vGone) discard;
  vec3 n = normalize(vN);
  gl_FragColor = vec4(haze(shellLit(shade(vWorld + n * 0.3), skylight(vWorld + n * 0.6)), vWorld), 1.0);
}`;

/** Một ô cửa của một tầng, hoặc cả cụm trên mái. */
export const BAY_VERT = /* glsl */ `
${DEPTH_VERT}
${NEAR}
${PROJECT}
${GROUND_GLSL}
uniform float uLift;
uniform float uDetail;
attribute vec4 aAnchor;
attribute float aPart;
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao, góc
attribute vec4 aBay; // mặt (4: mái), cột, tầng, kiểu x 256 + số hiệu
attribute vec4 aCell; // rộng ô, cao ô, cao chân ô, là cột cửa sổ
flat varying vec4 vBay;
flat varying vec4 vPart; // phần, đã hiện, kiểu, số hiệu
flat varying float vWin;
varying vec3 vRel;
varying vec3 vWorld;
varying float vHigh;
${DETAILED}
${HUDDLE}
void main() {
  vec3 l;
  if (aBay.x > 3.5) l = vec3(huddled(aAnchor.xy, aSize.xy) + position.xy, aCell.z + aAnchor.z * aCell.y + position.z);
  else {
    float span = mod(aBay.x, 2.0) > 0.5 ? aSize.y : aSize.x, deep = mod(aBay.x, 2.0) > 0.5 ? aSize.x : aSize.y;
    float at = (aBay.y + 0.5 + aAnchor.x) * aCell.x - span * 0.5 + position.x, y = position.y - deep * 0.5;
    l = vec3(aBay.x < 0.5 ? vec2(at, y) : aBay.x < 1.5 ? vec2(-y, at) : aBay.x < 2.5 ? vec2(-at, -y) : vec2(y, -at), aCell.z + aAnchor.z * aCell.y + position.z);
  }
  float c = cos(aSize.w), s = sin(aSize.w), foot = groundAt(aPos.xy, aPos.z);
  vRel = vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z);
  vWorld = vec3(aPos.xy, foot + uLift - 0.05) + vRel;
  float style = floor(aBay.w / 256.0), id = aBay.w - style * 256.0;
  float here = detailed(uEye, vec3(aPos.xy, foot), aSize.z, uDetail);
  vBay = aBay;
  vPart = vec4(aPart, here, style, id);
  vWin = aCell.w;
  vHigh = l.z;
  gl_Position = PROJECT(vWorld);
#ifdef SHADOW_PASS
  if (here <= 0.5) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#else
  if (here <= 0.0 || id / 255.0 * 0.98 + 0.01 > nearness(aPos.xy)) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#endif
}`;

export const BAY_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${SHADE}
${TONES}
flat varying vec4 vBay;
flat varying vec4 vPart;
flat varying float vWin;
varying vec3 vRel;
varying vec3 vWorld;
varying float vHigh;
void main() {
  if (speckle(gl_FragCoord.xy) >= vPart.y) discard;
  int part = int(vPart.x + 0.5);
  float style = vPart.z, id = vPart.w;
  vec3 v = normalize(uEye - vWorld), n = normalize(cross(dFdx(vRel), dFdy(vRel)));
  if (dot(n, v) < 0.0) n = -n;
  vec3 cell = vec3(vBay.y, vBay.z, vBay.x), col;
  float glass = 0.0;
  bool roof = vBay.x > 3.5;
  if (part == 10) { col = paneTone(id, style, cell); glass = 1.0; }
  else if (part == 19) { col = mix(glassTone(id) * 2.0, wallTone(id, style), 0.35); glass = 0.75; }
  else if (part == 9) col = roof ? wallTone(id, style) : bayWall(id, style, vWin);
  else if (part == 12) col = accentTone(id);
  else if (part == 16) col = stoneTone(id) * (0.94 + 0.10 * grain2(vWorld.xy * 2.0 + vHigh * 3.0));
  else if (part == 3) col = SLAB;
  else if (part == 5) col = roof ? vec3(0.72, 0.74, 0.75) : style > 1.5 && style < 2.5 ? wallTone(id, style) : FRAME;
  else if (part == 13) col = RAIL;
  else if (part == 11) col = vec3(0.36, 0.30, 0.25);
  else if (part == 18) col = vec3(0.10);
  else col = roof && n.z > 0.7 ? SLAB : TRIM;
  if (glass < 0.5) col *= 0.95 + 0.07 * grain2(vec2(vRel.x + vRel.y, vHigh) * 0.35 + id);
  float open = skylight(vWorld + n * 0.5);
  vec3 lit = sunlit(col, n, shade(vWorld + n * 0.22), open) + bounced(col, n, open);
  if (!roof) lit *= 0.80 + 0.20 * smoothstep(-0.2, 2.4, vHigh);
  gl_FragColor = vec4(haze(glazed(lit, n, v, cell, id, glass, 1.0), vWorld), 1.0);
}`;
