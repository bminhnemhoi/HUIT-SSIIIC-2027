/** Chữ tiếng Việt cho sa bàn: dòng trên bảng điều khiển và câu mô tả đọc cho trình đọc màn hình (aria-live). */
import { type AreaResult, KIND_LABEL_VI } from "./classify";
import type { Scene } from "./generate";

const coord = (v: number) => v.toFixed(4).replace(".", ",");
const pct = (v: number) => `${Math.round(v * 100)} %`;

export function confidenceVi(auto: AreaResult): string {
  if (auto.kind === null) return "Chưa đủ dữ liệu để nhận diện; hãy chọn kiểu";
  if (auto.uncertain) return `Chưa chắc (độ tin cậy ${pct(auto.confidence)}); kiểm lại và đổi kiểu nếu sai`;
  return `Tự nhận diện · độ tin cậy ${pct(auto.confidence)}`;
}

export function realShareVi(scene: Scene): string {
  if (scene.buildingSimulatedShare === null || scene.buildingSimulatedShare === 1) return "Toàn cảnh là mô phỏng theo kiểu khu vực";
  return `Nhà từ dữ liệu thật: ${pct(1 - scene.buildingSimulatedShare)}; cây, ruộng và phần còn lại mô phỏng`;
}

export function describeSaBan({
  center: [lng, lat],
  scene,
  auto,
  override,
}: {
  center: [number, number];
  scene: Scene;
  auto: AreaResult;
  override: boolean;
}): string {
  const n = (t: string) => scene.objects.filter((o) => o.type === t).length;
  const houses = n("nha_thap") + n("cao_oc");
  const parts = [`${houses} nhà`, `${n("cay")} cây`];
  if (n("cao_oc") > 0) parts.push(`trong đó ${n("cao_oc")} cao ốc`);
  if (n("thua_ruong") > 0) parts.push(`${n("thua_ruong")} thửa ruộng`);
  const how = override ? "kiểu do người dùng chọn tay" : confidenceVi(auto).toLowerCase();
  return `Sa bàn 3D mô phỏng quanh điểm ${coord(lat)}° B, ${coord(lng)}° Đ, bán kính 200 m: ${KIND_LABEL_VI[scene.kind]} (${how}). Có ${parts.join(", ")}. ${realShareVi(scene)}.`;
}
