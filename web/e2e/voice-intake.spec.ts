import { expect, test, type Page } from "@playwright/test";
import type { IncidentDetail, IncidentView, Role } from "../src/lib/api/types";
import { blockExternal } from "./helpers";

/**
 * F20 T017 (AC-F20-09, AC-F20-21): kiểm thử trình duyệt thật cho khối bản phiên âm theo đoạn,
 * nhãn nguồn (`live` / `cached`), nút nghe âm thanh gốc với `truc_xa` (và `chi_huy`), trạng thái
 * đã xóa theo hạn lưu, và thông báo từ chối với `doi_truong` / `quan_tri`.
 *
 * Mọi dữ liệu và byte WAV (44 byte đầu RIFF/PCM im lặng) đều TỔNG HỢP; chặn mọi yêu cầu ra ngoài máy.
 */

// 44-byte synthetic PCM WAV header (0 samples, valid audio/wav container, no real speech).
const SYNTHETIC_WAV_BYTES = Buffer.from([
  0x52, 0x49, 0x46, 0x46, 0x24, 0x00, 0x00, 0x00, 0x57, 0x41, 0x56, 0x45, 0x66, 0x6d, 0x74, 0x20,
  0x10, 0x00, 0x00, 0x00, 0x01, 0x00, 0x01, 0x00, 0x40, 0x1f, 0x00, 0x00, 0x80, 0x3e, 0x00, 0x00,
  0x02, 0x00, 0x10, 0x00, 0x64, 0x61, 0x74, 0x61, 0x00, 0x00, 0x00, 0x00,
]);

const NOW = "2026-12-23T09:00:00+07:00";

const INCIDENT_SUMMARY: IncidentView = {
  incident_id: "inc-voice-1",
  ticket_code: "VOICE1",
  state: "TRIAGED",
  priority: "P1",
  urgency: 92,
  credibility: 0.85,
  actionability: 0.9,
  abstained: false,
  decided_by: "system",
  rule_hits: ["R_TINH_MANG_NGUOI_GIA_NUOC_LEN"],
  rationale_vi: "Người già trong vùng nước đang lên (U=92/100).",
  location: {
    lat: 12.8896,
    lon: 109.257,
    resolution: "thon_to",
    confidence: 0.7,
    commune: "Xã Hòa Thịnh",
    commune_code: "22276",
    province: "Tỉnh Đắk Lắk",
    old_admin: "xã Hòa Thịnh, huyện Tây Hòa, tỉnh Phú Yên",
    uncertainty_m: 1000,
    in_area: true,
    precise: false,
  },
  people_count: 4,
  vulnerable: ["nguoi_gia"],
  hazards: ["nuoc_dang"],
  water_trend: "dang_len",
  reports: 2,
  independent_sources: 1,
  result_sources: ["rules"],
  assigned_team_id: null,
  first_reported_at: NOW,
  last_update_at: NOW,
};

const INCIDENT_DETAIL: IncidentDetail = {
  ...INCIDENT_SUMMARY,
  criteria: { L: 1, V: 0.8 },
  evidence: [],
  override_reason: null,
  ledger: [],
  pending_review: false,
  callback_questions: [
    "Ai đang gặp nạn?",
    "Ở đâu, gần mốc nào?",
    "Mấy người?",
    "Nguy hiểm gì ngay lúc này?",
  ],
  reread_marks: { people_count: "dau-so-nguoi-4", location: "dau-vi-tri" },
  requests: [
    {
      report_id: "msg-voice-1",
      channel: "hotline",
      received_at: NOW,
      sender_kind: "nan_nhan",
      people_count: 4,
      vulnerable: ["nguoi_gia"],
      hazards: ["nuoc_dang"],
      says_already_safe: false,
      missing_fields: [],
      extraction_confidence: 0.88,
      source: "rules",
      model_version: "rules-v1",
      has_contact: true,
      text: "NG: Alo cứu với nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, nước lên tới giường rồi.",
      transcript: {
        audio_available: true,
        duration_s: 12.4,
        engine: "fake",
        model_version: "fake-asr@synthetic",
        source: "live",
        synthetic: true,
        placeholder: false,
        segments: [
          {
            start_s: 0,
            end_s: 6,
            text: "Alo cứu với nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
            confidence: 0.92,
            speaker: "nguoi_goi",
            unclear: false,
          },
          {
            start_s: 6,
            end_s: 12.4,
            text: "nước lên tới giường rồi, có bà già tám mươi tuổi",
            confidence: 0.88,
            speaker: "nguoi_goi",
            unclear: false,
          },
        ],
        reread_fields: [],
      },
      reread: [
        {
          field: "people_count",
          reason: "self_correction",
          heard: ["5", "6"],
          chosen: "6",
          status: "open",
          segment_index: [1],
        },
        {
          field: "location",
          reason: "noise_adjacent",
          heard: ["Phú"],
          chosen: null,
          status: "open",
          segment_index: [0],
        },
      ],
    },
    {
      report_id: "msg-voice-2",
      channel: "hotline",
      received_at: NOW,
      sender_kind: "nguoi_than",
      people_count: 4,
      vulnerable: ["nguoi_gia"],
      hazards: ["nuoc_dang"],
      says_already_safe: false,
      missing_fields: [],
      extraction_confidence: 0.85,
      source: "rules",
      model_version: "rules-v1",
      has_contact: false,
      text: "NG: Gọi lại báo thêm nước vẫn đang lên.",
      transcript: {
        audio_available: false,
        duration_s: 5.0,
        engine: "fake",
        model_version: "fake-asr@synthetic",
        source: "cached",
        synthetic: true,
        placeholder: false,
        segments: [
          {
            start_s: 0,
            end_s: 5,
            text: "Gọi lại báo thêm nước vẫn đang lên",
            confidence: 0.85,
            speaker: "nguoi_goi",
            unclear: false,
          },
        ],
        reread_fields: [],
      },
      reread: [],
    },
  ],
};

async function stubVoiceConsole(
  page: Page,
  role: Role,
  audioRequests: { url: string; actorId?: string; actorRole?: string }[],
) {
  await page.addInitScript(
    ({ actorId, actorRole }) => {
      localStorage.setItem("ban-truc.demo-identity", JSON.stringify({ actorId, role: actorRole }));
    },
    { actorId: `e2e-${role}`, actorRole: role },
  );

  await page.route("**/api/**", async (route) => {
    const url = new URL(route.request().url());
    const p = url.pathname;

    if (p === "/api/events") {
      return route.fulfill({
        status: 200,
        contentType: "text/event-stream",
        body: `event: stream.hello\ndata: ${JSON.stringify({ boot_id: "e2e-voice", last_seq: 0 })}\n\n`,
      });
    }
    if (p === "/api/incidents") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify([INCIDENT_SUMMARY]) });
    }
    if (p === "/api/incidents/inc-voice-1") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(INCIDENT_DETAIL) });
    }
    if (p === "/api/messages/msg-voice-1/audio") {
      const headers = route.request().headers();
      audioRequests.push({
        url: p,
        actorId: headers["x-actor-id"],
        actorRole: headers["x-actor-role"],
      });
      if (headers["x-actor-role"] === "truc_xa" || headers["x-actor-role"] === "chi_huy") {
        return route.fulfill({
          status: 200,
          contentType: "audio/wav",
          headers: { "Cache-Control": "no-store" },
          body: SYNTHETIC_WAV_BYTES,
        });
      }
      return route.fulfill({
        status: 403,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Vai này không được nghe âm thanh gốc" }),
      });
    }
    if (p === "/api/meta") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          ruleset_version: "v1",
          urgency_weights: { L: 0.5, V: 0.5 },
          criteria_vi: { L: "Tính mạng", V: "Dễ tổn thương" },
        }),
      });
    }
    if (
      p === "/api/reviews" ||
      p === "/api/teams" ||
      p === "/api/dispatch/plans" ||
      p === "/api/outbox" ||
      p === "/api/ledger" ||
      p === "/api/needs-review" ||
      p === "/api/closures" ||
      p === "/api/policy/pending" ||
      p.endsWith("/household-candidates")
    ) {
      return route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    }
    if (p === "/api/mode") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          mode: "OFFLINE",
          mode_note: "Chế độ ngoại tuyến",
          changed_at: NOW,
          allowed: { ha: ["truc_xa", "chi_huy", "quan_tri"], nang: ["chi_huy", "quan_tri"] },
        }),
      });
    }
    if (p === "/api/automation") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ stopped: false }) });
    }
    if (p === "/api/blind-assessment/mode") {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ on: false }) });
    }
    if (p === "/api/reference/flood-zones") {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ type: "FeatureCollection", features: [] }),
      });
    }
    return route.fulfill({ status: 200, contentType: "application/json", body: "{}" });
  });

  await page.route("**/health", async (route) => {
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "ok",
        mode: "OFFLINE",
        mode_note: "Chế độ ngoại tuyến",
        mode_changed_at: NOW,
        llm_provider: "none",
        llm_model: null,
        asr: { engine: "fake", model_version: "fake-asr@synthetic", ready: true, cache_entries: 1 },
      }),
    });
  });
}

async function openVoiceEvidence(page: Page) {
  await page.goto("/");
  const queue = page.getByRole("listbox", { name: "Danh sách sự vụ" });
  await expect(queue.getByRole("option")).toHaveCount(1);
  await queue.getByRole("option").first().click();

  const detail = page.getByRole("complementary", { name: "Phiếu sự vụ VOICE1" });
  await expect(detail).toBeVisible();
  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();
  return detail;
}

test("F20 T017: truc_xa thấy bản phiên âm theo đoạn, nhãn nguồn live/cached, nghe được âm thanh và thấy trạng thái đã xóa", async ({
  page,
}) => {
  const external = await blockExternal(page);
  const audioRequests: { url: string; actorId?: string; actorRole?: string }[] = [];
  await stubVoiceConsole(page, "truc_xa", audioRequests);

  const detail = await openVoiceEvidence(page);
  const blocks = detail.getByRole("region", { name: "Bản phiên âm tin thoại" });
  await expect(blocks).toHaveCount(2);

  // Tin 1: nguồn live, 2 đoạn kèm giờ, người nói, độ tin cậy, nút nghe âm thanh gốc
  const first = blocks.nth(0);
  await expect(first.locator('[data-design-component="source"]')).toHaveText("live");
  await expect(first).toContainText("Dữ liệu tổng hợp");
  await expect(first).toContainText("0:00");
  await expect(first).toContainText("Người gọi:");
  await expect(first).toContainText("Alo cứu với nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa");
  await expect(first).toContainText("92%");
  await expect(first).toContainText("0:06");
  await expect(first).toContainText("88%");

  const listenBtn = first.getByRole("button", { name: "Nghe âm thanh gốc" });
  await expect(listenBtn).toBeVisible();
  await listenBtn.click();

  const player = first.getByLabel("Trình phát âm thanh gốc của tin thoại");
  await expect(player).toBeVisible();
  await expect(player).toHaveAttribute("src", /^blob:/);
  expect(audioRequests).toEqual([
    { url: "/api/messages/msg-voice-1/audio", actorId: "e2e-truc_xa", actorRole: "truc_xa" },
  ]);

  // Tin 2: nguồn cached, âm thanh đã xóa -> hiện thông báo 410, không có nút nghe
  const second = blocks.nth(1);
  await expect(second.locator('[data-design-component="source"]')).toHaveText("cached");
  await expect(second).toContainText("Gọi lại báo thêm nước vẫn đang lên");
  await expect(second).toContainText("Âm thanh đã xóa theo hạn lưu");
  await expect(second.getByRole("button", { name: "Nghe âm thanh gốc" })).toHaveCount(0);

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("F20 T017: doi_truong thấy thông báo từ chối nghe âm thanh gốc và trình duyệt không gọi API âm thanh", async ({
  page,
}) => {
  const external = await blockExternal(page);
  const audioRequests: { url: string; actorId?: string; actorRole?: string }[] = [];
  await stubVoiceConsole(page, "doi_truong", audioRequests);

  const detail = await openVoiceEvidence(page);
  const blocks = detail.getByRole("region", { name: "Bản phiên âm tin thoại" });
  await expect(blocks).toHaveCount(2);

  await expect(blocks.nth(0)).toContainText("Vai này không được nghe âm thanh gốc");
  await expect(blocks.nth(0).getByRole("button", { name: "Nghe âm thanh gốc" })).toHaveCount(0);
  await expect(blocks.nth(1)).toContainText("Vai này không được nghe âm thanh gốc");
  expect(audioRequests).toEqual([]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("F20 T030: bàn trực hiện chip Đọc lại, giá trị tự sửa 5 → 6 và 4 câu hỏi gọi lại", async ({ page }) => {
  const external = await blockExternal(page);
  const audioRequests: { url: string; actorId?: string; actorRole?: string }[] = [];
  await stubVoiceConsole(page, "truc_xa", audioRequests);

  const detail = await openVoiceEvidence(page);

  // Cờ "Đọc lại" cho số người tự sửa (AC-F20-03, AC-F20-14) và vị trí bị nhiễu (AC-F20-15)
  const rereadRegion = detail.getByRole("region", { name: "Trường cần đọc lại" });
  await expect(rereadRegion).toBeVisible();
  await expect(rereadRegion.getByText("Đọc lại", { exact: true }).first()).toBeVisible();
  await expect(rereadRegion).toContainText("Số người");
  await expect(rereadRegion).toContainText("5 → 6 (người gọi tự sửa)");
  await expect(rereadRegion).toContainText("Vị trí");
  await expect(rereadRegion).toContainText("Phú");

  // 4 câu hỏi cố định khi gọi lại (AC-F20-15)
  const questions = detail.getByRole("region", { name: "Câu hỏi khi gọi lại" });
  await expect(questions).toBeVisible();
  for (const q of [
    "Ai đang gặp nạn?",
    "Ở đâu, gần mốc nào?",
    "Mấy người?",
    "Nguy hiểm gì ngay lúc này?",
  ]) {
    await expect(questions).toContainText(q);
  }

  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});

test("F20 AC-F20-16: xác nhận Số người chỉ gửi trường đó, cờ Vị trí vẫn mở, và chip chuyển sang Đã xác nhận", async ({
  page,
}) => {
  const external = await blockExternal(page);
  await stubVoiceConsole(page, "truc_xa", []);
  // Máy chủ giả giữ trạng thái: sau PATCH, chi tiết sự vụ mang cờ đã xác nhận.
  let current = INCIDENT_DETAIL;
  const sent: unknown[] = [];
  await page.route("**/api/incidents/inc-voice-1", (route) => route.fulfill({ json: current }));
  await page.route("**/api/incidents/inc-voice-1/fields", async (route) => {
    if (route.request().method() !== "PATCH") return route.fallback();
    sent.push(route.request().postDataJSON());
    current = {
      ...INCIDENT_DETAIL,
      requests: INCIDENT_DETAIL.requests.map((r) => ({
        ...r,
        reread: (r.reread ?? []).map((f) => (f.field === "people_count" ? { ...f, status: "confirmed" as const } : f)),
      })),
    };
    return route.fulfill({ json: current });
  });

  const detail = await openVoiceEvidence(page);
  await detail.getByRole("button", { name: "Thao tác khác" }).click();
  await page.getByRole("menuitem", { name: "Sửa thông tin" }).click();
  const save = detail.getByRole("button", { name: "Lưu thay đổi" });
  await detail.getByLabel("Lý do sửa (bắt buộc)").fill("đã đọc lại với người gọi");
  await expect(save, "chưa đổi, chưa xác nhận thì không có gì để lưu").toBeDisabled();
  await detail.getByRole("checkbox", { name: "Số người: 4" }).check();
  await save.click();
  await detail.getByRole("tab", { name: /Bằng chứng/ }).click();

  const flags = detail.getByRole("region", { name: "Trường cần đọc lại" }).getByRole("listitem");
  await expect(flags.filter({ hasText: "Số người" })).toContainText("Đã xác nhận");
  await expect(flags.filter({ hasText: "Vị trí" })).toContainText("Đọc lại");
  expect(sent).toEqual([{ reason: "đã đọc lại với người gọi", confirmed: ["people_count"], confirmed_marks: { people_count: "dau-so-nguoi-4" } }]);
  expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
});
