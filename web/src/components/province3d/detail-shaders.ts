/** GLSL cho lớp nhìn gần: nhà theo khuôn, mặt đất, đường, cây. Mọi chi tiết vẽ bằng công thức nên phóng gần vẫn sắc. */
import { SURFACE } from "./materials";
import { SHADE } from "./shade";
import { COMMON, DEPTH_VERT } from "./shaders";

const NOISE = /* glsl */ `
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
`;

/** Vùng nhìn gần: trong bán kính thì vẽ nhà chi tiết, ngoài thì khối gọn; hai bên bù nhau bằng chấm mờ. */
export const NEAR = /* glsl */ `
uniform vec3 uNear; // tâm, bán kính
// Mỗi căn, mỗi cây đổi nguyên vật ở một khoảng cách riêng, nên không thấy vạch ranh.
float nearness(vec2 p) { return uNear.z < 1.0 ? 0.0 : smoothstep(uNear.z, uNear.z * 0.68, distance(p, uNear.xy)); }
`;

export const PROJECT = /* glsl */ `
#ifdef SHADOW_PASS
uniform mat4 uShadowMat;
#define PROJECT(p) (uShadowMat * vec4(p, 1.0))
#else
#define PROJECT(p) clipPull(p)
#endif
`;
export const SHADOW_PASS_FRAG = /* glsl */ `void main() { gl_FragColor = vec4(1.0); }`;

export const KIT_VERT = /* glsl */ `
${DEPTH_VERT}
${NEAR}
${PROJECT}
attribute vec4 aAnchor;
attribute float aPart;
attribute vec3 aPos;
attribute vec4 aSize; // dài, rộng, cao tường, góc
attribute vec4 aDepth;
attribute vec3 aFree;
attribute vec4 aTone; // màu mái đọc từ ảnh, kiểu nhà
attribute vec3 aMeta; // số thứ tự, số tầng, độ cao nóc
uniform float uSelected;
uniform float uLift;
uniform float uGrow;
varying vec3 vLocal;
varying vec3 vRel;
varying vec3 vWorld;
flat varying vec4 vInfo; // phần, độ sâu, hạt, kiểu nhà
flat varying vec4 vDim; // dài, rộng, cao tường, số tầng
flat varying vec3 vTone;
flat varying float vSel;
flat varying float vBit;
void main() {
  vBit = fract(aAnchor.x * 7.31 + aAnchor.y * 3.17 + aDepth.w * 5.3);
  float d = houseDepth(aDepth.xyz, aFree);
  vec3 l = vec3(aAnchor.x * aSize.x, aAnchor.y * aSize.y, aAnchor.z * aSize.z + aAnchor.w * aMeta.z) + position;
  float sel = abs(aMeta.x - uSelected) < 0.5 ? 1.0 : 0.0;
  if (aPart > 7.5 && aPart < 8.5) {
    // Viền báo ngập nằm ngay trên mặt nước; nhà khô thì thu về một điểm.
    l.z = d + 0.22;
    if (d < 0.05 && sel < 0.5) l = vec3(0.0, 0.0, -3.0);
#ifdef SHADOW_PASS
    l = vec3(0.0, 0.0, -3.0);
#endif
  }
  l.z *= uGrow;
  float c = cos(aSize.w), s = sin(aSize.w);
  vRel = vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z);
  vLocal = l;
  vWorld = aPos + vRel + vec3(0.0, 0.0, uLift - 0.05);
  vInfo = vec4(aPart, d, aDepth.w, aTone.w);
  vDim = vec4(aSize.xyz, aMeta.y);
  vTone = aTone.rgb;
  vSel = sel;
  gl_Position = PROJECT(vWorld);
#ifndef SHADOW_PASS
  if (aDepth.w * 0.98 + 0.01 > nearness(aPos.xy)) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#endif
}`;

export const KIT_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${NOISE}
${NEAR}
${SHADE}
${SURFACE}
uniform vec3 uShallow;
uniform vec3 uMid;
uniform vec3 uDeep;
uniform float uClock;
uniform vec3 uGauge; // mức ngập thấp nhất, cao nhất (m) của nhà đang chọn, và mức làm nổi 0–1
flat varying float vBit;
varying vec3 vLocal;
varying vec3 vRel;
varying vec3 vWorld;
flat varying vec4 vInfo;
flat varying vec4 vDim;
flat varying vec3 vTone;
flat varying float vSel;
float band(float x, float w, float aa) { return smoothstep(w + aa, w - aa, abs(x)); }
void main() {
  int part = int(vInfo.x + 0.5);
  int kit = int(vInfo.w + 0.5);
  float wet = vInfo.y, seed = vInfo.z;
  vec3 tint = wet < 1.0 ? uShallow : (wet < 2.0 ? mix(uShallow, uMid, smoothstep(0.9, 1.4, wet)) : mix(uMid, uDeep, smoothstep(1.9, 2.8, wet)));
  if (part == 8) {
    gl_FragColor = vec4(haze(vSel > 0.5 && wet < 0.05 ? vec3(0.98, 0.95, 0.86) : tint, vWorld), 1.0);
    return;
  }
  vec3 v = normalize(uEye - vWorld);
  vec3 n = normalize(cross(dFdx(vRel), dFdy(vRel)));
  if (dot(n, v) < 0.0) n = -n;
  float px = length(vec2(length(dFdx(vRel)), length(dFdy(vRel))));
  vec3 col;
  float gloss = 0.0;
  // Chọn lớp vật liệu trước rồi đọc ảnh một lần, ngoài mọi nhánh, để mức thu nhỏ tính đúng.
  float slope = length(vec2(vLocal.y, vLocal.z - vDim.z));
  bool tile = part == 1 && vTone.r > vTone.b * 1.22 && vTone.r > vTone.g * 1.12 && kit != 4;
  bool sideWall = abs(abs(vLocal.x) - vDim.x * 0.5) < min(0.04, abs(abs(vLocal.y) - vDim.y * 0.5));
  float layer = 2.0;
  vec2 uv = vec2(sideWall ? vLocal.y : vLocal.x, vLocal.z) / 2.6;
  if (part == 1) {
    layer = tile ? 0.0 : 1.0;
    uv = vec2(vLocal.x, slope) / (tile ? 2.5 : 1.9);
  } else if (part == 2) {
    layer = 1.0;
    uv = (kit == 1 || kit == 2 ? vLocal.yx : vLocal.xy) / 1.9;
  } else if (part == 3) {
    layer = 6.0;
    uv = vLocal.xy / 2.8;
  } else if (part == 7) {
    layer = 1.0;
    uv = vec2(abs(n.z) > 0.5 || !sideWall ? vLocal.x : vLocal.y, vLocal.z) / 1.9;
  }
  uv += vec2(floor(seed * 37.0) * 0.27, floor(seed * 91.0) * 0.19);
  vec3 skin = texture(uMat, vec3(uv, layer)).rgb * 2.0;
  vec3 skinN = texture(uMatN, vec3(uv, layer)).rgb;
  vec3 flatN = n;
  bool plain = part == 9;
  if (part <= 3 || part == 7 || plain) n = bumped(n, vRel, uv, skinN, part == 0 || plain ? 0.5 : tile ? 1.1 : 0.85);
  if (part == 0 || plain) {
    // Tường sơn: năm sắc hay gặp, loang ố nhẹ ở chân.
    float k = fract(seed * 9.7);
    col = k < 0.34 ? vec3(0.91, 0.87, 0.77) : k < 0.56 ? vec3(0.93, 0.83, 0.60) : k < 0.74 ? vec3(0.72, 0.83, 0.86) : k < 0.88 ? vec3(0.88, 0.89, 0.88) : vec3(0.72, 0.84, 0.74);
    vec3 ll = vLocal;
    bool onEnd = abs(abs(ll.x) - vDim.x * 0.5) < min(0.04, abs(abs(ll.y) - vDim.y * 0.5));
    float along = onEnd ? ll.y : ll.x;
    float span = onEnd ? vDim.y : vDim.x;
    float fh = vDim.z / vDim.w;
    float floorNo = clamp(floor(ll.z / fh), 0.0, vDim.w - 1.0);
    float z = ll.z - floorNo * fh;
    bool tube = kit == 1 || kit == 2;
    bool front = tube ? (onEnd && ll.x > 0.0) : (!onEnd && ll.y < 0.0);
    bool blank = tube && !onEnd;
    float cell = span / max(floor(span / (kit == 5 ? 3.4 : 3.0)), 1.0);
    float idx = floor((along + span * 0.5) / cell);
    float uu = mod(along + span * 0.5, cell) - cell * 0.5;
    float r = hash(vec2(idx + floorNo * 13.0, floor(seed * 255.0)));
    bool isDoor = front && (floorNo < 0.5 || tube || kit == 5) && (tube || abs(idx - floor(span / cell * 0.5)) < 0.1 || (kit == 5 && mod(idx, 2.0) < 0.5));
    float aa = px * 0.7;
    float inWall = plain ? 0.0 : step(0.0, ll.z) * step(ll.z, vDim.z - 0.3) * step(1.5, span);
    vec2 hw = isDoor ? vec2(tube && floorNo < 0.5 ? min(cell * 0.42, 1.7) : 0.62, 1.12) : vec2(0.62, 0.62);
    float cz = isDoor ? 1.14 : 1.65;
    float has = inWall * (blank ? step(0.82, r) : isDoor ? 1.0 : step(0.22, r));
    float frame = band(uu, hw.x + 0.11, aa) * band(z - cz, hw.y + 0.11, aa) * has;
    float pane = band(uu, hw.x, aa) * band(z - cz, hw.y, aa) * has;
    float mull = max(band(uu, 0.035, aa), band(fract((z - cz) / 0.62 + 0.5) - 0.5, 0.05, aa / 0.62));
    col *= 0.93 + 0.10 * vnoise(vec2(along * 0.7, ll.z * 0.9) + seed * 40.0);
    col *= mix(vec3(0.66, 0.60, 0.52), vec3(1.0), smoothstep(-0.1, 1.1, ll.z + 0.4 * vnoise(vec2(along * 1.6, seed * 70.0))));
    // Vệt nước cũ loang dưới mái.
    col *= 1.0 - 0.12 * smoothstep(0.55, 0.9, vnoise(vec2(along * 2.4, ll.z * 0.25) + seed * 11.0)) * smoothstep(0.0, 1.5, ll.z);
    if (vDim.w > 1.5) col *= 1.0 - 0.22 * band(z, 0.07, aa) * step(0.5, floorNo);
    vec3 wood = fract(seed * 5.1) < 0.5 ? vec3(0.34, 0.22, 0.14) : vec3(0.24, 0.36, 0.42);
    vec3 glass = mix(vec3(0.13, 0.17, 0.20), mix(vec3(0.66, 0.70, 0.72), vec3(0.40, 0.53, 0.68), 0.5), 0.18 + 0.55 * pow(1.0 - max(dot(n, v), 0.0), 2.0));
    vec3 leaf = isDoor ? (tube && floorNo < 0.5 ? vec3(0.50, 0.53, 0.55) * (0.86 + 0.14 * step(0.5, fract(z * 5.0))) : wood * 1.15) : glass;
    col = mix(col, fract(seed * 3.3) < 0.6 ? vec3(0.93, 0.92, 0.88) : wood, frame);
    col = mix(col, mix(leaf, wood * 0.9, isDoor ? 0.0 : mull), pane);
    // Khuôn cửa lõm vào tường: mép trên và mép phía nắng tối lại, bậu cửa sáng lên.
    float inset = pane * (smoothstep(hw.y - 0.42, hw.y, z - cz) * 0.55 + smoothstep(hw.x - 0.22, hw.x, abs(uu)) * 0.25);
    col *= 1.0 - inset;
    float sill = band(uu, hw.x + 0.2, aa) * band(z - cz + hw.y + 0.16, 0.05, aa) * has * (isDoor ? 0.0 : 1.0);
    col = mix(col, vec3(0.86, 0.84, 0.79), sill);
    col *= 1.0 - 0.34 * band(uu, hw.x + 0.2, aa) * smoothstep(0.55, 0.0, cz - hw.y - 0.2 - z) * step(z, cz - hw.y - 0.2) * has * (isDoor ? 0.0 : 1.0);
    col *= mix(mix(vec3(1.0), skin, 1.5), vec3(1.0), pane);
    n = normalize(mix(n, flatN, pane));
    if (!isDoor) gloss = pane * 0.6;
  } else if (part == 1) {
    // Mái: màu lấy từ ảnh vệ tinh, vân ngói hoặc sóng tôn vẽ bằng công thức.
    float lum = dot(vTone, vec3(0.30, 0.59, 0.11));
    if (tile) {
      col = mix(vec3(0.47, 0.25, 0.19), vec3(0.66, 0.39, 0.29), clamp(lum * 1.5 - 0.15, 0.0, 1.0));
      col *= mix(vec3(1.0), skin, 0.9);
      col = mix(col, col * vec3(0.66, 0.70, 0.62), smoothstep(0.62, 0.95, vnoise(vLocal.xy * 0.45 + seed * 31.0)) * 0.4);
    } else {
      vec3 base = clamp(vTone * 1.12 + 0.05, 0.0, 1.0);
      col = mix(vec3(lum * 1.1 + 0.05), base, 1.15);
      col = clamp(mix(col, vec3(0.60, 0.63, 0.65), 0.22), 0.14, 0.90);
      col *= mix(vec3(1.0), skin, 1.15);
      col *= 1.0 - 0.16 * band(fract(vLocal.x / 1.08) - 0.5, 0.03, px / 1.08) * clamp(1.3 - px / 0.5, 0.0, 1.0);
      float rust = smoothstep(0.62, 0.9, vnoise(vec2(vLocal.x * 1.1, vLocal.y * 0.28) + seed * 53.0)) * step(0.45, fract(seed * 6.7));
      col = mix(col, vec3(0.48, 0.29, 0.19), rust * 0.55);
      gloss = 0.16;
    }
  } else if (part == 2) {
    float k = fract(seed * 17.3);
    col = k < 0.4 ? vec3(0.42, 0.55, 0.62) : k < 0.7 ? vec3(0.62, 0.64, 0.64) : k < 0.85 ? vec3(0.34, 0.50, 0.42) : vec3(0.60, 0.34, 0.27);
    col *= mix(vec3(1.0), skin, 1.1);
    gloss = 0.14;
  } else if (part == 3) {
    col = vec3(0.66, 0.64, 0.60) * mix(vec3(1.0), skin, 1.2) * (0.86 + 0.22 * vnoise(vLocal.xy * 0.8 + seed * 21.0));
    if (vLocal.z > 2.0) col *= 1.0 - 0.10 * max(band(fract(vLocal.x / 1.2) - 0.5, 0.02, px / 1.2), band(fract(vLocal.y / 1.2) - 0.5, 0.02, px / 1.2));
  } else if (part == 4) col = fract(seed * 4.9) < 0.6 ? vec3(0.80, 0.78, 0.73) : vec3(0.42, 0.31, 0.23);
  else if (part == 5) {
    col = vec3(0.74, 0.78, 0.82);
    gloss = 0.7;
  } else if (part == 6) col = fract(seed * 8.3) < 0.7 ? vec3(0.92, 0.90, 0.85) : vec3(0.80, 0.70, 0.52);
  else if (part == 10) {
    // Kính: tối trong nhà, phản chiếu trời.
    col = vec3(0.07, 0.10, 0.12);
    gloss = 0.75;
  } else if (part == 11) {
    float k = fract(seed * 5.1);
    vec3 wood = k < 0.5 ? vec3(0.36, 0.22, 0.13) : k < 0.75 ? vec3(0.22, 0.36, 0.40) : vec3(0.27, 0.38, 0.27);
    col = wood * (0.86 + 0.28 * vnoise(vec2((vLocal.x + vLocal.y) * 26.0, vLocal.z * 2.2)));
    gloss = 0.06;
  } else if (part == 12) {
    float k = fract(seed * 7.9);
    col = k < 0.45 ? vec3(0.62, 0.65, 0.67) : k < 0.75 ? vec3(0.36, 0.50, 0.60) : vec3(0.66, 0.62, 0.52);
    gloss = 0.16;
  } else if (part == 13) {
    col = fract(seed * 11.7) < 0.6 ? vec3(0.16, 0.17, 0.18) : vec3(0.80, 0.80, 0.77);
    gloss = 0.12;
  } else if (part == 14) col = mix(vec3(0.16, 0.30, 0.09), vec3(0.34, 0.47, 0.16), vnoise(vLocal.xy * 6.0));
  else if (part == 15) col = vec3(0.60, 0.33, 0.21) * (0.85 + 0.25 * vnoise(vLocal.xy * 5.0 + vLocal.z * 4.0));
  else if (part == 16) {
    // Gạch ốp 30 x 60 cm có mạch vữa.
    float k = fract(seed * 23.0);
    vec2 q = vec2(sideWall ? vLocal.y : vLocal.x, vLocal.z) / vec2(0.6, 0.3);
    col = (k < 0.5 ? vec3(0.52, 0.34, 0.26) : k < 0.8 ? vec3(0.48, 0.49, 0.48) : vec3(0.62, 0.55, 0.42)) * (0.92 + 0.14 * hash(floor(q)));
    float fade = clamp(1.4 - px / 0.12, 0.0, 1.0);
    col = mix(col, vec3(0.70, 0.67, 0.61), fade * max(step(0.985, fract(q.x)), step(0.97, fract(q.y))));
    gloss = 0.10;
  } else if (part == 17) col = vec3(0.88, 0.87, 0.82) * (0.92 + 0.10 * vnoise(vLocal.xy * 1.3 + vLocal.z));
  else if (part == 18) col = vec3(0.07, 0.07, 0.075);
  else if (part == 19) {
    float k = vBit;
    col = k < 0.2 ? vec3(0.62, 0.16, 0.15) : k < 0.4 ? vec3(0.20, 0.33, 0.55) : k < 0.6 ? vec3(0.86, 0.84, 0.79) : k < 0.8 ? vec3(0.25, 0.27, 0.30) : vec3(0.78, 0.62, 0.32);
  } else if (part == 20) {
    float k = fract(seed * 17.3);
    col = k < 0.4 ? vec3(0.42, 0.55, 0.62) : k < 0.7 ? vec3(0.62, 0.64, 0.64) : k < 0.85 ? vec3(0.34, 0.50, 0.42) : vec3(0.60, 0.34, 0.27);
    col *= 0.88 + 0.2 * vnoise(vLocal.xy * 0.9 + seed * 9.0);
    gloss = 0.14;
  } else {
    col = mix(vec3(0.60, 0.66, 0.70), vec3(0.72, 0.70, 0.64), fract(seed * 13.0));
    col *= mix(vec3(1.0), skin, 1.1);
    float gate = band(vLocal.x, min(2.4, vDim.x * 0.2), px) * band(vLocal.z - 1.6, 1.9, px) * step(vLocal.y, -vDim.y * 0.5 + 0.05) * step(30.0, vDim.x * vDim.y);
    col = mix(col, vec3(0.30, 0.36, 0.42), gate);
  }
  float sh = shade(vWorld + flatN * 0.22);
  vec3 lit = sunlit(col, n, sh, skylight(vWorld + flatN * 0.5));
  // Góc tường sát đất tối lại, cho nhà bám xuống nền.
  if (n.z < 0.5) lit *= 0.74 + 0.26 * smoothstep(-0.2, 1.6, vLocal.z - wet);
  vec3 r = reflect(-v, n);
  vec3 sky = mix(vec3(0.88, 0.87, 0.82), vec3(0.45, 0.58, 0.74), clamp(r.z, 0.0, 1.0));
  lit = mix(lit, sky, gloss * (0.25 + 0.5 * pow(1.0 - max(dot(n, v), 0.0), 3.0)));
  lit += vec3(1.0, 0.92, 0.76) * gloss * pow(max(dot(r, uSun), 0.0), 40.0) * sh * 0.8;
  // Phần tường ướt ngay trên mặt nước.
  if (wet > 0.05) lit *= 1.0 - 0.32 * smoothstep(0.5, 0.0, vLocal.z - wet);
  // Sóng vỗ chân tường: đường bọt nhấp nhô quanh mực nước, chỉ thấy khi nhìn gần.
  if (wet > 0.05 && n.z < 0.5 && px < 0.12) {
    float along = vLocal.x + vLocal.y;
    float level = wet + 0.045 * sin(uClock * 1.7 + along * 2.3 + seed * 40.0) + 0.030 * sin(uClock * 2.9 - along * 5.1);
    float foam = smoothstep(0.09 + px, 0.02, abs(vLocal.z - level - 0.04)) * (0.45 + 0.55 * vnoise(vec2(along * 6.0 + uClock * 0.6, vLocal.z * 8.0)));
    lit = mix(lit, vec3(0.86, 0.85, 0.80), foam * 0.7 * clamp(1.6 - px / 0.075, 0.0, 1.0));
  }
  if (vSel > 0.5) {
    lit *= 1.06;
    // Vệt nước trên tường: cả khoảng từ mức thấp nhất tới mức cao nhất, vì dữ liệu chỉ cho biết khoảng.
    if (uGauge.y > 0.01) {
      float in01 = smoothstep(uGauge.x - 0.02, uGauge.x + 0.02, vLocal.z) * smoothstep(uGauge.y + 0.02, uGauge.y - 0.02, vLocal.z);
      lit = mix(lit, tint, uGauge.z * (0.34 * in01 + 0.55 * band(vLocal.z - uGauge.y, 0.03, px * 0.7)));
    }
  } else {
    // Nhà xung quanh lùi lại để căn đang xem nổi lên.
    float lum = dot(lit, vec3(0.30, 0.59, 0.11));
    lit = mix(lit, vec3(lum) * vec3(0.80, 0.82, 0.84) + 0.05, uGauge.z * 0.62);
  }
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

export const GROUND_VERT = /* glsl */ `
${DEPTH_VERT}
uniform float uLift;
uniform vec4 uRoofNear;
uniform vec4 uRoofWide;
varying vec3 vWorld;
varying vec4 vTile;
void main() {
  vWorld = position + vec3(0.0, 0.0, uLift);
  vTile = vec4(uRoofNear.xy + vec2(position.x, -position.y) * uRoofNear.z, uRoofWide.xy + vec2(position.x, -position.y) * uRoofWide.z);
  gl_Position = clipPull(vWorld);
}`;

/** Mặt đất: ảnh vệ tinh cho biết chỗ nào là cỏ, đất, sân; hạt cỏ, sỏi, khe gạch vẽ thêm bằng nhiễu nhiều cỡ. */
export const GROUND_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${NOISE}
${NEAR}
${SHADE}
${SURFACE}
// Hai cỡ, hai hướng xoay, trộn theo nhiễu: mắt không nhận ra ảnh lặp.
vec3 spread(sampler2DArray map, vec2 q, float size, float layer, float pick) {
  vec2 r = mat2(0.829, 0.559, -0.559, 0.829) * q;
  return mix(texture(map, vec3(q / size, layer)).rgb, texture(map, vec3(r / (size * 1.73) + 0.37, layer)).rgb, pick);
}
uniform sampler2D uRoofNearMap;
uniform sampler2D uRoofNearMask;
uniform sampler2D uRoofWideMap;
uniform sampler2D uRoofWideMask;
uniform vec4 uRoofNear;
uniform vec4 uRoofWide;
uniform vec2 uRoofNearAt;
uniform vec2 uRoofWideAt;
varying vec3 vWorld;
varying vec4 vTile;
vec4 photoAt(sampler2D map, sampler2D mask, vec2 tile, vec2 at, float radius, float bias) {
  float inside = smoothstep(radius - 0.75, radius - 1.75, length(tile - at));
  return vec4(texture2D(map, tile / 16.0, bias).rgb, inside * texture2D(mask, (floor(tile) + 0.5) / 16.0).r);
}
void main() {
  vec4 w = photoAt(uRoofWideMap, uRoofWideMask, vTile.zw, uRoofWideAt, uRoofWide.w, 0.0);
  vec4 k = photoAt(uRoofNearMap, uRoofNearMask, vTile.xy, uRoofNearAt, uRoofNear.w, 1.3);
  float have = max(w.a, k.a);
  float alpha = nearness(vWorld.xy) * have;
  if (alpha < 0.004) discard;
  vec3 ph = mix(w.rgb, k.rgb, k.a);
  vec2 q = vWorld.xy;
  float px = length(fwidth(q));
  float L = dot(ph, vec3(0.30, 0.59, 0.11));
  float big = vnoise(q * 0.06) * 0.6 + vnoise(q * 0.19) * 0.4;
  float mid = vnoise(q * 0.7) * 0.6 + vnoise(q * 1.9 + 7.0) * 0.4;
  float fine = vnoise(q * 5.2) * 0.55 + vnoise(q * 12.0 + 3.0) * 0.45;
  float fm = clamp(1.4 - px / 0.9, 0.0, 1.0), ff = clamp(1.4 - px / 0.14, 0.0, 1.0);
  float veg = smoothstep(0.006, 0.026, ph.g - max(ph.r * 0.97, ph.b) + (mid - 0.5) * 0.05);
  float blue = smoothstep(0.02, 0.08, ph.b - ph.r) * (1.0 - veg);
  float soil = smoothstep(0.06, 0.10, ph.r - ph.b + (mid - 0.5) * 0.06) * (1.0 - veg);
  float pick = smoothstep(0.35, 0.65, vnoise(q * 0.23 + 11.0));
  vec3 tGrass = spread(uMat, q, 3.4, 3.0, pick) * 2.0;
  vec3 tDirt = spread(uMat, q, 3.0, 4.0, pick) * 2.0;
  vec3 tYard = spread(uMat, q, 3.6, 6.0, pick) * 2.0;
  vec3 tLeafy = spread(uMat, q, 2.7, 7.0, pick) * 2.0;
  vec3 grass = mix(vec3(0.17, 0.27, 0.10), vec3(0.46, 0.55, 0.24), smoothstep(0.08, 0.46, L));
  grass *= mix(vec3(1.0), vec3(0.80, 0.92, 0.78) + vec3(0.42, 0.30, 0.22) * big, 0.8);
  grass *= 1.0 + (mid - 0.5) * 0.42 * fm + (fine - 0.5) * 0.62 * ff;
  grass = mix(grass, vec3(0.50, 0.42, 0.28), smoothstep(0.74, 0.90, big + (mid - 0.5) * 0.3) * 0.55);
  grass *= mix(vec3(1.0), mix(tGrass, tLeafy, smoothstep(0.45, 0.62, vnoise(q * 0.11 + 31.0)) * 0.6), 1.25);
  vec3 dirt = mix(vec3(0.46, 0.38, 0.28), vec3(0.64, 0.55, 0.42), smoothstep(0.2, 0.75, L));
  dirt *= 1.0 + (mid - 0.5) * 0.22 * fm + (fine - 0.5) * 0.34 * ff;
  dirt *= mix(vec3(1.0), tDirt, 1.1);
  // Sân gạch, xi măng: khe ô 3 m.
  vec3 yard = vec3(mix(0.46, 0.62, smoothstep(0.2, 0.85, L))) * vec3(1.03, 1.0, 0.94);
  vec2 g = abs(fract(q / 3.0) - 0.5);
  yard *= 1.0 - 0.16 * smoothstep(0.485 - px / 3.0, 0.5, max(g.x, g.y)) * clamp(1.4 - px / 0.3, 0.0, 1.0);
  yard *= 1.0 + (mid - 0.5) * 0.14 * fm + (fine - 0.5) * 0.12 * ff;
  yard *= mix(vec3(1.0), tYard, 1.5);
  // Cỏ thật ngả ô liu: bớt rực để không chói cạnh nước phù sa.
  grass = mix(vec3(dot(grass, vec3(0.30, 0.59, 0.11))) * vec3(1.04, 1.0, 0.82), grass, 0.62) * 0.9;
  vec3 col = mix(mix(yard, dirt, soil), grass, veg);
  col = mix(col, ph * (0.96 + 0.1 * mid), blue * 0.8);
  // Giữ một phần màu ảnh để từng thửa vẫn khác nhau, bỏ bớt mảng tối do bóng sẵn trong ảnh.
  col = mix(col, max(ph * 1.15 + 0.05, vec3(0.10, 0.13, 0.08)), 0.20);
  float bump = (vnoise(q * 1.9) - vnoise(q * 1.9 + vec2(0.4, 0.25))) * 0.5 * fm;
  vec3 n = normalize(vec3(bump * veg, bump * veg, 1.0));
  vec3 rough = spread(uMatN, q, 3.4, 3.0, pick) * veg + spread(uMatN, q, 3.0, 4.0, pick) * (1.0 - veg);
  n = normalize(n + vec3(rough.r * 2.0 - 1.0, rough.b * 2.0 - 1.0, 0.0) * 0.75);
  vec3 lit = sunlit(col, n, shade(vWorld + vec3(0.0, 0.0, 0.1)), skylight(vWorld + vec3(0.0, 0.0, 0.2)));
  gl_FragColor = vec4(haze(lit, vWorld), alpha);
}`;

/** Đường: `aRoad` = ngang (m, từ tim), dọc (m), nửa bề rộng, hạng; hạng âm là thành cầu. */
export const ROAD_VERT = /* glsl */ `
${DEPTH_VERT}
${PROJECT}
attribute vec4 aRoad;
uniform float uLift;
varying vec3 vWorld;
varying vec4 vRoad;
void main() {
  vWorld = position + vec3(0.0, 0.0, uLift);
  vRoad = aRoad;
#ifdef SHADOW_PASS
  gl_Position = PROJECT(vWorld);
#else
  gl_Position = clipPull(vWorld + normalize(uEye - vWorld) * 0.35);
#endif
}`;
export const ROAD_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${NOISE}
${SHADE}
${SURFACE}
uniform float uSolid;
varying vec3 vWorld;
varying vec4 vRoad;
float line(float x, float w, float aa) { return smoothstep(w + aa, w - aa, abs(x)) * min(1.0, w / aa + 0.15); }
void main() {
  float dist = length(vWorld - uEye);
  float a = uSolid > 0.5 ? 1.0 : smoothstep(3600.0, 1700.0, dist);
  if (a < 0.01) discard;
  float x = vRoad.x, s = vRoad.y, half_ = vRoad.z, rank = vRoad.w;
  vec3 n = vec3(0.0, 0.0, 1.0);
  vec3 col;
  vec2 uv = vec2(x, s) / 4.2;
  vec3 tar = texture(uMat, vec3(uv, 5.0)).rgb * 2.0, slab = texture(uMat, vec3(uv, 6.0)).rgb * 2.0, soil = texture(uMat, vec3(uv, 4.0)).rgb * 2.0;
  if (rank < -0.5) {
    n = normalize(cross(dFdx(vWorld - uEye), dFdy(vWorld - uEye)));
    if (dot(n, uEye - vWorld) < 0.0) n = -n;
    col = vec3(0.74, 0.72, 0.67) * (0.92 + 0.10 * vnoise(vWorld.xy * 0.6));
  } else {
    float aa = max(fwidth(x), 0.01);
    float fine = (vnoise(vWorld.xy * 6.0) - 0.5) * clamp(1.4 - aa / 0.12, 0.0, 1.0);
    float worn = vnoise(vec2(x * 0.9, s * 0.05)) - 0.5;
    if (rank < 2.5) {
      col = vec3(0.335, 0.335, 0.34) * (1.0 + worn * 0.22 + fine * 0.12) * mix(vec3(1.0), tar, 0.9);
      vec3 paint = vec3(0.90, 0.88, 0.80);
      col = mix(col, paint, line(abs(x) - (half_ - 0.45), 0.08, aa) * 0.85 * step(rank, 1.5));
      float dash = smoothstep(0.0, 0.2, fract(s / 8.0) - 0.0) * smoothstep(0.52, 0.48, fract(s / 8.0));
      col = mix(col, rank < 0.5 ? paint : vec3(0.92, 0.80, 0.42), line(x, 0.08, aa) * dash * 0.9);
    } else if (rank < 4.5) {
      // Đường bê tông: khe co giãn 5 m.
      col = vec3(0.66, 0.64, 0.59) * (1.0 + worn * 0.2 + fine * 0.08) * mix(vec3(1.0), slab, 1.4);
      col *= 1.0 - 0.22 * line(fract(s / 5.0) * 5.0 - 2.5, 0.04, max(fwidth(s), 0.01));
    } else col = vec3(0.60, 0.50, 0.37) * (1.0 + worn * 0.3 + fine * 0.15) * mix(vec3(1.0), soil, 0.9);
    if (uSolid < 0.5) {
      float rough = rank > 2.5 ? (vnoise(vWorld.xy * 0.9) - 0.5) * 0.5 : 0.0;
      a *= smoothstep(half_ + 0.02, half_ - max(aa * 1.5, rank > 4.5 ? 0.7 : 0.15), abs(x) + rough);
    }
  }
  vec3 lit = sunlit(col, n, shade(vWorld + n * 0.15), skylight(vWorld + n * 0.4));
  gl_FragColor = vec4(haze(lit, vWorld), a);
}`;

export const FLORA_VERT = /* glsl */ `
${DEPTH_VERT}
${PROJECT}
attribute float aPart;
attribute vec4 aAt; // gốc, hạt
attribute vec4 aShape; // bán kính, cao, góc, đậm nhạt
uniform float uLift;
uniform float uClock;
varying vec3 vWorld;
varying vec3 vN;
varying vec3 vLeaf;
flat varying vec3 vKind; // phần, hạt, đậm nhạt
void main() {
  float c = cos(aShape.z), s = sin(aShape.z);
  vec3 l = vec3(position.xy * aShape.x, position.z * aShape.y);
  l.xy = vec2(l.x * c - l.y * s, l.x * s + l.y * c);
  // Gió: ngọn đưa nhiều hơn gốc, mỗi cây lệch nhịp.
  if (aPart < 2.5) l.xy += vec2(0.8, 0.5) * sin(uClock * 1.3 + aAt.w * 40.0 + aAt.x * 0.05) * position.z * position.z * 0.16;
  vWorld = aAt.xyz + l + vec3(0.0, 0.0, uLift - 0.1);
  vN = vec3(normal.x * c - normal.y * s, normal.x * s + normal.y * c, normal.z);
  vLeaf = position * vec3(aShape.x, aShape.x, aShape.y);
  vKind = vec3(aPart, aAt.w, aShape.w);
  gl_Position = PROJECT(vWorld);
}`;
export const FLORA_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${NOISE}
${SHADE}
varying vec3 vWorld;
varying vec3 vN;
varying vec3 vLeaf;
flat varying vec3 vKind;
void main() {
  vec3 v = normalize(uEye - vWorld);
  vec3 n = normalize(vN);
  float seed = vKind.y;
  vec3 col;
  float leafy = 0.0;
  if (vKind.x < 0.5 || (vKind.x > 1.5 && vKind.x < 2.5)) {
    leafy = 1.0;
    col = mix(vec3(0.19, 0.31, 0.11), vec3(0.42, 0.53, 0.19), clamp(vKind.z + (seed - 0.5) * 0.5, 0.0, 1.0));
    float px = length(fwidth(vLeaf));
    vec2 q = vLeaf.xy + vLeaf.z * vec2(0.7, 1.3);
    float f = clamp(1.4 - px / 0.45, 0.0, 1.0);
    float m = vnoise(q * 2.1 + seed * 50.0) * 0.55 + vnoise(q * 5.3) * 0.45;
    col *= 1.0 + (m - 0.5) * 1.15 * f;
    n = normalize(n + (vec3(m, vnoise(q * 2.1 + 9.0), 0.5) - 0.5) * 0.9 * f);
  } else col = vKind.x < 1.5 ? vec3(0.36, 0.29, 0.22) : vec3(0.64, 0.62, 0.58);
  if (leafy < 0.5 && dot(n, v) < 0.0) n = -n;
  float sh = shade(vWorld + n * 0.5);
  vec3 lit = sunlight(col, n, mix(sh, 1.0, leafy * 0.18));
  lit += col * vec3(0.9, 0.9, 0.4) * leafy * 0.22 * max(dot(-v, uSun), 0.0);
  lit *= mix(1.0, 0.66 + 0.40 * clamp(n.z * 0.5 + 0.5, 0.0, 1.0), leafy);
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

/** Lan can, trụ cầu, cột điện ở gần: mẫu Blender xếp nhiều bản, màu theo đỉnh. */
export const SOLID_VERT = /* glsl */ `
${DEPTH_VERT}
${PROJECT}
attribute vec4 aColor; // màu, độ bóng
attribute vec4 aAt; // gốc, góc
attribute vec4 aShape; // co giãn dài, ngang, cao; độ dốc theo chiều dài
uniform float uLift;
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  float c = cos(aAt.w), s = sin(aAt.w);
  vec3 l = position * aShape.xyz;
  l.z += l.x * aShape.w;
  vec3 n = normal / aShape.xyz;
  vWorld = aAt.xyz + vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z + uLift);
  vN = vec3(n.x * c - n.y * s, n.x * s + n.y * c, n.z);
  vCol = aColor;
  gl_Position = PROJECT(vWorld);
}`;
export const SOLID_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${NOISE}
${SHADE}
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  vec3 n = normalize(vN), v = normalize(uEye - vWorld);
  if (dot(n, v) < 0.0) n = -n;
  vec3 col = vCol.rgb * (0.92 + 0.12 * vnoise(vWorld.xy * 0.6 + vWorld.z));
  vec3 lit = sunlit(col, n, shade(vWorld + n * 0.15), skylight(vWorld + n * 0.4));
  lit += vec3(1.0, 0.94, 0.82) * vCol.a * pow(max(dot(reflect(-v, n), uSun), 0.0), 50.0) * 0.6;
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

/** Xe và xuồng cứu hộ: màu theo đỉnh, phóng to khi nhìn xa để còn thấy. */
export const MOVER_VERT = /* glsl */ `
${DEPTH_VERT}
attribute vec4 aColor; // màu, độ bóng
uniform vec4 uMover; // vị trí, góc
uniform float uLift;
uniform float uClock;
uniform float uAfloat;
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  float k = clamp(distance(uEye, uMover.xyz) / 420.0, 1.0, 26.0);
  float c = cos(uMover.w), s = sin(uMover.w);
  vec3 l = position * k;
  // Xuồng nhấp nhô theo sóng và nghiêng nhẹ hai bên.
  l.z += uAfloat * (sin(uClock * 2.1 + position.x * 0.4) * 0.10 + position.y * sin(uClock * 1.4) * 0.07) * k;
  vec3 rel = vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z);
  vWorld = uMover.xyz + rel + vec3(0.0, 0.0, uLift + 0.1);
  vCol = aColor;
  vN = vec3(normal.x * c - normal.y * s, normal.x * s + normal.y * c, normal.z);
  gl_Position = clipPull(vWorld);
}`;
export const MOVER_FRAG = /* glsl */ `
precision highp float;
${COMMON}
varying vec3 vWorld;
varying vec4 vCol;
varying vec3 vN;
void main() {
  vec3 n = normalize(vN), v = normalize(uEye - vWorld), r = reflect(-v, n);
  vec3 lit = vCol.rgb * (mix(vec3(0.44, 0.42, 0.39), vec3(0.56, 0.60, 0.66), n.z * 0.5 + 0.5) + vec3(0.62, 0.56, 0.46) * max(dot(n, uSun), 0.0));
  vec3 sky = mix(vec3(0.84, 0.85, 0.83), vec3(0.45, 0.58, 0.72), clamp(r.z, 0.0, 1.0));
  lit = mix(lit, sky, vCol.a * (0.14 + 0.6 * pow(1.0 - max(dot(n, v), 0.0), 3.0)));
  lit += vec3(1.0, 0.94, 0.82) * vCol.a * pow(max(dot(r, uSun), 0.0), 60.0);
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;
/** Vệt nước sau xuồng: chữ V tỏa dần. */
export const WAKE_VERT = /* glsl */ `
${DEPTH_VERT}
uniform vec4 uMover;
uniform float uLift;
varying vec2 vQ;
void main() {
  float k = clamp(distance(uEye, uMover.xyz) / 420.0, 1.0, 26.0);
  float c = cos(uMover.w), s = sin(uMover.w);
  vQ = position.xy;
  vec2 l = vec2(-2.0 - position.x * 26.0, position.y * (1.4 + position.x * 7.5)) * k;
  vec3 p = uMover.xyz + vec3(l.x * c - l.y * s, l.x * s + l.y * c, uLift + 0.12);
  gl_Position = clipPull(p);
}`;
export const WAKE_FRAG = /* glsl */ `
precision highp float;
uniform float uClock;
varying vec2 vQ;
void main() {
  float arm = smoothstep(0.30, 0.0, abs(abs(vQ.y) - 0.78));
  float foam = smoothstep(0.5, 0.0, abs(vQ.y)) * smoothstep(0.35, 0.0, vQ.x);
  float ripple = 0.65 + 0.35 * sin(vQ.x * 46.0 - uClock * 7.0); // gợn trôi lùi ra xa xuồng
  float inner = smoothstep(0.14, 0.0, abs(abs(vQ.y) - 0.40)) * smoothstep(0.75, 0.1, vQ.x) * (0.55 + 0.45 * sin(vQ.x * 80.0 - uClock * 11.0));
  // Bọt khuấy ngay sau máy: hạt nhỏ đổi liên tục.
  vec2 cell = vec2(vQ.x * 90.0 - uClock * 14.0, vQ.y * 14.0);
  float grain = fract(sin(dot(floor(cell), vec2(127.1, 311.7))) * 43758.5453);
  float churn = smoothstep(0.55, 0.1, abs(vQ.y)) * smoothstep(0.55, 0.0, vQ.x) * (0.35 + 0.65 * grain);
  float white = max(max(arm * ripple, inner * 0.6), max(foam * 0.8, churn));
  gl_FragColor = vec4(0.95, 0.94, 0.90, white * pow(1.0 - vQ.x, 1.6) * 0.8);
}`;
