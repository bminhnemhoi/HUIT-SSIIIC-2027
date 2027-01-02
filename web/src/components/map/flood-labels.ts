/** Chỗ đặt nhãn độ sâu cạnh vùng ngập (điểm ảnh màn hình), tránh đè lên đội, sự vụ và nhãn khác. */
export type Box = { x0: number; y0: number; x1: number; y1: number };
export type Zone = { id: number; code: string; box: Box; w: number };
const H = 20;
const GAP = 4;

const around = (x: number, y: number, w: number): Box => ({ x0: x - w / 2, y0: y - H / 2, x1: x + w / 2, y1: y + H / 2 });
const hits = (a: Box, b: Box) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;

/** Mỗi vùng tối đa một nhãn; hết chỗ trống thì bỏ nhãn, rê chuột vào vùng vẫn đọc được độ sâu. */
export function placeFloodLabels(zones: Zone[], taken: Box[], view: Box): { id: number; code: string; x: number; y: number }[] {
  const used = [...taken];
  const out: { id: number; code: string; x: number; y: number }[] = [];
  for (const { id, code, box, w } of zones) {
    const b = { x0: Math.max(box.x0, view.x0), y0: Math.max(box.y0, view.y0), x1: Math.min(box.x1, view.x1), y1: Math.min(box.y1, view.y1) };
    if (b.x0 >= b.x1 || b.y0 >= b.y1) continue;
    const [cx, cy, near] = [(b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, H / 2 + GAP];
    const beside: [number, number][] = [[cx, b.y0 - near], [cx, b.y1 + near], [b.x1 + w / 2 + GAP, cy], [b.x0 - w / 2 - GAP, cy]];
    const within: [number, number][] = [[cx, b.y0 + near], [cx, b.y1 - near], [cx, cy]];
    const roomy = b.x1 - b.x0 > w && b.y1 - b.y0 > H * 3;
    for (const [x, y] of roomy ? [...within, ...beside] : beside) {
      const at = around(x, y, w);
      if (at.x0 < view.x0 || at.y0 < view.y0 || at.x1 > view.x1 || at.y1 > view.y1 || used.some((u) => hits(u, at))) continue;
      used.push(at);
      out.push({ id, code, x, y });
      break;
    }
  }
  return out;
}
