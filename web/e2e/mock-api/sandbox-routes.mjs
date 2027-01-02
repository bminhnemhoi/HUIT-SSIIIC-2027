/**
 * Các điểm của sa bàn nước dâng (F40) ở máy chủ giả. Mọi con số đọc từ `e2e/fixtures/sandbox.json`, tệp do máy chủ thật sinh trên
 * thung lũng nhân tạo (`backend/tests/test_sandbox_web_fixture.py`), nên ca kiểm vẫn so giao diện với đáp số của máy chủ thật.
 */
import { readFileSync } from "node:fs";
import { setSimulatedRows } from "./gd1-routes.mjs";

const data = JSON.parse(readFileSync(new URL("../fixtures/sandbox.json", import.meta.url), "utf8"));
let watch = null;

/** Về dữ liệu đầu; `server.mjs` gọi trong khối `POST /__mock/reset`. */
export function resetSandbox() {
  watch = null;
}

async function readBody(req) {
  let text = "";
  for await (const chunk of req) text += chunk;
  return JSON.parse(text || "{}");
}

/** Hộ được thêm ở mực này: hộ chưa rõ tình trạng nằm trong vùng ngập của mô hình, lấy đủ số trong bản xem trước. */
function added(preview) {
  return data.households.features
    .filter(({ properties: p }) => p.hand_cm !== null && p.hand_cm <= preview.stage_abs_cm && p.state === "chua_ro")
    .slice(-preview.to_add);
}

export async function handleSandbox(req, res, url, state, json) {
  const path = url.pathname.replace(/^\/api\/sandbox\//, "");
  if (path === url.pathname) return false;
  const reply = (status, body) => {
    json(res, status, body);
    return true;
  };
  if (req.method === "GET") {
    if (path === "meta" || path === "households" || path === "curves") return reply(200, data[path]);
    if (path === "stage") {
      const stage = data.stages[url.searchParams.get("delta_cm") ?? "0"];
      return stage ? reply(200, stage) : reply(422, { detail: "Bộ số mẫu chỉ có các mực cách nhau 50 cm" });
    }
    if (path === "watch") return reply(200, watch);
    return false;
  }
  if (req.method === "DELETE" && path === "watch") {
    watch = null;
    setSimulatedRows([]);
    return reply(204);
  }
  if (req.method !== "POST" || !path.startsWith("watch")) return false;
  if (req.headers["x-actor-role"] !== "chi_huy") return reply(403, { detail: "Chỉ người chỉ huy" });
  const body = await readBody(req);
  const figures = data.previews[String(body.delta_cm)];
  const preview = figures && { ...figures, preview_token: `mock-${body.delta_cm}` };
  if (!preview) return reply(422, { detail: "Mực nước không hợp lệ" });
  if (path === "watch:preview") return reply(200, preview);
  if (body.preview_token !== preview.preview_token) return reply(409, { code: "sandbox_preview_stale", message_vi: "Tình hình đã đổi" });
  const homes = added(preview);
  watch = {
    watch_id: "mock-watch",
    commune_code: "tat_ca",
    stage_abs_cm: preview.stage_abs_cm,
    delta_cm_at_creation: preview.delta_cm,
    dataset_version: preview.dataset_version,
    household_ids: homes.map((h) => h.properties.household_id),
    created_by: String(req.headers["x-actor-id"]),
    created_at: state.nowIso(),
    active: true,
    ended_reason: null,
    ended_at: null,
  };
  const label = `${preview.delta_cm > 0 ? "+" : "−"}${Math.abs(preview.delta_cm)} cm`;
  setSimulatedRows(
    homes.map(({ properties: p }) => ({
      household_id: p.household_id,
      commune_code: "22240",
      thon: p.thon,
      members: 3,
      flags: ["Người già"],
      state: p.state,
      silent_minutes: null,
      reason_vi: `Theo mô phỏng ${label} · Người già · chưa từng liên lạc được`,
      suggestion: "goi_xac_minh",
      open_check_request_id: null,
      basis: "mo_phong",
      simulated_stage_delta_cm: preview.delta_cm,
    })),
  );
  return reply(201, watch);
}
