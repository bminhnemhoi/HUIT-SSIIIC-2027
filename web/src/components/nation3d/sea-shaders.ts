/**
 * Mặt biển. Một công thức màu dùng chung cho hai nơi vẽ: ô nước phủ trên địa hình ở mọi mức phóng, và lớp sóng khi lại gần.
 * Số liệu theo ô (bờ, độ sâu, độ đục, bãi cát) ghi ở đầu data/tools/vn3d/bien.py.
 */
import { FRESH_GLSL } from "./fresh-water";

const DATA = /* glsl */ `
uniform sampler2D uSea;   // hai nửa chồng nhau, mỗi nửa 256 điểm và viền một điểm
uniform vec3 uSeaAt;      // góc và cạnh của ô đang vẽ trong ô số liệu, 0–1
uniform sampler2D uShore; // đường bờ vẽ từ đa giác thật
uniform vec3 uGrid;       // góc và cạnh của ô đang vẽ theo lưới vân đáy, xem seaGrid()
uniform vec3 uShoreAt;    // góc và cạnh của ô đang vẽ trong tấm bờ; cạnh 0: chưa có, dùng phần phủ của ô số liệu
struct Sea { float off; float depth; float kd; float beach; float own; float cover; };
Sea seaAt(vec2 uv) {
  vec2 p = (uSeaAt.xy + uv * uSeaAt.z) * 256.0 + 1.0;
  vec3 a = texture2D(uSea, p / vec2(258.0, 516.0)).rgb;
  vec3 b = texture2D(uSea, (p + vec2(0.0, 258.0)) / vec2(258.0, 516.0)).rgb;
  Sea s;
  s.off = sinh((a.r * 255.0 - 128.0) / 127.0 * 3.9778) * 60.0;
  s.depth = (exp(a.g * 7.6014) - 1.0) * 3.0;
  s.kd = 0.03 * pow(100.0, b.g);
  s.beach = b.r;
  s.own = b.b;
  // Bãi triều bản đồ ghi là đất nhưng quanh năm có nước: không có trong đa giác bờ, lấy theo ô số liệu.
  s.cover = uShoreAt.z > 0.0 ? max(texture2D(uShore, uShoreAt.xy + uv * uShoreAt.z).a, a.b * smoothstep(20.0, 60.0, s.off)) : a.b;
  return s;
}
`;

const NOISE = /* glsl */ `
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
// Nhiễu trơn kèm đạo hàm: x giá trị, yz độ dốc.
vec3 wave(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  float a = hash(i), b = hash(i + vec2(1.0, 0.0)), c = hash(i + vec2(0.0, 1.0)), d = hash(i + vec2(1.0, 1.0));
  float k = a - b - c + d;
  return vec3(a + (b - a) * u.x + (c - a) * u.y + k * u.x * u.y, du * (vec2(b - a, c - a) + k * u.yx));
}
`;

const COLOR = /* glsl */ `
vec3 seaBody(float kd) {
  float k = log(kd / 0.03) / log(100.0) * 5.0;
  vec3 c = mix(vec3(0.082, 0.245, 0.380), vec3(0.082, 0.292, 0.385), smoothstep(0.0, 1.0, k));
  c = mix(c, vec3(0.135, 0.350, 0.380), smoothstep(1.0, 2.0, k));
  c = mix(c, vec3(0.250, 0.415, 0.385), smoothstep(2.0, 3.0, k));
  c = mix(c, vec3(0.365, 0.430, 0.345), smoothstep(3.0, 4.0, k));
  return mix(c, vec3(0.440, 0.425, 0.320), smoothstep(4.0, 5.0, k));
}
/** Nước hút đỏ trước rồi mới tới lục, lam: cát dưới nước nông trong tự ngả xanh ngọc. Nước đục, bờ đá thì không thấy đáy. */
vec3 seaColor(Sea s, vec2 uv) {
  // Đáy rạn san hô chỗ cát chỗ đá, chỗ nông chỗ trũng (minh họa); cỡ vân nào nhỏ hơn điểm ảnh thì tắt.
  vec2 g = uGrid.xy + uv * uGrid.z;
  vec3 step3 = length(fwidth(g)) * vec3(0.13, 0.43, 1.7);
  float reef = (1.0 - s.beach) * smoothstep(0.14, 0.05, s.kd) * smoothstep(14.0, 4.0, s.depth);
  float rough = 0.0;
  if (reef > 0.01) {
    vec3 on = smoothstep(vec3(0.9), vec3(0.3), step3);
    rough = dot(vec3(wave(g * 0.13).x, wave(mat2(0.8, -0.6, 0.6, 0.8) * g * 0.43 + 17.0).x, wave(g * 1.7).x) - 0.5, on * vec3(1.0, 0.6, 0.3));
    s.depth *= exp(rough * 1.5 * reef);
  }
  vec3 fade = vec3(0.34, 0.075, 0.06) + s.kd * vec3(1.1, 1.0, 1.15);
  vec3 body = seaBody(s.kd) * mix(1.10, 0.90, smoothstep(8.0, 180.0, s.depth));
  vec3 sand = mix(body * 1.08, vec3(0.78, 0.72, 0.57), max(s.beach, smoothstep(0.14, 0.05, s.kd) * 0.9));
  sand = mix(sand, vec3(0.33, 0.33, 0.21), smoothstep(-0.15, 0.55, rough) * reef * 0.55);
  vec3 col = mix(body, sand, exp(-fade * s.depth * 1.8) * 0.94);
  // Cát ướt ở mép nước, khô dần vào trong.
  vec3 shore = mix(vec3(0.64, 0.565, 0.43), vec3(0.80, 0.725, 0.575), smoothstep(-6.0, -17.0, s.off));
  return mix(col, shore, s.beach * smoothstep(5.0, -5.0, s.off) * 0.88);
}
/** Chỗ có bọt sóng: bãi cát nhìn ra biển, không tính bờ trong đầm phá và cửa sông. */
float surf(Sea s) { return s.beach * smoothstep(0.78, 0.95, s.own); }
/** Ở bãi cát, nước loãng dần lên một dải cát ướt tự vẽ, vì ảnh chụp lệch đường bờ vài chục mét; bờ đá, kè thì nước vào sát. */
float seaAlpha(Sea s) {
  return max(s.cover, s.beach * smoothstep(-36.0, -15.0, s.off) * smoothstep(12.0, 4.0, s.off)) * s.own;
}
`;

/** Ảnh chụp chỉ còn góp phần này vào màu sông: đủ giữ sáng tối, không còn thấy đường ghép. */
const PHOTO_LEFT = 0.1;

const FULL_VERT = /* glsl */ `
varying vec2 vUv;
void main() { vUv = vec2(position.x * 0.5 + 0.5, 0.5 - position.y * 0.5); gl_Position = vec4(position.xy, 0.0, 1.0); }`;

/** Ô nước phủ trên địa hình: biển, dưới nó là sông hồ, nên cửa sông chuyển dần từ màu này sang màu kia. Bọt ở đây đứng yên và chỉ là một dải mờ, đủ cho nhìn xa và chế độ nhẹ. */
export const SEA_TILE_VERT = FULL_VERT;
export const SEA_TILE_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
uniform float uPx; // một điểm ảnh rộng bao nhiêu mét
uniform float uBase; // 1: ô nền mức thấp, lùi khỏi bờ một điểm ảnh vì đường bờ của nó thô
uniform sampler2D uRiver; // phần phủ của sông, hồ lớn
uniform float uRiverOn;
uniform sampler2D uFreshMap; // màu nước theo vùng: nửa trái sông, nửa phải hồ
uniform vec4 uFreshAt; // xem toneSpot()
${FRESH_GLSL}
${DATA}
${NOISE}
${COLOR}
void main() {
  Sea s = seaAt(vUv);
  vec3 col = seaColor(s, vUv);
  float foam = surf(s) * smoothstep(1.0, 7.0, s.off) * smoothstep(20.0 + uPx, 9.0, s.off) * 0.34 * smoothstep(26.0, 6.0, uPx);
  col = mix(col, vec3(0.90, 0.92, 0.90), foam);
  float a = seaAlpha(s) * mix(1.0, smoothstep(uPx * 0.5, uPx * 1.5, s.off), uBase);
  float fresh = texture2D(uRiver, vUv).a;
  float r = uRiverOn > 0.0 ? freshCover(fresh) * uRiverOn * (1.0 - ${PHOTO_LEFT}) * (1.0 - a) : 0.0;
  if (r > 0.0) {
    vec2 g = uGrid.xy + vUv * uGrid.z;
    float mid = mix(0.5, wave(g * vec2(0.31, 0.37)).x, smoothstep(0.9, 0.3, uGrid.z / 256.0 * 0.37));
    vec2 at = (uFreshAt.xy + vUv * uFreshAt.zw) * vec2(0.5, 1.0);
    vec3 tone = mix(texture2D(uFreshMap, at).rgb, texture2D(uFreshMap, at + vec2(0.5, 0.0)).rgb, lakeShare(fresh));
    col = mix(freshTone(tone, wave(g * 0.045).x, mid), col, a / (a + r));
  }
  gl_FragColor = vec4(col * (a + r), a + r);
}`;

/** Lớp sóng: tấm phẳng ở mực nước, theo từng ô. */
export const SEA_WAVE_VERT = /* glsl */ `
uniform vec4 uTile; // góc tây bắc (đông, bắc), cạnh theo mét
uniform float uLift;
varying vec2 vUv;
varying vec3 vWorld;
void main() {
  vUv = position.xy;
  vWorld = vec3(uTile.x + position.x * uTile.z, uTile.y - position.y * uTile.z, uLift);
  gl_Position = projectionMatrix * vec4(vWorld, 1.0);
}`;

export const SEA_WAVE_FRAG = /* glsl */ `
precision highp float;
varying vec2 vUv;
varying vec3 vWorld;
uniform mat4 projectionMatrix;
uniform vec3 uEye;
uniform vec3 uSun;
uniform vec3 uFog;
uniform float uFogFar;
uniform float uClock;
uniform vec2 uAnchor; // gốc của vân sóng so với gốc cảnh, để sóng không trôi theo máy quay
uniform float uShow;
uniform float uBorn;
uniform sampler2D uRipple; // độ dốc mặt sóng, xem sea-ripple.ts
${DATA}
${NOISE}
${COLOR}
/** Độ dốc của tấm sóng rộng size mét, xoay một góc và trôi theo gió. Mip của tấm tự làm phẳng khi nhìn xa nên không nhấp nháy. */
vec2 ripple(vec2 q, float size, float turn, vec2 drift) {
  float c = cos(turn), s = sin(turn);
  vec2 g = (texture2D(uRipple, (mat2(c, -s, s, c) * q + drift) / size).rg * 255.0 - 128.0) / 31.75;
  return mat2(c, s, -s, c) * g;
}
void main() {
  float dist = length(uEye - vWorld);
  float own = uShow * uBorn;
  Sea s = seaAt(vUv);
  float alpha = seaAlpha(s) * own;
  if (alpha < 0.004) discard;
  // Kéo về phía mắt: sát bờ, lưới địa hình 30 m còn nhô vài mét trên mực nước. Ra xa bờ chỉ kéo nhỉnh hơn mặt đất của lớp gần (0,8 + 0,0025 d), để không che cầu thấp.
  float pull = mix(2.5 + dist * 0.0032, 7.0 + dist * 0.004, smoothstep(160.0, 50.0, s.off));
  vec4 near = projectionMatrix * vec4(vWorld + (uEye - vWorld) / dist * min(pull, dist * 0.2), 1.0);
  gl_FragDepth = (gl_DepthRange.diff * near.z / near.w + gl_DepthRange.near + gl_DepthRange.far) * 0.5;
  vec2 q = vWorld.xy - uAnchor;
  float px = length(fwidth(q));
  float t = uClock;
  vec3 col = seaColor(s, vUv);

  // Bốn cỡ sóng xoay lệch nhau; vạt gió lớn làm chỗ gợn chỗ lặng nên không thấy vân lặp.
  vec3 broad = wave(q * 0.0055 + t * 0.004);
  float gust = 0.45 + 0.65 * broad.x + 0.45 * wave(q * 0.0017 + 31.0).x;
  float calm = smoothstep(0.0, 60.0, s.off) * 0.6 + 0.4;
  vec2 slope = ripple(q, 383.0, 0.35, vec2(t * 5.5, t * 1.0)) * 0.040
    + ripple(q, 131.0, 0.95, vec2(t * 3.4, -t * 0.7)) * 0.050
    + ripple(q, 47.0, 0.10, vec2(t * 2.1, t * 0.5)) * 0.055
    + ripple(q, 17.3, 0.72, vec2(t * 1.3, -t * 0.4)) * 0.055;
  slope *= gust;
  // Sóng lừng theo bờ: ngọn sóng song song với bãi, đi vào.
  float bank = wave(q * 0.013).x * 1.5 + wave(q * 0.047).x * 0.5;
  vec3 n = normalize(vec3(-slope * calm, 1.0));
  vec3 v = normalize(uEye - vWorld);
  float facing = max(dot(n, v), 0.0);
  float fres = 0.02 + 0.62 * pow(1.0 - facing, 5.0);
  vec3 r = reflect(-v, n);
  vec3 sky = mix(vec3(0.80, 0.84, 0.85), vec3(0.40, 0.56, 0.74), clamp(r.z * 1.4, 0.0, 1.0));
  // Mặt sóng nghiêng về phía mắt thấy sâu hơn, nghiêng ra thì sáng hơn.
  float lean = dot(slope, normalize(uSun.xy));
  vec3 lit = col * clamp(1.0 + lean * 0.78, 0.68, 1.4);
  lit = mix(lit, sky, fres);
  lit += vec3(1.0, 0.95, 0.86) * pow(max(dot(r, uSun), 0.0), 260.0) * 0.45;

  // Bọt: chỉ ở bờ cát hướng ra biển.
  float open = surf(s);
  if (open > 0.02 && s.off < 130.0) {
    float fine = smoothstep(5.0, 1.2, px);
    float lace = wave(q * 0.9 + broad.yz * 3.0).x * 0.55 + wave(q * 2.3 - broad.yz * 3.0).x * 0.45;
    float swing = sin(t * 0.62 + bank * 5.0);
    float edge = 7.0 + 4.0 * swing;
    float wash = smoothstep(edge + 1.6, edge - 0.4, s.off) * smoothstep(-5.0, 2.0, s.off) * (smoothstep(0.42, 0.72, lace) * 0.55 + smoothstep(2.6, 0.2, abs(s.off - edge)) * 0.75);
    float run = s.off / 27.0 + t / 8.5 + bank;
    float crest = fract(run), id = floor(run);
    float patchy = smoothstep(0.42, 0.68, wave(q * 0.021 + id * 7.3).x);
    float zone = smoothstep(10.0, 20.0, s.off) * smoothstep(78.0, 34.0, s.off);
    float roll = smoothstep(0.0, 0.06, crest) * smoothstep(0.42, 0.06, crest) * patchy * zone;
    roll *= mix(smoothstep(0.30, 0.66, lace + 0.30 * smoothstep(0.2, 0.05, crest)), 0.6, 1.0 - fine);
    float foam = clamp(wash * mix(0.5, 1.0, fine) + roll * 0.85, 0.0, 1.0) * open * smoothstep(9.0, 3.5, px);
    // Nhìn xa thì về đúng dải mờ của ô phủ bên dưới.
    float still = smoothstep(1.0, 7.0, s.off) * smoothstep(22.0, 9.0, s.off) * 0.34 * open * smoothstep(3.5, 9.0, px);
    lit = mix(lit, vec3(0.93, 0.95, 0.94), max(foam, still));
  }
  float haze = 1.0 - exp(-pow(dist / uFogFar, 1.6));
  float glow = pow(max(dot(-v, uSun), 0.0), 6.0);
  lit = mix(lit, mix(uFog, vec3(1.0, 0.92, 0.78), glow * 0.5), clamp(haze, 0.0, 0.9) * 0.45);
  gl_FragColor = vec4(lit, alpha);
}`;
