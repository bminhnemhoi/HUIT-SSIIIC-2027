// Chạy ở worktree có mã web: chép tệp này vào web/e2e/spike-r05.spec.ts (worktree e6c-f41-theme hoặc nhánh có web/).
// Lệnh: cd web && CI=1 E2E_MOCK=1 node e2e/mock-api/server.mjs & CI=1 E2E_MOCK=1 pnpm exec playwright test spike-r05.spec.ts --workers=1 --repeat-each=2
import { expect, test, type Page, type Request } from "@playwright/test";
import { layers, namedFlavor } from "@protomaps/basemaps";
import { E2E_MAP_KEY } from "../src/lib/test-hook";

/**
 * PHÉP THỬ R05 (F41 T003) — đổi nền bản đồ sáng/tối mà KHÔNG tải lại dữ liệu sự vụ.
 * Chạy trong worktree e6c-f41-theme với máy chủ giả `node e2e/mock-api/server.mjs` (cổng 8000):
 *   cd web && NEXT_PUBLIC_E2E=1 pnpm build
 *   CI=1 E2E_MOCK=1 node e2e/mock-api/server.mjs &
 *   CI=1 E2E_MOCK=1 pnpm exec playwright test spike-r05.spec.ts --workers=1 --repeat-each=2
 * Đây là phép thử, KHÔNG phải mã sản phẩm; chép vào specs/041-design-system/spikes/r05-setstyle.spec.ts.
 */
const API = (process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000").replace(/\/+$/, "");
const LOCAL_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);
const KEY = E2E_MAP_KEY;

type Snapshot = {
  sources: string[];
  businessSources: string[];
  layers: string[];
  businessLayers: string[];
  incidentFeatures: number;
  queriedIncidentFeatures: number;
  view: { lng: number; lat: number; zoom: number; bearing: number; pitch: number };
  images: string[];
  baseLayerCount: number;
  sourceUrl: string | null;
  style: Record<string, unknown>;
};

/** Chặn yêu cầu ra Internet như các spec khác; chỉ ghi nhận, không chặn máy cục bộ. */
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

/** Chờ bản đồ tải xong và nguồn sự vụ đã có dữ liệu GeoJSON. */
async function waitForIncidentsOnMap(page: Page): Promise<void> {
  await page.waitForFunction(
    (key) => {
      const m = (window as unknown as Record<string, any>)[key];
      return Boolean(m && m.isStyleLoaded() && m.getSource("incidents"));
    },
    KEY,
    { timeout: 45_000 },
  );
  await page.waitForFunction(
    (key) => {
      const m = (window as unknown as Record<string, any>)[key];
      const source = m.getSource("incidents");
      const serialized = source?.serialize?.();
      const data = serialized?.data ?? serialized;
      return Boolean(data && data.type === "FeatureCollection" && data.features?.length > 0);
    },
    KEY,
    { timeout: 45_000 },
  );
  await settle(page);
}

/** Chờ `idle`; nếu bản đồ đã yên thì trả ngay, tối đa 15 giây. */
async function settle(page: Page): Promise<void> {
  await page.evaluate(
    (key) =>
      new Promise<void>((resolve) => {
        const m = (window as unknown as Record<string, any>)[key];
        if (!m || m.loaded()) return resolve();
        let done = false;
        const finish = () => {
          if (done) return;
          done = true;
          m.off("idle", finish);
          resolve();
        };
        m.once("idle", finish);
        setTimeout(finish, 15_000);
      }),
    KEY,
  );
}

/** Đo (a) nguồn/lớp nghiệp vụ, (b) số feature sự vụ, (c) khung nhìn, (d) ảnh. */
async function snapshot(page: Page): Promise<Snapshot> {
  return page.evaluate((key) => {
    const m = (window as unknown as Record<string, any>)[key];
    const style = m.getStyle() as Record<string, any>;
    const sources = Object.keys(style.sources ?? {});
    const baseLayerCount = style.layers.filter((l: any) => !l.source || l.source === "protomaps").length;
    const businessLayers = style.layers
      .filter((l: any) => Boolean(l.source) && l.source !== "protomaps")
      .map((l: any) => l.id as string);
    const source = m.getSource("incidents");
    const serialized = source?.serialize?.();
    const data = serialized?.data ?? serialized;
    const incidentFeatures =
      data && data.type === "FeatureCollection" && Array.isArray(data.features) ? data.features.length : -1;
    const queried = typeof m.querySourceFeatures === "function" ? m.querySourceFeatures("incidents").length : -1;
    const center = m.getCenter();
    return {
      sources,
      businessSources: sources.filter((id) => id !== "protomaps"),
      layers: style.layers.map((l: any) => l.id as string),
      businessLayers,
      incidentFeatures,
      queriedIncidentFeatures: queried,
      view: {
        lng: center.lng,
        lat: center.lat,
        zoom: m.getZoom(),
        bearing: m.getBearing(),
        pitch: m.getPitch(),
      },
      images: m.listImages(),
      baseLayerCount,
      sourceUrl: style.sources?.protomaps?.url ?? null,
      style,
    };
  }, KEY);
}

/** Thay style nền với `diff: true` + `transformStyle` giữ nguồn và lớp nghiệp vụ của style cũ. */
async function setBaseStylePreservingBusiness(page: Page, next: Record<string, unknown>): Promise<string> {
  return page.evaluate(
    ({ key, nextStyle }) =>
      new Promise<string>((resolve) => {
        const m = (window as unknown as Record<string, any>)[key];
        let done = false;
        const finish = (note: string) => {
          if (done) return;
          done = true;
          resolve(note);
        };
        m.once("idle", () => finish("idle"));
        setTimeout(() => finish("timeout"), 25_000);
        try {
          m.setStyle(nextStyle, {
            diff: true,
            transformStyle: (previous: any, incoming: any) => {
              const sources: Record<string, any> = { ...incoming.sources };
              for (const id of Object.keys(previous.sources ?? {})) {
                if (id !== "protomaps") sources[id] = previous.sources[id];
              }
              const businessLayers = previous.layers.filter(
                (l: any) => Boolean(l.source) && l.source !== "protomaps",
              );
              return { ...incoming, sources, layers: [...incoming.layers, ...businessLayers] };
            },
          });
        } catch (error) {
          finish(`error: ${String(error)}`);
        }
      }),
    { key: KEY, nextStyle: next },
  );
}

/** Đếm yêu cầu mạng trong lúc đổi nền. */
function watchRequests(page: Page) {
  const data: string[] = [];
  const pmtiles: string[] = [];
  const listener = (request: Request) => {
    const url = request.url();
    if (/\/api\/(incidents|teams|flood|events)(?:[/?]|$)/.test(url)) data.push(url);
    if (/\.pmtiles(?:[/?]|$)/.test(url)) pmtiles.push(url);
  };
  page.on("request", listener);
  return {
    data,
    pmtiles,
    stop: () => page.off("request", listener),
  };
}

function sameList(a: string[], b: string[]): boolean {
  return a.length === b.length && [...a].sort().every((v, i) => v === [...b].sort()[i]);
}

function sameView(a: Snapshot["view"], b: Snapshot["view"]): boolean {
  return (
    Math.abs(a.lng - b.lng) < 1e-9 &&
    Math.abs(a.lat - b.lat) < 1e-9 &&
    Math.abs(a.zoom - b.zoom) < 1e-9 &&
    Math.abs(a.bearing - b.bearing) < 1e-9 &&
    Math.abs(a.pitch - b.pitch) < 1e-9
  );
}

/** Đo một lượt đổi nền (sáng rồi về tối) trên một trang mới. */
async function measureRound(page: Page, round: number) {
  const external = await blockExternal(page);
  await page.goto("/");
  await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
  await waitForIncidentsOnMap(page);

  const baseline = await snapshot(page);
  const lightBase = {
    version: 8,
    sources: { protomaps: baseline.style.sources ? (baseline.style.sources as any).protomaps : { type: "vector", url: baseline.sourceUrl } },
    layers: layers("protomaps", namedFlavor("light"), { lang: "vi" }) as unknown[],
  };

  // ---- Phương án 1, chiều tối -> sáng ----
  const toLight = watchRequests(page);
  const lightNote = await setBaseStylePreservingBusiness(page, lightBase);
  await settle(page);
  toLight.stop();
  const light = await snapshot(page);

  // Đổi ảnh canvas: ảnh nghiệp vụ (team-*, p1-tag, cluster-*) nếu còn, không thì ảnh dò cùng kích thước.
  const imageProbe = await page.evaluate((key) => {
    const m = (window as unknown as Record<string, any>)[key];
    const ids: string[] = m.listImages();
    let id = ids.find((candidate) => candidate === "p1-tag" || candidate.startsWith("team-") || candidate.startsWith("cluster-"));
    let added = false;
    if (!id) {
      const canvas = document.createElement("canvas");
      canvas.width = 8;
      canvas.height = 8;
      const ctx = canvas.getContext("2d");
      if (!ctx) return { ok: false, error: "no 2d context", ids };
      ctx.fillStyle = "#00ff00";
      ctx.fillRect(0, 0, 8, 8);
      m.addImage("r05-probe", ctx.getImageData(0, 0, 8, 8));
      id = "r05-probe";
      added = true;
    }
    const image = m.getImage(id);
    const width = image?.data?.width ?? 0;
    const height = image?.data?.height ?? 0;
    if (!width || !height) return { ok: false, id, added, error: "no ImageData", ids };
    const fresh = new ImageData(width, height);
    for (let i = 0; i < fresh.data.length; i += 4) {
      fresh.data[i] = 255;
      fresh.data[i + 1] = 0;
      fresh.data[i + 2] = 255;
      fresh.data[i + 3] = 255;
    }
    try {
      m.updateImage(id, fresh);
      const result = { ok: true, id, added, size: [width, height], hasImage: m.hasImage(id), ids };
      if (added) m.removeImage(id);
      return result;
    } catch (error) {
      return { ok: false, id, added, size: [width, height], error: String(error), ids };
    }
  }, KEY);

  // ---- Phương án 1, chiều sáng -> tối (style ban đầu, chỉ giữ lớp nền) ----
  const initialStyle = baseline.style as Record<string, any>;
  const darkBase = {
    ...initialStyle,
    sources: { protomaps: initialStyle.sources.protomaps },
    layers: initialStyle.layers.filter((l: any) => !l.source || l.source === "protomaps"),
  };
  const toDark = watchRequests(page);
  const darkNote = await setBaseStylePreservingBusiness(page, darkBase);
  await settle(page);
  toDark.stop();
  const dark = await snapshot(page);

  const passLight =
    sameList(light.businessSources, baseline.businessSources) &&
    sameList(light.businessLayers, baseline.businessLayers) &&
    light.incidentFeatures === baseline.incidentFeatures &&
    light.incidentFeatures > 0 &&
    sameView(light.view, baseline.view) &&
    toLight.data.length === 0;
  const passDark =
    sameList(dark.businessSources, baseline.businessSources) &&
    sameList(dark.businessLayers, baseline.businessLayers) &&
    dark.incidentFeatures === baseline.incidentFeatures &&
    dark.incidentFeatures > 0 &&
    sameView(dark.view, baseline.view) &&
    toDark.data.length === 0;

  // ---- Phương án 2 chỉ khi phương án 1 không đạt: setPaintProperty trên lớp nền ----
  let paintOnly: Record<string, unknown> | null = null;
  if (!passLight || !passDark) {
    const paintRequests = watchRequests(page);
    await page.evaluate((key) => {
      const m = (window as unknown as Record<string, any>)[key];
      const style = m.getStyle();
      const picked = style.layers
        .filter((l: any) => l.source === "protomaps" && l.paint && l.paint["fill-color"])
        .slice(0, 3);
      for (const layer of picked) m.setPaintProperty(layer.id, "fill-color", "#e8dcc0");
    }, KEY);
    await settle(page);
    paintRequests.stop();
    const painted = await snapshot(page);
    paintOnly = {
      layers: painted.layers.length,
      businessSources: painted.businessSources,
      businessLayers: painted.businessLayers,
      incidentFeatures: painted.incidentFeatures,
      viewKept: sameView(painted.view, baseline.view),
      dataRequests: paintRequests.data,
      pmtilesRequests: paintRequests.pmtiles.length,
      kept:
        sameList(painted.businessSources, baseline.businessSources) &&
        sameList(painted.businessLayers, baseline.businessLayers) &&
        painted.incidentFeatures === baseline.incidentFeatures &&
        sameView(painted.view, baseline.view) &&
        paintRequests.data.length === 0,
    };
  }

  const result = {
    round,
    baseline: {
      businessSources: baseline.businessSources,
      businessLayers: baseline.businessLayers,
      incidentFeatures: baseline.incidentFeatures,
      queriedIncidentFeatures: baseline.queriedIncidentFeatures,
      view: baseline.view,
      images: baseline.images,
      baseLayerCount: baseline.baseLayerCount,
      sourceUrl: baseline.sourceUrl,
    },
    light: {
      note: lightNote,
      businessSources: light.businessSources,
      businessLayers: light.businessLayers,
      incidentFeatures: light.incidentFeatures,
      queriedIncidentFeatures: light.queriedIncidentFeatures,
      view: light.view,
      images: light.images,
      baseLayerCount: light.baseLayerCount,
      dataRequests: toLight.data,
      pmtilesRequests: toLight.pmtiles.length,
      pass: passLight,
    },
    dark: {
      note: darkNote,
      businessSources: dark.businessSources,
      businessLayers: dark.businessLayers,
      incidentFeatures: dark.incidentFeatures,
      queriedIncidentFeatures: dark.queriedIncidentFeatures,
      view: dark.view,
      images: dark.images,
      baseLayerCount: dark.baseLayerCount,
      dataRequests: toDark.data,
      pmtilesRequests: toDark.pmtiles.length,
      pass: passDark,
    },
    imageProbe,
    paintOnly,
    external,
  };
  // In một dòng máy đọc được để chép vào research.md.
  console.log(`R05_RESULT ${JSON.stringify(result)}`);
  return result;
}

for (const round of [1, 2]) {
  test(`R05 đổi nền sáng/tối giữ dữ liệu sự vụ — lượt ${round}`, async ({ page, request }) => {
    test.setTimeout(180_000);
    const health = await request.get(`${API}/health`, { timeout: 5_000 });
    expect(health.ok(), `Cần máy chủ giả ở ${API} (node e2e/mock-api/server.mjs)`).toBeTruthy();

    const result = await measureRound(page, round);

    // Phép thử phải trả lời được câu hỏi; nếu không lấy được bản đồ có sự vụ thì dừng và báo.
    expect(result.baseline.incidentFeatures, "Bản đồ chưa có feature sự vụ nào").toBeGreaterThan(0);
    expect(result.light.businessSources, "Mất nguồn nghiệp vụ sau khi đổi nền").toEqual(
      expect.arrayContaining(result.baseline.businessSources),
    );
    expect(result.external, `Yêu cầu ra Internet: ${result.external.join(", ")}`).toEqual([]);
  });
}
