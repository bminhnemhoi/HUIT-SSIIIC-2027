import { useMemo } from "react";
import { useHouseholdReview } from "@/lib/api/gd1-queries";
import { useHouseholdMap } from "@/lib/api/queries-households";
import { householdStateVi } from "@/lib/household-state";
import { onWater, pickHouse, toLocal, type World3D } from "./data";
import type { CareHome } from "./house-card";

/** Hộ đã rõ là an toàn thì thôi không nhắc. */
const SETTLED = ["da_so_tan", "o_lai_an_toan", "da_kiem_tra"];
/** Nhà một tầng là đặc điểm căn nhà, chưa đủ để coi là hộ cần ưu tiên. */
const NOT_CARE = "Nhà một tầng";
/** Điểm khai báo cách nhà quá mức này (m) thì không gán vào căn nào. */
const MATCH_M = 40;
/** Quanh điểm khai báo trong tầm này (m) không có nhà nào (ngoài biển, giữa rừng) thì tọa độ sai, không vẽ. */
const LOST_M = 300;

/** Hộ cần ưu tiên nằm trong khung cảnh. Máy chủ quyết vai nào được xem; vai khác nhận danh sách rỗng. */
export function useCareHomes(world: World3D | null): CareHome[] {
  const map = useHouseholdMap(world != null);
  const review = useHouseholdReview(1, 200);
  return useMemo(() => {
    if (!world || !map.data) return [];
    const flags = new Map((review.data?.rows ?? []).map((r) => [r.household_id, r.flags.filter((f) => f !== NOT_CARE)]));
    const [x0, y0, x1, y1] = world.meta.extent;
    const out: CareHome[] = [];
    for (const { geometry, properties: p } of map.data.features) {
      const notes = flags.get(p.household_id) ?? (p.cannot_self_move ? ["Người không tự di chuyển được"] : []);
      if (!notes.length || SETTLED.includes(p.state)) continue;
      const at = geometry.coordinates as [number, number];
      const [x, y] = toLocal(world.meta.origin, at);
      if (x < x0 || x > x1 || y < y0 || y > y1) continue;
      if (!world.houses.x.some((hx, k) => Math.abs(hx - x) < LOST_M && Math.hypot(hx - x, world.houses.y[k] - y) < LOST_M)) continue;
      const i = pickHouse(world.houses, x, y, MATCH_M);
      // Sát bờ thì trong 300 m vẫn có nhà: điểm rơi xuống mặt nước mà không trúng căn nào cũng là tọa độ sai.
      if (i < 0 && onWater(world.sea, world.meta.sea.box, x, y)) continue;
      out.push({ id: p.household_id, at, members: p.members, notes, state: householdStateVi(p.state), off: i < 0 ? null : Math.round(Math.hypot(world.houses.x[i] - x, world.houses.y[i] - y)) });
    }
    return out;
  }, [world, map.data, review.data]);
}
