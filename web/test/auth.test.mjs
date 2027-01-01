// Phiên đăng nhập của bàn trực (F26 T024, F12 T059): chế độ demo không đổi gì; chế độ đăng nhập gửi cookie ở mọi lời
// gọi, hết phiên thì lệnh ghi dừng ngay còn yêu cầu đọc chờ đăng nhập lại. Thay fetch bằng bản giả. Chạy: pnpm test.
import assert from "node:assert/strict";
import { afterEach, beforeEach, describe, test as nodeTest } from "node:test";
import { ApiError, api, describeError, setSessionGate } from "@/lib/api/client";
import { API_BASE } from "@/lib/config";

/** Mã `auth.ts` giữ trạng thái ở cấp mô-đun: mỗi ca nạp một bản mới, bằng một địa chỉ mới. */
let auth;
let turn = 0;
let calls;
let sessionAlive;
let mode;
let role;
let who;

const ME = { user_id: "chi-huy-a", display_name: "Chỉ huy A", communes: ["24130"], team_id: null };
const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
/** Mã sai có thể đứng chờ mãi: báo đỏ sau 5 giây thay vì treo cả lượt kiểm thử. */
const test = (name, run) => nodeTest(name, { timeout: 5000 }, run);
/** Chờ mọi lời hứa đang dở xong. Không dùng `setTimeout`: `live-stream.test.mjs` thay nó bằng đồng hồ giả cho cả tiến trình. */
const flush = async () => {
  for (let i = 0; i < 20; i++) await new Promise((resolve) => setImmediate(resolve));
};

// Mọi thứ nằm trong một khối: `beforeEach` ở ngoài sẽ chạy cho cả các tệp kiểm thử khác cùng tiến trình.
describe("phiên đăng nhập", () => {
  const realFetch = globalThis.fetch;
  beforeEach(async () => {
    calls = [];
    sessionAlive = false;
    mode = "login";
    role = "chi_huy";
    who = ME.user_id;
    globalThis.fetch = async (url, init = {}) => {
      const path = String(url).slice(API_BASE.length);
      calls.push({ path, method: init.method ?? "GET", credentials: init.credentials, headers: init.headers });
      if (path === "/api/meta") return reply(200, mode === null ? {} : { auth_mode: mode });
      if (path === "/api/auth/login") {
        sessionAlive = true;
        return reply(200, ME);
      }
      if (path === "/api/auth/logout") return new Response(null, { status: 204 });
      if (!sessionAlive) return reply(401, { detail: "Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại" });
      if (path === "/api/auth/me") return reply(200, { ...ME, user_id: who, role, expires_at: new Date(Date.now() + 3600_000).toISOString() });
      return reply(200, { ok: true });
    };
    auth = await import(`../src/lib/auth.ts?luot=${++turn}`);
    auth.installSessionGate();
  });

  // Đăng xuất gỡ đồng hồ hết phiên, kẻo tiến trình kiểm thử không thoát.
  afterEach(async () => {
    await auth.signOut();
    setSessionGate(null);
    globalThis.fetch = realFetch;
  });

  describe("chế độ demo", () => {
    for (const [name, value] of [["máy chủ báo demo", "demo"], ["máy chủ cũ không báo", null]]) {
      test(`${name}: không gửi cookie, không gọi điểm đăng nhập, không hỏi mật khẩu`, async () => {
        mode = value;
        sessionAlive = true;
        await api("/api/incidents");
        assert.equal(auth.authState().phase, "demo");
        assert.deepEqual(calls.map((c) => [c.path, c.credentials]), [["/api/meta", "same-origin"], ["/api/incidents", "same-origin"]]);
        assert.deepEqual(await auth.reauthHeaders("plan-1"), {});
      });
    }

    test("401 ở chế độ demo vẫn báo thiếu danh tính như cũ, không treo", async () => {
      mode = "demo";
      await assert.rejects(api("/api/incidents"), (err) => describeError(err).title === "Thiếu danh tính demo");
    });
  });

  describe("chế độ đăng nhập", () => {
    test("cookie thành của người khác, hay của vai khác: phải tải lại trang, không đổi tên ngay trên màn của người trước", async () => {
      for (const change of [() => (who = "truc-xa-a"), () => (role = "truc_xa")]) {
        who = ME.user_id;
        role = "chi_huy";
        await auth.signOut();
        await auth.signIn("chi-huy-a", "x");
        change();
        await auth.checkSession();
        const { phase, session, leave } = auth.authState();
        assert.deepEqual([phase, session, leave], ["signedOut", null, "reload"]);
      }
    });

    test("cùng người đăng nhập lại sau khi hết phiên thì giữ nguyên màn; tự đăng xuất thì về trang đăng nhập", async () => {
      await auth.signIn("chi-huy-a", "x");
      sessionAlive = false;
      await auth.checkSession();
      assert.equal(auth.authState().phase, "expired");
      await auth.signIn("chi-huy-a", "x");
      await auth.checkSession();
      assert.deepEqual([auth.authState().phase, auth.authState().leave], ["signedIn", undefined]);
      await auth.signOut();
      assert.deepEqual([auth.authState().phase, auth.authState().leave], ["signedOut", "login"]);
    });

    test("mọi lời gọi mang cookie phiên, chế độ chỉ hỏi một lần", async () => {
      sessionAlive = true;
      await Promise.all([api("/api/incidents"), api("/api/teams"), api("/api/incidents/a/actions", { method: "POST", body: {} })]);
      assert.equal(calls.filter((c) => c.path === "/api/meta").length, 1);
      const rest = calls.filter((c) => c.path !== "/api/meta");
      assert.equal(rest.length, 4);
      assert.ok(rest.every((c) => c.credentials === "include"), JSON.stringify(rest));
    });

    test("hết phiên: lệnh ghi dừng ngay và không tự gửi lại; yêu cầu đọc chờ rồi tự gọi lại sau khi đăng nhập", async () => {
      await auth.signIn("chi-huy-a", "x");
      sessionAlive = false;
      calls = [];

      let read = "chưa xong";
      const reading = api("/api/incidents").then((v) => (read = v));
      await assert.rejects(api("/api/tickets/A/done", { method: "POST", body: {} }), (err) => {
        assert.ok(err instanceof ApiError);
        assert.deepEqual(describeError(err), {
          title: "Phiên đăng nhập đã hết hạn",
          lines: ["Chưa có gì được ghi. Đăng nhập lại rồi bấm lại."],
        });
        return true;
      });
      await flush();
      assert.equal(auth.authState().phase, "expired");
      assert.equal(auth.authState().session.identity.actorId, "chi-huy-a", "còn nhớ phải nhập lại mật khẩu của ai");
      assert.equal(read, "chưa xong");

      await auth.signIn("chi-huy-a", "x");
      await reading;
      assert.deepEqual(read, { ok: true });
      assert.equal(calls.filter((c) => c.path === "/api/tickets/A/done").length, 1, "lệnh ghi chỉ đi đúng một lần");
    });

    test("màn hình đóng khi đang chờ thì yêu cầu đọc thôi chờ", async () => {
      await auth.signIn("chi-huy-a", "x");
      sessionAlive = false;
      const stop = new AbortController();
      const reading = api("/api/incidents", { signal: stop.signal });
      await flush();
      stop.abort();
      await assert.rejects(reading, { name: "AbortError" });
    });

    test("đăng nhập đúng mà trình duyệt chặn cookie thì nói đúng nguyên nhân", async () => {
      const real = globalThis.fetch;
      globalThis.fetch = async (url, init) => {
        const res = await real(url, init);
        sessionAlive = false; // cookie không được giữ: lần đọc phiên kế tiếp vẫn là 401
        return res;
      };
      await assert.rejects(auth.signIn("chi-huy-a", "x"), auth.CookieBlockedError);
      assert.notEqual(auth.authState().phase, "signedIn");
    });

    test("duyệt điều động: vai không được duyệt thì không hỏi mật khẩu; phương án mới hủy hộp hỏi của phương án cũ", async () => {
      role = "truc_xa";
      await auth.signIn("truc-xa-a", "x");
      assert.deepEqual(await auth.reauthHeaders("plan-1"), {});
      role = "chi_huy";
      await auth.signIn("chi-huy-a", "x");
      const first = auth.reauthHeaders("plan-1");
      void auth.reauthHeaders("plan-2");
      await assert.rejects(first, (err) => describeError(err).title === "Chưa gửi");
    });
  });

  test("đường quay lại sau đăng nhập chỉ nhận đường dẫn trong trang", () => {
    assert.equal(auth.safeNext("/bao-cao?muc=nhat-ky"), "/bao-cao?muc=nhat-ky");
    for (const bad of [null, "", "//xau.example", "/\\xau.example", "https://xau.example", "javascript:alert(1)", "/dang-nhap?tiep=/"]) {
      assert.equal(auth.safeNext(bad), null, String(bad));
    }
    // Trình duyệt bỏ tab và xuống dòng, coi "\\" là "/", rút gọn "." và "..": đọc như nó đọc, không so chuỗi thô.
    for (const bad of ["/\t/xau.example", "/\n/xau.example", "/\r\\xau.example", "/..//xau.example", "/.//xau.example", "/./dang-nhap"]) {
      assert.equal(auth.safeNext(bad), null, JSON.stringify(bad));
    }
  });
});
