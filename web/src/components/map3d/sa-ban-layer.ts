/**
 * Lớp tùy biến MapLibre vẽ sa bàn three.js chung ngữ cảnh WebGL và bộ đệm độ sâu với bản đồ (renderingMode "3d").
 * Cảnh three.js tính bằng mét cục bộ quanh điểm nhấn; ma trận mô hình đưa mét sang tọa độ Mercator của MapLibre.
 * Chỉ yêu cầu vẽ lại (`triggerRepaint`) trong lúc hoạt cảnh chạy, xong thì bản đồ về chế độ nghỉ, không tốn khung hình.
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from "maplibre-gl";
import { Camera, DirectionalLight, HemisphereLight, Matrix4, Scene, Vector3, WebGLRenderer } from "three";
import type { BuiltScene } from "./build-scene";

export type SaBanLayer = CustomLayerInterface & {
  /** Thay cảnh đang hiện; `animate` false thì hiện ngay (người dùng bật giảm chuyển động). */
  show: (input: { center: [number, number]; built: BuiltScene; animate: boolean }) => void;
  clear: () => void;
};

export const SA_BAN_LAYER_ID = "sa-ban-3d";

export function createSaBanLayer(mercator: typeof import("maplibre-gl").MercatorCoordinate): SaBanLayer {
  let map: MLMap | null = null;
  let renderer: WebGLRenderer | null = null;
  const camera = new Camera();
  const scene = new Scene();
  const local = new Matrix4();
  const mvp = new Matrix4();
  let current: { built: BuiltScene; start: number; done: boolean } | null = null;

  // Ánh sáng dịu kiểu sa bàn: trời sáng phủ đều, nắng xiên từ đông nam để mặt khối có sáng tối rõ mà không gắt.
  scene.add(new HemisphereLight("#f4f6f1", "#b9c0ad", 1.7));
  const sun = new DirectionalLight("#fff6e8", 1.9);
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
      renderer = new WebGLRenderer({ canvas: m.getCanvas(), context: gl, antialias: true });
      renderer.autoClear = false;
    },
    render(_gl, options: CustomRenderMethodInput) {
      if (!renderer || !current) return;
      if (!current.done) current.done = current.built.reveal((performance.now() - current.start) / 1000);
      // Ma trận chiếu theo khuyến nghị của MapLibre 5+ (`defaultProjectionData.mainMatrix`), nhân ma trận mô hình mét → Mercator.
      mvp.fromArray(options.defaultProjectionData.mainMatrix as unknown as number[]);
      camera.projectionMatrix.multiplyMatrices(mvp, local);
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
      renderer.resetState();
      renderer.render(scene, camera);
      if (!current.done) map?.triggerRepaint();
    },
    // Bản đồ đổi kiểu (`setStyle`) cũng gọi onRemove: chỉ bỏ bộ vẽ, giữ cảnh để khi lớp được gắn lại thì vẽ tiếp.
    // Giải phóng cảnh là việc của `clear()` (hook gọi khi gỡ).
    onRemove() {
      renderer?.dispose();
      renderer = null;
      map = null;
    },
    show({ center, built, animate }) {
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
      scene.add(built.group);
      current = { built, start: performance.now(), done: !animate };
      map?.triggerRepaint();
    },
    clear,
  };
}
