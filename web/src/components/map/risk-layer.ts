/**
 * Lớp nguy cơ theo xã trên bản đồ bàn trực (F22 T008, T023, T025): định nghĩa lớp MapLibre và nội dung cửa sổ chi tiết.
 * Một sắc cam đậm dần theo bậc, không có xanh lá; luôn nằm dưới vùng ngập, đội và sự vụ. Xã chưa có dữ liệu chỉ có viền
 * xám đứt, không tô (specs/022 research R-10). Có ranh giới thì tô đa giác, không thì vòng tròn cố định ở tâm xã.
 */
import type { ExpressionSpecification, FilterSpecification, LayerSpecification } from "maplibre-gl";
import { TOKENS } from "@/design/tokens";
import type { CommuneRiskLayer, CommuneRiskProps, RiskBand } from "@/lib/api/queries-ban-do";
import { fmtNum } from "@/lib/format";
import {
  COMMUNE_SHAPE_SOURCE_VI,
  RISK_ATTRIBUTION_VI,
  RISK_BAND_VI,
  RISK_NO_REPORT_VI,
  cachedVi,
  dataTimeVi,
  riskPKindVi,
} from "@/lib/vocab-ban-do";
import { MAP_COLORS } from "./geo";

export const RISK_SOURCE = "commune-risk";
export const RISK_FILL_LAYER = "commune-risk-fill";
export const RISK_LINE_LAYER = "commune-risk-line";
export const RISK_NODATA_LAYER = "commune-risk-nodata";
export const RISK_POINT_LAYER = "commune-risk-point";
export const RISK_LAYERS = [RISK_FILL_LAYER, RISK_LINE_LAYER, RISK_NODATA_LAYER, RISK_POINT_LAYER] as const;
/** Lớp bấm được để xem chi tiết một xã. */
export const RISK_CLICK_LAYERS = [RISK_FILL_LAYER, RISK_POINT_LAYER] as const;

/** Một sắc cam cho cả ba bậc; bậc chỉ khác độ đậm. */
export const RISK_COLOR = TOKENS.dark["risk-3"];
export const RISK_OPACITY: Record<RiskBand, number> = { thap: 0.08, trung_binh: 0.22, cao: 0.42, chua_co_du_lieu: 0 };
/** Ngoài thời hạn: độ đậm còn một nửa (R-10, AC-F22-21). */
export const RISK_EXPIRED_FACTOR = 0.5;

const byBand = (value: (band: RiskBand) => number): ExpressionSpecification =>
  [
    "match",
    ["get", "band"],
    ...(["thap", "trung_binh", "cao"] as const).flatMap((b) => [b, value(b)]),
    0,
  ] as unknown as ExpressionSpecification;

const HAS_DATA = ["!=", ["get", "band"], "chua_co_du_lieu"] as unknown as FilterSpecification;
const NO_DATA = ["==", ["get", "band"], "chua_co_du_lieu"] as unknown as FilterSpecification;
/** Lớp vòng tròn vẽ ở MỌI đỉnh nếu gặp đa giác, nên phải lọc đúng xã chỉ có tâm. */
const IS_POINT = ["==", ["geometry-type"], "Point"] as unknown as FilterSpecification;

/** Độ đậm theo hạn của lớp, để đổi khi đồng hồ ra khỏi khoảng hiệu lực. */
export function riskPaint(inValidity: boolean): {
  fill: ExpressionSpecification;
  line: ExpressionSpecification;
  point: ExpressionSpecification;
} {
  const k = inValidity ? 1 : RISK_EXPIRED_FACTOR;
  return {
    fill: byBand((b) => RISK_OPACITY[b] * k),
    line: byBand(() => 0.5 * k),
    // Vòng tròn nhỏ hơn đa giác nhiều nên đậm hơn một chút mới đọc được bậc.
    point: byBand((b) => Math.min(1, RISK_OPACITY[b] * 1.6) * k),
  };
}

export function riskLayers(inValidity: boolean): LayerSpecification[] {
  const paint = riskPaint(inValidity);
  return [
    {
      id: RISK_FILL_LAYER,
      type: "fill",
      source: RISK_SOURCE,
      // Xã chưa có dữ liệu vẫn ở lớp này (độ đậm 0) để bấm vào xem được.
      paint: { "fill-color": RISK_COLOR, "fill-opacity": paint.fill },
    },
    {
      id: RISK_LINE_LAYER,
      type: "line",
      source: RISK_SOURCE,
      filter: HAS_DATA,
      paint: { "line-color": RISK_COLOR, "line-width": 1, "line-opacity": paint.line },
    },
    {
      id: RISK_NODATA_LAYER,
      type: "line",
      source: RISK_SOURCE,
      filter: NO_DATA,
      paint: { "line-color": MAP_COLORS.none, "line-width": 1, "line-opacity": 0.8, "line-dasharray": [3, 3] },
    },
    {
      id: RISK_POINT_LAYER,
      type: "circle",
      source: RISK_SOURCE,
      filter: IS_POINT,
      paint: {
        "circle-radius": 16,
        "circle-color": RISK_COLOR,
        "circle-opacity": paint.point,
        "circle-stroke-width": 1.5,
        "circle-stroke-color": ["case", NO_DATA, MAP_COLORS.none, RISK_COLOR] as unknown as ExpressionSpecification,
        "circle-stroke-opacity": inValidity ? 0.7 : 0.35,
      },
    },
  ];
}

export interface RiskDetail {
  title: string;
  rows: [label: string, value: string][];
  notes: string[];
}

/** "Xã Hòa Thịnh (cũ: xã Hòa Thịnh, huyện Tây Hòa)" (AC-F22-04). */
export function communeTitleVi(p: Pick<CommuneRiskProps, "commune_name" | "old_names">): string {
  const old = p.old_names.map((n) => n.charAt(0).toLowerCase() + n.slice(1)).join("; ");
  return old ? `${p.commune_name} (cũ: ${old})` : p.commune_name;
}

/** Nội dung cửa sổ chi tiết của một xã, chưa dính DOM để kiểm được bằng `node --test`. */
export function riskDetail(p: CommuneRiskProps, layer: CommuneRiskLayer): RiskDetail {
  const rows: RiskDetail["rows"] = [];
  const notes: string[] = [];
  const band = RISK_BAND_VI[p.band] ?? RISK_BAND_VI.chua_co_du_lieu;
  if (layer.kind === "da_tinh") {
    if (p.no_data || p.score == null) rows.push(["Điểm nguy cơ", RISK_BAND_VI.chua_co_du_lieu]);
    else {
      rows.push(
        ["Điểm nguy cơ", `${fmtNum(p.score)} (${band})`],
        ["Mưa so với ngưỡng (p)", `${fmtNum(p.p)}, ${riskPKindVi(p.p_kind)}`],
        ["Phơi nhiễm (e)", fmtNum(p.e)],
      );
    }
    rows.push(["Sự vụ đang mở (n)", String(p.n ?? 0)]);
    if (!p.no_data && p.raw != null) {
      rows.push(["Giá trị thô", `${fmtNum(p.raw)}${p.capped ? ", đã chạm trần 1" : ""}`]);
    }
    if ((p.n ?? 0) === 0) notes.push(RISK_NO_REPORT_VI);
  } else {
    rows.push(["Mức minh họa", p.level == null ? band : `${band} (${fmtNum(p.level)})`]);
  }
  rows.push(
    ["Dữ liệu lúc", dataTimeVi(layer.data_time)],
    ["Phiên bản", layer.version ?? "chưa rõ"],
    ["Nguồn", cachedVi(layer.source_label)],
  );
  if (layer.in_validity === false) notes.unshift("Ngoài thời hạn");
  if (layer.attribution) notes.push(layer.attribution);
  return { title: communeTitleVi(p), rows, notes };
}

/** `properties` đi qua MapLibre thì mảng thành chuỗi JSON: đọc lại cho đúng kiểu. */
export function readRiskProps(raw: Record<string, unknown>): CommuneRiskProps {
  let old: unknown = raw.old_names;
  if (typeof old === "string") {
    try {
      old = JSON.parse(old);
    } catch {
      old = [];
    }
  }
  return { ...(raw as unknown as CommuneRiskProps), old_names: Array.isArray(old) ? old.map(String) : [] };
}

/** Dựng cửa sổ chi tiết. Chỉ `textContent`: tên xã và câu ghi công đến từ tệp dữ liệu, không được thành HTML. */
export function riskPopup(d: RiskDetail): HTMLElement {
  const el = document.createElement("div");
  el.className = "max-w-72 text-xs text-ink";
  const title = document.createElement("strong");
  title.className = "block text-ui-sm";
  title.textContent = d.title;
  el.appendChild(title);
  const list = document.createElement("dl");
  list.className = "mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1";
  for (const [label, value] of d.rows) {
    const dt = document.createElement("dt");
    dt.className = "text-ink-soft";
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.className = "min-w-0 break-words tabular";
    dd.textContent = value;
    list.append(dt, dd);
  }
  el.appendChild(list);
  for (const text of d.notes) {
    const p = document.createElement("p");
    p.className = "mt-2";
    p.textContent = text;
    el.appendChild(p);
  }
  return el;
}

export function riskAttribution(kind: CommuneRiskLayer["kind"]): string {
  return `${RISK_ATTRIBUTION_VI[kind === "da_tinh" ? "da_tinh" : "minh_hoa"]} · ${COMMUNE_SHAPE_SOURCE_VI}`;
}
