import type { Map as MLMap } from "maplibre-gl";

/**
 * Lớp phủ gắn vào bản đồ từ một thành phần riêng (vẽ vùng, nguy cơ, tuyến, vùng tìm) thay vì từ `incident-map.tsx`. Bản đồ
 * dựng lại khi đổi sáng/tối, và lúc đó React có thể chạy một lượt effect với đối tượng bản đồ vừa gỡ.
 */
export function mapAlive(map: MLMap | null): map is MLMap {
  return map !== null && !map._removed;
}

/** Gỡ các lớp rồi gỡ nguồn. Bản đồ đã bị gỡ thì lớp mất theo, không làm gì. */
export function removeOverlay(map: MLMap, layers: readonly string[], sources: readonly string[]): void {
  if (!mapAlive(map)) return;
  for (const id of layers) if (map.getLayer(id)) map.removeLayer(id);
  for (const id of sources) if (map.getSource(id)) map.removeSource(id);
}

/** Lớp mốc để chèn bên dưới; mốc chưa có thì `undefined` (MapLibre đặt lên trên cùng). */
export function beneath(map: MLMap, id: string): string | undefined {
  return map.getLayer(id) ? id : undefined;
}
