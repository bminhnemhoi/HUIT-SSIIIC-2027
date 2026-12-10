/**
 * Trạng thái mở/thu gọn của chú giải bản đồ. Thuần TypeScript để kiểm thử bằng node (test/map-legend.test.mjs).
 *
 * Chú giải đầy đủ che khoảng 40% chiều cao bản đồ trên laptop 1366×768, nên khi khung bản đồ thấp hơn
 * `LEGEND_OPEN_MIN_HEIGHT_PX` thì mặc định thu gọn thành một nút "Chú giải"; đủ cao thì mở sẵn. Người trực bấm nút thì
 * lựa chọn đó thắng mặc định và được nhớ trong phiên (sessionStorage), kể cả khi tải lại trang.
 */

/** Khung bản đồ cao từ chừng này (px) trở lên thì chú giải mở sẵn. */
export const LEGEND_OPEN_MIN_HEIGHT_PX = 640;
export const LEGEND_STORAGE_KEY = "ban-truc.map-legend-open";

/** Khoảng cách tối thiểu (px) từ đáy bản đồ tới chú giải, như trước khi thu gọn được (bottom-8). */
const LEGEND_BOTTOM_MIN_PX = 32;
const LEGEND_ATTRIBUTION_GAP_PX = 8;

/** Phần của Storage mà chú giải dùng; kiểm thử thay bằng bản giả. */
export interface ChoiceStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

/** Mở hay thu gọn: lựa chọn của người trực thắng; chưa chọn thì theo chiều cao khung (chưa đo được thì thu gọn). */
export function legendOpen(choice: boolean | null, mapHeightPx: number | null): boolean {
  if (choice !== null) return choice;
  return mapHeightPx !== null && mapHeightPx >= LEGEND_OPEN_MIN_HEIGHT_PX;
}

/** Lựa chọn đã lưu trong phiên; chưa chọn, giá trị lạ hoặc không đọc được kho thì `null`. */
export function readLegendChoice(storage: ChoiceStorage | null | undefined): boolean | null {
  try {
    const raw = storage?.getItem(LEGEND_STORAGE_KEY);
    return raw === "1" ? true : raw === "0" ? false : null;
  } catch {
    return null;
  }
}

export function writeLegendChoice(storage: ChoiceStorage | null | undefined, open: boolean): void {
  try {
    storage?.setItem(LEGEND_STORAGE_KEY, open ? "1" : "0");
  } catch {
    /* chế độ riêng tư hoặc hết chỗ: vẫn nhớ trong bộ nhớ (createLegendChoiceStore) */
  }
}

/**
 * Kho lựa chọn cho `useSyncExternalStore`: đọc sessionStorage một lần, sau đó giữ trong bộ nhớ, nên nút vẫn bấm được
 * khi trình duyệt chặn sessionStorage.
 */
export function createLegendChoiceStore(storage: () => ChoiceStorage | null | undefined) {
  let cached: boolean | null | undefined;
  const listeners = new Set<() => void>();
  return {
    get(): boolean | null {
      if (cached === undefined) cached = readLegendChoice(storage());
      return cached;
    },
    set(open: boolean): void {
      cached = open;
      writeLegendChoice(storage(), open);
      listeners.forEach((l) => l());
    },
    subscribe(listener: () => void): () => void {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
  };
}

/**
 * Khoảng cách từ đáy bản đồ tới chú giải: luôn nằm trên dòng ghi công của MapLibre (Protomaps, © OpenStreetMap theo
 * ODbL, ghi chú vùng ngập tổng hợp), kể cả khi khung hẹp làm dòng đó xuống hai dòng.
 */
export function legendBottomPx(attributionHeightPx: number | null): number {
  if (attributionHeightPx === null) return LEGEND_BOTTOM_MIN_PX;
  return Math.max(LEGEND_BOTTOM_MIN_PX, Math.ceil(attributionHeightPx) + LEGEND_ATTRIBUTION_GAP_PX);
}
