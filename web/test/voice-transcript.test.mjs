import assert from "node:assert/strict";
import { afterEach, describe, it } from "node:test";
import { ApiError, fetchAudioBlob } from "../src/lib/api/client.ts";
import { canListenAudio } from "../src/lib/permissions.ts";
import {
  AUDIO_UI_VI,
  CALLBACK_QUESTIONS_VI,
  describeLedger,
  REREAD_FIELD_VI,
  REREAD_STATUS_VI,
  SPEAKER_VI,
} from "../src/lib/vocab.ts";
import {
  audioPlaybackState,
  formatConfidencePct,
  formatRereadHeard,
  formatSegmentTime,
  hasOpenLocationReread,
  openRereadFields,
  resolveCallbackQuestions,
  stillAsRead,
} from "../src/lib/voice-transcript.ts";

const originalFetch = globalThis.fetch;

afterEach(() => {
  globalThis.fetch = originalFetch;
});

describe("F20 T024: quyền nghe âm thanh gốc (AC-F20-09, AC-F20-21)", () => {
  it("chỉ truc_xa và chi_huy được nghe âm thanh gốc; doi_truong và quan_tri bị chặn", () => {
    assert.equal(canListenAudio("truc_xa"), true);
    assert.equal(canListenAudio("chi_huy"), true);
    assert.equal(canListenAudio("doi_truong"), false);
    assert.equal(canListenAudio("quan_tri"), false);
    for (const bad of ["", null, undefined, "vai_la"]) {
      assert.equal(canListenAudio(bad), false, String(bad));
    }
  });

  it("audioPlaybackState trả đúng trạng thái allowed / purged / denied", () => {
    assert.deepEqual(audioPlaybackState({ role: "truc_xa", audioAvailable: true }), { kind: "allowed" });
    assert.deepEqual(audioPlaybackState({ role: "chi_huy", audioAvailable: true }), { kind: "allowed" });

    assert.deepEqual(audioPlaybackState({ role: "truc_xa", audioAvailable: false }), {
      kind: "purged",
      message: AUDIO_UI_VI.audioPurged,
    });
    assert.equal(AUDIO_UI_VI.audioPurged, "Âm thanh đã xóa theo hạn lưu");

    for (const role of ["doi_truong", "quan_tri"]) {
      // Kể cả khi âm thanh còn hay đã xóa, vai không có quyền luôn nhận thông báo từ chối
      assert.deepEqual(audioPlaybackState({ role, audioAvailable: true }), {
        kind: "denied",
        message: AUDIO_UI_VI.playbackDenied,
      });
      assert.deepEqual(audioPlaybackState({ role, audioAvailable: false }), {
        kind: "denied",
        message: AUDIO_UI_VI.playbackDenied,
      });
    }
    assert.equal(AUDIO_UI_VI.playbackDenied, "Vai này không được nghe âm thanh gốc");
  });
});

describe("F20 T024: định dạng đoạn phiên âm và từ vựng tiếng Việt", () => {
  it("formatSegmentTime định dạng mm:ss chuẩn, không âm", () => {
    assert.equal(formatSegmentTime(0), "0:00");
    assert.equal(formatSegmentTime(6.4), "0:06");
    assert.equal(formatSegmentTime(65.9), "1:05");
    assert.equal(formatSegmentTime(-3), "0:00");
  });

  it("formatConfidencePct định dạng phần trăm nằm trong 0..100%", () => {
    assert.equal(formatConfidencePct(0.924), "92%");
    assert.equal(formatConfidencePct(0), "0%");
    assert.equal(formatConfidencePct(1), "100%");
    assert.equal(formatConfidencePct(1.5), "100%");
    assert.equal(formatConfidencePct(-0.2), "0%");
  });

  it("nhãn người nói và nhật ký TRANSCRIBE / AUDIO_PURGED có dấu tiếng Việt", () => {
    assert.equal(SPEAKER_VI.nguoi_goi, "Người gọi");
    assert.equal(SPEAKER_VI.tong_dai_vien, "Tổng đài viên");
    assert.equal(SPEAKER_VI.khong_ro, "Chưa rõ người nói");

    const tr = describeLedger({
      seq: 1,
      at: "2026-12-23T09:00:00+07:00",
      actor_kind: "system",
      actor_id: "asr",
      action: "TRANSCRIBE",
      incident_id: "inc-1",
      payload: { source: "live", segments: 2, min_confidence: 0.88, placeholder: false },
      ruleset_version: "v1",
      model_version: "fake",
      prev_hash: "0",
      hash: "abc",
    });
    assert.equal(tr.title, "Phiên âm tin thoại");
    assert.match(tr.detail, /trực tiếp|live/i);

    const purged = describeLedger({
      seq: 2,
      at: "2026-12-23T09:05:00+07:00",
      actor_kind: "human",
      actor_id: "admin-1",
      action: "AUDIO_PURGED",
      incident_id: "inc-1",
      payload: { reason: "het_han_luu" },
      ruleset_version: "v1",
      model_version: null,
      prev_hash: "abc",
      hash: "def",
    });
    assert.equal(purged.title, "Xóa âm thanh gốc");
  });
});

describe("F20 T024: fetchAudioBlob gửi header vai, không cache, xử lý 403 và 410", () => {
  it("gửi X-Actor-Id, X-Actor-Role và cache: no-store khi tải âm thanh", async () => {
    let seenUrl = "";
    let seenInit;
    globalThis.fetch = async (url, init) => {
      seenUrl = String(url);
      seenInit = init;
      return new Response(new Uint8Array([1, 2, 3]), {
        status: 200,
        headers: { "content-type": "audio/wav" },
      });
    };

    const blob = await fetchAudioBlob("msg/1", { actorId: "truc-1", role: "truc_xa" });
    assert.match(seenUrl, /\/api\/messages\/msg%2F1\/audio$/);
    assert.equal(seenInit.method, "GET");
    assert.equal(seenInit.cache, "no-store");
    assert.equal(seenInit.headers["X-Actor-Id"], "truc-1");
    assert.equal(seenInit.headers["X-Actor-Role"], "truc_xa");
    assert.equal(blob.size, 3);
  });

  it("trả ApiError(410) khi âm thanh đã xóa và ApiError(403) khi sai vai", async () => {
    globalThis.fetch = async () =>
      new Response(JSON.stringify({ detail: "Âm thanh đã xóa theo hạn lưu" }), {
        status: 410,
        headers: { "content-type": "application/json" },
      });
    await assert.rejects(
      () => fetchAudioBlob("msg-1", { actorId: "truc-1", role: "truc_xa" }),
      (err) => err instanceof ApiError && err.status === 410 && err.detail.includes("Âm thanh đã xóa"),
    );

    globalThis.fetch = async () =>
      new Response(JSON.stringify({ detail: "Vai này không được nghe âm thanh gốc" }), {
        status: 403,
        headers: { "content-type": "application/json" },
      });
    await assert.rejects(
      () => fetchAudioBlob("msg-1", { actorId: "doi-1", role: "doi_truong" }),
      (err) => err instanceof ApiError && err.status === 403,
    );
  });
});

describe("F20 T033: cờ Đọc lại, giá trị tự sửa và 4 câu hỏi gọi lại (AC-F20-03, AC-F20-14, AC-F20-15)", () => {
  it("định dạng giá trị nghe được theo đúng lý do (tự sửa 5 → 6, nhiễu cạnh bên, độ tin cậy thấp)", () => {
    assert.equal(
      formatRereadHeard({ reason: "self_correction", heard: ["5", "6"], chosen: "6" }),
      "5 → 6 (người gọi tự sửa)",
    );
    assert.equal(
      formatRereadHeard({ reason: "noise_adjacent", heard: ["Phú"], chosen: null }),
      "Phú (nhiễu cạnh bên)",
    );
    assert.equal(
      formatRereadHeard({ reason: "low_confidence", heard: ["3"], chosen: "3" }),
      "3 (độ tin cậy thấp)",
    );
    assert.equal(
      formatRereadHeard({ reason: "conflicting_values", heard: ["4", "7"], chosen: "7" }),
      "4 / 7 (giá trị khác nhau)",
    );
    assert.equal(REREAD_FIELD_VI.people_count, "Số người");
    assert.equal(REREAD_FIELD_VI.location, "Vị trí");
    assert.equal(REREAD_STATUS_VI.open, "Đọc lại");
  });

  it("resolveCallbackQuestions ưu tiên dữ liệu backend, rơi về 4 câu cố định khi có cờ vị trí đang mở", () => {
    const custom = ["Câu 1?", "Câu 2?"];
    assert.deepEqual(resolveCallbackQuestions({ callback_questions: custom, requests: [] }), custom);

    const openLoc = [
      {
        reread: [
          { field: "location", reason: "noise_adjacent", heard: ["Phú"], chosen: null, status: "open", segment_index: [0] },
        ],
      },
    ];
    assert.equal(hasOpenLocationReread(openLoc), true);
    assert.deepEqual(resolveCallbackQuestions({ requests: openLoc }), CALLBACK_QUESTIONS_VI);
    assert.equal(CALLBACK_QUESTIONS_VI.length, 4);

    const closedLoc = [
      {
        reread: [
          { field: "location", reason: "noise_adjacent", heard: ["Phú"], chosen: "Hòa Thịnh", status: "confirmed", segment_index: [0] },
        ],
      },
    ];
    assert.equal(hasOpenLocationReread(closedLoc), false);
    assert.deepEqual(resolveCallbackQuestions({ requests: closedLoc }), []);
  });

  it("liệt kê mỗi trường còn cờ đang mở một lần, bỏ cờ đã xác nhận hay đã sửa (AC-F20-16)", () => {
    const flag = (field, status) => ({ field, status, reason: "low_confidence", heard: [], chosen: null, segment_index: [] });
    const requests = [
      { reread: [flag("hazard", "open"), flag("people_count", "open"), flag("location", "confirmed")] },
      { reread: [flag("people_count", "open"), flag("age", "corrected")] },
      {},
    ];
    assert.deepEqual(openRereadFields(requests), ["people_count", "hazard"]);
    assert.deepEqual(openRereadFields([]), []);
  });

  it("chỉ xác nhận thứ còn y như lúc đánh dấu; giá trị hay cờ đổi thì phải đánh dấu lại (AC-F20-16)", () => {
    const ticked = { people_count: "sau-nguoi", hazard: "nuoc-dang", location: undefined };
    assert.deepEqual(stillAsRead(ticked, { people_count: "sau-nguoi", hazard: "nuoc-dang" }), ["people_count", "hazard"]);
    assert.deepEqual(stillAsRead(ticked, { people_count: "tam-nguoi", hazard: "nuoc-dang" }), ["hazard"]);
    assert.deepEqual(stillAsRead(ticked, {}), []);
    assert.deepEqual(stillAsRead(ticked, undefined), []);
  });
});
