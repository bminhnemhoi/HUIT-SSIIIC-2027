/**
 * Tấm độ cao của mặt đất ĐANG VẼ. MapLibre dựng mặt đất bằng lưới tam giác, càng xa lưới càng thưa và số đo càng thô, nên độ cao
 * đọc thẳng từ dữ liệu chỉ khớp khi nhìn gần. Ở đây xin MapLibre vẽ chính lưới đó vào hai tấm ảnh quanh tâm nhìn; nhà, cây, đường đọc
 * lại trong shader nên luôn chạm đất, kể cả lúc mặt đất đổi mức chi tiết. Không đọc ngược về CPU, trừ khi gọi phép đo.
 */
import type { CustomRenderMethodInput } from "maplibre-gl";
import type { Drawn } from "./terrain-pairs";
import { ExternalTexture, Vector4, type IUniform } from "three";

const SIZE = 2048;
/** Nửa cạnh hai tấm (m): tấm gần phủ hết vùng nhìn gần, tấm rộng phủ hết tầm cây xa. */
const HALF_M = [2700, 16000] as const;
/** Tâm nhìn đi quá phần này của nửa cạnh thì mới vẽ lại tấm; phần thừa ở mép đủ bù. */
const DRIFT = 0.06;

/** `groundAt(p, z)`: độ cao mặt đất đang vẽ tại p (m); ngoài tấm hoặc chỗ chưa có số đo thì trả về `z`. */
export const GROUND_GLSL = /* glsl */ `
uniform highp sampler2D uGroundNear;
uniform highp sampler2D uGroundWide;
uniform vec4 uGroundNearAt; // gốc, số điểm trên một mét, 1 khi dùng được
uniform vec4 uGroundWideAt;
float groundIn(highp sampler2D map, vec2 q, float z) {
  ivec2 i = ivec2(floor(q));
  vec2 f = q - vec2(i);
  vec4 h = vec4(texelFetch(map, i, 0).r, texelFetch(map, i + ivec2(1, 0), 0).r, texelFetch(map, i + ivec2(0, 1), 0).r, texelFetch(map, i + ivec2(1, 1), 0).r);
  // Đúng 0 là chỗ chưa vẽ (hoặc mặt biển, khi đó z cũng là 0).
  if (h.x == 0.0 || h.y == 0.0 || h.z == 0.0 || h.w == 0.0) return z;
  return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}
bool groundHas(vec4 at, vec2 q) { return at.w > 0.5 && min(q.x, q.y) >= 0.0 && max(q.x, q.y) < ${SIZE - 1}.0; }
float groundAt(vec2 p, float z) {
  vec2 q = uGroundNearAt.xy + p * uGroundNearAt.z;
  if (groundHas(uGroundNearAt, q)) return groundIn(uGroundNear, q, z);
  q = uGroundWideAt.xy + p * uGroundWideAt.z;
  return groundHas(uGroundWideAt, q) ? groundIn(uGroundWide, q, z) : z;
}
`;

/** Đổi một shader đỉnh sang đứng trên mặt đang vẽ: mọi chỗ dùng gốc của vật (`name`) nhận độ cao mới. */
export function standOn(src: string, name: "aPos" | "aAt", type: "vec3" | "vec4", when = "true"): string {
  const decl = new RegExp(`attribute ${type} ${name};[^\\n]*\\n`);
  const head = decl.exec(src);
  if (!head || !src.includes("void main() {")) throw new Error(`shader đổi, không còn ${name}`);
  const cut = head.index + head[0].length;
  const rest = src.slice(cut).replace(new RegExp(`\\b${name}\\b`, "g"), `${name}On`);
  const rebuilt = type === "vec4" ? `vec4(${name}.xy, groundAt(${name}.xy, ${name}.z), ${name}.w)` : `vec3(${name}.xy, groundAt(${name}.xy, ${name}.z))`;
  return `${src.slice(0, cut)}${type} ${name}On;\n${GROUND_GLSL}${rest.replace("void main() {", `void main() {\n  ${name}On = ${when === "true" ? rebuilt : `${when} ? ${rebuilt} : ${name}`};`)}`;
}

type Sheet = { tex: WebGLTexture; x: number; y: number; half: number };
/** Hệ mét cục bộ: gốc theo Mercator 0–1 và số đơn vị Mercator trên một mét. */
export type Frame = { x: number; y: number; unit: number };

/** Từ mét trong hệ `f` sang điểm ảnh của tấm. Hàng đầu của tấm là mép nam. */
export const sheetPlace = (s: { x: number; y: number; half: number }, f: Frame): [number, number, number] => {
  const k = SIZE / (2 * s.half);
  return [(f.x - s.x + s.half) * k - 0.5, (s.y + s.half - f.y) * k - 0.5, f.unit * k];
};

export function createGroundMap() {
  let sheets: Sheet[] = [];
  let gl: WebGL2RenderingContext | null = null;
  let last = "";
  let drawn: Drawn["tiles"] = [];
  let draws = 0;
  const tex = [new ExternalTexture(null), new ExternalTexture(null)];
  const maps: Record<string, IUniform> = { uGroundNear: { value: tex[0] }, uGroundWide: { value: tex[1] } };

  const make = (g: WebGL2RenderingContext) => {
    gl = g;
    if (!g.getExtension("EXT_color_buffer_float")) return;
    sheets = HALF_M.map((_, i) => {
      const t = g.createTexture();
      g.bindTexture(g.TEXTURE_2D, t);
      g.texStorage2D(g.TEXTURE_2D, 1, g.R32F, SIZE, SIZE);
      for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.NEAREST], [g.TEXTURE_MAG_FILTER, g.NEAREST], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v);
      g.bindTexture(g.TEXTURE_2D, null);
      tex[i].sourceTexture = t;
      return { tex: t, x: 0, y: 0, half: 0 };
    });
  };

  return {
    maps,
    /** Uniform vị trí cho một hệ mét; mỗi lớp giữ một bộ và gọi `place` trước khi vẽ. */
    at: () => ({ uGroundNearAt: { value: new Vector4() }, uGroundWideAt: { value: new Vector4() } }),
    place(u: Record<string, IUniform>, f: Frame) {
      ["uGroundNearAt", "uGroundWideAt"].forEach((k, i) => {
        const s = sheets[i];
        if (s?.half) (u[k].value as Vector4).set(...sheetPlace(s, f), 1);
        else (u[k].value as Vector4).set(0, 0, 0, 0);
      });
    },
    /**
     * Gọi trong `prerender`. `c`: tâm nhìn; `sign`: chữ ký của mặt đất đang vẽ (terrain-pairs.ts), giống lần trước và tâm chưa đi xa thì giữ tấm cũ.
     * `sign` rỗng nghĩa là không biết mặt đất có đổi hay không, khi đó vẽ lại mỗi khung hình.
     */
    draw(g: WebGL2RenderingContext, o: CustomRenderMethodInput, c: Frame, { sign, tiles }: Drawn) {
      drawn = tiles;
      if (g !== gl) make(g);
      const paint = o.renderTerrainHeightMap;
      if (!sheets.length || !paint) {
        for (const s of sheets) s.half = 0;
        return;
      }
      const fresh = sign === "" || sign !== last;
      last = sign;
      sheets.forEach((s, i) => {
        const half = HALF_M[i] * c.unit;
        const near = Math.max(Math.abs(c.x - s.x), Math.abs(c.y - s.y)) < half * DRIFT && Math.abs(s.half / half - 1) < 0.02;
        if (near && !fresh) return;
        Object.assign(s, { x: c.x, y: c.y, half });
        paint({ texture: s.tex, width: SIZE, height: SIZE, bounds: [c.x - half, c.y - half, c.x + half, c.y + half] });
        draws++;
      });
    },
    /** Phép đo: đọc một tấm về CPU. Chậm, chỉ dùng khi kiểm tra. */
    read(which: 0 | 1): { data: Float32Array; size: number; place: (f: Frame) => [number, number, number] } | null {
      const s = sheets[which];
      if (!gl || !s?.half) return null;
      const fbo = gl.createFramebuffer();
      const was = gl.getParameter(gl.FRAMEBUFFER_BINDING) as WebGLFramebuffer | null;
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, s.tex, 0);
      const data = new Float32Array(SIZE * SIZE);
      gl.readPixels(0, 0, SIZE, SIZE, gl.RED, gl.FLOAT, data);
      gl.bindFramebuffer(gl.FRAMEBUFFER, was);
      gl.deleteFramebuffer(fbo);
      const at = { ...s };
      return { data, size: SIZE, place: (f) => sheetPlace(at, f) };
    },
    draws: () => draws,
    /** Các ô mặt đất MapLibre đang vẽ: z, x, y. */
    tiles: () => drawn,
    dispose() {
      for (const s of sheets) gl?.deleteTexture(s.tex);
      sheets = [];
    },
  };
}
export type GroundMap = ReturnType<typeof createGroundMap>;
