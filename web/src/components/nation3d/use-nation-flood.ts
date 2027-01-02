import type { Map as MLMap, Marker } from "maplibre-gl";
import { useEffect, useMemo, useState } from "react";
import { layerOf, type HazardKind, type Hazards } from "@/components/province3d/hazard-data";
import { boxAround, cellsOf, useHazardCells, useHazardLayers } from "@/components/province3d/use-hazards";
import { VN } from "./boot";
import type { BBox4 } from "./communes";
import { floodShapes } from "./flood-mask";
import { NATION_LAYER_ID, type NationLayer } from "./house-layer";
import { blend, clipTo, isFine, softened, withEvent, type EventFlood, type Shape } from "./scope";

/** Từ mức này một ô ngập 160 m đã to hơn 20 điểm ảnh: cần bản mịn. */
const FINE_ZOOM = 12.8;

/** Vẽ thiên tai lên bản đồ cả nước; lại gần thì tự thay vùng ngập bằng bản 20 m nơi máy chủ có, nơi khác làm mềm mép ô. */
export function useNationFlood(stage: { map: MLMap; Ctor: typeof Marker; layer: NationLayer } | null, shapes: Shape[], picked: Hazards | undefined, on: Record<HazardKind, boolean>, day: number, event?: EventFlood) {
  const map = stage?.map ?? null;
  /** Khung nửa độ đang nhìn khi đã phóng gần, để xin bản ngập 20 m dù người dùng chưa chọn xã nào. */
  const [look, setLook] = useState("");
  useEffect(() => {
    if (!map) return;
    const read = () => {
      const { lng, lat } = map.getCenter();
      const inside = lng > VN[0] && lng < VN[2] && lat > VN[1] && lat < VN[3];
      setLook(map.getZoom() >= FINE_ZOOM && inside ? boxAround([lng, lat]).join() : "");
    };
    map.on("moveend", read);
    return () => void map.off("moveend", read);
  }, [map]);
  const lookBox = useMemo(() => (look ? (look.split(",").map(Number) as BBox4) : null), [look]);
  const cells = useMemo(() => (lookBox ? cellsOf(lookBox) : []), [lookBox]);
  const nearby = useHazardCells(cells);
  // Nơi chưa có bản 20 m thì giữ nguyên bản cả nước, không vẽ lại lớp ngập cho khỏi chớp.
  const fine = useMemo(() => (shapes.length ? cells.flatMap((box, i) => (isFine(nearby[i]) ? [{ box, data: clipTo(nearby[i], shapes) }] : [])) : []), [nearby, cells, shapes]);
  const drawn = useMemo(() => {
    if (!picked || !lookBox) return withEvent(picked, event);
    // Nước ngoài khung nửa độ vẫn thấy ở chân trời, nên khung làm mềm rộng hơn một chút.
    const [w, s, e, n] = lookBox;
    const soft = softened(picked, [w - 0.1, s - 0.1, e + 0.1, n + 0.1]);
    return withEvent(fine.reduce((all, c) => blend(all, c.data, c.box), soft), event);
  }, [picked, fine, lookBox, event]);
  useHazardLayers(map, stage?.Ctor ?? null, drawn, on, day, NATION_LAYER_ID, false);
  useEffect(() => {
    stage?.layer.setFlood(on.flood && drawn ? floodShapes(layerOf(drawn, "flood")?.data?.features ?? []) : []);
  }, [stage, drawn, on.flood]);
  // Nước lũ nhìn gần cùng màu phù sa với sông: giữ viền sáng tới khi mặt đất nhìn gần tự vẽ viền. Lớp ngập dựng lại mỗi khi một trong các mục dưới đổi.
  useEffect(() => {
    if (!map?.getLayer("tt-ngap-1")) return;
    map.setPaintProperty("tt-ngap-1", "line-opacity", ["interpolate", ["linear"], ["zoom"], 15.6, 1, 16.6, 0.35]);
    map.setPaintProperty("tt-ngap-1", "line-width", ["interpolate", ["linear"], ["zoom"], 13, 1, 15, 1.8]);
  }, [map, drawn, on, day]);
}
