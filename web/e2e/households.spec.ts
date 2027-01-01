import { type APIRequestContext, expect, type Page, test } from "@playwright/test";
import type { Map as MLMap } from "maplibre-gl";

import { API, blockExternal, postMessage } from "./helpers";

/**
 * Sổ hộ trên màn hình thật (F38 T034, T044, T049; F15 T029), máy chủ thật ở OFFLINE, chặn mọi yêu cầu ra ngoài:
 * tầng hộ và vùng im lặng trên bản đồ, chọn hộ cho sự vụ, ghi tình trạng một hộ, đội đánh dấu "Đã kiểm tra".
 * Hộ là dữ liệu TỔNG HỢP của kịch bản S1. Các ca này XÓA dữ liệu demo.
 */
const CHI_HUY = { "X-Actor-Id": "e2e-chi-huy", "X-Actor-Role": "chi_huy" };
const TRUC_XA = { "X-Actor-Id": "e2e-truc-xa", "X-Actor-Role": "truc_xa" };

interface HouseholdFeature {
  geometry: { coordinates: [number, number] };
  properties: { household_id: string; state: string; cannot_self_move: boolean; outside_image?: boolean };
}

let backendUp = false;

test.beforeAll(async ({ request }) => {
  try {
    const res = await request.get(`${API}/health`, { timeout: 3000 });
    backendUp = res.ok() && ((await res.json()) as { mode: string }).mode === "OFFLINE";
  } catch {
    backendUp = false;
  }
});

test.beforeEach(async ({ request }) => {
  test.skip(!backendUp, `Không có máy chủ OFFLINE ở ${API}; bỏ qua sổ hộ.`);
  await request.post(`${API}/api/replay/stop`, { headers: CHI_HUY });
  await expect
    .poll(async () => (await request.post(`${API}/api/demo/reset`, { headers: CHI_HUY })).status(), { timeout: 20_000 })
    .toBe(200);
});

async function become(page: Page, role: string, actorId: string): Promise<void> {
  await page.addInitScript(
    (value) => localStorage.setItem("ban-truc.demo-identity", value),
    JSON.stringify({ role, actorId }),
  );
}

async function householdsOf(request: APIRequestContext): Promise<HouseholdFeature[]> {
  const res = await request.get(`${API}/api/households/map`, { headers: TRUC_XA });
  expect(res.ok(), await res.text()).toBeTruthy();
  return ((await res.json()) as { features: HouseholdFeature[] }).features;
}

/** Lời xác nhận nổi; tìm riêng ở đây vì nội dung trang có thể chứa cùng câu chữ. */
const toast = (page: Page, text: string) => page.locator("[data-sonner-toast]").filter({ hasText: text });

/**
 * Giữ câu trả lời của một đường dẫn cho tới khi biểu mẫu vừa gửi đã rời màn. Dữ liệu mới về trước câu trả lời là chuyện thường
 * khi máy bận hoặc mạng chậm; người trực vẫn phải thấy lời xác nhận.
 */
async function holdUntil(page: Page, url: string, method: string, formGone: () => Promise<void>): Promise<void> {
  await page.route(url, async (route) => {
    if (route.request().method() !== method) return route.fallback();
    const response = await route.fetch();
    await formGone();
    await route.fulfill({ response }).catch(() => undefined); // trang có thể đã hủy yêu cầu cùng với biểu mẫu
  });
}

/** Khoảng cách gần đúng giữa hai điểm (m); đủ cho vài trăm mét. */
function metres(a: [number, number], b: [number, number]): number {
  const k = Math.cos((a[1] * Math.PI) / 180);
  return Math.hypot((a[0] - b[0]) * 111_320 * k, (a[1] - b[1]) * 110_574);
}

async function mapReady(page: Page): Promise<void> {
  await expect
    .poll(
      () =>
        page.evaluate(() => {
          const m = (window as unknown as { __cuunanMap?: MLMap }).__cuunanMap;
          return m !== undefined && m.isStyleLoaded() && m.areTilesLoaded() && m.loaded();
        }),
      { timeout: 45_000, message: "Chờ bản đồ tải xong" },
    )
    .toBe(true);
}

/** Thuộc tính của các hình đang vẽ ở một lớp. */
function drawn(page: Page, layer: string): Promise<Record<string, unknown>[]> {
  return page.evaluate((id) => {
    const m = (window as unknown as { __cuunanMap: MLMap }).__cuunanMap;
    return m.queryRenderedFeatures({ layers: [id] }).map((f) => f.properties as Record<string, unknown>);
  }, layer);
}

test("tang ho va vung im lang tren ban do", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "truc_xa", "e2e-truc-xa");
  const households = await householdsOf(request);
  const alone = households
    .filter((h) => h.properties.state === "mat_lien_lac" && h.properties.cannot_self_move)
    .map((h) => h.properties.household_id)
    .sort();
  expect(alone.length, "S1 phải có hộ mất liên lạc có người không tự di chuyển được").toBeGreaterThan(0);

  await page.goto("/");
  await mapReady(page);
  const legend = page.getByRole("button", { name: "Chú giải" });
  if ((await legend.getAttribute("aria-expanded")) !== "true") await legend.click();
  const householdSwitch = page.getByRole("switch", { name: /^Hộ dân/ });
  await expect(householdSwitch).toHaveAttribute("aria-checked", "false");
  await householdSwitch.click();
  await page.getByRole("button", { name: "Xem toàn vùng" }).click();
  await mapReady(page);

  await test.step("thu nho ca vung: gom cum, nhung ho nguy hiem dung rieng", async () => {
    await expect.poll(async () => (await drawn(page, "hh-clusters")).length, { timeout: 20_000 }).toBeGreaterThan(0);
    await expect
      .poll(async () => [...new Set((await drawn(page, "hh-alone")).map((p) => String(p.household_id)))].sort(), {
        message: "Mọi hộ mất liên lạc có người không tự di chuyển được phải là điểm riêng",
      })
      .toEqual(alone);
  });

  await test.step("phong to: diem mang trang thai cua ho", async () => {
    const known = new Map(households.map((h) => [h.properties.household_id, h.properties.state]));
    const target = households.find((h) => h.properties.state === "da_so_tan")!;
    await page.evaluate((c) => {
      (window as unknown as { __cuunanMap: MLMap }).__cuunanMap.jumpTo({ center: c, zoom: 16 });
    }, target.geometry.coordinates);
    await mapReady(page);
    await expect
      .poll(async () => (await drawn(page, "hh-points")).map((p) => p.household_id))
      .toContain(target.properties.household_id);
    for (const p of await drawn(page, "hh-points")) expect(p.state).toBe(known.get(String(p.household_id)));
  });

  await test.step("hinh cua moi ho theo dung trang thai; ho chua ro noi hon ho da ro (AC-F38-18)", async () => {
    // Hình MapLibre thật sự vẽ, không phải thuộc tính của điểm: mọi hộ dùng chung một hình thì ca này phải đỏ.
    const marks = async (state: string, layer: string) => {
      const h = households.find((x) => x.properties.state === state && !(state === "mat_lien_lac" && x.properties.cannot_self_move !== (layer === "hh-alone")));
      if (!h) return null;
      await page.evaluate((c) => {
        (window as unknown as { __cuunanMap: MLMap }).__cuunanMap.jumpTo({ center: c, zoom: 17 });
      }, h.geometry.coordinates);
      await mapReady(page);
      return page.evaluate((id) => {
        const m = (window as unknown as { __cuunanMap: MLMap }).__cuunanMap;
        return m.queryRenderedFeatures({ layers: [id] }).map((f) => {
          const look = f.layer as unknown as { layout: Record<string, unknown>; paint: Record<string, unknown> };
          const image = look.layout["icon-image"] as string | { name: string };
          return {
            state: String(f.properties.state),
            image: typeof image === "string" ? image : image.name,
            size: Number(look.layout["icon-size"]),
            opacity: Number(look.paint["icon-opacity"] ?? 1),
          };
        });
      }, layer);
    };
    const seen = new Map<string, { image: string; size: number; opacity: number }>();
    for (const [state, layer] of [["chua_ro", "hh-points"], ["da_so_tan", "hh-points"], ["mat_lien_lac", "hh-alone"]] as const) {
      const list = await marks(state, layer);
      expect(list?.length, `S1 phải có hộ ${state} để so hình`).toBeGreaterThan(0);
      for (const it of list!) {
        expect(it.image).toBe(`hh:${it.state}`);
        seen.set(it.state, it);
      }
    }
    expect(new Set([...seen.values()].map((v) => v.image)).size).toBe(seen.size);
    const quiet = seen.get("da_so_tan")!;
    for (const state of ["chua_ro", "mat_lien_lac"]) {
      expect(seen.get(state)!.size).toBeGreaterThan(quiet.size);
      expect(seen.get(state)!.opacity).toBeGreaterThan(quiet.opacity);
    }
  });

  await test.step("bam mot ho ngoai anh ve tinh: noi ro chua biet co ngap; ho trong anh thi khong noi", async () => {
    const popup = page.locator(".maplibregl-popup");
    for (const outside of [true, false]) {
      const wanted = households.filter((h) => Boolean(h.properties.outside_image) === outside);
      expect(wanted.length, outside ? "S1 phải có hộ ngoài ảnh vệ tinh" : "S1 phải có hộ trong ảnh").toBeGreaterThan(0);
      const at = await test.step(outside ? "ngoai anh" : "trong anh", async () => {
        for (const h of wanted) {
          await page.evaluate((c) => {
            (window as unknown as { __cuunanMap: MLMap }).__cuunanMap.jumpTo({ center: c, zoom: 18 });
          }, h.geometry.coordinates);
          await mapReady(page);
          const hit = await page.evaluate((c) => {
            const m = (window as unknown as { __cuunanMap: MLMap }).__cuunanMap;
            const p = m.project(c as [number, number]);
            const box = m.getCanvas().getBoundingClientRect();
            const ids = m.queryRenderedFeatures([p.x, p.y]).map((f) => f.layer.id);
            return ids.length && ids[0].startsWith("hh-") ? { x: box.left + p.x, y: box.top + p.y } : null;
          }, h.geometry.coordinates);
          if (hit) return hit;
        }
        return null;
      });
      expect(at, "Phải có một hộ không bị dấu khác che").not.toBeNull();
      await page.mouse.click(at!.x, at!.y);
      await expect(popup).toContainText("người");
      const unseen = popup.getByText("Ngoài ảnh vệ tinh, chưa biết có ngập");
      if (outside) await expect(unseen).toBeVisible();
      else await expect(unseen).toHaveCount(0);
    }
  });

  await test.step("vung im lang: noi ro du lieu tong hop, de nghi khao sat khong bam hai lan", async () => {
    await page.getByRole("switch", { name: /^Hộ dân/ }).click(); // tắt tầng hộ để cú bấm rơi vào ô
    await expect.poll(async () => (await drawn(page, "hh-points")).length).toBe(0);
    await page.getByRole("switch", { name: /^Vùng im lặng/ }).click();
    await legend.click(); // chú giải che giữa bản đồ: thu lại rồi mới bấm ô
    await expect(legend).toHaveAttribute("aria-expanded", "false");
    const cells = (await (await request.get(`${API}/api/silence-cells`, { headers: TRUC_XA })).json()) as {
      features: { geometry: { coordinates: [number, number][][] }; properties: { cell_id: string; is_silent: boolean } }[];
    };
    const cell = cells.features.find((f) => f.properties.is_silent)!;
    const ring = cell.geometry.coordinates[0];
    const centre: [number, number] = [
      ring.slice(0, 4).reduce((s, p) => s + p[0], 0) / 4,
      ring.slice(0, 4).reduce((s, p) => s + p[1], 0) / 4,
    ];
    const clickCell = async () => {
      const at = await page.evaluate((c) => {
        const m = (window as unknown as { __cuunanMap: MLMap }).__cuunanMap;
        m.jumpTo({ center: c, zoom: 16 });
        const p = m.project(c);
        const box = m.getCanvas().getBoundingClientRect();
        // Lệch tâm: đề nghị khảo sát xong thì điểm sự vụ nằm đúng tâm ô, bấm tâm là bấm sự vụ chứ không phải bấm ô.
        return { x: box.left + p.x + 28, y: box.top + p.y + 28 };
      }, centre);
      await mapReady(page);
      await expect.poll(async () => (await drawn(page, "silence-fill")).map((p) => p.cell_id)).toContain(cell.properties.cell_id);
      await page.mouse.click(at.x, at.y);
    };
    for (const p of await drawn(page, "silence-fill")) expect(p.is_silent).toBe(true);
    // Gạch chéo theo hệ thiết kế (T037): thiếu tin thì không được tô như một mức.
    expect(
      await page.evaluate(() => {
        const m = (window as unknown as { __cuunanMap: MLMap }).__cuunanMap;
        const pattern = m.getPaintProperty("silence-fill", "fill-pattern") as string;
        return { pattern, loaded: m.hasImage(pattern) };
      }),
    ).toEqual({ pattern: "silence-hatch", loaded: true });
    await clickCell();
    const popup = page.locator(".maplibregl-popup");
    await expect(popup).toContainText(/Vùng im lặng · \d+ nhà trong vùng ngập/);
    await expect(popup).toContainText("nguồn số nhà: dữ liệu tổng hợp");
    await popup.getByRole("button", { name: "Đề nghị khảo sát vùng" }).click();
    await expect(page.getByText("Đã đề nghị khảo sát vùng")).toBeVisible();

    await expect
      .poll(async () => {
        const now = (await (await request.get(`${API}/api/silence-cells`, { headers: TRUC_XA })).json()) as {
          features: { properties: { cell_id: string; open_check_incident_id: string | null } }[];
        };
        return now.features.find((f) => f.properties.cell_id === cell.properties.cell_id)?.properties.open_check_incident_id ?? null;
      })
      .not.toBeNull();
    await expect(async () => {
      await clickCell();
      await expect(popup).toContainText("Đã có sự vụ khảo sát vùng đang mở.", { timeout: 1_000 });
    }).toPass({ timeout: 20_000 });
    await expect(popup.getByRole("button", { name: "Đề nghị khảo sát vùng" })).toHaveCount(0);
  });
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("chon ho cho su vu khi gan khong chac", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "truc_xa", "e2e-truc-xa");
  const households = await householdsOf(request);
  // Một điểm cách mọi hộ hơn 100 m (máy không tự gắn) nhưng có ít nhất HAI hộ trong 1 km, để người trực thật sự phải chọn.
  const all = households.map((h) => h.geometry.coordinates);
  let spot: [number, number] | undefined;
  for (const [lon, lat] of all) {
    const at: [number, number] = [lon, lat + 0.0025];
    if (all.every((o) => metres(o, at) > 150) && all.filter((o) => metres(o, at) < 900).length >= 2) {
      spot = at;
      break;
    }
  }
  expect(spot, "Không tìm được điểm thử").toBeDefined();
  const { incident_id: id } = await postMessage(request, {
    text: "Nước vào nhà ngang bụng, 2 người cần đưa ra",
    location: { lat: spot![1], lon: spot![0], accuracy_m: 10 },
  });
  const near = (await (
    await request.get(`${API}/api/incidents/${id}/household-candidates`, { headers: TRUC_XA })
  ).json()) as { household_id: string; distance_m: number }[];
  expect(near.length, "Phải có ít nhất hai hộ gần đó để chọn").toBeGreaterThanOrEqual(2);
  // Chọn ứng viên thứ HAI: chọn hộ đầu thì giao diện luôn gửi hộ gần nhất cũng vẫn xanh.
  const chosen = near[1];
  expect(chosen.household_id).not.toBe(near[0].household_id);

  await page.goto(`/?id=${encodeURIComponent(id)}`);
  await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
  const group = page.getByRole("group", { name: "Hộ gần nhất" });
  await expect(group).toBeVisible();
  const options = group.getByRole("radio");
  await expect(options).toHaveCount(near.length);
  const button = page.getByRole("button", { name: "Gắn hộ này" });
  await expect(button).toBeDisabled(); // máy không chọn hộ
  const row = group.locator("label").filter({ hasText: chosen.household_id });
  await expect(row).toContainText(`${Math.round(chosen.distance_m)} m`);
  await row.click();
  await holdUntil(page, "**/api/incidents/*/household-candidates", "GET", () => expect(group).toHaveCount(0));
  await button.click();
  await expect(toast(page, `Đã gắn hộ ${chosen.household_id}`)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Hộ gắn với sự vụ" })).toBeVisible();
  await expect(group).toHaveCount(0);

  const detail = (await (await request.get(`${API}/api/incidents/${id}`, { headers: TRUC_XA })).json()) as {
    household_links: { household_id: string; method: string }[];
    location: { plus_code: string };
  };
  // F08 T018: vị trí từ máy của người gửi có Plus Code để đọc qua điện thoại hoặc bộ đàm.
  expect(detail.location.plus_code).toMatch(/^[2-9A-Z]{8}\+[2-9A-Z]{2,}$/);
  await expect(page.getByText(detail.location.plus_code, { exact: true })).toBeVisible();
  expect(detail.household_links).toMatchObject([{ household_id: chosen.household_id, method: "nguoi_chon" }]);

  await page.unroute("**/api/incidents/*/household-candidates");
  await page.getByRole("button", { name: "Gỡ gắn" }).click();
  await page.getByLabel("Lý do gỡ gắn").fill("Chọn nhầm hộ (TỔNG HỢP)");
  await page.locator("form").filter({ has: page.getByLabel("Lý do gỡ gắn") }).getByRole("button", { name: /Gỡ/ }).click();
  await expect(toast(page, "Đã gỡ gắn hộ")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Hộ gắn với sự vụ" })).toHaveCount(0);
  await expect(group).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("ghi tinh trang mot ho thi ho roi hang ra soat", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "truc_xa", "e2e-truc-xa");
  const review = async () =>
    (await (await request.get(`${API}/api/households/review`, { headers: TRUC_XA })).json()) as {
      total: number;
      rows: { household_id: string }[];
    };
  const before = await review();
  const target = before.rows[0].household_id;

  await page.goto("/");
  await page.getByRole("button", { name: /hộ chưa rõ tình trạng/ }).click();
  const card = page.getByRole("region", { name: "Rà soát hộ" });
  const row = card.getByRole("listitem").filter({ hasText: target });
  await row.getByRole("button", { name: "Ghi tình trạng" }).click();
  const save = row.locator("form").getByRole("button", { name: "Ghi tình trạng" });
  await expect(save).toBeDisabled(); // chưa chọn thì chưa ghi được
  await row.getByRole("radio", { name: "Đã sơ tán" }).check();
  await holdUntil(page, "**/api/households/coverage*", "GET", () => expect(row).toHaveCount(0));
  await save.click();
  await expect(toast(page, "Đã ghi tình trạng hộ")).toBeVisible();
  await expect(card.getByRole("listitem").filter({ hasText: target })).toHaveCount(0);

  const after = await review();
  expect(after.total).toBe(before.total - 1);
  expect(after.rows.map((r) => r.household_id)).not.toContain(target);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("dan danh sach ma ho da so tan: ho co trong so roi hang, ma la bao lai", async ({ page, request }) => {
  await blockExternal(page);
  await become(page, "truc_xa", "e2e-truc-xa");
  const review = async () =>
    (await (await request.get(`${API}/api/households/review`, { headers: TRUC_XA })).json()) as {
      total: number;
      rows: { household_id: string }[];
    };
  const before = await review();
  const ids = before.rows.slice(0, 2).map((r) => r.household_id);

  await page.goto("/");
  await page.getByRole("button", { name: /hộ chưa rõ tình trạng/ }).click();
  const card = page.getByRole("region", { name: "Rà soát hộ" });
  await card.getByRole("button", { name: "Ghi hàng loạt cho điểm sơ tán" }).click();
  await card.getByLabel("Mã hộ đã có mặt (mỗi dòng một mã)").fill([...ids, "HO-KHONG-CO"].join("\n"));
  await card.getByRole("button", { name: "Ghi 3 hộ đã sơ tán" }).click();
  await expect(card.getByRole("status").filter({ hasText: "HO-KHONG-CO" }), "mã không có trong sổ phải được nêu ra").toBeVisible();
  for (const id of ids) await expect(card.getByRole("listitem").filter({ hasText: id })).toHaveCount(0);
  expect((await review()).total).toBe(before.total - 2);
});

test("doi danh dau ho da kiem tra tren the", async ({ page, request }) => {
  const external = await blockExternal(page);
  await become(page, "doi_truong", "e2e-doi-truong");
  const households = await householdsOf(request);
  // Hộ đứng một mình trong 100 m thì máy tự gắn (F38 R-04).
  const target = households.find((h) =>
    households.every((o) => o === h || metres(o.geometry.coordinates, h.geometry.coordinates) > 150),
  )!;
  const hid = target.properties.household_id;
  const { incident_id: id } = await postMessage(request, {
    text: "Cứu với, nước lên tới mái rồi, có bà 85 tuổi nằm liệt",
    sender_kind: "nan_nhan",
    location: { lat: target.geometry.coordinates[1], lon: target.geometry.coordinates[0], accuracy_m: 10 },
  });
  const plan = (await (await request.post(`${API}/api/dispatch/propose`, { headers: CHI_HUY })).json()) as { plan_id: string };
  const decided = await request.post(`${API}/api/dispatch/${plan.plan_id}/decision`, { headers: CHI_HUY, data: { approve: [id] } });
  expect(decided.ok(), await decided.text()).toBeTruthy();
  const incident = (await (await request.get(`${API}/api/incidents/${id}`, { headers: CHI_HUY })).json()) as {
    assigned_team_id: string;
    ticket_code: string;
  };
  const teams = (await (await request.get(`${API}/api/teams`)).json()) as { team_id: string; name: string }[];
  const shown = teams
    .find((t) => t.team_id === incident.assigned_team_id)!
    .name.replace(/\s*\(TỔNG HỢP\)/i, "")
    .replace(/\s*mô phỏng.*$/i, "")
    .trim();

  await page.goto("/doi");
  await expect(page.getByText("đội mô phỏng")).toBeVisible();
  await page.getByRole("radiogroup", { name: "Đội của bạn" }).getByRole("radio", { name: shown }).first().click();
  const task = page.getByRole("article", { name: `Nhiệm vụ ${incident.ticket_code}` });
  const list = task.getByRole("region", { name: "Hộ cần kiểm tra" });
  await expect(list.getByRole("listitem")).toHaveCount(1);
  await expect(list).toContainText(hid);
  await list.getByRole("button", { name: "Đã kiểm tra" }).click();
  await expect(page.getByText(`Đã ghi hộ ${hid} đã kiểm tra`)).toBeVisible();
  await expect(list.getByRole("button", { name: "Đã kiểm tra" })).toHaveCount(0);
  await expect(list.getByText("Đã kiểm tra", { exact: true })).toBeVisible();
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
