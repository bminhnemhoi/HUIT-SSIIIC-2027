// Lời báo sau khi chỉ huy quyết một phương án. Sự kiện SSE `plan.decided` có thể tới trước phản hồi HTTP: danh sách
// phương án được đọc lại, phương án vừa quyết sang lịch sử và thẻ phương án bị gỡ. TanStack Query bỏ qua `onSuccess`
// truyền vào `mutate(...)` khi thành phần đã gỡ, nên lời báo "Đã phê duyệt N lệnh" mất (2 trên 3 lần chạy thật).
// Kiểm thử chạy MutationObserver thật của TanStack Query (cái `useMutation` dùng bên dưới). Chạy: pnpm test.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { describe, test } from "node:test";
import { decisionToastVi, sendDecision } from "@/lib/plans";

// Bản CommonJS của gói: bản ES module nhập `jsx` từ react/jsx-runtime (CommonJS), Node không đọc được tên đó.
const { MutationObserver, QueryClient } = createRequire(import.meta.url)("@tanstack/react-query");

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

/** Một thẻ phương án đang hiện: observer có người nghe, như `useMutation` đăng ký khi thành phần gắn vào cây. */
function mountedCard(mutationFn) {
  const observer = new MutationObserver(new QueryClient(), { mutationFn });
  const unmount = observer.subscribe(() => {});
  return { observer, unmount };
}

const VARS = { planId: "plan-1", body: { approve: ["inc-1", "inc-2"], note: "" } };

describe("lời báo sau khi quyết phương án", () => {
  test("thẻ phương án bị gỡ trước khi có phản hồi: vẫn báo đã phê duyệt", async () => {
    const gate = deferred();
    const { observer, unmount } = mountedCard(() => gate.promise);
    const seen = [];
    const sent = sendDecision(observer.mutate, VARS, (p) => seen.push(decisionToastVi(p, 2).title));
    unmount(); // plan.decided tới trước: phương án sang lịch sử, PlanCard gỡ
    gate.resolve({ plan_id: "plan-1", status: "DA_DUYET" });
    await sent;
    assert.deepEqual(seen, ["Đã phê duyệt 2 lệnh"]);
  });

  test("cách cũ (onSuccess truyền vào mutate) mất lời báo khi thẻ đã gỡ: lý do phải đổi", async () => {
    const gate = deferred();
    const { observer, unmount } = mountedCard(() => gate.promise);
    const seen = [];
    const sent = observer.mutate(VARS, { onSuccess: () => seen.push("báo") });
    unmount();
    gate.resolve({ plan_id: "plan-1", status: "DA_DUYET" });
    await sent;
    assert.deepEqual(seen, []);
  });

  test("thẻ còn hiện thì báo đúng một lần", async () => {
    const { observer } = mountedCard(async () => ({ plan_id: "plan-1", status: "TU_CHOI" }));
    const seen = [];
    await sendDecision(observer.mutate, VARS, (p) => seen.push(decisionToastVi(p, 0).title));
    assert.deepEqual(seen, ["Đã từ chối phương án"]);
  });

  test("lỗi (ví dụ 403 lá chắn chính sách) không báo thành công và không thành lời hứa bị bỏ rơi", async () => {
    const { observer } = mountedCard(async () => {
      throw new Error("403 POL-004");
    });
    const seen = [];
    await sendDecision(observer.mutate, VARS, () => seen.push("báo"));
    assert.deepEqual(seen, []);
    assert.equal(observer.getCurrentResult().status, "error"); // thẻ còn hiện thì hiện lỗi qua decide.error
  });

  test("nội dung lời báo theo kết quả phương án", () => {
    assert.deepEqual(decisionToastVi({ status: "DA_DUYET" }, 3), {
      title: "Đã phê duyệt 3 lệnh",
      description: "Sự vụ chuyển sang Đã giao đội; tin tự động cho người báo đã vào hộp thư đi.",
    });
    assert.deepEqual(decisionToastVi({ status: "TU_CHOI" }, 0), {
      title: "Đã từ chối phương án",
      description: "Các sự vụ quay về hàng chờ điều động.",
    });
  });
});
