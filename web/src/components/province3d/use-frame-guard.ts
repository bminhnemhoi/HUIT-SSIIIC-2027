import type { Map as MLMap } from "maplibre-gl";
import { useEffect, useRef, type RefObject } from "react";
import { drawsOnCpu, sharpRatio } from "./gpu";
import type { WorldLayer } from "./world-layer";

/** Giữ cảnh 3D mượt trên máy yếu. Dùng chung cho màn Toàn cảnh và bản đồ 3D của Bàn trực. */
export function useFrameGuard(mapRef: RefObject<MLMap | null>, layerRef: RefObject<WorldLayer | null>, active: boolean, comparing = false) {
  const quality = useRef(0);
  // Tự giảm tải: ba lô khung liên tiếp dưới 55 khung/giây thì hạ độ phân giải, rồi bỏ bóng đổ.
  useEffect(() => {
    const m = mapRef.current;
    const layer = layerRef.current;
    if (!active || !m || !layer) return;
    let last = 0;
    let buf: number[] = [];
    let slow = 0;
    let fast = 0;
    let tries = 0;
    const from = quality.current;
    // Máy không có card đồ họa vẽ ở mức thấp ngay từ đầu, không bao giờ được nâng lên.
    const full = drawsOnCpu() ? 0.5 : sharpRatio();
    const apply = (n: number) => {
      const was = quality.current;
      quality.current = n;
      // Bỏ phần vẽ dư trước, rồi mới giảm nét, sau cùng mới bỏ bóng đổ.
      const r = Math.min(full, n >= 4 ? 0.8 : n >= 2 ? 1 : n === 1 ? Math.min(window.devicePixelRatio, 1.5) : full);
      if (m.getPixelRatio() !== r) m.setPixelRatio(r);
      if (n < 3 !== was < 3) layer.setShadows(n < 3);
      if (n < 5 !== was < 5) layer.setClose(n < 5);
    };
    const onRender = () => {
      const now = performance.now();
      const gap = now - last;
      last = now;
      // Khựng lúc đang tải ảnh là do mạng và do dựng cảnh, không phải do card yếu.
      if (gap > 250 || !m.areTilesLoaded()) return;
      buf.push(gap);
      if (buf.length < 90) return;
      const p75 = buf.sort((a, b) => a - b)[67];
      buf = [];
      slow = p75 > 18.2 ? slow + 1 : 0;
      fast = p75 < 17.2 ? fast + 1 : 0;
      if (slow >= 3 && quality.current < 5) {
        slow = 0;
        apply(quality.current + 1);
      } else if (fast >= 6 && quality.current > 0 && tries < 3) {
        // Hết nghẽn thì trả lại độ nét; thử vài lần thôi để không nhấp nháy giữa hai mức.
        fast = 0;
        tries += 1;
        apply(quality.current - 1);
      }
    };
    m.on("render", onRender);
    return () => {
      m.off("render", onRender);
      // So hai ngày vẽ cảnh hai lần: có phải giảm nét thì chỉ giảm trong lúc đó.
      if (comparing && mapRef.current === m) apply(from);
    };
  }, [mapRef, layerRef, active, comparing]);
}
