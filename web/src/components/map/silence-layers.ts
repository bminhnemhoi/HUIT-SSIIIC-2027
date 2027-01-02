/**
 * Hai lớp bản đồ của F38 đặt trong bảng Chú giải sẵn có (T037, T038): "Vùng im lặng" (`/api/silence-cells`) và "Hộ dân"
 * (`/api/households/map`). Mặc định tắt; tắt thì không gọi API. Hộ là điểm nhỏ hơn điểm sự vụ, phân biệt trạng thái
 * bằng hình (không chỉ màu); hộ mất liên lạc có người không tự di chuyển được luôn đứng riêng, không gom cụm.
 */
import type { ExpressionSpecification, FilterSpecification, LayerSpecification } from "maplibre-gl";
import type { HouseholdMapProps } from "@/lib/api/queries-households";
import { MAP_MAX_ZOOM } from "@/lib/config";
import { MAP_COLORS } from "./geo";
import { hatchImage } from "./hatch";

export const SILENCE_SOURCE = "silence";
export const SILENCE_FILL_LAYER = "silence-fill";
export const SILENCE_LINE_LAYER = "silence-line";

/** Nguồn gom cụm cho hộ thường, nguồn rời cho hộ phải đứng riêng. */
export const HH_CLUSTER_SOURCE = "households";
export const HH_ALONE_SOURCE = "households-alone";
export const HH_CLUSTER_LAYER = "hh-clusters";
export const HH_POINT_LAYER = "hh-points";
export const HH_ALONE_LAYER = "hh-alone";
export const HH_ICON_PREFIX = "hh:";
export const HH_CLUSTER_ICON_PREFIX = "hhc:";

/** Sáu trạng thái sổ hộ, cùng thứ tự với `HouseholdState` của máy chủ. */
export const HOUSEHOLD_STATES = [
  "chua_ro",
  "da_so_tan",
  "o_lai_an_toan",
  "can_ho_tro",
  "mat_lien_lac",
  "da_kiem_tra",
] as const;
export type HouseholdMapState = (typeof HOUSEHOLD_STATES)[number];

/** Hình của từng trạng thái: chú giải dùng cùng bảng này nên hình trên bản đồ và trong chú giải luôn khớp. */
export type HouseholdShape = "open" | "circle" | "dot" | "diamond" | "ring" | "square";
export const HOUSEHOLD_STATE_SHAPE: Record<HouseholdMapState, HouseholdShape> = {
  chua_ro: "open",
  da_so_tan: "circle",
  o_lai_an_toan: "dot",
  can_ho_tro: "diamond",
  mat_lien_lac: "ring",
  da_kiem_tra: "square",
};

export function householdShape(state: string): HouseholdShape {
  return HOUSEHOLD_STATE_SHAPE[state as HouseholdMapState] ?? "open";
}

/** Hộ mất liên lạc mà có người không tự di chuyển được: luôn đứng riêng, không gom cụm (T037). */
export function householdAlone(props: Pick<HouseholdMapProps, "state" | "cannot_self_move">): boolean {
  return props.state === "mat_lien_lac" && props.cannot_self_move === true;
}

/** Chia điểm hộ thành hai nguồn: gom cụm và đứng riêng. */
export function splitHouseholds<T extends { properties: HouseholdMapProps }>(features: readonly T[]): {
  cluster: T[];
  alone: T[];
} {
  const cluster: T[] = [];
  const alone: T[] = [];
  for (const f of features) (householdAlone(f.properties) ? alone : cluster).push(f);
  return { cluster, alone };
}

/** Dòng chú giải của tầng hộ. Hộ ngoài ảnh vệ tinh đếm riêng: chưa biết có ngập, không được gọi là "trong vùng ngập". */
export function householdsNoteVi(features: readonly { properties: Pick<HouseholdMapProps, "outside_image"> }[]): string {
  const outside = features.filter((f) => f.properties.outside_image).length;
  const note = `${features.length - outside} hộ trong vùng ngập`;
  return `${note}${outside ? `, ${outside} hộ ngoài ảnh vệ tinh chưa biết có ngập` : ""} · nguồn: sổ hộ của xã`;
}

/** Nguồn số nhà của vùng im lặng: bản demo là dữ liệu tổng hợp, không phải sổ nhà thật. */
export function silenceSourceVi(source: unknown): string {
  return source === "that" ? "số nhà thật" : "dữ liệu tổng hợp";
}

const SILENT: FilterSpecification = ["==", ["get", "is_silent"], true] as unknown as FilterSpecification;

export const SILENCE_HATCH_IMAGE = "silence-hatch";

/** Mẫu gạch chéo "chưa có dữ liệu" của hệ thiết kế (F38 T037): im lặng là thiếu tin, không phải an toàn. */
export const silenceHatch = () => hatchImage({ color: MAP_COLORS.none, size: 8, width: 1.4 });

/** Ô im lặng nằm dưới điểm sự vụ: gạch chéo xám, viền nét đứt xám; không đỏ, không cam. */
export function silenceLayers(): LayerSpecification[] {
  return [
    {
      id: SILENCE_FILL_LAYER,
      type: "fill",
      source: SILENCE_SOURCE,
      filter: SILENT,
      paint: { "fill-pattern": SILENCE_HATCH_IMAGE, "fill-opacity": 0.75 },
    },
    {
      id: SILENCE_LINE_LAYER,
      type: "line",
      source: SILENCE_SOURCE,
      filter: SILENT,
      paint: {
        "line-color": MAP_COLORS.none,
        "line-opacity": 0.85,
        "line-width": 1.2,
        "line-dasharray": [2, 2],
      },
    },
  ];
}

/** Tùy chọn gom cụm của nguồn hộ thường; hộ đứng riêng nằm ở nguồn khác nên không bị gộp. */
export const HOUSEHOLD_CLUSTER = {
  cluster: true,
  clusterRadius: 34,
  /** Gom tới tận mức phóng to tối đa: nhiều hộ cùng một nhà luôn là một dấu có số đếm, không chồng khuất nhau. */
  clusterMaxZoom: MAP_MAX_ZOOM,
} as const;

const STATE_ICON: ExpressionSpecification = ["concat", HH_ICON_PREFIX, ["get", "state"]] as unknown as ExpressionSpecification;

/** Hộ đã rõ tình trạng. Hộ chưa rõ và mất liên lạc phải nổi hơn chúng (AC-F38-18), nên chúng nhỏ hơn, mờ hơn, vẽ dưới. */
export const SETTLED_STATES = ["da_so_tan", "o_lai_an_toan", "da_kiem_tra"] as const satisfies readonly HouseholdMapState[];
const bySettled = (settled: number, rest: number) =>
  ["match", ["get", "state"], [...SETTLED_STATES], settled, rest] as unknown as ExpressionSpecification;

/** Các lớp hộ, dưới điểm sự vụ: dấu nhóm, điểm thường, điểm đứng riêng. */
export function householdLayers(): LayerSpecification[] {
  return [
    {
      id: HH_CLUSTER_LAYER,
      type: "symbol",
      source: HH_CLUSTER_SOURCE,
      filter: ["has", "point_count"],
      layout: {
        "icon-image": ["concat", HH_CLUSTER_ICON_PREFIX, ["get", "point_count"]] as unknown as ExpressionSpecification,
        "icon-allow-overlap": true,
        "icon-ignore-placement": true,
      },
    },
    {
      id: HH_POINT_LAYER,
      type: "symbol",
      source: HH_CLUSTER_SOURCE,
      filter: ["!", ["has", "point_count"]],
      layout: {
        "icon-image": STATE_ICON,
        "icon-size": bySettled(0.75, 1.15),
        "symbol-sort-key": bySettled(0, 1),
        "icon-allow-overlap": true,
        "icon-ignore-placement": true,
      },
      paint: { "icon-opacity": bySettled(0.65, 1) },
    },
    {
      id: HH_ALONE_LAYER,
      type: "symbol",
      source: HH_ALONE_SOURCE,
      layout: { "icon-image": STATE_ICON, "icon-size": 1.15, "icon-allow-overlap": true, "icon-ignore-placement": true },
    },
  ];
}

/** Ảnh vẽ bằng canvas ở mật độ 2× (thêm vào bản đồ với `pixelRatio: 2`), như dấu sự vụ. */
const ICON_SCALE = 2;

function drawIcon(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void) {
  const c = document.createElement("canvas");
  c.width = Math.ceil(width * ICON_SCALE);
  c.height = Math.ceil(height * ICON_SCALE);
  const ctx = c.getContext("2d")!;
  ctx.scale(ICON_SCALE, ICON_SCALE);
  draw(ctx);
  const img = ctx.getImageData(0, 0, c.width, c.height);
  return { width: c.width, height: c.height, data: img.data };
}

const HH_ICON_SIZE = 15;
const HH_ICON_C = HH_ICON_SIZE / 2;

/** Hình 15 px cho một trạng thái hộ: nhỏ hơn dấu sự vụ, đọc được cả khi không phân biệt màu. */
export function householdIcon(state: HouseholdMapState) {
  const shape = HOUSEHOLD_STATE_SHAPE[state];
  return drawIcon(HH_ICON_SIZE, HH_ICON_SIZE, (ctx) => {
    const c = HH_ICON_C;
    const r = 5;
    ctx.lineJoin = "round";
    ctx.fillStyle = MAP_COLORS.cream;
    ctx.strokeStyle = MAP_COLORS.ink;
    ctx.lineWidth = 1.5;
    if (shape === "diamond") {
      ctx.beginPath();
      ctx.moveTo(c, c - r);
      ctx.lineTo(c + r, c);
      ctx.lineTo(c, c + r);
      ctx.lineTo(c - r, c);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else if (shape === "square") {
      ctx.beginPath();
      ctx.rect(c - r + 0.75, c - r + 0.75, r * 2 - 1.5, r * 2 - 1.5);
      ctx.fill();
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.arc(c, c, r - 0.75, 0, 2 * Math.PI);
      if (shape === "open" || shape === "ring") {
        // Đĩa mực viền kem: đọc được trên cả nền tối lẫn nền sáng (viền mực đơn lẻ chìm hẳn trên nền tối).
        ctx.lineWidth = shape === "ring" ? 5 : 4;
        ctx.stroke();
        ctx.fillStyle = MAP_COLORS.ink;
        ctx.fill();
        ctx.strokeStyle = MAP_COLORS.cream;
        ctx.lineWidth = shape === "ring" ? 2.75 : 1.25;
        ctx.stroke();
      } else {
        ctx.fill();
        ctx.stroke();
      }
    }
    if (shape === "dot") {
      ctx.beginPath();
      ctx.arc(c, c, 1.6, 0, 2 * Math.PI);
      ctx.fillStyle = MAP_COLORS.ink;
      ctx.fill();
    }
  });
}

/** Dấu nhóm hộ: đĩa kem nhỏ có số hộ, viền mực; nhỏ hơn dấu nhóm sự vụ. */
export function householdClusterIcon(count: number) {
  const size = count < 10 ? 20 : 24;
  const c = size / 2;
  const label = count > 999 ? "999+" : String(count);
  return drawIcon(size, size, (ctx) => {
    ctx.beginPath();
    ctx.arc(c, c, c - 1.5, 0, 2 * Math.PI);
    ctx.fillStyle = MAP_COLORS.cream;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = MAP_COLORS.ink;
    ctx.stroke();
    ctx.fillStyle = MAP_COLORS.ink;
    ctx.font = `700 ${label.length > 2 ? 8.5 : 10}px "Be Vietnam Pro", system-ui, sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, c, c + 0.5);
  });
}

/** Đọc mã ảnh dấu nhóm hộ do `householdLayers()` sinh ra; mã khác trả null. */
export function parseHouseholdClusterImage(id: string): number | null {
  const m = /^hhc:(\d+)$/.exec(id);
  return m ? Number(m[1]) : null;
}
