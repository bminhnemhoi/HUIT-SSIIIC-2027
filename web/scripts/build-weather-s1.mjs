#!/usr/bin/env node
/**
 * Sinh số thời tiết lưu sẵn cho kịch bản S1 (lũ Đông Đắk Lắk, 19/11 18:00 → 21/11 06:00, giờ Việt Nam) để trang
 * Toàn quốc vẽ gió, mưa, mây, sóng và sông dâng khi chạy ngoại tuyến. Một khung mỗi 3 giờ; bản đồ chọn khung gần
 * đồng hồ kịch bản nhất. Nguồn: Open-Meteo (CC BY 4.0): Historical Weather API (ERA5), Marine API, Flood API (GloFAS).
 *
 * Chạy một lần khi cần làm lại số (cần mạng): `node scripts/build-weather-s1.mjs`. Kết quả:
 * src/components/vnmap/data/weather-s1.json. Không chạy lúc demo, không chạy trong kiểm thử.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const DIR = new URL("../src/components/vnmap/data/", import.meta.url);
const read = (f) => JSON.parse(readFileSync(new URL(f, DIR), "utf8"));
const land = read("weather-points.json").map((p) => ({ lat: p.lat, lon: p.lon, code: p.provinceCode }));
const sea = read("sea-points.json");
const rivers = read("river-points.json");
const stations = [...land, ...sea.map((p) => ({ lat: p.lat, lon: p.lon, code: null }))];

const FIRST = "2025-11-19T18:00";
const LAST = "2025-11-21T06:00";
const STEP_H = 3;
const coords = (pts) => ({ latitude: pts.map((p) => p.lat.toFixed(4)).join(","), longitude: pts.map((p) => p.lon.toFixed(4)).join(",") });
const q = (o) => new URLSearchParams(o).toString();

async function get(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  const j = await r.json();
  return Array.isArray(j) ? j : [j];
}

const wx = await get(
  `https://archive-api.open-meteo.com/v1/archive?${q({
    ...coords(stations),
    start_date: "2025-11-19",
    end_date: "2025-11-21",
    hourly: "precipitation,wind_speed_10m,wind_direction_10m,wind_gusts_10m,cloud_cover,temperature_2m",
    timezone: "Asia/Bangkok",
    wind_speed_unit: "kmh",
  })}`,
);
const marine = await get(
  `https://marine-api.open-meteo.com/v1/marine?${q({ ...coords(sea), start_date: "2025-11-19", end_date: "2025-11-21", hourly: "wave_height", timezone: "Asia/Bangkok" })}`,
);
const flood = await get(
  `https://flood-api.open-meteo.com/v1/flood?${q({ ...coords(rivers), start_date: "2025-10-20", end_date: "2025-11-21", daily: "river_discharge" })}`,
);
if (wx.length !== stations.length || marine.length !== sea.length || flood.length !== rivers.length) throw new Error("số điểm trả về không khớp");

const times = wx[0].hourly.time;
const frames = [];
for (let i = times.indexOf(FIRST); i >= 0 && i <= times.indexOf(LAST); i += STEP_H) {
  const at = times[i];
  const points = stations.map((s, k) => {
    const h = wx[k].hourly;
    const p = [0, 1, 2].map((d) => h.precipitation[i - d] ?? 0);
    // Mưa lúc này: trung bình 3 giờ vừa qua nghiêng về giờ gần nhất; giờ gần nhất đã tạnh thì 0, giống lớp thời tiết live.
    const rainMmh = p[0] > 0 ? (3 * p[0] + 2 * p[1] + p[2]) / 6 : 0;
    const r1 = (v) => Math.round((v ?? 0) * 10) / 10;
    return {
      lat: s.lat,
      lon: s.lon,
      code: s.code,
      rainMmh: r1(rainMmh),
      windKmh: r1(h.wind_speed_10m[i]),
      windFromDeg: Math.round(h.wind_direction_10m[i] ?? 0),
      gustKmh: r1(h.wind_gusts_10m[i]),
      cloudPct: Math.round(h.cloud_cover[i] ?? 0),
      tempC: h.temperature_2m[i] == null ? null : r1(h.temperature_2m[i]),
    };
  });
  const mi = marine[0].hourly.time.indexOf(at);
  const waves = sea.flatMap((s, k) => {
    const v = marine[k].hourly.wave_height[mi];
    return v == null ? [] : [{ lat: s.lat, lon: s.lon, heightM: Math.round(v * 10) / 10 }];
  });
  const day = at.slice(0, 10);
  const riverNow = rivers.flatMap((rv, k) => {
    const d = flood[k].daily;
    const di = d.time.indexOf(day);
    const today = d.river_discharge[di];
    const past = d.river_discharge.slice(Math.max(0, di - 30), di).filter((v) => v != null).sort((a, b) => a - b);
    if (today == null || past.length < 10) return [];
    const med = past[Math.floor(past.length / 2)];
    const ratio = med > 0 ? today / med : 0;
    if (ratio < 1.5) return [];
    return [{ id: rv.id, name: rv.name, lat: rv.lat, lon: rv.lon, ratio: Math.round(ratio * 10) / 10, level: ratio >= 4 ? 3 : ratio >= 2.5 ? 2 : 1 }];
  });
  frames.push({ at: `${at}:00+07:00`, points, waves, rivers: riverNow });
}

const out = { source: "Open-Meteo (CC BY 4.0): ERA5, Marine, GloFAS", scenario: "S1-dong-dak-lak-2025-11", frames };
writeFileSync(new URL("weather-s1.json", DIR), JSON.stringify(out));
console.log(`${frames.length} khung, ${fileURLToPath(new URL("weather-s1.json", DIR))}`);
