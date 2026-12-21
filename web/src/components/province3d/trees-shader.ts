/**
 * Cây: mỗi cây một tấm ảnh quay về phía mắt, trộn ba góc chụp gần nhất trong 64 góc nên đi vòng quanh vẫn thấy đúng dáng.
 * Tấm ảnh kèm pháp tuyến nên bắt nắng theo cảnh; lượt dựng bóng thì tấm quay về phía mặt trời.
 */
import { SPECIES } from "./materials";
import { COMMON, DEPTH_VERT } from "./shaders";
import { SHADE } from "./shade";
import { NEAR, PROJECT } from "./detail-shaders";

const f = (n: number) => n.toFixed(4);
const table = `
const vec4 KIND[4] = vec4[4](${SPECIES.map((s) => `vec4(${s.ctr.map(f).join(", ")}, ${f(s.rad)})`).join(", ")});
const vec2 BODY[4] = vec2[4](${SPECIES.map((s) => `vec2(${f(s.high)}, ${f(s.half)})`).join(", ")});
`;

export const TREE_VERT = /* glsl */ `
${DEPTH_VERT}
${NEAR}
${PROJECT}
${table}
attribute vec4 aAt; // gốc, loài + hạt
attribute vec4 aShape; // bán kính, cao, góc, đậm nhạt
uniform float uLift;
uniform float uClock;
uniform vec3 uCastDir;
uniform sampler2D uDepth;
uniform vec4 uBox; // góc tây bắc, 1 / bề rộng, 1 / bề cao của khung độ sâu
varying vec3 vWorld;
varying vec2 vOff;
varying vec2 vA;
varying vec2 vB;
varying vec2 vC;
flat varying vec2 fA;
flat varying vec2 fB;
flat varying vec2 fC;
flat varying vec3 vW;
flat varying vec3 vR;
flat varying vec3 vT;
flat varying vec3 vD;
flat varying vec3 vKind; // hạt, đậm nhạt, bán kính thật
vec3 axisR(vec3 d) { return normalize(cross(vec3(0.0, 0.0, 1.0), d)); }
vec3 frameDir(vec2 g) {
  vec2 q = g / 7.0 * 2.0 - 1.0;
  vec2 p = vec2(q.x + q.y, q.x - q.y) * 0.5;
  return normalize(vec3(p, max(1.0 - abs(p.x) - abs(p.y), 0.0)));
}
vec2 frameUv(vec2 g, vec3 off) {
  vec3 d = frameDir(g);
  vec3 r = axisR(d);
  return vec2(dot(off, r), -dot(off, cross(d, r))) * 0.5 + 0.5;
}
void main() {
  int k = int(aAt.w);
  float seed = fract(aAt.w);
  vec3 ctr = KIND[k].xyz;
  float rad = KIND[k].w;
  float sz = aShape.y / BODY[k].x;
  float sx = clamp(aShape.x / BODY[k].y, sz * 0.75, sz * 1.45);
  vec3 S = vec3(sx, sx, sz);
  float c = cos(aShape.z), s = sin(aShape.z);
  mat3 rot = mat3(c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0);
  vec3 base = aAt.xyz + vec3(0.0, 0.0, uLift - 0.1);
#ifdef SHADOW_PASS
  vec3 d = normalize((uCastDir * rot) / S);
#else
  vec3 d = normalize(((uEye - base) * rot) / S - ctr);
#endif
  if (length(d.xy) < 0.02) d = normalize(d + vec3(0.03, 0.0, 0.0));
  vec3 r = axisR(d), t = cross(d, r);
  vec3 off = r * position.x + t * position.y;
  vec3 l = ctr + off * rad;
  vWorld = base + rot * (S * l);
  float high = clamp(l.z / BODY[k].x, 0.0, 1.0);
  vWorld.xy += vec2(0.8, 0.5) * sin(uClock * 1.2 + seed * 40.0 + aAt.x * 0.05) * high * high * 0.11;
  vec3 q = vec3(d.xy, max(d.z, 0.0));
  q /= abs(q.x) + abs(q.y) + q.z;
  vec2 g = clamp((vec2(q.x + q.y, q.x - q.y) * 0.5 + 0.5) * 7.0, 0.0, 6.9999);
  vec2 b = floor(g), e = g - b;
  fA = b;
  fB = b + 1.0;
  fC = b + (e.x > e.y ? vec2(1.0, 0.0) : vec2(0.0, 1.0));
  vec3 w = vec3(1.0 - max(e.x, e.y), min(e.x, e.y), abs(e.x - e.y));
  w *= w;
  vW = w / (w.x + w.y + w.z);
  vA = frameUv(fA, off);
  vB = frameUv(fB, off);
  vC = frameUv(fC, off);
  vec2 page = vec2(float(k % 2), float(k / 2)) * 8.0;
  fA += page;
  fB += page;
  fC += page;
  vOff = position.xy;
  vR = rot * r;
  vT = rot * t;
  vD = rot * d;
  vKind = vec3(seed, aShape.w, rad * sx);
  gl_Position = PROJECT(vWorld);
  // Bụi thấp chìm dưới nước thì không vẽ, để ngọn không lởm chởm trên mặt lũ.
  float wet = atTime(textureLod(uDepth, vec2(aAt.x - uBox.x, uBox.y - aAt.y) * uBox.zw, 0.0).rgb * 5.1);
  if (wet > 0.04 && wet + uRise > aShape.y * 0.45) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#ifndef SHADOW_PASS
  if (seed * 0.98 + 0.01 > nearness(aAt.xy)) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
#endif
}`;

const SAMPLE = /* glsl */ `
uniform sampler2D uTree;
uniform sampler2D uTreeN;
varying vec2 vOff;
varying vec2 vA;
varying vec2 vB;
varying vec2 vC;
flat varying vec2 fA;
flat varying vec2 fB;
flat varying vec2 fC;
flat varying vec3 vW;
float lod;
vec2 cellUv(vec2 frame, vec2 uv) { return (frame + clamp(uv, 0.03, 0.97)) / 16.0; }
vec3 three(sampler2D map) {
  return textureLod(map, cellUv(fA, vA), lod).rgb * vW.x + textureLod(map, cellUv(fB, vB), lod).rgb * vW.y + textureLod(map, cellUv(fC, vC), lod).rgb * vW.z;
}
void measure() { lod = clamp(log2(max(length(dFdx(vOff)), length(dFdy(vOff))) * 128.0) - 0.35, 0.0, 4.5); }
`;

export const TREE_CAST_FRAG = /* glsl */ `
precision highp float;
${SAMPLE}
void main() {
  measure();
  if (three(uTreeN).g < 0.42) discard;
  gl_FragColor = vec4(1.0);
}`;

export const TREE_FRAG = /* glsl */ `
precision highp float;
${COMMON}
${SHADE}
${SAMPLE}
varying vec3 vWorld;
flat varying vec3 vR;
flat varying vec3 vT;
flat varying vec3 vD;
flat varying vec3 vKind;
void main() {
  measure();
  vec3 e = three(uTreeN);
  // Thu nhỏ thì tán bị loãng: bù lại để cây xa không trụi lá.
  float a = e.g * (1.0 + lod * 0.22);
  a = (a - 0.42) / max(fwidth(a), 0.02) + 0.5;
  if (a < 0.06) discard;
  vec2 q = e.rb * 2.0 - 1.0;
  vec3 view = vec3(q, sqrt(max(1.0 - dot(q, q), 0.05)));
  // Khối tán tròn cho sắc sáng tối lớn, pháp tuyến lá cho chi tiết nhỏ.
  float bulge = sqrt(max(1.0 - dot(vOff, vOff) * 1.9, 0.0));
  vec3 big = normalize(vec3(vOff * 1.3, bulge * 0.9 + 0.12));
  vec3 m = normalize(mix(big, view, 0.45));
  vec3 n = normalize(vR * m.x + vT * m.y + vD * m.z);
  vec3 col = three(uTree);
  float lum = dot(col, vec3(0.30, 0.59, 0.11));
  float leaf = smoothstep(-0.02, 0.05, col.g - max(col.r * 0.98, col.b));
  vec3 fresh = mix(vec3(0.74, 0.88, 0.66), vec3(0.98, 0.94, 0.64), fract(vKind.x * 7.3));
  col = mix(col, mix(vec3(lum), col, 0.74) * fresh * mix(0.82, 1.12, vKind.y), leaf);
  vec3 p = vWorld + vD * bulge * vKind.z * 0.42;
  float sh = shade(p + n * 0.3);
  vec3 lit = sunlit(col, n, sh, 0.62 + 0.38 * clamp(vOff.y * 1.4 + 0.75, 0.0, 1.0));
  // Nắng xuyên lá khi nhìn ngược sáng.
  lit += col * vec3(1.0, 0.95, 0.35) * leaf * 0.28 * pow(max(dot(-vD, uSun), 0.0), 2.0) * sh;
  gl_FragColor = vec4(haze(lit, vWorld), clamp(a, 0.0, 1.0));
}`;
