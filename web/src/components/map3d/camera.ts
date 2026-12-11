/** Chuyến bay camera tới điểm nhấn: nghiêng 55°, khoảng 0,6 giây, vừa khít vùng sa bàn. Hàm thuần, không cần bản đồ. */
import { RADIUS_M } from "./generate";

const EARTH_CIRCUMFERENCE_M = 40_075_016.686;
/** MapLibre dùng ô 512 px. */
const TILE_PX = 512;
/** Chừa lề quanh đĩa sa bàn để rìa mờ dần không sát mép khung nhìn. */
const MARGIN = 1.15;

export const SA_BAN_PITCH = 55;
export const SA_BAN_BEARING = -18;
export const FLIGHT_MS = 600;

export function metersPerPixel(zoom: number, lat: number): number {
  return (EARTH_CIRCUMFERENCE_M * Math.cos((lat * Math.PI) / 180)) / (TILE_PX * 2 ** zoom);
}

export function zoomForSpan(spanM: number, viewportPx: number, lat: number, maxZoom: number): number {
  const zoom = Math.log2((EARTH_CIRCUMFERENCE_M * Math.cos((lat * Math.PI) / 180) * viewportPx) / (TILE_PX * spanM));
  return Math.min(maxZoom, zoom);
}

export const easeInOutCubic = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

export function flightOptions({
  center,
  viewportPx,
  maxZoom,
  reducedMotion,
}: {
  center: [number, number];
  /** Cạnh ngắn của khung bản đồ (px). */
  viewportPx: number;
  maxZoom: number;
  reducedMotion: boolean;
}) {
  return {
    center,
    zoom: zoomForSpan(2 * RADIUS_M * MARGIN, viewportPx, center[1], maxZoom),
    pitch: SA_BAN_PITCH,
    bearing: SA_BAN_BEARING,
    duration: reducedMotion ? 0 : FLIGHT_MS,
    easing: easeInOutCubic,
  };
}
