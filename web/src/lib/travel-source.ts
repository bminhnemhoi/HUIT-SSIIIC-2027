/**
 * Đọc `DispatchPlan.closures_snapshot` thành câu tiếng Việt theo từng phương tiện.
 *
 * Hai dạng backend sinh ra (`backend/src/cuunan/geo/matrix.py`):
 * - mặc định (đường chim bay cho mọi đội): đúng chuỗi cũ `MATRIX_NOTE`;
 * - khi bật ma trận Goong: các đoạn `"<mã phương tiện>: <ghi chú>"` nối bằng `" · "`, cuối cùng là
 *   `"chưa tính vùng ngập"`. Mã phương tiện là ASCII, ghi chú đã là tiếng Việt (trừ `Goong car (live)`).
 */
import type { TeamMode } from "@/lib/api/types";
import { TEAM_MODE_VI } from "@/lib/vocab";

/** Chuỗi của solver khi không có ma trận ngoài (giữ nguyên từng byte ở backend). */
export const LEGACY_MATRIX_NOTE = "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)";
const FLOOD_NOTE = "chưa tính vùng ngập";
const SPEED: Record<TeamMode, string> = { duong_bo: "20", ca_no: "12", di_bo: "3,5" };
const ORIGIN_VI: Record<string, string> = {
  live: "lấy trực tiếp lúc lập phương án",
  cached: "lấy từ bộ đệm",
  "live + cached": "một phần lấy trực tiếp, một phần từ bộ đệm",
};
const VEHICLE_VI: Record<string, string> = { car: "ô tô", bike: "xe đạp", motorcycle: "xe máy", truck: "xe tải" };

export interface TravelSourceLine {
  mode: TeamMode | null;
  /** "Đường bộ", "Ca nô"… hoặc "Mọi phương tiện". */
  label: string;
  text: string;
  /** true nếu thời gian lấy từ dịch vụ định tuyến theo đường thật (Goong), không phải ước lượng. */
  routed: boolean;
}

export interface TravelSource {
  lines: TravelSourceLine[];
  /** Backend ghi rõ chưa tính vùng ngập (luôn đúng ở GĐ0). */
  floodIgnored: boolean;
  raw: string;
}

function goongText(note: string): { text: string; routed: boolean } {
  const m = /^Goong (\w+) \((live \+ cached|live|cached)\)(.*)$/u.exec(note);
  if (!m) return { text: note, routed: note.startsWith("Goong") };
  const [, vehicle, origin, rest] = m;
  return {
    text: `đường thật theo Goong (${VEHICLE_VI[vehicle] ?? vehicle}), ${ORIGIN_VI[origin] ?? origin}${rest}`,
    routed: true,
  };
}

export function describeTravelSource(snapshot: string | null | undefined): TravelSource {
  const raw = (snapshot ?? "").trim();
  if (!raw || raw === LEGACY_MATRIX_NOTE || raw.startsWith("uoc-luong-duong-chim-bay")) {
    return {
      lines: [
        {
          mode: null,
          label: "Mọi phương tiện",
          text: `ước lượng đường chim bay ×1,4 (đường bộ ${SPEED.duong_bo} km/h, ca nô ${SPEED.ca_no} km/h, đi bộ ${SPEED.di_bo} km/h)`,
          routed: false,
        },
      ],
      floodIgnored: true,
      raw,
    };
  }
  const lines: TravelSourceLine[] = [];
  let floodIgnored = false;
  for (const part of raw.split(" · ")) {
    const i = part.indexOf(": ");
    const key = i > 0 ? part.slice(0, i) : "";
    if (i > 0 && key in TEAM_MODE_VI) {
      const mode = key as TeamMode;
      const { text, routed } = goongText(part.slice(i + 2));
      lines.push({ mode, label: TEAM_MODE_VI[mode], text, routed });
    } else if (part.trim() === FLOOD_NOTE) {
      floodIgnored = true;
    } else if (part.trim()) {
      lines.push({ mode: null, label: "Ghi chú", text: part.trim(), routed: false });
    }
  }
  return { lines, floodIgnored, raw };
}
