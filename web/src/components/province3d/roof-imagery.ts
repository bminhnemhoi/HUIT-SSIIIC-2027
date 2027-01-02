/**
 * Ảnh vệ tinh phủ lên mái nhà. Hai tấm ảnh cuộn quanh chỗ đang nhìn (mức 18 cho gần, mức 16 cho xa hơn); mỗi tấm
 * 16 × 16 ô, ô ra khỏi vùng nhìn thì nhường chỗ cho ô mới. Ảnh tải trực tuyến để hiển thị, không lưu lại.
 * Chưa có ô nào (mất mạng, không có khóa) thì mái dùng màu trung tính như cũ.
 */
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, NearestFilter, RedFormat, RepeatWrapping, RGBAFormat, Texture, Vector2, Vector4, type WebGLRenderer } from "three";

const N = 16;
const TILE = 256;
const MAX_LOADING = 8;
const UPLOADS_PER_FRAME = 2;
const FADE_STEP = 16;
/** Ô mức 16 giữ trong bộ nhớ để đọc màu mái và chỗ có cây xanh: mỗi điểm khoảng 2,3 m, cả phường chỉ khoảng 200 ô. */
const PX = 256;
const SURVEY_Z = 16;
const SURVEY_LOADING = 12;

type Slot = { key: string; state: "empty" | "loading" | "ready" | "failed"; bitmap?: ImageBitmap; retryAt: number };
export type RoofLevel = ReturnType<typeof createLevel>;

/** `origin` là gốc cục bộ theo Mercator [0, 1]; `unit` là số đơn vị Mercator trên một mét. */
function createLevel(z: number, radius: number, minZoom: number, origin: { x: number; y: number }, unit: number) {
  const size = 2 ** z;
  const base = [Math.floor((origin.x * size) / N) * N, Math.floor((origin.y * size) / N) * N];
  const color = new DataTexture(null, N * TILE, N * TILE, RGBAFormat);
  color.wrapS = color.wrapT = RepeatWrapping;
  color.magFilter = LinearFilter;
  color.minFilter = LinearMipmapLinearFilter;
  color.generateMipmaps = true;
  // Chỉ cấp bộ nhớ, chưa có dữ liệu: từng ô được chép vào sau.
  color.source.dataReady = false;
  color.needsUpdate = true;
  const mask = new DataTexture(new Uint8Array(N * N), N, N, RedFormat);
  mask.wrapS = mask.wrapT = RepeatWrapping;
  mask.magFilter = mask.minFilter = NearestFilter;
  mask.unpackAlignment = 1;
  mask.needsUpdate = true;
  return {
    z,
    size,
    radius,
    minZoom,
    base,
    color,
    mask,
    slots: Array.from({ length: N * N }, (): Slot => ({ key: "", state: "empty", retryAt: 0 })),
    /** Từ mét cục bộ sang tọa độ ô: xy là gốc, z là số ô trên một mét. */
    place: new Vector4(origin.x * size - base[0], origin.y * size - base[1], unit * size, radius),
    center: new Vector2(-999, -999),
  };
}

export const tileSlot = (x: number, y: number) => (((y % N) + N) % N) * N + (((x % N) + N) % N);

export function createRoofImagery(url: (z: number, x: number, y: number) => string, origin: { x: number; y: number }, unit: number, enabled = true) {
  const levels = [createLevel(18, 6.5, 15, origin, unit), createLevel(16, 7.5, 13.2, origin, unit)];
  const abort = new AbortController();
  let loading = 0;
  let version = 0;
  const probe = typeof OffscreenCanvas === "undefined" ? null : new OffscreenCanvas(PX, PX).getContext("2d", { willReadFrequently: true });

  const request = (l: RoofLevel, s: Slot, x: number, y: number) => {
    const key = `${x}/${y}`;
    s.bitmap?.close();
    s.bitmap = undefined;
    s.key = key;
    s.state = "loading";
    loading++;
    fetch(url(l.z, x, y), { signal: abort.signal, priority: "low" })
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
      .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
      .then((bmp) => {
        if (s.key !== key || abort.signal.aborted) return bmp.close();
        s.bitmap = bmp;
      })
      .catch(() => {
        if (s.key !== key) return;
        s.state = "failed";
        s.retryAt = performance.now() + 15000;
      })
      .finally(() => loading--);
  };

  const survey = new Map<string, Uint8ClampedArray | "loading" | "failed">();
  const queue: { x: number; y: number; key: string }[] = [];
  let surveying = 0;
  const size = 2 ** SURVEY_Z;
  const tileOf = (x: number, y: number) => [origin.x * size + x * unit * size, origin.y * size - y * unit * size];
  const pump = () => {
    while (probe && surveying < SURVEY_LOADING && queue.length) {
      const t = queue.shift()!;
      surveying++;
      // Nhà và cây chờ đúng ảnh này mới dựng, nên không xếp sau ảnh nền.
      fetch(url(SURVEY_Z, t.x, t.y), { signal: abort.signal, priority: "high" })
        .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(String(r.status)))))
        .then((b) => createImageBitmap(b, { colorSpaceConversion: "none", premultiplyAlpha: "none" }))
        .then((bmp) => {
          probe.drawImage(bmp, 0, 0, PX, PX);
          bmp.close();
          survey.set(t.key, probe.getImageData(0, 0, PX, PX).data);
        })
        .catch(() => survey.set(t.key, "failed"))
        .finally(() => {
          surveying--;
          version++;
          if (!abort.signal.aborted) pump();
        });
    }
  };

  return {
    levels,
    /** Xin ảnh khảo sát quanh một điểm; `first` thì chen lên đầu hàng. Trả về true khi đã có đủ (hoặc chắc chắn không có). */
    survey(x: number, y: number, r: number, first = false): boolean {
      if (!enabled || !probe) return true;
      const [ax, ay] = tileOf(x - r, y + r);
      const [bx, by] = tileOf(x + r, y - r);
      let done = true;
      for (let ty = Math.floor(ay); ty <= Math.floor(by); ty++)
        for (let tx = Math.floor(ax); tx <= Math.floor(bx); tx++) {
          const key = `${tx}/${ty}`;
          const s = survey.get(key);
          if (s === "loading" && first) {
            const i = queue.findIndex((t) => t.key === key);
            if (i > 0) queue.unshift(...queue.splice(i, 1));
          }
          if (s === undefined) {
            survey.set(key, "loading");
            if (first) queue.unshift({ x: tx, y: ty, key });
            else queue.push({ x: tx, y: ty, key });
          }
          if (s === undefined || s === "loading") done = false;
        }
      pump();
      return done;
    },
    /** Tăng mỗi khi có thêm ô ảnh gần, để lớp chi tiết biết mà dựng lại. */
    version: () => version,
    /** Màu ảnh (0–1) tại một điểm cục bộ; null khi ô chưa về. Trung bình 3 × 3 điểm, mỗi điểm khoảng 2,3 m. */
    colorAt(x: number, y: number, wide = 1): { r: number; g: number; b: number } | null {
      const [tx, ty] = tileOf(x, y);
      const [ix, iy] = [Math.floor(tx), Math.floor(ty)];
      const px = survey.get(`${ix}/${iy}`);
      if (!px || typeof px === "string") return null;
      const [cx, cy] = [Math.floor((tx - ix) * PX), Math.floor((ty - iy) * PX)];
      let [r, g, b, n] = [0, 0, 0, 0];
      for (let j = -wide; j <= wide; j++)
        for (let i = -wide; i <= wide; i++) {
          const k = (Math.min(Math.max(cy + j, 0), PX - 1) * PX + Math.min(Math.max(cx + i, 0), PX - 1)) * 4;
          r += px[k];
          g += px[k + 1];
          b += px[k + 2];
          n += 255;
        }
      return { r: r / n, g: g / n, b: b / n };
    },
    /** Gọi mỗi khung hình: xin ô còn thiếu quanh điểm nhìn, đưa ô đã tải lên card đồ họa, cho hiện dần. Trả về true khi còn việc. */
    update(renderer: WebGLRenderer, at: { x: number; y: number }, zoom: number): boolean {
      let busy = false;
      let uploads = 0;
      for (const l of levels) {
        if (zoom < l.minZoom) continue;
        const cx = at.x * l.size;
        const cy = at.y * l.size;
        l.center.set(cx - l.base[0], cy - l.base[1]);
        const want: [number, number, number][] = [];
        for (let y = Math.floor(cy - l.radius); y <= cy + l.radius; y++)
          for (let x = Math.floor(cx - l.radius); x <= cx + l.radius; x++) {
            const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
            if (d <= l.radius) want.push([d, x, y]);
          }
        want.sort((a, b) => a[0] - b[0]);
        let touched = false;
        const m = l.mask.image.data as Uint8Array;
        for (const [, x, y] of want) {
          const i = tileSlot(x, y);
          const s = l.slots[i];
          if (s.key !== `${x}/${y}` || (s.state === "failed" && performance.now() > s.retryAt)) {
            if (m[i]) {
              m[i] = 0;
              touched = true;
            }
            busy = true;
            if (loading < MAX_LOADING) request(l, s, x, y);
            continue;
          }
          if (s.state === "loading") {
            busy = true;
            if (!s.bitmap || uploads >= UPLOADS_PER_FRAME) continue;
            const t = new Texture(s.bitmap);
            t.flipY = false;
            t.generateMipmaps = false;
            t.needsUpdate = true;
            renderer.copyTextureToTexture(t, l.color, null, new Vector2((i % N) * TILE, Math.floor(i / N) * TILE));
            t.dispose();
            s.bitmap.close();
            s.bitmap = undefined;
            s.state = "ready";
            uploads++;
          }
          if (s.state === "ready" && m[i] < 255) {
            m[i] = Math.min(255, m[i] + FADE_STEP);
            touched = busy = true;
          }
        }
        if (touched) l.mask.needsUpdate = true;
      }
      return busy;
    },
    dispose() {
      abort.abort();
      for (const l of levels) {
        l.color.dispose();
        l.mask.dispose();
        for (const s of l.slots) s.bitmap?.close();
      }
    },
  };
}
