/**
 * Vật liệu ảnh chụp (Poly Haven, CC0) và cây chụp sẵn từ 64 hướng trong Blender. Dựng bằng data/tools/build_vat_lieu_3d.py.
 * Tệp chưa về thì lớp nhìn gần dùng sắc trung tính, về rồi thì hiện lên, không chặn cảnh.
 */
import { DataArrayTexture, DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, Texture, type IUniform } from "three";

const URL = "/geo3d/vat-lieu";
const SIDE = 512;
/** Thứ tự lớp trong be-mat.webp. */
export const MAT = { tile: 0, iron: 1, plaster: 2, grass: 3, dirt: 4, asphalt: 5, concrete: 6, leafy: 7 } as const;
const LAYERS = 8;

/** Loài cây trong cay.webp: tâm khung chụp, bán kính khung, chiều cao và nửa bề rộng tán của mô hình gốc (m). */
export const SPECIES = [
  { ctr: [0.033, 0.175, 2.493], rad: 3.921, high: 5.0, half: 2.4 },
  { ctr: [0.051, -0.917, 1.687], rad: 3.148, high: 3.39, half: 2.1 },
  { ctr: [0.15, -0.763, 2.258], rad: 3.215, high: 4.54, half: 1.8 },
  { ctr: [0.545, 0.049, 4.758], rad: 5.824, high: 9.5, half: 3.1 },
] as const;

const bitmap = async (name: string, signal: AbortSignal) => {
  const r = await fetch(`${URL}/${name}`, { signal });
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return createImageBitmap(await r.blob(), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
};

/** Ảnh dải dọc thành mảng lớp, để mỗi lớp lặp được. */
const stack = (bmp: ImageBitmap, anisotropy: number) => {
  const canvas = new OffscreenCanvas(SIDE, SIDE * LAYERS);
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx) throw new Error("Không mở được canvas 2D");
  ctx.drawImage(bmp, 0, 0);
  bmp.close();
  const t = new DataArrayTexture(new Uint8Array(ctx.getImageData(0, 0, SIDE, SIDE * LAYERS).data.buffer), SIDE, SIDE, LAYERS);
  t.format = RGBAFormat;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = anisotropy;
  t.needsUpdate = true;
  return t;
};
const atlas = (bmp: ImageBitmap) => {
  const t = new Texture(bmp);
  t.flipY = false;
  t.magFilter = LinearFilter;
  t.minFilter = LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.needsUpdate = true;
  return t;
};

export function createMaterials(onReady: () => void) {
  const grey = (v: number[]) => {
    const t = new DataArrayTexture(new Uint8Array(Array.from({ length: LAYERS }, () => v).flat()), 1, 1, LAYERS);
    t.needsUpdate = true;
    return t;
  };
  const clear = new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  clear.needsUpdate = true;
  const uniforms: Record<"uMat" | "uMatN" | "uTree" | "uTreeN", IUniform> = {
    uMat: { value: grey([128, 128, 128, 255]) },
    uMatN: { value: grey([128, 200, 128, 255]) },
    uTree: { value: clear },
    uTreeN: { value: clear },
  };
  const abort = new AbortController();
  const get = (n: string) => bitmap(n, abort.signal);
  Promise.all([get("be-mat.webp"), get("be-mat-n.webp"), get("cay.webp"), get("cay-n.webp")])
    .then(([a, b, c, d]) => {
      if (abort.signal.aborted) return;
      const old = [uniforms.uMat.value, uniforms.uMatN.value, clear];
      uniforms.uMat.value = stack(a, 8);
      uniforms.uMatN.value = stack(b, 8);
      uniforms.uTree.value = atlas(c);
      uniforms.uTreeN.value = atlas(d);
      for (const t of old) t.dispose();
      onReady();
    })
    .catch(() => undefined);
  return {
    uniforms,
    dispose() {
      abort.abort();
      for (const u of Object.values(uniforms)) (u.value as Texture).dispose();
    },
  };
}

/** Lấy vật liệu: `rgb` nhân với màu nền (0.5 là giữ nguyên), `bump` bẻ pháp tuyến theo ảnh. */
export const SURFACE = /* glsl */ `
uniform sampler2DArray uMat;
uniform sampler2DArray uMatN;
vec3 bumped(vec3 n, vec3 p, vec2 uv, vec3 tex, float k) {
  vec3 dx = dFdx(p), dy = dFdy(p);
  vec2 ux = dFdx(uv), uy = dFdy(uv);
  vec3 a = cross(dy, n), b = cross(n, dx);
  vec3 t = a * ux.x + b * uy.x, s = a * ux.y + b * uy.y;
  float m = inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-12));
  vec2 q = (tex.rb * 2.0 - 1.0) * k;
  return normalize(n + (t * q.x + s * q.y) * m);
}
`;
