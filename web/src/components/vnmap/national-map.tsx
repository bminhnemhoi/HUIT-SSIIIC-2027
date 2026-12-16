"use client";

import { useMemo } from "react";
import { SimulatedLabel } from "@/components/atlas/simulated";
import { useHealth, useIncidents, useReplay } from "@/lib/api/queries";
import { CLOSED_STATES } from "@/lib/vocab";
import rain72 from "./data/rain72-2025-11-21.json";
import type { MapData } from "./map-controller";
import type { RegionSummary } from "./types";
import mapData from "./vn-map-data.json";
import { DESK_PROVINCE, VietnamMap } from "./vietnam-map";

/**
 * Cấp rủi ro lũ MÔ PHỎNG theo kịch bản S1 (11/2025), không phải bản tin chính thức. Mưa 72 giờ là số đo thật
 * (Open-Meteo, lịch sử ERA5) ngày 21/11/2025; số nơi cần cứu của Đắk Lắk lấy thẳng từ bàn trực.
 */
const RISK: Record<string, { level: number; note: string }> = {
  "66": { level: 4, note: "Lũ lớn trên sông Ba, sông Kỳ Lộ" },
  "56": { level: 3, note: "Mưa rất to vùng ven biển" },
  "52": { level: 3, note: "Lũ quét, sạt lở vùng núi" },
  "68": { level: 2, note: "Mưa to, nguy cơ sạt lở" },
  "51": { level: 2, note: "Mưa to diện rộng" },
  "48": { level: 1, note: "Mưa vừa" },
};
const RAIN = rain72 as Record<string, number>;
const GEO = mapData as unknown as MapData;

/** Trang Toàn quốc (S21): bản đồ 34 tỉnh nét mực, thời tiết động, chọn tỉnh thì phóng vào; Đắk Lắk mở bàn trực. */
export function NationalMap() {
  const incidents = useIncidents();
  const replay = useReplay();
  const health = useHealth();
  const open = incidents.data?.filter((i) => !CLOSED_STATES.includes(i.state)).length ?? null;

  const regions = useMemo<RegionSummary[]>(
    () =>
      GEO.provinces.map((p) => ({
        code: p.code,
        name: p.name,
        severity: RISK[p.code]?.level ?? 0,
        incidents: p.code === DESK_PROVINCE ? open : null,
        note: RISK[p.code]?.note ?? "",
        rain72mm: RAIN[p.code] ?? null,
      })),
    [open],
  );
  const needMost = useMemo(
    () => regions.filter((r) => r.severity > 0).sort((a, b) => b.severity - a.severity).map((r) => r.code),
    [regions],
  );
  const replaying = !!replay.data?.scenario_id;
  const weather = useMemo(
    () => (replaying || !replay.isSuccess ? { mode: "replay" as const, at: health.data?.now ?? null } : { mode: "live" as const }),
    [replaying, replay.isSuccess, health.data?.now],
  );
  const hit = needMost.length;

  return (
    <VietnamMap
      geo={GEO}
      regions={regions}
      needMost={needMost}
      weather={weather}
      footLine={`Kịch bản lũ 19–21/11/2025. ${hit} tỉnh có cảnh báo (mô phỏng).`}
    >
      <p className="kicker-row">
        Toàn quốc <SimulatedLabel />
      </p>
      <h1 id="hero-title">
        {hit} tỉnh đang có <em>cảnh báo lũ</em>
      </h1>
      <p className="lede">Chọn một tỉnh để xem tình hình. Đắk Lắk có bàn trực đang chạy.</p>
    </VietnamMap>
  );
}
