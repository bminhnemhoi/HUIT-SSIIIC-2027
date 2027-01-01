/**
 * Phép tính của sa bàn nước dâng ở trình duyệt (F40 T021), cùng một quy tắc với `backend/src/cuunan/sandbox/engine.py`: một
 * điểm ngập ở mực s khi HAND ≤ s. Hàm thuần, không phụ thuộc React hay bản đồ. `test/sandbox.test.mjs` so từng con số với tệp
 * do máy chủ sinh (`e2e/fixtures/sandbox.json`).
 */
import type { components } from "@/lib/api/schema";

type Schemas = components["schemas"];
export type Band = Schemas["Band"];
export type StageResult = Schemas["FloodStageResult"];
export type Baseline = Schemas["StageBaseline"];
export type Watch = Schemas["SimulatedWatch"];
export type WatchPreview = Schemas["WatchPreview"];

/** `GET /api/sandbox/meta`. */
export interface SandboxMeta {
  dataset: {
    version: string;
    bbox: [number, number, number, number];
    source_name: string;
    source_release: string;
    attribution: string;
    disclaimer: string;
    resolution_m: number;
    vertical_error_cm: number;
  };
  baseline: Baseline;
  delta_range_cm: [number, number];
  step_cm: number;
  roof_risk_depth_cm: number;
  fit_threshold: number;
  /** `tong_hop`: số nhà theo ô do kịch bản dựng ra, không phải số đếm thật. */
  buildings_source: "tong_hop" | "that";
}

/** `GET /api/sandbox/curves`: phần tử thứ k là giá trị ở mực k × bước. */
export interface SandboxCurves {
  stage_abs_cm: number[];
  area_km2: number[];
  roofs_est: number[];
}

/** Thuộc tính của một hộ ở `GET /api/sandbox/households`. Không tên, không số điện thoại. */
export interface SandboxHome {
  household_id: string;
  thon: string;
  hand_cm: number | null;
  method: "nha" | "tam_thon" | "ngoai_khu_vuc" | "thieu_du_lieu";
  state: string;
  vulnerable_any: boolean;
  cannot_self_move: boolean;
  single_storey: boolean;
  location_resolution: "nha" | "thon";
}

export type SandboxHomes = {
  type: "FeatureCollection";
  features: { type: "Feature"; geometry: { type: "Point"; coordinates: [number, number] } | null; properties: SandboxHome }[];
};

/** Các con số của bảng: như `FloodStageResult`, bớt phần mực nền và phiên bản đã có ở `meta`. */
export type StageNumbers = Pick<
  StageResult,
  | "stage_abs_cm"
  | "delta_cm"
  | "area_km2"
  | "roofs_est"
  | "households"
  | "vulnerable_households"
  | "roof_risk_houses"
  | "unknown_households"
  | "outside_model"
>;

const UNKNOWN_STATES = new Set(["chua_ro", "mat_lien_lac"]);

/** Số phần tử ≤ `limit` trong mảng tăng dần (tìm nhị phân). */
export function countUpTo(sorted: readonly number[], limit: number): number {
  let lo = 0;
  let hi = sorted.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (sorted[mid] <= limit) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}

/** Hộ đã chia sẵn thành các mảng HAND tăng dần, để mỗi lần kéo thanh chỉ còn vài phép tìm nhị phân. */
export interface HomeIndex {
  size: number;
  outside: number;
  all: number[];
  vulnerable: number[];
  singleStorey: number[];
  unknown: number[];
}

export function indexHomes(homes: readonly SandboxHome[]): HomeIndex {
  const hands = (keep: (h: SandboxHome) => boolean) =>
    homes.flatMap((h) => (h.hand_cm !== null && keep(h) ? [h.hand_cm] : [])).sort((a, b) => a - b);
  const all = hands(() => true);
  return {
    size: homes.length,
    outside: homes.length - all.length,
    all,
    vulnerable: hands((h) => h.vulnerable_any),
    singleStorey: hands((h) => h.single_storey),
    unknown: hands((h) => UNKNOWN_STATES.has(h.state)),
  };
}

const floorStep = (cm: number, step: number) => Math.floor(Math.max(0, cm) / step) * step;

/** Mực tuyệt đối của mô hình ở một độ lệch của thanh; không xuống dưới lòng sông. */
export function stageAt(meta: SandboxMeta, deltaCm: number): number {
  return floorStep(meta.baseline.stage_abs_cm + deltaCm, meta.step_cm);
}

export function numbersAt(meta: SandboxMeta, curves: SandboxCurves, homes: HomeIndex, deltaCm: number): StageNumbers {
  const step = meta.step_cm;
  const stage = stageAt(meta, deltaCm);
  const error = meta.dataset.vertical_error_cm;
  const band = (value: (s: number) => number): Band => ({
    low: value(floorStep(stage - error, step)),
    mid: value(stage),
    high: value(floorStep(stage + error, step)),
  });
  const count = (hands: number[], minDepth = 0) =>
    homes.size === 0 ? null : band((s) => countUpTo(hands, s - minDepth));
  return {
    stage_abs_cm: stage,
    delta_cm: stage - meta.baseline.stage_abs_cm,
    area_km2: band((s) => curves.area_km2[s / step]),
    roofs_est: band((s) => curves.roofs_est[s / step]),
    households: count(homes.all),
    vulnerable_households: count(homes.vulnerable),
    roof_risk_houses: count(homes.singleStorey, meta.roof_risk_depth_cm),
    unknown_households: homes.size === 0 ? null : countUpTo(homes.unknown, stage),
    outside_model: homes.outside,
  };
}

/** Lớp độ sâu, cùng mã với `depth_class` của lớp vùng ngập (nhãn ở `DEPTH_VI`). */
export function depthClass(depthCm: number): "duoi_0_5m" | "0_5_1m" | "1_2m" | "tren_2m" {
  if (depthCm < 50) return "duoi_0_5m";
  if (depthCm < 100) return "0_5_1m";
  return depthCm < 200 ? "1_2m" : "tren_2m";
}

/** Dấu trừ toán học (U+2212) để trình đọc màn hình và cột số không lẫn với gạch nối. */
export function signedCm(deltaCm: number): string {
  return `${deltaCm > 0 ? "+" : deltaCm < 0 ? "−" : ""}${Math.abs(deltaCm)} cm`;
}

const whole = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 0 });

/** "khoảng 41 (32–55)"; khoảng thu về một số thì chỉ ghi số đó. */
export function bandText(b: Band): string {
  const [low, mid, high] = [b.low, b.mid, b.high].map((v) => whole.format(v));
  return low === high ? mid : `khoảng ${mid} (${low}–${high})`;
}

/** Tên của mốc 0 trên thanh: chỉ gọi là "mực hiện tại" khi mực nền có khớp với một lớp vùng ngập. */
export function zeroName(baseline: Baseline): string {
  return baseline.source === "chua_hieu_chinh" ? "mực lòng sông" : "mực hiện tại";
}

/** Dòng nói mực nền lấy từ đâu và tin được tới đâu (AC-F40-07). */
export function baselineText(baseline: Baseline): { text: string; warn: string | null } {
  const fit = baseline.fit_iou == null ? null : `${Math.round(baseline.fit_iou * 100)}%`;
  if (baseline.source === "chua_hieu_chinh") {
    return {
      text: "Mực nền chưa hiệu chỉnh: 0 cm là mực lòng sông.",
      warn: baseline.flood_layer_version
        ? `Lớp ngập ${baseline.flood_layer_version} không theo địa hình (khớp ${fit}).`
        : "Chưa có lớp vùng ngập để so.",
    };
  }
  return {
    text: `Mực nền theo lớp ngập ${baseline.flood_layer_version}, khớp ${fit}.`,
    warn: baseline.trusted ? null : "Mực nền chưa tin cậy.",
  };
}

/** Giá trị trình đọc màn hình đọc khi đổi mực (AC-F40-22). */
export function stageSpeech(deltaCm: number, households: Band | null): string {
  const level = deltaCm === 0 ? "0" : `${deltaCm > 0 ? "cộng" : "trừ"} ${Math.abs(deltaCm)}`;
  const count = households ? `khoảng ${whole.format(households.mid)} hộ bị ảnh hưởng` : "chưa có sổ hộ";
  return `${level} xăng-ti-mét, ${count}`;
}
