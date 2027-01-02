"use client";

/** Thử mức nước giả định ngay trên cảnh Đông Hòa của Bàn trực, và tìm chỗ khô gần nhất cho sự vụ đã rõ căn nhà. */
import type { Map as MLMap } from "maplibre-gl";
import { XIcon } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { MapInset } from "@/components/map/incident-map";
import { Button } from "@/components/ui/button";
import { countsRaised, pickHouse, spareAt, type World3D } from "@/components/province3d/data";
import { routeToDry } from "@/components/province3d/network";
import type { WorldLayer } from "@/components/province3d/world-layer";
import { ABS, FLY_MS, boxOf, roomy } from "./marks";

/** Ngày đo 20/11/2025, cùng ngày với lớp nước của cảnh. */
const DAY = 0;
const num = new Intl.NumberFormat("vi-VN");
const one = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const sum = (c: readonly number[]) => c.reduce((a, b) => a + b, 0);

export function WaterTool({ stage, at, inset, reduced, onClose }: { stage: { map: MLMap; layer: WorldLayer; world: World3D }; at: [number, number] | null; inset: MapInset; reduced: boolean; onClose: () => void }) {
  const { map, layer, world } = stage;
  const [rise, setRise] = useState(0);
  const [lon, lat] = at ?? [null, null];
  const spot = lon == null || lat == null ? "" : `${lon},${lat}`;
  // Nhớ theo chỗ: chọn sự vụ khác thì phải bấm tìm lại.
  const [asked, setAsked] = useState("");
  const house = useMemo(() => (lon == null || lat == null ? -1 : pickHouse(world.houses, ...layer.toLocal([lon, lat]), 35)), [world, layer, lon, lat]);
  const finding = asked !== "" && asked === spot && house >= 0;
  const path = useMemo(
    () => (finding ? routeToDry(world.net, [world.houses.x[house], world.houses.y[house]], (x, y) => spareAt(world, DAY, x, y), DAY, rise) : null),
    [finding, world, house, rise],
  );
  const base = useMemo(() => sum(world.meta.counts[DAY]), [world]);
  const total = useMemo(() => (rise > 0 ? sum(countsRaised(world.houses, DAY, rise)) : base), [world, rise, base]);

  useEffect(() => layer.setRise(rise), [layer, rise]);
  useEffect(() => () => layer.setRise(0), [layer]);
  useEffect(() => {
    if (!path) return;
    layer.setHouseRoute(path.pts);
    layer.setRoute("house", 1);
    return () => layer.setHouseRoute(null);
  }, [layer, path]);
  // Chỉ thu khung khi vừa bấm tìm; kéo mức nước thì khung đứng yên.
  const show = () => {
    setAsked(spot);
    const p = routeToDry(world.net, [world.houses.x[house], world.houses.y[house]], (x, y) => spareAt(world, DAY, x, y), DAY, rise);
    if (p) map.fitBounds(boxOf(p.pts.map(([x, y]) => layer.toLngLat(x, y))), { ...ABS, padding: roomy(inset), maxZoom: 17, pitch: 50, bearing: map.getBearing(), duration: reduced ? 0 : FLY_MS });
  };

  return (
    <section aria-label="Thử mức nước" className="grid w-72 gap-3 rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink shadow-float">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-semibold">Thử mức nước</h2>
        <button type="button" onClick={onClose} aria-label="Đóng thử mức nước" className="-my-2 -mr-2 grid size-9 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink">
          <XIcon className="size-4" aria-hidden />
        </button>
      </div>
      <div>
        <div className="flex items-baseline justify-between gap-2">
          <label htmlFor="ban-nuoc-len">Nước lên thêm</label>
          <output htmlFor="ban-nuoc-len" className="font-semibold tabular">{one.format(rise)} m</output>
        </div>
        <input id="ban-nuoc-len" type="range" min={0} max={2} step={0.1} value={rise} onChange={(e) => setRise(Number(e.target.value))} aria-valuetext={`${one.format(rise)} mét, giả định`} className="h-6 w-full cursor-pointer accent-primary" />
      </div>
      <p role="status" className="grid gap-1">
        <span className="text-ui-2xl leading-none font-bold tabular">{num.format(total)}</span>
        <span className="text-ink-soft tabular">nhà ngập ở phường Đông Hòa, thêm {num.format(total - base)} nhà</span>
      </p>
      {house >= 0 && (
        <>
          <Button variant="secondary" onClick={show}>
            Tìm chỗ khô gần nhất
          </Button>
          {finding && (
            <p role="status">
              {path ? (
                <>
                  <b className="font-semibold tabular">Cách {path.km < 1 ? `${num.format(Math.round(path.km * 100) * 10)} m` : `${one.format(path.km)} km`}</b>
                  {path.floodedKm >= 0.05 ? `, có ${one.format(path.floodedKm)} km ngập từ 0,5 m` : ", không đoạn nào ngập 0,5 m"}. Đội cần xác minh tại chỗ.
                </>
              ) : (
                "Không tìm được đường. Gọi đội xác minh."
              )}
            </p>
          )}
        </>
      )}
      <p className="text-ui-xs text-ink-soft">Giả định trên mực nước 20/11/2025, không phải dự báo.</p>
    </section>
  );
}
