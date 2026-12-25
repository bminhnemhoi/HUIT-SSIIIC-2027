/**
 * Tấm màu và loại đất quanh chỗ nhìn, cuộn theo ô z14. Cây gần, cây xa và sườn núi cùng đọc tấm này nên luôn cùng màu với nhau
 * và với ảnh vệ tinh tại chỗ. Điểm ảnh đen (bóng núi, thiếu ảnh) và điểm mây không tính; chỗ không còn điểm nào dùng được thì
 * shader lùi về màu rừng theo vùng và độ cao. Ảnh chỉ đọc để hiển thị, không lưu lại.
 */
import type { PMTiles } from "pmtiles";
import { DataTexture, LinearFilter, RepeatWrapping, Vector2, Vector4, type IUniform, type WebGLRenderer } from "three";
import type { Frame } from "./ground-map";
import { LAND } from "./near-tiles";
import { onLimestone } from "./sharp-dem";
import { HOUSE_Z } from "./tiles";

const N = 2 ** HOUSE_Z;
/** Tấm cuộn 16 × 16 ô z14, mỗi ô 64 điểm (khoảng 37 m một điểm). */
const SPAN = 16;
export const TEXEL = 64;
const SIDE = SPAN * TEXEL;
/** Quá mức này (tính theo ô) không còn cây hay sườn nào cần màu. */
const REACH = 6.6;
const LOADING = 6;
/** Chỉ chép các mảnh 64 × 64 vừa đổi, nhiều nhất từng này mảnh một lượt; gom lượt vì lần nào card cũng phải đổi bản tấm đang dùng. */
const PIECES = 16;
const FLUSH_MS = 260;
/** Ô mới hiện màu dần trong chừng này (ms). */
const FADE_MS = 900;

/** Điểm ảnh dùng được: không đen, không phải mây hay sương trắng đục. */
export const usable = (r: number, g: number, b: number) => {
  const [hi, lo] = [Math.max(r, g, b), Math.min(r, g, b)];
  return r * 0.3 + g * 0.59 + b * 0.11 > 26 && !(lo > 150 && hi - lo < 34);
};

/** Ảnh 256 × 256 thành `TEXEL` × `TEXEL` điểm: màu trung bình của điểm dùng được, và phần điểm dùng được (0–255). */
export function toneOf(px: ArrayLike<number>): Uint8Array {
  const k = 256 / TEXEL;
  const out = new Uint8Array(TEXEL * TEXEL * 4);
  const all = [0, 0, 0, 0];
  for (let j = 0; j < TEXEL; j++)
    for (let i = 0; i < TEXEL; i++) {
      const s = [0, 0, 0, 0];
      for (let y = j * k; y < (j + 1) * k; y++)
        for (let x = i * k; x < (i + 1) * k; x++) {
          const q = (y * 256 + x) * 4;
          if (!usable(px[q], px[q + 1], px[q + 2])) continue;
          for (let c = 0; c < 3; c++) s[c] += px[q + c];
          s[3]++;
        }
      const o = (j * TEXEL + i) * 4;
      if (s[3]) for (let c = 0; c < 3; c++) out[o + c] = s[c] / s[3];
      out[o + 3] = (s[3] / (k * k)) * 255;
      for (let c = 0; c < 4; c++) all[c] += s[c];
    }
  // Điểm trống nhận màu chung của ô, để nội suy ở mép không kéo về đen.
  if (all[3]) for (let o = 0; o < out.length; o += 4) if (!out[o + 3]) for (let c = 0; c < 3; c++) out[o + c] = all[c] / all[3];
  return out;
}

/** Ô không có số liệu mặt đất mà ảnh quá nửa là biển (`tone` của `toneOf`): coi cả ô là nước, đảo nhỏ trong đó giữ nguyên ảnh. Núi ngoài biên giới cũng thiếu số liệu nhưng không phải biển. */
export function seaOf(tone: ArrayLike<number>): Uint8Array | null {
  let sea = 0;
  for (let o = 0; o < tone.length; o += 4) if (tone[o] < tone[o + 1] * 0.62) sea++;
  return sea > tone.length / 8 ? new Uint8Array(tone.length).map((_, i) => (i % 4 === 3 ? 255 : 0)) : null;
}

/** Loại đất 256 × 256 thành phần ruộng, xây dựng, rừng, nước của từng điểm (0–255). */
export function landOf(px: ArrayLike<number>): Uint8Array {
  const k = 256 / TEXEL;
  const out = new Uint8Array(TEXEL * TEXEL * 4);
  const slot: Record<number, number> = { [LAND.field]: 0, [LAND.built]: 1, [LAND.tree]: 2, [LAND.mangrove]: 2, [LAND.water]: 3 };
  const add = 255 / (k * k);
  const sum = new Float32Array(out.length);
  for (let y = 0; y < 256; y++)
    for (let x = 0; x < 256; x++) {
      const c = slot[px[(y * 256 + x) * 4]];
      if (c !== undefined) sum[(Math.floor(y / k) * TEXEL + Math.floor(x / k)) * 4 + c] += add;
    }
  out.set(sum);
  return out;
}

export const TONE_GLSL = /* glsl */ `
uniform sampler2D uTone; // màu ảnh tại chỗ, phần dùng được
uniform sampler2D uLand; // ruộng, xây dựng, rừng, nước
uniform sampler2D uToneOn; // theo ô: đã có màu (mở dần), núi đá vôi
uniform vec4 uToneAt; // gốc theo ô, số ô trên một mét, vĩ độ
vec2 toneUv(vec2 p) { return (uToneAt.xy + vec2(p.x, -p.y) * uToneAt.z) / ${SPAN}.0; }
float toneOn(vec2 p) { return smoothstep(0.1, 0.9, textureLod(uToneOn, toneUv(p), 0.0).r); }
// Màu rừng khi ảnh không dùng được: Nam sáng hơn, càng lên cao càng sẫm và ngả lam.
vec3 wildTone(float z) {
  vec3 low = mix(vec3(0.240, 0.318, 0.165), vec3(0.215, 0.300, 0.172), smoothstep(12.0, 20.0, uToneAt.w));
  return mix(low, vec3(0.200, 0.272, 0.172), smoothstep(700.0, 2300.0, z));
}
// Ảnh chụp qua hơi nước: rừng ngả xanh lam, hoặc sương mỏng làm nền nhạt và xám. Đất trống ngả nâu thì không tính, sát mép nước cũng không: sắc lam ở đó là của biển.
float blueCast(vec4 tone, vec4 land) {
  float pale = (tone.g - min(tone.r, tone.b)) / max(tone.g, 0.01), l = dot(tone.rgb, vec3(0.30, 0.59, 0.11));
  return max(smoothstep(0.70, 0.86, tone.b / max(tone.g, 0.01)), smoothstep(0.28, 0.38, l) * smoothstep(0.44, 0.30, pale)) * smoothstep(-0.01, 0.01, tone.g - tone.r) * smoothstep(0.25, 0.02, land.a);
}
// Sáng tối của cả sườn núi; climb: đất cao lên bao nhiêu khi đi về phía mặt trời. Nền rừng và cây xa dùng chung nên sống núi, khe núi vẫn rõ.
float reliefOf(float climb) { return clamp(1.0 - climb * 0.55, 0.64, 1.14); }
vec3 leafTone(vec2 p, float z) {
  vec4 t = textureLod(uTone, toneUv(p), 0.0);
  vec3 wild = wildTone(z);
  vec3 c = mix(wild, t.rgb, smoothstep(0.15, 0.6, t.a) * toneOn(p));
  float l = dot(c, vec3(0.30, 0.59, 0.11)), w = dot(wild, vec3(0.30, 0.59, 0.11));
  float to = clamp(l, w * 1.06, w * 1.36);
  // Đất trống, ruộng chín quanh cây không được nhuộm vàng tán lá: giữ sáng tối của ảnh, sắc thì kéo về xanh rừng.
  float green = smoothstep(-0.02, 0.05, c.g - max(c.r, c.b));
  vec3 leaf = mix(wild * (to / w), c * (to / max(l, 0.01)), 0.25 + 0.4 * green);
  // Giữ trong khoảng sắc của rừng thật: không ngả vàng chanh, không xanh gắt.
  return vec3(clamp(leaf.r, leaf.g * 0.66, leaf.g * 0.76), leaf.g, clamp(leaf.b, leaf.g * 0.48, leaf.g * 0.58));
}
`;

type Slot = { key: string; state: "none" | "loading" | "ready" | "failed"; retryAt: number };

export function createToneMap(url: ((z: number, x: number, y: number) => string) | undefined, surface: PMTiles, pixels: (b: Blob) => Promise<Uint8ClampedArray>, repaint: () => void) {
  const [tone, land] = [0, 1];
  const tex = [tone, land].map(() => {
    const t = new DataTexture(new Uint8Array(SIDE * SIDE * 4), SIDE, SIDE);
    t.wrapS = t.wrapT = RepeatWrapping;
    t.magFilter = t.minFilter = LinearFilter;
    t.needsUpdate = true;
    return t;
  });
  const on = new Uint8Array(SPAN * SPAN * 4);
  const onTex = new DataTexture(on, SPAN, SPAN);
  onTex.wrapS = onTex.wrapT = RepeatWrapping;
  onTex.magFilter = onTex.minFilter = LinearFilter;
  onTex.needsUpdate = true;
  let ticked = 0;
  /** Mở dần các ô đã có màu; ô không tải được ảnh cũng mở, shader tự dùng màu rừng. Ô vừa đổi chủ tắt ngay. Trả về true khi còn ô đang mở. */
  const fade = (now: number) => {
    const step = Math.max(Math.round((Math.min(now - ticked, 100) / FADE_MS) * 255), 1);
    ticked = now;
    let [busy, touched] = [false, false];
    slots.forEach((s, i) => {
      const known = s.state === "ready" || s.state === "failed";
      const want = !known ? 0 : waiting.length ? on[i * 4] : 255;
      const next = want < on[i * 4] ? want : Math.min(on[i * 4] + step, want);
      if (next !== on[i * 4]) [on[i * 4], touched] = [next, true];
      if (known && next < 255) busy = true;
    });
    if (touched) onTex.needsUpdate = true;
    return busy;
  };
  const slots = Array.from({ length: SPAN * SPAN }, (): Slot => ({ key: "", state: "none", retryAt: 0 }));
  const abort = new AbortController();
  let [loading, flushed] = [0, 0];
  const waiting: { data: Uint8Array; to: number; at: Vector2 }[] = [];
  const piece = new DataTexture(new Uint8Array(TEXEL * TEXEL * 4), TEXEL, TEXEL);
  let near = { x: NaN, y: NaN };

  const put = (x: number, y: number, data: Uint8Array | null, to: number) => void waiting.push({ data: data ?? new Uint8Array(TEXEL * TEXEL * 4), to, at: new Vector2((x % SPAN) * TEXEL, (y % SPAN) * TEXEL) });
  const load = async (s: Slot, x: number, y: number) => {
    const key = `${x}/${y}`;
    // Tải lại ảnh cho chính ô này thì giữ nguyên hình đang hiện.
    Object.assign(s, s.key === key ? { retryAt: Infinity } : { key, state: "loading" });
    loading++;
    try {
      const [photo, surf, lime] = await Promise.all([
        url ? fetch(url(HOUSE_Z, x, y), { signal: abort.signal, priority: "low" }).then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status))))).then(pixels).catch(() => null) : null,
        surface.getZxy(HOUSE_Z, x, y, abort.signal).then((r) => (r ? pixels(new Blob([r.data], { type: "image/png" })) : null)).catch(() => null),
        onLimestone(x, y),
      ]);
      if (s.key !== key || abort.signal.aborted) return;
      on[((y % SPAN) * SPAN + (x % SPAN)) * 4 + 1] = lime ? 255 : 0;
      // Thiếu dữ liệu thì ghi trống: chỗ này vừa thuộc về một ô cách đây gần 40 km.
      const shade = photo && toneOf(photo);
      put(x, y, shade, tone);
      put(x, y, surf ? landOf(surf) : shade && seaOf(shade), land);
      Object.assign(s, { state: photo || !url ? "ready" : "failed", retryAt: performance.now() + 15000 });
    } finally {
      loading--;
      repaint();
    }
  };

  return {
    uniforms: { uTone: { value: tex[0] }, uLand: { value: tex[1] }, uToneOn: { value: onTex } } as Record<string, IUniform>,
    /** Xin các ô quanh `c` (Mercator 0–1), gần trước. */
    update(renderer: WebGLRenderer, c: { x: number; y: number }) {
      const [cx, cy] = [c.x * N, c.y * N];
      const now = performance.now();
      const due = waiting.length > 0 && now - flushed > FLUSH_MS;
      if (due) flushed = now;
      for (const w of due ? waiting.splice(0, PIECES) : []) {
        piece.image.data = w.data;
        renderer.copyTextureToTexture(piece, tex[w.to], null, w.at);
      }
      if (waiting.length) repaint();
      if (fade(now)) repaint();
      if (loading >= LOADING) return;
      near = { x: Math.floor(cx), y: Math.floor(cy) };
      const list: { x: number; y: number; d: number }[] = [];
      for (let y = Math.floor(cy - REACH); y <= cy + REACH; y++)
        for (let x = Math.floor(cx - REACH); x <= cx + REACH; x++) {
          const s = slots[(y % SPAN) * SPAN + (x % SPAN)];
          const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
          if (d < REACH && (s.key !== `${x}/${y}` || (s.state === "failed" && now > s.retryAt)) && (s.state !== "loading" || s.key !== `${x}/${y}`)) list.push({ x, y, d });
        }
      list.sort((a, b) => a.d - b.d);
      for (const { x, y } of list.slice(0, LOADING - loading)) void load(slots[(y % SPAN) * SPAN + (x % SPAN)], x, y);
    },
    /** Gốc của hệ mét `f` theo ô của tấm. */
    place(at: Vector4, f: Frame) {
      const lat = (Math.atan(Math.sinh(Math.PI * (1 - 2 * f.y))) * 180) / Math.PI;
      at.set((f.x * N) % SPAN, (f.y * N) % SPAN, f.unit * N, lat);
    },
    stats: () => ({ loading, at: near, ready: slots.filter((s) => s.state === "ready").length }),
    dispose() {
      abort.abort();
      for (const t of [...tex, onTex, piece]) t.dispose();
    },
  };
}
export type ToneMap = ReturnType<typeof createToneMap>;
