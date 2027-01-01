import { drawIcon } from "./geo";

/**
 * Mẫu gạch chéo để tô vùng (`fill-pattern`), thêm vào bản đồ với `pixelRatio: 2`. Một chiều: thiếu dữ liệu, vùng im lặng
 * (DESIGN.md "gạch chéo"). Hai chiều: vùng chặn đường.
 */
export function hatchImage({ color, size = 8, width = 1.2, cross = false }: { color: string; size?: number; width?: number; cross?: boolean }) {
  return drawIcon(size, size, (ctx) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    // Kéo nét qua cả hai góc còn lại để các ô mẫu ghép liền, không hở ở chỗ nối.
    for (const d of [-size, 0, size]) {
      ctx.moveTo(d - 1, size + 1);
      ctx.lineTo(d + size + 1, -1);
      if (cross) {
        ctx.moveTo(d - 1, -1);
        ctx.lineTo(d + size + 1, size + 1);
      }
    }
    ctx.stroke();
  });
}
