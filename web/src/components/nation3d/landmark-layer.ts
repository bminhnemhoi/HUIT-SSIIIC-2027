/** Vẽ danh thắng: chỉ nạp mẫu khi bay tới gần, xa thì dùng bản gọn. Dùng chung máy quay và ánh sáng với lớp nhà cả nước. */
import { BufferAttribute, BufferGeometry, DoubleSide, LessDepth, Mesh, Scene, ShaderMaterial, type Camera, type IUniform, type WebGLRenderer } from "three";
import { LANDMARK_DIR, parseLandmark, type Landmark } from "./landmarks";
import { LANDMARK_FRAG, LANDMARK_SHADOW_VERT, LANDMARK_VERT, SHADOW_FRAG } from "./shaders";
import { DEM_Z, demAt } from "./tiles";

const LOAD_M = 16000;
const DROP_M = 40000;
const FINE_M = 2600;
/** Nhỏ hơn tỉ lệ này so với khoảng cách thì không đáng vẽ. */
const TINY = 1 / 420;
/** Cầu thấp nhìn từ vài cây số: lớp sóng kéo độ sâu về phía mắt nhiều hơn công trình nên lấn mất mặt cầu. Công trình đứng trên nước kéo hơn mặt sóng. */
const OVER_WATER_VERT = LANDMARK_VERT.replace("clipPull(vWorld, 0.4)", "clipPull(vWorld, 4.0 + length(uEye - vWorld) * 0.0033)");

type Item = { mark: Landmark; x: number; y: number; state: "none" | "loading" | "ready"; z: number; body: Mesh[]; shade: Mesh | null; retryAt: number };

export function createLandmarkLayer(marks: Landmark[], u: Record<string, IUniform>, dem: (x: number, y: number) => Promise<Uint8ClampedArray | null>, repaint: () => void) {
  const abort = new AbortController();
  const scene = new Scene();
  const body = new ShaderMaterial({ vertexShader: LANDMARK_VERT, fragmentShader: LANDMARK_FRAG, uniforms: u, side: DoubleSide });
  const overWater = new ShaderMaterial({ vertexShader: OVER_WATER_VERT, fragmentShader: LANDMARK_FRAG, uniforms: u, side: DoubleSide });
  const shade = new ShaderMaterial({ vertexShader: LANDMARK_SHADOW_VERT, fragmentShader: SHADOW_FRAG, uniforms: u, side: DoubleSide, transparent: true, depthWrite: true, depthFunc: LessDepth });
  const items: Item[] = marks.map((mark) => ({ mark, x: (mark.lon + 180) / 360, y: (1 - Math.asinh(Math.tan((mark.lat * Math.PI) / 180)) / Math.PI) / 2, state: "none", z: 0, body: [], shade: null, retryAt: 0 }));

  /** Chân công trình: mặt đất ở tâm; với cầu và đảo là mực nước, tức chỗ thấp nhất quanh đó. */
  const baseOf = async (it: Item) => {
    const n = 2 ** DEM_Z;
    const at = async (x: number, y: number) => {
      const t = await dem(Math.floor(x * n), Math.floor(y * n));
      return t ? demAt(t, (x * n) % 1, (y * n) % 1) : 0;
    };
    if (it.mark.mat_0 === "dat") return at(it.x, it.y);
    const r = Math.max(it.mark.dai, it.mark.rong, 60) / 2 / (40075017 * Math.cos((it.mark.lat * Math.PI) / 180));
    const ring = await Promise.all(Array.from({ length: 16 }, (_, i) => at(it.x + Math.cos(i * 0.3927) * r * (i % 2 ? 1 : 0.4), it.y + Math.sin(i * 0.3927) * r * (i % 2 ? 1 : 0.4))));
    return Math.min(...ring);
  };

  const load = async (it: Item) => {
    it.state = "loading";
    try {
      const [buf, z] = await Promise.all([fetch(`${LANDMARK_DIR}/${it.mark.id}.bin`, { signal: abort.signal }).then((r) => (r.ok ? r.arrayBuffer() : Promise.reject(new Error(String(r.status))))), baseOf(it)]);
      if (abort.signal.aborted) return;
      it.z = z;
      const geos = parseLandmark(buf, it.mark.goc).map((s) => {
        const g = new BufferGeometry();
        g.setAttribute("position", new BufferAttribute(s.position, 3));
        g.setAttribute("normal", new BufferAttribute(s.normal, 3));
        g.setAttribute("aPaint", new BufferAttribute(s.color, 4));
        g.setIndex(new BufferAttribute(s.index, 1));
        return g;
      });
      it.body = geos.map((g) => new Mesh(g, it.mark.mat_0 === "dat" ? body : overWater));
      it.shade = new Mesh(geos.at(-1)!, shade);
      it.shade.renderOrder = 1;
      for (const m of [...it.body, it.shade]) {
        m.frustumCulled = false;
        m.matrixAutoUpdate = false;
        m.visible = false;
        scene.add(m);
      }
      it.state = "ready";
      repaint();
    } catch {
      it.state = "none";
      it.retryAt = performance.now() + 4000;
    }
  };
  const drop = (it: Item) => {
    scene.remove(...it.body, ...(it.shade ? [it.shade] : []));
    it.body.forEach((m) => m.geometry.dispose());
    Object.assign(it, { body: [], shade: null, state: "none" });
  };

  return {
    /** `c`: tâm nhìn Mercator 0–1; `flat`: một mét ở vĩ độ tâm nhìn. */
    render(renderer: WebGLRenderer, camera: Camera, c: { x: number; y: number }, flat: number, cosLat: number) {
      let seen = 0;
      const eye = u.uEye.value as { x: number; y: number; z: number };
      for (const it of items) {
        const [x, y] = [(it.x - c.x) / flat, (c.y - it.y) / flat];
        const far = Math.hypot(x, y);
        if (it.state === "ready" && far > DROP_M) drop(it);
        const size = Math.max(it.mark.cao, it.mark.dai, it.mark.rong);
        const d = Math.hypot(x - eye.x, y - eye.y, it.z - eye.z);
        const show = size / Math.max(d, 1) > TINY;
        if (it.state === "none" && far < LOAD_M && show && performance.now() > it.retryAt) void load(it);
        if (it.state !== "ready") continue;
        const fine = d < FINE_M + size * 4 ? 0 : 1;
        it.body.forEach((m, i) => (m.visible = show && i === fine));
        it.shade!.visible = show && it.mark.mat_0 === "dat" && d < 5200;
        const k = cosLat / Math.cos((it.mark.lat * Math.PI) / 180);
        for (const m of [...it.body, it.shade!]) {
          m.matrix.makeScale(k, k, 1).setPosition(x, y, it.z);
          m.matrixWorldNeedsUpdate = true;
        }
        if (show) seen++;
      }
      if (seen) renderer.render(scene, camera);
      return seen;
    },
    dispose() {
      abort.abort();
      items.forEach(drop);
      body.dispose();
      overWater.dispose();
      shade.dispose();
    },
  };
}
