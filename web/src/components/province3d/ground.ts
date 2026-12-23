/**
 * Mặt đất nhìn gần của phường Đông Hòa. Tách khỏi GROUND_FRAG vì bản đồ cả nước vá thẳng vào chuỗi đó.
 *
 * Loại đất lấy từ ảnh vệ tinh; chỗ nào chưa có ảnh nét (thiếu khóa, mất mạng) thì dùng ảnh 10 m lưu sẵn, nên cỏ và đất không
 * biến mất. Bùn ướt nằm theo bản đồ độ sâu: dọc mép nước đang có, và chỗ đã ngập ở mốc trước mà nay khô. Vị trí là dữ liệu, còn
 * hình dáng cỏ, sỏi, bùn là minh họa. Vật liệu Poly Haven (CC0), dựng bằng data/tools/build_mat_dat_3d.py.
 */
import { DataArrayTexture, DataTexture, LinearFilter, LinearMipmapLinearFilter, RedFormat, RepeatWrapping, RGBAFormat, Texture, Vector4, type IUniform } from "three";
import { DATA_URL, toLocal, type World3D } from "./data";
import { NEAR } from "./detail-shaders";
import { paddyGlsl } from "./ground-paddy";
import { PATH_GLSL, buildPathsInSlices, pathTextures } from "./ground-path";
import { SHADE } from "./shade";
import { COMMON } from "./shaders";

/** Thứ tự hàng trong mat-dat.webp, khớp LAYERS của build_mat_dat_3d.py. */
export const LAND = { grass: 0, packed: 1, soil: 2, silt: 3, rice: 4 } as const;
const LAYERS = 5;
const SIDE = 512;
/** Ảnh nền thu còn một nửa: vẫn hơn độ nét 10 m của nguồn, mà chỉ tốn 16 MB bộ nhớ đồ họa. */
const BASE_SCALE = 0.5;

const layer = (n: number) => n.toFixed(1);

export const WARD_GROUND_FRAG = /* glsl */ `
precision highp float;
precision highp sampler2DArray;
${COMMON}
${NEAR}
${SHADE}
uniform sampler2DArray uLand; // pháp tuyến x, y; độ sáng; độ phủ
uniform sampler2D uBase;
uniform vec4 uBaseBox; // góc tây bắc, 1 / bề rộng, 1 / bề cao
uniform float uBaseOn;
uniform sampler2D uSea;
uniform vec3 uSeaBox;
uniform sampler2D uDepth;
uniform vec4 uBox;
uniform float uTime;
uniform float uRise;
uniform float uFlood;
uniform float uWaterAlpha;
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
const mat2 TURN = mat2(0.829, 0.559, -0.559, 0.829);
vec4 photoAt(sampler2D map, sampler2D mask, vec2 tile, vec2 at, float radius, float bias) {
  float inside = smoothstep(radius - 0.75, radius - 1.75, length(tile - at));
  return vec4(texture2D(map, tile / 16.0, bias).rgb, inside * texture2D(mask, (floor(tile) + 0.5) / 16.0).r);
}
// Mỗi vật liệu có hai cách trải (cỡ và hướng khác nhau) chia vùng theo nhiễu. Ranh hẹp nên phần lớn điểm chỉ đọc một lần.
vec4 land(vec2 q, vec2 dx, vec2 dy, float size, float l, float pick) {
  vec4 a = vec4(0.0), b = vec4(0.0);
  if (pick < 0.99) {
    a = textureGrad(uLand, vec3(q / size, l), dx / size, dy / size);
    a.xy = a.xy * 2.0 - 1.0;
  }
  if (pick > 0.01) {
    float s = size * 1.37;
    b = textureGrad(uLand, vec3(TURN * q / s + 0.37, l), TURN * dx / s, TURN * dy / s);
    b.xy = (b.xy * 2.0 - 1.0) * TURN;
  }
  return mix(a, b, pick);
}
${paddyGlsl(layer(LAND.rice))}
${PATH_GLSL}
float dayAt(vec3 d) { return uTime < 1.0 ? mix(d.x, d.y, uTime) : mix(d.y, d.z, uTime - 1.0); }
void main() {
  vec2 q = vWorld.xy;
  vec2 dx = dFdx(q), dy = dFdy(q);
  float px = length(abs(dx) + abs(dy));
  // Khung vẽ đã dày hơn điểm ảnh màn hình, nên đọc mức ảnh nét hơn một chút: hạt sỏi, lá cỏ không bị nhòe khi nhìn xiên.
  dx *= 0.68;
  dy *= 0.68;
  vec2 seaUv = vec2(q.x - uSeaBox.x, uSeaBox.y - q.y) * uSeaBox.z;
  vec2 dryUv = vec2(q.x - uBox.x, uBox.y - q.y) * uBox.zw;
  float near = nearness(q);
  if (near < 0.004 || textureLod(uSea, seaUv, 1.6).r > 0.10 || textureLod(uSea, seaUv, 0.0).g > 0.4) discard;
  vec3 days = textureLod(uDepth, dryUv, 0.0).rgb * 5.1 * uFlood;
  float now = dayAt(days);
  now += uRise * smoothstep(0.02, 0.2, now);
  vec2 rim = min(dryUv, 1.0 - dryUv);
  // Nước sâu che kín đất: khỏi tính những thứ không ai thấy.
  if (now > 1.0 && uWaterAlpha > 0.99 && min(rim.x, rim.y) > 0.04) discard;

  vec4 wide = textureGrad(uLand, vec3(q / 173.0, 0.0), dx / 173.0, dy / 173.0);
  vec4 some = textureGrad(uLand, vec3(TURN * q / 41.0, 2.0), TURN * dx / 41.0, TURN * dy / 41.0);
  float big = wide.a, mid = some.a;
  float pick = smoothstep(0.44, 0.56, textureLod(uLand, vec3(q.yx / 610.0, 1.0), 4.0).a);

  vec4 w = photoAt(uRoofWideMap, uRoofWideMask, vTile.zw, uRoofWideAt, uRoofWide.w, 0.0);
  vec4 k = photoAt(uRoofNearMap, uRoofNearMask, vTile.xy, uRoofNearAt, uRoofNear.w, 1.3);
  float have = max(w.a, k.a);
  float alpha = near * max(have, uBaseOn);
  if (alpha < 0.004) discard;
  // Ảnh lưu sẵn một điểm rộng cả chục mét: xê dịch theo nhiễu để ranh thửa không thành bậc thang nhòe.
  vec2 stray = (vec2(big, mid) - 0.5) * 11.0 + (some.xy - 0.5) * 7.0;
  vec3 ph = texture2D(uBase, vec2(q.x + stray.x - uBaseBox.x, uBaseBox.y - q.y - stray.y) * uBaseBox.zw).rgb;
  vec3 low = ph;
  ph = mix(ph, mix(w.rgb, k.rgb, k.a), have);
  float L = dot(ph, vec3(0.30, 0.59, 0.11));

  float lush = smoothstep(0.015, 0.075, ph.g - max(ph.r, ph.b));
  float veg = smoothstep(0.004, 0.022, ph.g - max(ph.r * 0.97, ph.b) + (mid - 0.5) * 0.030);
  float open = smoothstep(0.05, 0.10, ph.r - ph.b + (big - 0.5) * 0.05) * (1.0 - veg);
  float blue = smoothstep(0.02, 0.08, ph.b - ph.r) * (1.0 - veg) * have;

  // Bùn và nước đọng: mép nước hiện tại, và nơi nước đã rút.
  float around = dayAt(textureLod(uDepth, dryUv, 2.6).rgb * 5.1 * uFlood);
  float past = max(days.x, uTime > 1.0 ? days.y : 0.0);
  float bank = smoothstep(0.02, 0.30, around + (mid - 0.5) * 0.10);
  // Ngập sâu thì phù sa nhiều, ngập nông chỉ lấm tấm; đọng thành mảng chứ không trải đều.
  float left = smoothstep(0.15, 1.9, past) * smoothstep(0.30, 0.72, big * 0.6 + mid * 0.4 + 0.10 * min(past, 1.5)) * smoothstep(0.02, 0.5, uTime) * 0.75;
  float muddy = clamp(max(bank, left), 0.0, 1.0);

  vec2 slope = vec2(0.0);
  vec3 col = vec3(0.0);
  float shine = 0.0;

  // Lối mòn: mép lô nhô theo nhiễu, nền đất nện, hai vệt bánh xe lõm, giữa có lối còn sót dải cỏ.
  vec2 side = vec2(0.0);
  vec4 lane = px < 0.8 ? pathAt(q, side) : vec4(9.0, 0.0, 0.0, 0.0);
  float trail = 0.0, off = 0.0, rut = 0.0, crest = 0.0, tuft = 0.0;
  if (lane.z > 0.0) {
    off = lane.x / lane.z;
    float ragged = abs(off) + (some.a - 0.5) * 0.45 + (some.b - 0.5) * 1.1;
    float blur_ = max(px / lane.z * 0.7, 0.07);
    trail = smoothstep(1.06 + blur_, 0.92 - blur_, ragged) * step(lane.w, 1.5) * clamp(1.7 - px / 0.45, 0.0, 1.0);
    float r = (abs(off) - 0.52) / 0.17;
    rut = exp(-r * r) * trail;
    crest = smoothstep(0.30, 0.10, abs(off) + (mid - 0.5) * 0.35) * step(0.42, fract(lane.w)) * trail;
    // Cỏ dại mọc thành bụi dọc hai mép, nơi không ai giẫm.
    tuft = smoothstep(0.85, 1.10, ragged) * smoothstep(1.85, 1.35, ragged) * smoothstep(0.42, 0.58, some.b + (mid - 0.5) * 0.25) * step(lane.w, 1.5) * clamp(1.7 - px / 0.45, 0.0, 1.0);
  }
  vec4 g = vec4(0.0, 0.0, 0.5, 0.0);
  if (max(veg, max(crest, tuft)) > 0.02) g = land(q, dx, dy, 15.0, ${layer(LAND.grass)}, pick);
  // Ruộng chỉ nằm nơi ảnh vệ tinh cũng thấy xanh, để bãi cát, sân, đường trong ô 10 m không thành lúa.
  // Xét theo ảnh nền chứ không theo ảnh nét: khóm lúa 3D đặt theo ảnh nền (cover() bên dưới), hai bên phải khớp nhau.
  vec2 fieldUv = vec2(q.x + stray.x * 0.35 - uBaseBox.x, uBaseBox.y - q.y - stray.y * 0.35) * uBaseBox.zw;
  float sown = smoothstep(0.004, 0.022, low.g - max(low.r * 0.97, low.b) + (mid - 0.5) * 0.030);
  float field = texture2D(uField, fieldUv).r * smoothstep(0.10, 0.60, sown);
  Paddy rice = Paddy(vec3(0.0), vec2(0.0), 0.0, 0.0);
  if (field > 0.28) rice = paddyAt(q, dx, dy, px, normalize(uEye - vWorld), big, mid, field);
  rice.cover *= 1.0 - trail;
  rice.verge *= 1.0 - trail;
  // Cỏ mọc dày hay thưa theo từng khoảnh; chỗ thưa lộ đất, ranh theo đúng từng bụi trong ảnh chụp.
  float thick = clamp((g.a - 0.52 + big * 0.50 + lush * 0.42) * 2.2, 0.0, 1.0);
  thick *= 1.0 - muddy * smoothstep(0.75, 0.25, g.a) * 0.75;
  float grassy = mix(veg * thick, 1.0, rice.verge * 0.85) * (1.0 - rice.cover);
  grassy = mix(grassy, crest * smoothstep(0.34, 0.60, g.a + (mid - 0.5) * 0.5), trail);
  grassy = max(grassy, tuft * smoothstep(0.30, 0.55, g.a) * (1.0 - rice.cover));
  float bare = 1.0 - grassy - rice.cover;
  if (bare > 0.02) {
    vec4 s = open > 0.55 ? land(q, dx, dy, 20.0, ${layer(LAND.soil)}, pick) : land(q, dx, dy, 15.0, ${layer(LAND.packed)}, pick);
    vec3 earth = mix(vec3(0.30, 0.232, 0.155), vec3(0.50, 0.415, 0.30), clamp(L * 0.9 + (s.a - 0.5) * 0.34, 0.0, 1.0));
    // Sân đất thật loang lổ: mảng còn ẩm sẫm màu, mảng cỏ bò và rêu.
    earth *= 1.0 - 0.30 * smoothstep(0.50, 0.74, mid * 0.65 + big * 0.35);
    earth = mix(earth, vec3(0.175, 0.195, 0.085) * (0.6 + 0.8 * s.a), smoothstep(0.54, 0.72, some.b * 0.6 + big * 0.4) * 0.7 * (1.0 - open));
    // Quanh nhà: đất nện xen sân xi măng, khe ô 3 m chỉ có trên xi măng.
    float paved = smoothstep(0.50, 0.58, big * 0.55 + mid * 0.25 + L * 0.35) * (1.0 - veg) * (1.0 - open);
    vec2 cut = abs(fract(q / 3.0) - 0.5);
    float seam = smoothstep(0.485 - px / 3.0, 0.5, max(cut.x, cut.y)) * clamp(1.4 - px / 0.3, 0.0, 1.0);
    vec3 slab = vec3(mix(0.44, 0.60, smoothstep(0.2, 0.85, L))) * vec3(1.03, 1.0, 0.94) * (1.0 - 0.22 * seam) * (0.86 + 0.28 * mid);
    if (trail > 0.01) {
      // Đất nện sáng màu, vệt bánh sẫm và lõm, sỏi lộ rõ hơn chỗ khác.
      vec3 trod = mix(vec3(0.50, 0.40, 0.272), vec3(0.72, 0.60, 0.43), clamp(0.25 + mid * 0.5 + (s.a - 0.5) * 0.4, 0.0, 1.0));
      earth = mix(earth, trod * (1.0 - 0.46 * rut), trail);
      paved *= 1.0 - trail;
      slope += side * sign(off) * ((abs(off) - 0.52) / 0.17) * rut * 1.0 * clamp(1.5 - px / 0.12, 0.25, 1.0);
      s.xy *= 1.0 + 0.9 * trail;
      s.b = mix(s.b, clamp(0.5 + (s.b - 0.5) * 1.5, 0.0, 1.0), trail);
    }
    float grit = s.b * 2.0;
    col += mix(earth * mix(1.0, grit, open > 0.55 ? 0.8 : 1.25), slab * mix(1.0, grit, 0.45), paved) * bare;
    slope += s.xy * bare * mix(1.5, 0.35, paved);
  }
  if (grassy > 0.02) {
    vec3 leaf = mix(vec3(0.135, 0.215, 0.075), vec3(0.37, 0.43, 0.19), smoothstep(0.06, 0.46, L));
    leaf *= mix(vec3(1.12, 0.98, 0.74), vec3(0.84, 1.02, 0.82), mid) * (0.80 + 0.40 * big);
    leaf *= mix(1.0, g.b * 2.0, 1.55) * (0.70 + 0.45 * g.a);
    col += leaf * grassy;
    slope += g.xy * grassy * 2.1;
  }
  if (field > 0.28) {
    // Bờ cỏ xanh tươi hơn bãi cỏ thường, phía lúa che thì tối.
    float bund = smoothstep(0.30, 0.50, field) * (1.0 - rice.cover);
    col *= mix(vec3(1.0), vec3(0.98, 1.30, 0.82) * (rice.verge / max(bund, 0.001)), bund);
    col += rice.col * rice.cover;
    slope += rice.slope;
  }
  col = mix(col, ph * (0.90 + 0.2 * mid), blue * 0.8);
  // Giữ một phần màu ảnh để từng thửa vẫn khác nhau.
  col = mix(col, max(ph * 1.10 + 0.04, vec3(0.10, 0.12, 0.07)), 0.16 * (1.0 - rice.cover));

  if (muddy > 0.02) {
    vec4 m = land(TURN * q, TURN * dx, TURN * dy, 27.0, ${layer(LAND.silt)}, pick);
    float film = muddy * mix(1.0, smoothstep(0.95, 0.35, g.a), grassy * 0.75) * (1.0 - 0.72 * rice.cover) * (1.0 - 0.62 * trail * (1.0 - rut));
    vec3 mud = mix(vec3(0.225, 0.172, 0.112), vec3(0.385, 0.305, 0.205), m.a) * mix(1.0, m.b * 2.0, 1.4);
    // Đất ngấm nước sẫm lại trước, phù sa phủ lên sau.
    col *= 1.0 - 0.38 * muddy * (1.0 - 0.6 * max(rice.cover, trail));
    col = mix(col, mud, film * 0.86);
    slope = mix(slope, (m.xy * TURN) * 1.7, film * 0.6);
    // Nước đọng ở chỗ trũng và trong vệt bánh xe.
    float pool = film * max(smoothstep(0.34, 0.14, m.a + (mid - 0.5) * 0.25), rut * smoothstep(0.62, 0.40, some.b));
    col = mix(col, vec3(0.21, 0.165, 0.11), pool * 0.8);
    slope *= 1.0 - 0.9 * pool;
    shine = film * 0.30 + pool * 0.70;
  }

  vec3 n = normalize(vec3(slope * 0.85, 1.0));
  float sh = shade(vWorld + vec3(0.0, 0.0, 0.1));
  vec3 lit = sunlit(col, n, sh, skylight(vWorld + vec3(0.0, 0.0, 0.2)));
  if (shine > 0.01) {
    vec3 v = normalize(uEye - vWorld);
    vec3 r = reflect(-v, n);
    float fres = 0.05 + 0.95 * pow(1.0 - max(dot(n, v), 0.0), 4.0);
    vec3 sky = mix(vec3(0.80, 0.83, 0.84), vec3(0.45, 0.55, 0.64), clamp(r.z, 0.0, 1.0));
    lit = mix(lit, sky * mix(0.6, 1.0, sh), clamp(fres * 1.5 + 0.10, 0.0, 0.8) * shine);
    lit += vec3(1.0, 0.94, 0.82) * pow(max(dot(r, uSun), 0.0), 60.0) * 0.35 * shine * sh;
  }
  gl_FragColor = vec4(haze(lit, vWorld), alpha);
}`;

/** Bốn cột ảnh xám của một hàng thành một lớp RGBA. */
const interleave = (row: Uint8ClampedArray, out: Uint8Array, at: number) => {
  for (let y = 0; y < SIDE; y++)
    for (let x = 0; x < SIDE; x++)
      for (let c = 0; c < 4; c++) out[at + (y * SIDE + x) * 4 + c] = row[(y * SIDE * 4 + c * SIDE + x) * 4];
};

/** Vật liệu và ảnh nền cho mặt đất. Tệp chưa về thì đất giữ sắc trung tính, về rồi thì hiện lên, không chặn cảnh. */
export function createGround({ meta, houses, net }: Pick<World3D, "meta" | "houses" | "net">, onReady: () => void) {
  const [west, south, east, north] = meta.baseBounds;
  const blank = new DataArrayTexture(new Uint8Array(LAYERS * 4).fill(128), 1, 1, LAYERS);
  blank.needsUpdate = true;
  const none = new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  none.needsUpdate = true;
  const [x0, y0] = toLocal(meta.origin, [west, south]);
  const [x1, y1] = toLocal(meta.origin, [east, north]);
  const noPath = pathTextures({ seg: new Float32Array(1024), n: 0, grid: new Uint16Array(4), cols: 1, rows: 1 }, meta.extent);
  const uniforms: Record<"uPathGrid" | "uPathSeg" | "uPathBox" | "uLand" | "uBase" | "uField" | "uBaseBox" | "uBaseOn", IUniform> = {
    uLand: { value: blank },
    uPathGrid: { value: noPath.grid },
    uPathSeg: { value: noPath.seg },
    uPathBox: { value: noPath.box },
    uBase: { value: none },
    uField: { value: none },
    uBaseBox: { value: new Vector4(x0, y1, 1 / (x1 - x0), 1 / (y1 - y0)) },
    uBaseOn: { value: 0 },
  };
  const abort = new AbortController();
  const blob = async (url: string) => {
    const r = await fetch(url, { signal: abort.signal });
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    return r.blob();
  };
  const smooth = <T extends Texture>(t: T, anisotropy: number): T => {
    t.magFilter = LinearFilter;
    t.minFilter = LinearMipmapLinearFilter;
    t.generateMipmaps = true;
    t.anisotropy = anisotropy;
    t.needsUpdate = true;
    return t;
  };
  const swap = (key: "uLand" | "uBase" | "uField", t: Texture) => {
    if (uniforms[key].value !== none) (uniforms[key].value as Texture).dispose();
    uniforms[key].value = t;
    onReady();
  };
  const loadLand = async () => {
    const bmp = await createImageBitmap(await blob("/geo3d/vat-lieu/mat-dat.webp"), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
    const ctx = new OffscreenCanvas(SIDE * 4, SIDE).getContext("2d", { willReadFrequently: true });
    if (!ctx) throw new Error("Không mở được canvas 2D");
    const data = new Uint8Array(SIDE * SIDE * LAYERS * 4);
    for (let l = 0; l < LAYERS; l++) {
      ctx.drawImage(bmp, 0, -l * SIDE);
      interleave(ctx.getImageData(0, 0, SIDE * 4, SIDE).data, data, l * SIDE * SIDE * 4);
      // Nhường luồng chính giữa các lớp để cảnh không khựng lúc nạp.
      await new Promise((r) => setTimeout(r, 0));
      if (abort.signal.aborted) return bmp.close();
    }
    bmp.close();
    const t = new DataArrayTexture(data, SIDE, SIDE, LAYERS);
    t.format = RGBAFormat;
    t.wrapS = t.wrapT = RepeatWrapping;
    swap("uLand", smooth(t, 8));
  };
  const loadBase = async () => {
    const file = await blob(`${DATA_URL}/base.webp`);
    const full = await createImageBitmap(file, { colorSpaceConversion: "none" });
    const small = await createImageBitmap(full, { resizeWidth: Math.round(full.width * BASE_SCALE), resizeQuality: "high" });
    full.close();
    if (abort.signal.aborted) return small.close();
    const t = new Texture(small);
    t.flipY = false;
    uniforms.uBaseOn.value = 1;
    swap("uBase", smooth(t, 4));
  };
  /** Ảnh thu nhỏ đọc được trên CPU, để đặt khóm lúa đúng chỗ shader vẽ ruộng. */
  const readable = (image: ImageBitmap) => {
    const c = new OffscreenCanvas(image.width, image.height).getContext("2d", { willReadFrequently: true });
    if (!c) throw new Error("trình duyệt không đọc được ảnh");
    c.drawImage(image, 0, 0);
    return c.getImageData(0, 0, image.width, image.height);
  };
  const loadField = async () => {
    const t = new Texture(await createImageBitmap(await blob(`${DATA_URL}/dat-trong.png`), { colorSpaceConversion: "none" }));
    if (abort.signal.aborted) return (t.image as ImageBitmap).close();
    t.format = RedFormat;
    t.flipY = false;
    swap("uField", smooth(t, 1));
  };
  const loadPaths = async () => {
    const paths = await buildPathsInSlices(abort.signal, houses, net, meta.extent);
    if (!paths) return null;
    const t = pathTextures(paths, meta.extent);
    noPath.grid.dispose();
    noPath.seg.dispose();
    uniforms.uPathGrid.value = t.grid;
    uniforms.uPathSeg.value = t.seg;
    uniforms.uPathBox.value = t.box;
    onReady();
    return paths;
  };
  const paths = loadPaths();
  const [base, field] = [loadBase(), loadField()];
  /** Shader đang vẽ gì tại một điểm: 0 đất trống, 1 cỏ (ảnh vệ tinh thấy xanh), 2 lúa (xanh và là đất trồng trọt). Chỉ đọc ảnh khi có
   * nơi cần, vì tốn chừng 12 MB. */
  const cover = () => Promise.all([base, field]).then(() => {
    if (abort.signal.aborted) return null;
    const [crop, photo] = [readable(uniforms.uField.value.image as ImageBitmap), readable(uniforms.uBase.value.image as ImageBitmap)];
    const box = uniforms.uBaseBox.value;
    const at = (d: ImageData, x: number, y: number) => {
      const c = Math.floor((x - box.x) * box.z * d.width);
      const r = Math.floor((box.y - y) * box.w * d.height);
      return c < 0 || r < 0 || c >= d.width || r >= d.height ? -1 : (r * d.width + c) * 4;
    };
    return (x: number, y: number) => {
      const [i, j] = [at(crop, x, y), at(photo, x, y)];
      if (j < 0) return 0;
      const [r, g, b] = photo.data.subarray(j, j + 3);
      return g - Math.max(r * 0.97, b) <= 4 ? 0 : i >= 0 && crop.data[i] >= 160 ? 2 : 1;
    };
  });
  for (const job of [loadLand(), base, field, paths]) job.catch((e: unknown) => !abort.signal.aborted && console.warn("Không nạp được vật liệu mặt đất:", e));
  return {
    uniforms,
    /** Các lối mòn, có sau khi tính xong; null nếu cảnh đã đóng. */
    paths,
    cover,
    dispose() {
      abort.abort();
      for (const t of [none, ...(["uLand", "uBase", "uField", "uPathGrid", "uPathSeg"] as const).map((k) => uniforms[k].value)]) (t as Texture).dispose();
    },
  };
}
