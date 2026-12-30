import { type APIRequestContext, expect, test } from "@playwright/test";

import { API, blockExternal, postMessage } from "./helpers";
import { actorOf, detailOf, HOW_TO_RUN, incidentOf, openEvidence, resetDesk, serverKind } from "./media-desk";
import { tone } from "./media-fixtures";

/**
 * F20 T017 (AC-F20-09) và T030 (AC-F20-03): bản phiên âm theo đoạn, nghe âm thanh gốc theo vai, chip "Đọc lại" và bốn câu hỏi
 * khi gọi lại. Máy chủ là mã thật; bộ nhận dạng giọng là bộ GIẢ của `tests/media_fakes_server.py`: âm thanh là một nốt nhạc,
 * lời thoại viết sẵn chọn theo độ dài tệp. Không ca nào ở đây đo nhận dạng giọng thật.
 */
let server: Awaited<ReturnType<typeof serverKind>> = "down";
const REFUSED = "Cần vai Cán bộ trực xã hoặc Người chỉ huy để nghe âm thanh gốc";

test.beforeAll(async ({ request }) => {
  server = await serverKind(request);
});
test.beforeEach(async ({ request }) => {
  test.skip(server === "down", `Không với tới backend ở ${API}; bỏ qua.`);
  await resetDesk(request);
});

/** Gửi một tin thoại như form người dân; trả mã sự vụ. */
async function sendVoice(request: APIRequestContext, seconds: number): Promise<string> {
  const file = tone(seconds);
  const res = await request.post(`${API}/api/messages/audio`, { data: file.buffer, headers: { "Content-Type": file.mimeType } });
  expect(res.status(), await res.text()).toBe(202);
  return incidentOf(request, (await res.json()).ticket_code);
}

test.describe("bản phiên âm và nghe lại (T017)", () => {
  test.beforeEach(() => test.skip(server !== "fakes", HOW_TO_RUN));

  test("cán bộ trực thấy từng đoạn, nhãn live rồi cached, và nghe được âm thanh gốc", async ({ page, request }) => {
    const external = await blockExternal(page);
    const id = await sendVoice(request, 1);
    expect(await sendVoice(request, 1)).toBe(id); // cùng bản ghi âm: gộp vào sự vụ cũ, máy dùng lại bản đã nghe
    const panel = await openEvidence(page, "truc_xa", id);
    const notes = panel.getByRole("region", { name: "Tin thoại" }).locator("> ol > li");
    await expect(notes).toHaveCount(2);
    await expect(notes.nth(0).getByText("live", { exact: true })).toBeVisible();
    await expect(notes.nth(1).getByText("cached", { exact: true })).toBeVisible();
    await expect(notes.nth(0).getByText("Máy nghe thành chữ, có thể sai")).toBeVisible();

    const rows = notes.nth(0).getByRole("list", { name: "Bản phiên âm theo đoạn" }).getByRole("listitem");
    await expect(rows).toHaveCount(4);
    await expect(rows.nth(0)).toContainText("0:00");
    await expect(rows.nth(0)).toContainText("Người trực");
    await expect(rows.nth(0)).toContainText("chắc 97%");
    await expect(rows.nth(2)).toContainText("Người gọi");
    await expect(rows.nth(2)).toContainText("Nhà có năm à không sáu người đang kẹt trên gác");
    await expect(rows.nth(3)).toContainText("nghe không rõ");
    expect(await rows.nth(3).innerText()).not.toContain("%");

    // Chưa bấm thì chưa tải giọng của người dân về máy
    const asked = page.waitForRequest((r) => r.url().includes("/audio?index=0"));
    await expect(notes.nth(0).locator("audio")).toHaveCount(0);
    await notes.nth(0).getByRole("button", { name: /^Nghe tin thoại/ }).click();
    expect((await asked).headers()["x-actor-role"]).toBe("truc_xa");
    const audio = notes.nth(0).locator("audio");
    await expect(audio).toBeVisible();
    await expect.poll(() => audio.evaluate((el: HTMLAudioElement) => el.duration)).toBeCloseTo(1, 1);
    expect(external, `Yêu cầu ra Internet: ${external.join(", ")}`).toEqual([]);
  });

  test("đội trưởng: không có nút nghe, có lý do; máy chủ cũng từ chối", async ({ page, request }) => {
    const id = await sendVoice(request, 1);
    const msg = (await detailOf(request, id)).requests[0].report_id;
    const panel = await openEvidence(page, "doi_truong", id);
    await expect(panel.getByText(REFUSED)).toBeVisible();
    await expect(panel.getByRole("button", { name: /^Nghe/ })).toHaveCount(0);
    await expect(panel.getByRole("list", { name: "Bản phiên âm theo đoạn" })).toHaveCount(0);
    for (const role of ["doi_truong", "quan_tri"] as const) {
      const res = await request.get(`${API}/api/messages/${msg}/audio`, { headers: actorOf(role) });
      expect(res.status()).toBe(403);
      expect((await res.json()).detail).toBe(REFUSED);
    }
  });

  test("máy không nghe ra chữ: nói rõ phải nghe lại, vẫn có nút nghe", async ({ page, request }) => {
    const id = await sendVoice(request, 3);
    const panel = await openEvidence(page, "chi_huy", id);
    await expect(panel.getByText("Máy chưa nghe được tin này.")).toBeVisible();
    await expect(panel.getByRole("button", { name: /^Nghe tin thoại/ })).toBeVisible();
  });

  test("âm thanh đã xóa: đang mở thì báo khi bấm nghe, mở lại thì không còn nút", async ({ page, request }) => {
    const id = await sendVoice(request, 1);
    const msg = (await detailOf(request, id)).requests[0].report_id;
    const panel = await openEvidence(page, "truc_xa", id);
    const purged = await request.post(`${API}/api/messages/${msg}/audio/purge`, { data: { reason: "rut_dong_y" }, headers: actorOf("quan_tri") });
    expect(purged.ok(), await purged.text()).toBeTruthy();
    const listen = panel.getByRole("button", { name: /^Nghe tin thoại/ });
    if (await listen.isVisible()) {
      await listen.click();
      await expect(panel.getByRole("alert")).toContainText("Âm thanh đã xóa theo hạn lưu");
    }
    await page.reload();
    await page.getByRole("listbox", { name: "Danh sách sự vụ" }).locator(`#q-${id}`).click();
    await page.getByRole("tab", { name: /^Bằng chứng/ }).click();
    await expect(panel.getByText("Âm thanh đã xóa theo hạn lưu.")).toBeVisible();
    await expect(listen).toHaveCount(0);
  });
});

test.describe("đọc lại với người gọi (T030)", () => {
  test("tin thoại: chip, hai giá trị nghe được, bốn câu hỏi; xác nhận thì cờ tắt và có một bản ghi", async ({ page, request }) => {
    test.skip(server !== "fakes", HOW_TO_RUN);
    const id = await sendVoice(request, 1);
    const before = await detailOf(request, id);
    const panel = await openEvidence(page, "truc_xa", id);
    const block = panel.getByRole("region", { name: "Đọc lại với người gọi" });
    const people = block.getByRole("listitem").filter({ hasText: "Số người" });
    await expect(people.getByText("Đọc lại", { exact: true })).toBeVisible();
    await expect(people.getByText("5 → 6 (người gọi tự sửa)")).toBeVisible();
    const questions = panel.getByRole("region", { name: "Hỏi khi gọi lại" }).getByRole("listitem");
    await expect(questions).toHaveText(["Ai đang gặp nạn?", "Ở đâu, gần mốc nào?", "Mấy người?", "Nguy hiểm gì ngay lúc này?"]);

    await people.getByRole("button", { name: "Người gọi nói đúng" }).click();
    const dialog = page.getByRole("alertdialog");
    await expect(dialog).toContainText("Chỉ ghi khi bạn đã đọc lại với người gọi");
    await dialog.getByRole("button", { name: "Ghi là đúng" }).click();
    await expect(page.getByText("Số người: đã ghi là đúng theo người gọi")).toBeVisible();
    await expect(block.getByText("Số người: người gọi nói đúng")).toBeVisible();
    await expect(people.getByText("Đọc lại", { exact: true })).toHaveCount(0);

    const after = await detailOf(request, id);
    for (const key of ["priority", "state", "people_count"]) expect(after[key], key).toEqual(before[key]);
    expect(after.requests[0].transcript.segments).toEqual(before.requests[0].transcript.segments);
    const edits = after.ledger.filter((e: { action: string }) => e.action === "EDIT_FIELDS");
    expect(edits).toHaveLength(1);
    expect(edits[0].payload.reason).toBe("đã đọc lại với người gọi");
  });

  test("bản ghi cuộc gọi dạng chữ (dữ liệu tổng hợp) cũng có chip, chạy với máy chủ thường", async ({ page, request }) => {
    const { incident_id } = await postMessage(request, {
      text: "[Bản ghi cuộc gọi]\nTĐV: Nhà mình mấy người?\nNG: Năm... à không, sáu người, nhà ở thôn Phú Thứ xã Hòa Thịnh, nước ngập tới ngực",
    });
    const panel = await openEvidence(page, "truc_xa", incident_id);
    await expect(panel.getByText("5 → 6 (người gọi tự sửa)")).toBeVisible();
    await expect(panel.getByRole("region", { name: "Tin thoại" })).toHaveCount(0);
  });

  test("tin nghe rõ: không có chip, không có câu hỏi gọi lại", async ({ page, request }) => {
    const { incident_id } = await postMessage(request, { text: "Nước ngập tới ngực, 2 người kẹt ở thôn Phú Thứ xã Hòa Thịnh" });
    const panel = await openEvidence(page, "truc_xa", incident_id);
    await expect(panel.getByRole("heading", { name: "Người và nguy hiểm" })).toBeVisible();
    await expect(panel.getByText("Đọc lại", { exact: true })).toHaveCount(0);
    await expect(panel.getByText("Hỏi khi gọi lại")).toHaveCount(0);
  });
});
