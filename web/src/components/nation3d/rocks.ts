/**
 * Gờ đá trên vách và tảng đá dưới chân vách, chỉ ở gần: ba mẫu Blender (data/tools/blender_da_3d.py) xếp nhiều bản. Card tự đọc mặt đất
 * đang vẽ: chỗ dốc đứng thành gờ đá ngả theo vách, chỗ thoải ngay dưới vách cao thành tảng lăn, chỗ khác thu về không. Đây là minh họa.
 */
import { BufferAttribute, type BufferGeometry } from "three";
import { PROJECT } from "../province3d/detail-shaders";
import { COMMON, DEPTH_VERT } from "../province3d/shaders";
import { SHADE } from "../province3d/shade";
import { NOISE, SLOPE_GLSL, STONE_GLSL } from "./slope-layer";

export const ROCK_KINDS = 3;
/** Ngoài khoảng này (m) đá thu nhỏ dần rồi mất hẳn, vân đá trên sườn lo phần còn lại. */
export const ROCK_M = [650, 950] as const;

export const ROCK_VERT = /* glsl */ `
${DEPTH_VERT}
${PROJECT}
${SLOPE_GLSL}
attribute vec4 aAt; // gốc, hạt ngẫu nhiên
attribute float aDim;
varying vec3 vWorld;
varying vec3 vN;
varying float vDim;
void main() {
  vec3 root = vec3(aAt.xy, groundAt(aAt.xy, aAt.z));
  vec3 g = slopeNormal(root.xy, root.z, 7.0);
  float flatLen = max(length(g.xy), 0.001), r1 = fract(aAt.w * 17.3), r2 = fract(aAt.w * 53.9), r3 = fract(aAt.w * 91.7);
  vec2 h = g.xy / flatLen;
  // Trên vách chỉ một phần ba số chỗ có gờ: dày hơn thì thành lấm tấm.
  float wall = smoothstep(0.78, 0.66, g.z) * step(0.66, fract(aAt.w * 71.3));
  float over = groundAt(root.xy - h * 24.0, root.z) - root.z;
  float foot = step(g.z, 0.985) * smoothstep(0.78, 0.86, g.z) * smoothstep(14.0, 22.0, over) * step(0.35, r2);
  bool up = wall > foot;
  float size = (up ? wall * (3.0 + 6.5 * r1 * r1) : foot * (0.7 + 2.3 * r1 * r1)) * smoothstep(${ROCK_M[1]}.0, ${ROCK_M[0]}.0, distance(root, uEye));
  if (size < 0.25) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    return;
  }
  vec3 k = size * (up ? vec3(0.62, 0.8 + 0.9 * r2, 0.7 + 0.7 * r3) : vec3(1.0, 0.8 + 0.4 * r2, 0.75));
  float a = atan(h.y, h.x) + (up ? (r3 - 0.5) * 0.9 : r3 * 6.28), c = cos(a), s = sin(a);
  vec3 l = position * k, n = normal / k;
  if (up) {
    // Xoay nghiêng trên mặt vách và cắm sâu quá nửa: chỉ còn gờ nhô ra, viền không tròn như viên cuội.
    float t = (fract(aAt.w * 37.1) - 0.5) * 2.2, ct = cos(t), st = sin(t);
    l.yz = vec2(l.y * ct - l.z * st, l.y * st + l.z * ct);
    n.yz = vec2(n.y * ct - n.z * st, n.y * st + n.z * ct);
    l.x -= k.x * 0.42;
  }
  vWorld = root + vec3(l.x * c - l.y * s, l.x * s + l.y * c, l.z + (up ? 0.0 : size * 0.2));
  vN = vec3(n.x * c - n.y * s, n.x * s + n.y * c, n.z);
  if (up) {
    // Ngả theo mặt vách: càng lên cao càng lùi vào trong.
    float back = min(g.z / flatLen, 1.2);
    vWorld.xy -= h * l.z * back;
    vN.z += dot(vN.xy, h) * back;
  }
  vDim = up ? mix(1.0, aDim, 0.5) : aDim;
  gl_Position = PROJECT(vWorld);
}`;

export const ROCK_FRAG = /* glsl */ `
precision highp float;
precision highp sampler2DArray;
${COMMON}
${NOISE}
${SHADE}
${SLOPE_GLSL}
${STONE_GLSL}
varying vec3 vWorld;
varying vec3 vN;
varying float vDim;
void main() {
  vec3 n = normalize(vN);
  if (dot(n, uEye - vWorld) < 0.0) n = -n;
  vec3 w = axes(n);
  float px = length(fwidth(vWorld)), f2 = clamp(1.5 - px / 2.6, 0.0, 1.0);
  vec4 tone = texture2D(uTone, toneUv(vWorld.xy));
  vec3 col = stoneAt(vWorld, w, mix(tone.rgb, wildTone(vWorld.z), max(badPhoto(tone), 1.0 - toneOn(vWorld.xy))), 1.0, f2);
  // Rêu, cỏ bám mặt trên.
  col = mix(col, leafTone(vWorld.xy, vWorld.z) * 1.05, smoothstep(0.55, 0.95, n.z + (vnoise(vWorld.xy * 0.9) - 0.5) * 0.7) * 0.6);
  vec3 m = bend(n, three(uRockN, vWorld, 11.0, 0.0, w), w, 0.7 * f2);
  vec3 lit = sunlit(col, m, shade(vWorld + n * 0.4), 1.1 * vDim);
  lit = max(lit, col * (0.66 + 0.10 * m.z) * mix(0.6, 1.0, vDim));
  gl_FragColor = vec4(haze(lit, vWorld), 1.0);
}`;

/** Đọc tang-da.bin: mỗi mẫu [số đỉnh, số chỉ số, đỉnh i16 x 8, chỉ số u16, đệm tròn 4 byte]. */
export function parseRocks(buf: ArrayBuffer): Record<"position" | "normal" | "aDim" | "index", BufferAttribute>[] {
  const out = [];
  for (let at = 0; at < buf.byteLength; ) {
    const [nv, ni] = new Uint32Array(buf, at, 2);
    const v = new Int16Array(buf, at + 8, nv * 8);
    const [pos, nor, dim] = [new Float32Array(nv * 3), new Float32Array(nv * 3), new Float32Array(nv)];
    for (let i = 0; i < nv; i++) {
      for (let k = 0; k < 3; k++) {
        pos[i * 3 + k] = v[i * 8 + k] / 30000;
        nor[i * 3 + k] = v[i * 8 + 3 + k] / 32767;
      }
      dim[i] = v[i * 8 + 6] / 32767;
    }
    const index = new BufferAttribute(new Uint16Array(buf.slice(at + 8 + nv * 16, at + 8 + nv * 16 + ni * 2)), 1);
    out.push({ position: new BufferAttribute(pos, 3), normal: new BufferAttribute(nor, 3), aDim: new BufferAttribute(dim, 1), index });
    at += Math.ceil((8 + nv * 16 + ni * 2) / 4) * 4;
  }
  return out;
}

const frac = (v: number) => v - Math.floor(v);
/** Chỗ đặt đá trong một ô nhỏ: lưới 24 m có xê dịch, chỉ nơi sườn dốc hoặc ngay dưới sườn dốc. Trả về x, y, z, hạt nối tiếp. */
export function rockSpots(cx: number, cy: number, left: number, top: number, cell: number, zAt: (x: number, y: number) => number, isFree: (x: number, y: number, r: number) => boolean): Float32Array {
  const out: number[] = [];
  const n = Math.max(Math.round(cell / 24), 1);
  const fall = (x: number, y: number) => [(zAt(x - 12, y) - zAt(x + 12, y)) / 24, (zAt(x, y - 12) - zAt(x, y + 12)) / 24];
  for (let j = 0; j < n; j++)
    for (let i = 0; i < n; i++) {
      const seed = frac(Math.sin((cx * n + i) * 12.9898 + (cy * n + j) * 78.233) * 43758.5453);
      const [x, y] = [left + ((i + frac(seed * 31.7)) / n) * cell, top - ((j + frac(seed * 71.3)) / n) * cell];
      const [gx, gy] = fall(x, y);
      const steep = Math.hypot(gx, gy);
      if (steep < 0.08) continue;
      const [ux, uy] = fall(x - (gx / steep) * 26, y - (gy / steep) * 26);
      if (Math.max(steep, Math.hypot(ux, uy)) > 0.55 && isFree(x, y, 4)) out.push(x, y, zAt(x, y), seed);
    }
  return new Float32Array(out);
}

export const applyRock = (g: BufferGeometry, t: ReturnType<typeof parseRocks>[number]) => {
  for (const name of ["position", "normal", "aDim"] as const) g.setAttribute(name, t[name]);
  g.setIndex(t.index);
};
