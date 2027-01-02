import { expect, test, type APIRequestContext, type Page } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";

import { type PostedMessage, postMessage } from "./helpers";

/**
 * F12 T028: kiểm thử trình duyệt bản đồ ngoại tuyến của bàn trực, chạy với MÁY CHỦ THẬT.
 * Đọc bản đồ qua móc T002 (`window.__cuunanMap`, chỉ gắn khi NEXT_PUBLIC_E2E=1).
 * Cần backend đang chạy (`uv run cuunan-api`); không với tới thì bỏ qua như smoke.spec.ts.
 *
 * Mọi tin đều TỔNG HỢP. Không dùng chờ cứng: mọi chỗ chờ đều là chờ trạng thái bản đồ/dữ liệu ổn định.
 */
declare global {
  interface Window {
    __cuunanMap?: MLMap;
  }
}

const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const CHI_HUY = { "X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa" };

/** Khung nhìn mặc định của bàn trực (web/src/lib/config.ts DEFAULT_BOUNDS). */
const DESK_BOUNDS: [[number, number], [number, number]] = [
  [108.6, 12.6],
  [109.5, 13.8],
];
/** Hai điểm đại diện cho hai quần đảo (web/src/components/map/incident-map.tsx). */
const HOANG_SA: [number, number] = [112.25, 16.55];
const TRUONG_SA: [number, number] = [114, 9.5];

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok();
  } catch {
    backendUp = false;
  }
});

test.beforeEach(() => {
  test.skip(!backendUp, `Không với tới backend ở ${API}; bỏ qua kiểm thử bản đồ.`);
});

/** Chặn VÀ ghi lại mọi yêu cầu ra ngoài máy (demo phải chạy OFFLINE, F12 tiêu chí 2). Chép từ smoke.spec.ts. */
async function blockExternal(page: Page): Promise<string[]> {
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.protocol === "data:" || url.protocol === "blob:" || LOCAL_HOSTS.has(url.hostname)) {
      return route.continue();
    }
    external.push(url.href);
    return route.abort("blockedbyclient");
  });
  return external;
}


async function resetDemo(request: APIRequestContext): Promise<void> {
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  const res = await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY });
  expect(res.ok(), `Làm mới dữ liệu demo thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
}

/** Gửi tin rồi chờ tới khi tin có sự vụ (F05 GĐ1: phản hồi chỉ là biên nhận). */
async function sendMessage(request: APIRequestContext, text: string, headers: Record<string, string> = {}): Promise<PostedMessage> {
  return postMessage(request, { text }, { api: API, headers });
}

/** Chờ bản đồ dựng xong style, tải xong ô và không còn chuyển động khung nhìn. */
async function waitMapIdle(page: Page): Promise<void> {
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = window.__cuunanMap;
          return m !== undefined && m.isStyleLoaded() && m.areTilesLoaded() && m.loaded();
        }),
      { timeout: 45_000, message: "Chờ bản đồ tải xong" },
    )
    .toBe(true);
}

async function jumpTo(page: Page, center: [number, number], zoom: number): Promise<void> {
  await page.evaluate(
    ([c, z]) => window.__cuunanMap!.jumpTo({ center: c as [number, number], zoom: z as number }),
    [center, zoom] as const,
  );
  await waitMapIdle(page);
}

/** Tên nguồn phải hiện trên màn hình, suy từ chính lớp ngập máy chủ đang dùng (AC-F12-16): tổng hợp hay ảnh vệ tinh. */
async function floodSource(request: APIRequestContext): Promise<string> {
  const res = await request.get(`${API}/api/reference/flood-zones`);
  expect(res.ok(), await res.text()).toBeTruthy();
  const zones = ((await res.json()) as { features: { properties: { source: string } }[] }).features;
  const names = new Set(zones.map((z) => (z.properties.source.includes("emsr848") ? "Copernicus EMSR848" : "dữ liệu tổng hợp")));
  expect(names.size, "Lớp ngập phải có vùng, và mỗi lớp chỉ một nguồn").toBe(1);
  return [...names][0];
}

interface RenderedCounts {
  clustered: number;
  singles: number;
  clusters: number;
}

/** Đếm sự vụ đang vẽ: tổng số trong các nhãn nhóm + số chấm lẻ, bỏ trùng theo mã nhóm/mã sự vụ. */
async function renderedIncidentCounts(page: Page): Promise<RenderedCounts> {
  return page.evaluate(() => {
    const m = window.__cuunanMap!;
    const seenClusters = new Set<number>();
    const seenSingles = new Set<string>();
    let clustered = 0;
    let singles = 0;
    for (const f of m.queryRenderedFeatures({ layers: ["inc-clusters", "inc-points", "inc-selected"] })) {
      const p = f.properties as Record<string, unknown>;
      if (p.cluster) {
        const id = Number(p.cluster_id);
        if (!seenClusters.has(id)) {
          seenClusters.add(id);
          clustered += Number(p.point_count);
        }
      } else {
        const id = String(p.id ?? "");
        if (id && !seenSingles.has(id)) {
          seenSingles.add(id);
          singles += 1;
        }
      }
    }
    return { clustered, singles, clusters: seenClusters.size };
  });
}

/** Bán kính thật của vòng trong nguồn "areas", đo từ hộp bao của đa giác (m). */
async function areaRadii(page: Page): Promise<Record<string, number>> {
  return page.evaluate(() => {
    type Area = { properties?: { id?: string } | null; geometry: { coordinates: number[][][] } };
    const src = window.__cuunanMap!.getSource("areas") as unknown as {
      serialize?: () => { data?: { features?: Area[] } };
    };
    const feats = src.serialize?.().data?.features ?? [];
    const out: Record<string, number> = {};
    for (const f of feats) {
      const id = f.properties?.id;
      if (!id || id in out) continue;
      const ring = f.geometry.coordinates[0] ?? [];
      if (!ring.length) continue;
      const lons = ring.map((p) => p[0]);
      const lats = ring.map((p) => p[1]);
      const latMid = (Math.min(...lats) + Math.max(...lats)) / 2;
      const radiusLat = ((Math.max(...lats) - Math.min(...lats)) / 2) * 110_574;
      const radiusLon = ((Math.max(...lons) - Math.min(...lons)) / 2) * 111_320 * Math.cos((latMid * Math.PI) / 180);
      out[id] = Math.round(Math.max(radiusLat, radiusLon));
    }
    return out;
  });
}

test("nen va lop", async ({ page, request }) => {
  test.setTimeout(120_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  const posted = await sendMessage(request, "Nuoc ngap toi mai, 3 nguoi ket tren noc nha o thon 2 xa Hoa Thinh");
  expect(posted.merged).toBe(false);
  await page.goto("/");
  await waitMapIdle(page);

  const state = await page.evaluate(() => {
    const m = window.__cuunanMap!;
    const rendered = m.queryRenderedFeatures();
    const bySource: Record<string, number> = {};
    for (const f of rendered) bySource[f.source] = (bySource[f.source] ?? 0) + 1;
    const style = m.getStyle();
    const basemapLayer = style.layers.find((l) => "source" in l && l.source === "protomaps");
    return {
      hasBasemapSource: Boolean(m.getSource("protomaps")),
      basemapLoaded: m.isSourceLoaded("protomaps"),
      basemapLayer: basemapLayer?.id ?? null,
      protomaps: bySource.protomaps ?? 0,
      flood: bySource.flood ?? 0,
      teams: bySource.teams ?? 0,
      // Sự vụ đang chọn nằm ở nguồn riêng, tách khỏi cụm (quyết định 18/12/2026).
      incidents: (bySource.incidents ?? 0) + (bySource.selected ?? 0),
      objectsOnCanvas: rendered.length,
    };
  });
  console.log(`nen va lop — ${JSON.stringify(state)}`);

  // Nguồn nền pmtiles đã tải và có đối tượng vẽ trên khung nhìn.
  expect(state.hasBasemapSource, "Thiếu nguồn nền pmtiles").toBe(true);
  expect(state.basemapLoaded, "Nguồn nền pmtiles chưa tải xong").toBe(true);
  expect(state.protomaps, "Không có đối tượng nền pmtiles nào được vẽ").toBeGreaterThan(0);
  // Ba nguồn dữ liệu của bàn trực đều có ít nhất một đối tượng được vẽ.
  expect(state.flood, "Không có vùng ngập nào được vẽ").toBeGreaterThan(0);
  expect(state.teams, "Không có đội nào được vẽ").toBeGreaterThan(0);
  expect(state.incidents, "Không có sự vụ nào được vẽ").toBeGreaterThan(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khung ca nuoc: thu nho", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  await jumpTo(page, [111.4, 14.6], 0);
  // jumpTo với zoom 0 bị khung khóa kéo về mức thu nhỏ nhất của bản đồ.
  const view = await page.evaluate(() => {
    const m = window.__cuunanMap!;
    const b = m.getBounds();
    return {
      zoom: m.getZoom(),
      minZoom: m.getMinZoom(),
      west: b.getWest(),
      east: b.getEast(),
      south: b.getSouth(),
      north: b.getNorth(),
      hoangSa: b.contains([112.25, 16.55] as never),
      truongSa: b.contains([114, 9.5] as never),
    };
  });
  console.log(`khung ca nuoc: thu nho — ${JSON.stringify(view)}`);
  // jumpTo zoom 0 bị khung khóa kéo về mức xa nhất mà khung nhìn còn nằm trong VN_VIEW_BOUNDS (≈4,88).
  expect(view.zoom).toBeLessThan(5);
  expect(view.hoangSa, `Khung nhìn không chứa Hoàng Sa: ${JSON.stringify(view)}`).toBe(true);
  expect(view.truongSa, `Khung nhìn không chứa Trường Sa: ${JSON.stringify(view)}`).toBe(true);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khung ca nuoc: quan dao", async ({ page }) => {
  test.setTimeout(120_000);
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);

  /** Đo hình vẽ và nhãn của một quần đảo ở mức phóng 9. */
  async function island(center: [number, number], label: string) {
    await jumpTo(page, center, 9);
    // MapLibre đặt opacity thẳng vào style của marker đang trong khung nhìn: chờ hai lần đọc liên tiếp bằng nhau mới đo.
    let previous: number[] | null = null;
    await expect
      .poll(
        async () => {
          const ops = await page.evaluate(() =>
            [...document.querySelectorAll<HTMLElement>(".vn-isl-label")].map((e) =>
              Number.parseFloat(getComputedStyle(e).opacity),
            ),
          );
          const stable =
            previous !== null &&
            ops.length === 2 &&
            ops.every((v, i) => Math.abs(v - previous![i]) < 0.01);
          previous = ops;
          return stable;
        },
        { timeout: 5_000, message: "Chờ độ mờ nhãn quần đảo ổn định" },
      )
      .toBe(true);
    return page.evaluate((text) => {
      const m = window.__cuunanMap!;
      // Đánh giá biểu thức độ mờ đang dùng của lớp đất/đường tỉnh tại mức phóng hiện tại.
      const evalAt = (expr: unknown, zoom: number): number | null => {
        if (typeof expr === "number") return expr;
        if (!Array.isArray(expr) || expr[0] !== "interpolate") return null;
        const stops = expr.slice(3) as number[];
        if (stops.length < 2) return null;
        if (zoom <= stops[0]) return stops[1];
        for (let i = 0; i + 3 < stops.length; i += 2) {
          const z1 = stops[i];
          const v1 = stops[i + 1];
          const z2 = stops[i + 2];
          const v2 = stops[i + 3];
          if (zoom >= z1 && zoom <= z2) return v1 + ((v2 - v1) * (zoom - z1)) / (z2 - z1);
        }
        return stops[stops.length - 1];
      };
      const labelEl = [...document.querySelectorAll<HTMLElement>(".vn-isl-label")].find((e) =>
        (e.textContent ?? "").includes(text),
      );
      return {
        zoom: m.getZoom(),
        landShapes: m.queryRenderedFeatures({ layers: ["vn-islands-land"] }).length,
        lineShapes: m.queryRenderedFeatures({ layers: ["vn-islands-line"] }).length,
        landOpacity: evalAt(m.getPaintProperty("vn-islands-land", "fill-opacity"), m.getZoom()),
        lineOpacity: evalAt(m.getPaintProperty("vn-islands-line", "line-opacity"), m.getZoom()),
        labelFound: Boolean(labelEl),
        labelOpacity: labelEl ? Number.parseFloat(getComputedStyle(labelEl).opacity) : null,
      };
    }, label);
  }

  const hoangSa = await island(HOANG_SA, "Hoàng Sa");
  const truongSa = await island(TRUONG_SA, "Trường Sa");
  console.log(`khung ca nuoc: quan dao — Hoàng Sa ${JSON.stringify(hoangSa)}; Trường Sa ${JSON.stringify(truongSa)}`);

  // Điều kiện tiên quyết: hai nhãn HTML có mặt và hai lớp đất/đường tỉnh vẫn trả đối tượng cho vùng đảo.
  expect(hoangSa.labelFound && truongSa.labelFound, "Thiếu nhãn quần đảo trong DOM").toBe(true);
  expect(hoangSa.landShapes + hoangSa.lineShapes, "Không có hình đất/đường tỉnh quanh Hoàng Sa").toBeGreaterThan(0);
  expect(truongSa.landShapes + truongSa.lineShapes, "Không có hình đất/đường tỉnh quanh Trường Sa").toBeGreaterThan(0);

  expect(hoangSa.landOpacity ?? 0, `Độ mờ hình Hoàng Sa: ${hoangSa.landOpacity}`).toBeGreaterThan(0);
  expect(hoangSa.lineOpacity ?? 0, `Độ mờ đường tỉnh Hoàng Sa: ${hoangSa.lineOpacity}`).toBeGreaterThan(0);
  expect(hoangSa.labelOpacity ?? 0, `Độ mờ nhãn Hoàng Sa: ${hoangSa.labelOpacity}`).toBeGreaterThan(0);
  expect(truongSa.labelOpacity ?? 0, `Độ mờ nhãn Trường Sa: ${truongSa.labelOpacity}`).toBeGreaterThan(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khung ca nuoc: nen ngoai vung", async ({ page }) => {
  test.setTimeout(120_000);
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);

  const countBasemap = () =>
    page.evaluate(() => {
      const m = window.__cuunanMap!;
      return m.queryRenderedFeatures().filter((f) => f.source === "protomaps").length;
    });

  // Trong vùng chi tiết (Đắk Lắk) nền pmtiles phải có đối tượng, để phép kiểm dưới đây có nghĩa.
  await jumpTo(page, [109.18, 13.05], 9);
  await expect.poll(countBasemap, { timeout: 20_000, message: "Chờ nền chi tiết vẽ xong" }).toBeGreaterThan(0);
  const inArea = await countBasemap();
  await jumpTo(page, HOANG_SA, 9);
  const atHoangSa = await countBasemap();
  await jumpTo(page, TRUONG_SA, 9);
  const atTruongSa = await countBasemap();
  console.log(`khung ca nuoc: nen ngoai vung — trong vùng ${inArea}; Hoàng Sa ${atHoangSa}; Trường Sa ${atTruongSa}`);

  expect(inArea, "Nền chi tiết không vẽ gì trong vùng chi tiết").toBeGreaterThan(0);
  expect(atHoangSa, "Nền nước ngoài bị vẽ ở Hoàng Sa").toBe(0);
  expect(atTruongSa, "Nền nước ngoài bị vẽ ở Trường Sa").toBe(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khung ca nuoc: lop ranh gioi", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  const ids = await page.evaluate(() => {
    const style = window.__cuunanMap!.getStyle();
    const basemapLayers = style.layers.filter((l) => "source" in l && l.source === "protomaps").map((l) => l.id);
    // Lớp của nền vẽ ranh giới (quốc gia/hành chính), tên biển và địa danh đảo.
    const forbidden = basemapLayers.filter((id) => /^boundaries|ocean|island/i.test(id) || id === "places_country");
    return { basemapLayers: basemapLayers.length, forbidden };
  });
  console.log(`khung ca nuoc: lop ranh gioi — ${JSON.stringify(ids)}`);
  expect(ids.basemapLayers, "Không có lớp nền nào để kiểm").toBeGreaterThan(0);

  expect(ids.forbidden, `Lớp nền còn lại: ${ids.forbidden.join(", ")}`).toEqual([]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("khung ca nuoc: nut ve dia ban", async ({ page }) => {
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  const button = page.getByRole("button", { name: "Xem toàn vùng" });
  await expect(button).toBeVisible();

  await jumpTo(page, HOANG_SA, 9);
  await button.click();
  await waitMapIdle(page);
  const view = await page.evaluate((bounds) => {
    const m = window.__cuunanMap!;
    const b = m.getBounds();
    return {
      zoom: m.getZoom(),
      contains: bounds.every(([lon, lat]) => b.contains([lon, lat] as never)),
    };
  }, [DESK_BOUNDS[0], DESK_BOUNDS[1]]);
  console.log(`khung ca nuoc: nut ve dia ban — ${JSON.stringify(view)}`);
  expect(view.contains, "Bấm nút không đưa về khung địa bàn").toBe(true);
  expect(view.zoom).toBeGreaterThan(6);
  await expect(button).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("gom cum", async ({ page, request }) => {
  test.setTimeout(180_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  // Phát lại S1 rồi dừng hẳn: dữ liệu cụm phải khớp đúng số sự vụ máy chủ đang có, không viết cứng 49.
  const started = await request.post(`${API}/api/replay/start`, { headers: CHI_HUY, data: { speed: 20_000 } });
  expect(started.ok(), `Bắt đầu phát lại thất bại: ${started.status()} ${await started.text()}`).toBeTruthy();
  await expect
    .poll(async () => ((await (await request.get(`${API}/api/replay`)).json()) as { running: boolean }).running, {
      timeout: 90_000,
      message: "Chờ phát lại S1 xong",
    })
    .toBe(false);

  const incidents = (await (await request.get(`${API}/api/incidents`)).json()) as {
    location: { lat: number | null };
  }[];
  const total = incidents.length;
  const noCoords = incidents.filter((i) => i.location.lat == null).length;
  expect(total, "Phát lại không tạo sự vụ nào").toBeGreaterThan(0);

  await page.goto("/");
  await waitMapIdle(page);
  // Mức nhìn trọn địa bàn: nút "Xem toàn vùng" dùng đúng khung mặc định của bàn trực.
  await page.getByRole("button", { name: "Xem toàn vùng" }).click();
  await waitMapIdle(page);

  await expect
    .poll(
      async () => {
        const c = await renderedIncidentCounts(page);
        return c.clustered + c.singles + noCoords === total;
      },
      { timeout: 30_000, message: "Chờ cụm, chấm lẻ và sự vụ chưa có tọa độ đếm đủ" },
    )
    .toBe(true);
  const counts = await renderedIncidentCounts(page);
  console.log(
    `gom cum — tổng ${total}; nhóm ${counts.clusters} mang ${counts.clustered} sự vụ; chấm lẻ ${counts.singles}; chưa có tọa độ ${noCoords}`,
  );
  expect(counts.clustered + counts.singles + noCoords).toBe(total);
  expect(counts.clusters, "Nhìn trọn địa bàn mà không có dấu nhóm nào").toBeGreaterThan(0);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("vong bat dinh", async ({ page, request }) => {
  test.setTimeout(120_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  const commune = await sendMessage(request, "nha so 12 thon 3 xa Hoa Thinh, nuoc ngap");
  const pinned = await sendMessage(request, "Mot nguoi bi thuong o cho xa Hoa My, can cuu");
  const pinnedRes = await request.post(`${API}/api/incidents/${pinned.incident_id}/location`, {
    headers: TRUC_XA,
    data: { lat: 12.9, lon: 109.27, note: "ghim thu (TỔNG HỢP)" },
  });
  expect(pinnedRes.ok(), `Ghim vị trí thất bại: ${pinnedRes.status()} ${await pinnedRes.text()}`).toBeTruthy();

  // Máy chủ là nguồn sự thật của bán kính: nó tính theo diện tích từng xã, không dùng hằng số cấp xã 3 km.
  const uncertaintyOf = async (id: string): Promise<number> => {
    const res = await request.get(`${API}/api/incidents/${id}`, { headers: TRUC_XA });
    expect(res.ok(), `Đọc sự vụ ${id} thất bại: ${res.status()} ${await res.text()}`).toBeTruthy();
    const detail = (await res.json()) as { location: { uncertainty_m?: number | null } };
    expect(detail.location.uncertainty_m, `Sự vụ ${id} thiếu uncertainty_m`).not.toBeNull();
    return detail.location.uncertainty_m!;
  };
  const communeUncertainty = await uncertaintyOf(commune.incident_id);
  const pinnedUncertainty = await uncertaintyOf(pinned.incident_id);
  expect(communeUncertainty, "Số máy chủ của sự vụ tâm xã").toBeGreaterThanOrEqual(3_000);
  expect(pinnedUncertainty, "Số máy chủ của sự vụ đã ghim").toBeLessThanOrEqual(100);

  // Chỉ sự vụ đang chọn có vòng, và chỉ khi vị trí là ước lượng; ghim xong thì vòng mất (quyết định 18/12/2026).
  await page.goto(`/?id=${commune.incident_id}`);
  await waitMapIdle(page);
  await expect
    .poll(async () => Object.keys(await areaRadii(page)), { timeout: 20_000, message: "Chờ nguồn vòng vẽ xong" })
    .toEqual([commune.incident_id]);
  const measured = (await areaRadii(page))[commune.incident_id];
  // Vòng phải khớp số máy chủ gửi; cho phép 5% vì phép đo lấy hộp bao của đa giác xấp xỉ đường tròn.
  expect(
    Math.abs(measured - communeUncertainty) / communeUncertainty,
    `Vòng tâm xã lệch quá 5%: đo ${measured} m, máy chủ ${communeUncertainty} m`,
  ).toBeLessThanOrEqual(0.05);

  await page.goto(`/?id=${pinned.incident_id}`);
  await waitMapIdle(page);
  await expect.poll(async () => Object.keys(await areaRadii(page)), { message: "Sự vụ đã ghim không còn vòng" }).toEqual([]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("vong bat dinh: chu thich", async ({ page, request }) => {
  test.setTimeout(120_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  const commune = await sendMessage(request, "nha so 12 thon 3 xa Hoa Thinh, nuoc ngap");
  expect(commune.ticket_code).toBeTruthy();
  await page.goto("/");
  await waitMapIdle(page);
  // Phóng đủ gần để sự vụ là một chấm lẻ, rồi rê chuột lên đúng tọa độ của nó.
  await jumpTo(page, [109.259364, 12.877373], 14);
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = window.__cuunanMap!;
          const f = m.queryRenderedFeatures({ layers: ["inc-points", "inc-selected"] });
          return f.length;
        }),
      { timeout: 20_000, message: "Chờ chấm sự vụ hiện ra" },
    )
    .toBeGreaterThan(0);

  const pt = await page.evaluate(() => window.__cuunanMap!.project([109.259364, 12.877373]));
  const box = await page.locator("canvas.maplibregl-canvas").boundingBox();
  const popup = page.locator(".maplibregl-popup-content");
  await page.mouse.move(box!.x + pt.x - 1, box!.y + pt.y - 1);
  await page.mouse.move(box!.x + pt.x, box!.y + pt.y);
  await expect(popup).toContainText(commune.ticket_code, { timeout: 10_000 });
  const text = await popup.innerText();
  console.log(`vong bat dinh: chu thich — ô thông tin: ${JSON.stringify(text)}`);
  // Điều kiện tiên quyết: ô thông tin mở đúng sự vụ và đã có một câu về vòng ước lượng.
  expect(text).toContain("ước lượng");

  // AC-F12-14: nói thẳng cách xác định vị trí, không chỉ nêu sai số.
  expect(text).toContain("vị trí ước lượng theo tâm xã");
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nhan tong hop: chu giai", async ({ page, request }) => {
  const flood = await floodSource(request);
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  const button = page.getByRole("button", { name: /Chú giải/ });
  await expect(button).toBeVisible();
  if ((await button.getAttribute("aria-expanded")) === "false") await button.click();
  const panel = page.locator(".legend-pop");
  await expect(panel).toBeVisible();
  const text = await panel.innerText();
  console.log(`nhan tong hop: chu giai — ${JSON.stringify(text)}`);
  // Điều kiện tiên quyết: chú giải có mục vùng ngập.
  expect(text).toContain("Vùng ngập");

  // AC-F12-16
  expect(text).toContain(`Nguồn: ${flood}.`);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

/** Các điểm trên từng dòng chữ mà một khối khác đang đè lên, hoặc nằm ngoài khung nhìn; rỗng là đọc được trọn. */
function hiddenText(el: Element): string[] {
  const range = document.createRange();
  range.selectNodeContents(el);
  return [...range.getClientRects()]
    .filter((r) => r.width > 4)
    .flatMap((r) => [0.02, 0.25, 0.5, 0.75, 0.98].map((k) => [r.left + r.width * k, r.top + r.height / 2]))
    .filter(([x, y]) => !document.elementFromPoint(x, y)?.closest(".maplibregl-map"))
    .map(([x, y]) => `${Math.round(x)},${Math.round(y)}`);
}

test("nhan tong hop: dong nguon ban do", async ({ page, request }) => {
  const flood = await floodSource(request);
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  const attribution = page.locator(".maplibregl-ctrl-attrib");
  await expect(attribution).toBeVisible();
  const text = await attribution.innerText();
  console.log(`nhan tong hop: dong nguon ban do — ${JSON.stringify(text)}`);
  // AC-F12-16
  expect(text).toContain(`Ngập: ${flood}`);

  // Ghi công phải đọc được trọn ở mọi cỡ màn, cả khi hàng đợi và phiếu cùng mở: không khối nào đè lên chữ.
  await page.getByRole("listbox", { name: "Danh sách sự vụ" }).getByRole("option").first().click();
  await expect(page.getByRole("complementary", { name: /^Phiếu sự vụ/ })).toBeVisible();
  for (const [width, height] of [
    [1280, 720],
    [1440, 900],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    await expect
      .poll(() => attribution.locator(".maplibregl-ctrl-attrib-inner").evaluate(hiddenText), {
        message: `Chữ ghi công bị che ở cỡ ${width}×${height}`,
      })
      .toEqual([]);
  }
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nhan tong hop: o thong tin", async ({ page, request }) => {
  const flood = await floodSource(request);
  test.setTimeout(120_000);
  const external = await blockExternal(page);
  await page.goto("/");
  await waitMapIdle(page);
  // Chọn một điểm nằm trong vùng ngập mà không có sự vụ/đội nào đè lên, rồi rê chuột tới đó.
  const hit = await page.evaluate(() => {
    const m = window.__cuunanMap!;
    const blockers = ["inc-p1-tag", "inc-clusters", "inc-points", "teams"];
    for (const f of m.queryRenderedFeatures({ layers: ["flood-fill"] })) {
      const ring = (f.geometry as GeoJSON.Polygon).coordinates[0] ?? [];
      if (!ring.length) continue;
      const lon = ring.reduce((s, p) => s + p[0], 0) / ring.length;
      const lat = ring.reduce((s, p) => s + p[1], 0) / ring.length;
      // Chuột chỉ tới được điểm ảnh nguyên; vùng vệ tinh ở mức nhìn cả xã có khi chỉ rộng vài điểm ảnh.
      const at = m.project([lon, lat]);
      const p = { x: Math.round(at.x), y: Math.round(at.y) };
      if (p.x < 0 || p.y < 0 || p.x > m.getContainer().clientWidth || p.y > m.getContainer().clientHeight) continue;
      if (m.queryRenderedFeatures([p.x, p.y], { layers: blockers }).length) continue;
      if (!m.queryRenderedFeatures([p.x, p.y], { layers: ["flood-fill"] }).length) continue;
      // Thẻ nổi của bàn trực che một phần bản đồ: con trỏ phải chạm đúng canvas mới có mousemove của bản đồ.
      if (document.elementFromPoint(p.x, p.y)?.tagName !== "CANVAS") continue;
      return { x: p.x, y: p.y };
    }
    return null;
  });
  expect(hit, "Không tìm được điểm nào chỉ có vùng ngập dưới con trỏ").not.toBeNull();
  const box = await page.locator("canvas.maplibregl-canvas").boundingBox();
  const popup = page.locator(".maplibregl-popup-content");
  await page.mouse.move(box!.x + hit!.x - 1, box!.y + hit!.y - 1);
  await page.mouse.move(box!.x + hit!.x, box!.y + hit!.y);
  await expect(popup).toContainText("Vùng ngập", { timeout: 10_000 });
  const text = await popup.innerText();
  console.log(`nhan tong hop: o thong tin — ${JSON.stringify(text)}`);
  expect(text).toContain(flood);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("nhan tong hop: dong nguon bang chung", async ({ page, request }) => {
  test.setTimeout(120_000);
  await resetDemo(request);
  const external = await blockExternal(page);
  const flood = await floodSource(request);
  // Ảnh vệ tinh chỉ làm bằng chứng cho tin gần giờ chụp, nên phải phát S1: tin gửi bây giờ không có bằng chứng ngập.
  const started = await request.post(`${API}/api/replay/start`, { headers: CHI_HUY, data: { speed: 20_000 } });
  expect(started.ok(), await started.text()).toBeTruthy();
  await expect
    .poll(async () => ((await (await request.get(`${API}/api/replay`)).json()) as { running: boolean }).running, { timeout: 60_000 })
    .toBe(false);
  type Detail = { incident_id: string; evidence: { type: string; source: string }[] };
  let wet: { id: string; source: string } | null = null;
  for (const { incident_id } of (await (await request.get(`${API}/api/incidents`)).json()) as Detail[]) {
    const detail = (await (await request.get(`${API}/api/incidents/${incident_id}`, { headers: TRUC_XA })).json()) as Detail;
    const found = detail.evidence.find((e) => e.type === "vung_ngap");
    if (found) {
      wet = { id: incident_id, source: found.source };
      break;
    }
  }
  expect(wet, "S1 phải có sự vụ nằm trong vùng ngập").not.toBeNull();
  await page.goto(`/?id=${encodeURIComponent(wet!.id)}`);
  await waitMapIdle(page);
  const panel = page.getByRole("complementary", { name: /Phiếu sự vụ/ });
  await expect(panel).toBeVisible();
  await panel.getByRole("tab", { name: /Bằng chứng/ }).click();
  const evidence = panel.getByRole("tabpanel");
  // AC-F12-16: dòng bằng chứng nêu đúng nguồn của lớp đang dùng, và đó là chữ máy chủ ghi.
  expect(wet!.source).toContain(flood === "Copernicus EMSR848" ? "EMSR848" : flood);
  const source = evidence.getByText(wet!.source).first();
  await expect(source).toBeVisible();
  console.log(`nhan tong hop: dong nguon bang chung — ${JSON.stringify(await source.innerText())}`);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
