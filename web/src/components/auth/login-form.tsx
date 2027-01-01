"use client";

import { Loader2Icon } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type SubmitEvent } from "react";
import { ErrorNotice } from "@/components/console/error-notice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError, describeError } from "@/lib/api/client";
import type { Role } from "@/lib/api/types";
import { CookieBlockedError, resolveAuth, safeNext, signIn, useAuth } from "@/lib/auth";
import { API_BASE, PRODUCT_NAME } from "@/lib/config";
import { DEMO_ROLES } from "@/lib/identity";

/** Trang đăng nhập của bàn trực (F26 T024). Tài khoản do quản trị viên cấp bằng lệnh `cuunan-account`, không tự đăng ký. */
export function LoginForm() {
  const { phase, session } = useAuth();
  const router = useRouter();
  const [userId, setUserId] = useState("");
  const [password, setPassword] = useState("");
  /** Tài khoản nhiều vai: máy chủ đòi chọn thì ô này mới hiện. */
  const [askRole, setAskRole] = useState(false);
  const [role, setRole] = useState<Role | "">("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const userInput = useRef<HTMLInputElement>(null);
  const passwordInput = useRef<HTMLInputElement>(null);
  const signedInRole = phase === "signedIn" ? session?.identity.role : undefined;

  useEffect(() => void resolveAuth(), []);
  // Trình quản lý mật khẩu, hay người gõ nhanh, điền trước khi mã trang chạy: lấy lại chữ đang có trong ô, nếu không lần vẽ
  // sau xóa trắng. Chỉ đọc được sau khi gắn vào trình duyệt.
  useEffect(() => {
    if (userInput.current?.value) setUserId(userInput.current.value);
    if (passwordInput.current?.value) setPassword(passwordInput.current.value);
  }, []);
  // Đã có phiên (vừa đăng nhập, hoặc mở lại trang này) thì vào thẳng: đội trưởng về thẻ của đội, người khác về bàn trực.
  // Đường quay lại đọc ở đây, không bằng `useSearchParams`: hàm đó làm bản dựng bỏ cả form ra khỏi HTML ban đầu, và người
  // dùng mạng chậm thấy trang trắng cho tới khi mã tải xong.
  useEffect(() => {
    if (!signedInRole) return;
    const next = safeNext(new URLSearchParams(window.location.search).get("tiep"));
    router.replace(next ?? (signedInRole === "doi_truong" ? "/doi" : "/"));
  }, [signedInRole, router]);

  const submit = async (e: SubmitEvent) => {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await signIn(userId, password, role || undefined);
    } catch (err) {
      setBusy(false);
      // Lần đầu bị hỏi vai không phải lỗi: chỉ mở ô chọn vai.
      if (err instanceof ApiError && err.status === 400 && !askRole) return setAskRole(true);
      setError(err);
      if (err instanceof ApiError && err.status === 401) {
        setPassword("");
        passwordInput.current?.focus();
      }
    }
  };

  return (
    <div className="w-full max-w-sm">
      <p className="text-ui-md font-semibold">{PRODUCT_NAME}</p>
      <h1 className="mt-1 font-display text-ui-2xl [text-wrap:balance]">
        Đăng nhập <em className="text-primary not-italic">bàn trực</em>
      </h1>
      {phase === "demo" ? (
        <div className="mt-6 space-y-4 text-ui-md text-ink-soft">
          <p>Máy chủ đang chạy chế độ demo, không cần đăng nhập. Chọn vai ở góc phải bàn trực.</p>
          <Button asChild className="h-11 rounded-control px-4">
            <Link href="/">Về bàn trực</Link>
          </Button>
        </div>
      ) : (
        // `post`: bấm Enter trước khi mã trang chạy thì trình duyệt tự gửi form, và mật khẩu không được nằm trên địa chỉ.
        <form method="post" onSubmit={submit} className="mt-6 space-y-4">
          <div className="space-y-2">
            <Label htmlFor="dn-ma">Mã người dùng</Label>
            <Input
              ref={userInput}
              id="dn-ma"
              name="username"
              autoComplete="username"
              autoCapitalize="none"
              spellCheck={false}
              autoFocus
              required
              maxLength={64}
              value={userId}
              onChange={(e) => setUserId(e.target.value)}
              className="h-11 rounded-control"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="dn-mat-khau">Mật khẩu</Label>
            <Input
              ref={passwordInput}
              id="dn-mat-khau"
              name="password"
              type="password"
              autoComplete="current-password"
              required
              maxLength={256}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-11 rounded-control"
            />
          </div>
          {askRole && (
            <div className="space-y-2">
              <Label htmlFor="dn-vai">Tài khoản này có nhiều vai. Chọn vai cho ca này</Label>
              <select
                id="dn-vai"
                required
                autoFocus
                value={role}
                onChange={(e) => setRole(e.target.value as Role | "")}
                className="h-11 w-full rounded-control border border-input bg-background px-3 text-ui-base text-ink"
              >
                <option value="">Chọn vai</option>
                {DEMO_ROLES.map((r) => (
                  <option key={r.role} value={r.role}>
                    {r.label}
                  </option>
                ))}
              </select>
            </div>
          )}
          <ErrorNotice error={error} describe={describeLoginError} />
          <Button type="submit" className="h-11 w-full rounded-control" disabled={busy} aria-busy={busy}>
            {busy && <Loader2Icon className="animate-spin" aria-hidden />}
            Đăng nhập
          </Button>
          <p className="text-ui-sm text-ink-soft">Quên mật khẩu hay chưa có tài khoản: gọi quản trị viên của xã.</p>
        </form>
      )}
    </div>
  );
}

/** Cookie phiên chỉ đi giữa hai địa chỉ cùng tên máy: trang ở `localhost` thì không giữ được phiên của `127.0.0.1`. */
function sameHostUrl(): string {
  return `${window.location.protocol}//${new URL(API_BASE).hostname}:${window.location.port}`;
}

function describeLoginError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof CookieBlockedError) {
    return { title: "Trình duyệt không giữ được phiên", lines: [`Mật khẩu đúng. Mở lại trang bằng địa chỉ ${sameHostUrl()} rồi đăng nhập.`] };
  }
  if (err instanceof ApiError) {
    if (err.status === 400) return { title: "Tài khoản này không nhận vai đó", lines: ["Chọn một vai bạn được giao."] };
    if (err.status === 401) return { title: err.detail, lines: [] };
    if (err.status === 423) return { title: err.detail, lines: ["Nhập sai quá nhiều lần. Gọi quản trị viên nếu cần vào ngay."] };
  }
  return describeError(err);
}
