/**
 * Lớp tùy biến MapLibre vẽ sa bàn three.js chung ngữ cảnh WebGL và bộ đệm độ sâu với bản đồ (renderingMode "3d").
 * Cảnh three.js tính bằng mét cục bộ quanh điểm nhấn; ma trận mô hình đưa mét sang tọa độ Mercator của MapLibre.
 * Chỉ yêu cầu vẽ lại (`triggerRepaint`) trong lúc hoạt cảnh chạy, xong thì bản đồ về chế độ nghỉ, không tốn khung hình.
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import { Camera, DirectionalLight, HemisphereLight, Matrix4, Scene, Vector3, WebGLRenderer } from "three";
import type { BuiltScene } from "./build-scene";
import type { HazardEvent } from "./events";
import type { Hazard } from "./hazard";
import { createFrameSampler } from "./quality";

export type SaBanLayer = CustomLayerInterface & {
  /**
   * Thay cảnh đang hiện. `animate` là hoạt cảnh mọc lên (false thì hiện ngay); `motion` là mọi chuyển động còn lại (mưa, sóng
   * nước, gió): false khi người dùng bật giảm chuyển động, lúc đó thiên tai hiện thành một khung hình tĩnh.
   */
  show: (input: { center: [number, number]; built: BuiltScene; animate: boolean; motion: boolean }) => void;
  /** Đổi thiên tai của cảnh đang hiện (nhà đổi màu, mặt nước, mưa, gió); không làm gì khi chưa có cảnh. */
  setHazard: (h: Hazard) => void;
  /** Đổi thiên tai thứ hai của cảnh đang hiện (lũ quét, sạt lở, cháy rừng, hạn hán, động đất); không làm gì khi chưa có cảnh. */
  setEvent: (e: HazardEvent) => void;
  /** Số đo của khung vừa vẽ, cho hộp `?debug=1`; null khi chưa vẽ khung nào. */
  stats: () => SaBanStats | null;
  clear: () => void;
};

export type SaBanStats = { frameMs: number; calls: number; triangles: number; idle: boolean };

export const SA_BAN_LAYER_ID = "sa-ban-3d";

export type SaBanLayerHooks = {
  /**
   * Thời gian từng khung (ms): một lô khi hoạt cảnh mọc lên xong, rồi mỗi lô 30 khung chừng nào mưa, sóng nước hay gió còn
   * chạy. Dùng để tự hạ mức chất lượng, kể cả khi máy chỉ chậm lại lúc mưa to.
   */
  onFrameSample?: (frameMs: number[]) => void;
  /** Không tạo được bộ vẽ three.js trên ngữ cảnh của bản đồ: giao diện chuyển sang mô tả bằng chữ. */
  onError?: (error: unknown) => void;
};

export function createSaBanLayer(mercator: typeof import("maplibre-gl").MercatorCoordinate, hooks: SaBanLayerHooks = {}): SaBanLayer {
  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  const sampler = createFrameSampler();
  let lastRenderAt = 0;
  let emaMs = 0;
  let drawn = { calls: 0, triangles: 0 };
  const camera = new Camera();
  const scene = new Scene();
  const local = new Matrix4();
  const mvp = new Matrix4();
  let current: { built: BuiltScene; start: number; done: boolean; motion: boolean } | null = null;

  // Ánh sáng dịu kiểu sa bàn: trời sáng phủ đều, nắng xiên từ đông nam để mặt khối có sáng tối rõ mà không gắt.
  // Bão kéo mây thì cả hai đèn giảm cùng tỷ lệ (`built.lightScale()`).
  const SKY_INTENSITY = 1.7;
  const SUN_INTENSITY = 1.9;
  const sky = new HemisphereLight("#f4f6f1", "#b9c0ad", SKY_INTENSITY);
  scene.add(sky);
  const sun = new DirectionalLight("#fff6e8", SUN_INTENSITY);
  sun.position.set(0.6, 1, 0.45).multiplyScalar(300);
  scene.add(sun);

  const clear = () => {
    if (!current) return;
    scene.remove(current.built.group);
    current.built.dispose();
    current = null;
    map?.triggerRepaint();
  };

  return {
    id: SA_BAN_LAYER_ID,
    type: "custom",
    renderingMode: "3d",
    onAdd(m, gl) {
      map = m;
      try {
        renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl, antialias: true });
        renderer.autoClear = false;
      } catch (error) {
        renderer = null;
        hooks.onError?.(error);
      }
    },
    render(_gl, options: CustomRenderMethodInput) {
      if (!renderer || !current) return;
      const now = performance.now();
      const gap = now - lastRenderAt;
      if (lastRenderAt > 0 && gap < 1000) emaMs = emaMs === 0 ? gap : emaMs * 0.9 + gap * 0.1;
      lastRenderAt = now;
      // Chỉ đo khi chính cảnh này đang giữ vòng vẽ lại; bản đồ nghỉ rồi vẽ lại sau một lần kéo thanh trượt thì khoảng nghỉ không phải khung chậm.
      const looping = !current.done || (current.motion && current.built.animating());
      if (!looping) sampler.reset();
      const batch = looping ? sampler.push(now) : null;
      if (batch) hooks.onFrameSample?.(batch);
      if (!current.done) {
        current.done = current.built.reveal((now - current.start) / 1000);
        if (current.done) {
          const rest = sampler.flush();
          if (rest.length > 0) hooks.onFrameSample?.(rest);
        }
      }
      // Mưa, sóng nước và gió chạy theo thời gian kể từ lúc hiện cảnh; giảm chuyển động thì đứng ở khung đầu.
      current.built.tick(current.motion ? (now - current.start) / 1000 : 0);
      const light = current.built.lightScale();
      sky.intensity = SKY_INTENSITY * light;
      sun.intensity = SUN_INTENSITY * light;
      // Ma trận chiếu theo khuyến nghị của MapLibre 5+ (`defaultProjectionData.mainMatrix`), nhân ma trận mô hình mét → Mercator.
      mvp.fromArray(options.defaultProjectionData.mainMatrix as unknown as number[]);
      camera.projectionMatrix.multiplyMatrices(mvp, local);
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      renderer.resetState();
      renderer.render(scene, camera);
      drawn = { calls: renderer.info.render.calls, triangles: renderer.info.render.triangles };
      if (!current.done || (current.motion && current.built.animating())) map?.triggerRepaint();
    },
    // Bản đồ đổi kiểu (`setStyle`) cũng gọi onRemove: chỉ bỏ bộ vẽ, giữ cảnh để khi lớp được gắn lại thì vẽ tiếp.
    // Giải phóng cảnh là việc của `clear()` (hook gọi khi gỡ).
    onRemove() {
      renderer?.dispose();
      renderer = null;
      map = null;
    },
    show({ center, built, animate, motion }) {
      clear();
      const origin = mercator.fromLngLat(center, 0);
      const s = origin.meterInMercatorCoordinateUnits();
      // three.js: y lên, x đông, z nam. Mercator: z lên, x đông, y nam. Xoay quanh trục x rồi lật trục y.
      local
        .makeTranslation(origin.x, origin.y, origin.z ?? 0)
        .scale(new Vector3(s, -s, s))
        .multiply(new Matrix4().makeRotationX(Math.PI / 2));
      if (animate) built.reveal(0);
      else built.finishReveal();
      built.setMotion(motion);
      scene.add(built.group);
      current = { built, start: performance.now(), done: !animate, motion };
      // Dựng cảnh mới là một khung rất dài: không để nó lọt vào mẫu và kéo mức chất lượng xuống oan.
      sampler.reset();
      emaMs = 0;
      lastRenderAt = 0;
      map?.triggerRepaint();
    },
    setHazard(h) {
      if (!current) return;
      current.built.setHazard(h);
      map?.triggerRepaint();
    },
    setEvent(e) {
      if (!current) return;
      current.built.setEvent(e);
      map?.triggerRepaint();
    },
    stats() {
      if (lastRenderAt === 0) return null;
      return { frameMs: emaMs, calls: drawn.calls, triangles: drawn.triangles, idle: performance.now() - lastRenderAt > 1000 };
    },
    clear,
  };
}
