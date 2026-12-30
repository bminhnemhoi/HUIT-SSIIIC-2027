"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import { ApiError, describeError } from "@/lib/api/client";
import { checkSession, installSessionGate, reauthenticate, signIn, useAuth, useReauthAsk, watchOtherTabs } from "@/lib/auth";
import { PasswordDialog } from "./password-dialog";

// Gắn ngay khi nạp mã, trước truy vấn đầu tiên của bàn trực (F26 T024).
installSessionGate();

/**
 * Cửa của bàn trực ở chế độ đăng nhập. Chưa đăng nhập thì sang `/dang-nhap`. Hết phiên giữa chừng thì chỉ phủ một hộp nhập
 * lại mật khẩu: cây màn hình giữ nguyên nên chữ đang gõ không mất (AC-F26-17). Chế độ demo: không vẽ gì thêm.
 */
export function SessionGate({ children }: { children: ReactNode }) {
  const { phase, session, leave } = useAuth();
  const router = useRouter();
  const ask = useReauthAsk();
  useEffect(watchOtherTabs, []);
  useEffect(() => {
    if (phase !== "signedOut") return;
    if (leave === "login") return window.location.replace("/dang-nhap");
    if (leave === "reload") return window.location.reload();
    const here = window.location.pathname + window.location.search;
    router.replace(here === "/" ? "/dang-nhap" : `/dang-nhap?tiep=${encodeURIComponent(here)}`);
  }, [phase, leave, router]);

  if (phase === "signedOut") return <p className="p-8 text-ui-md text-ink-soft">Đang mở trang đăng nhập…</p>;
  return (
    <>
      {children}
      {ask && phase === "signedIn" && session && (
        <PasswordDialog
          key={ask.planId}
          title="Nhập lại mật khẩu để quyết định"
          description="Quyết định có hiệu lực ngay khi gửi, nên cần chắc người bấm là bạn."
          who={session.identity.actorId}
          submitLabel="Gửi quyết định"
          onSubmit={async (password) => {
            try {
              ask.settle(await reauthenticate(password, ask.planId));
            } catch (err) {
              // 401 có hai nghĩa: sai mật khẩu, hoặc phiên vừa hết. Phiên hết thì hộp đăng nhập lại hiện ra thay.
              if (err instanceof ApiError && err.status === 401) await checkSession();
              throw err;
            }
          }}
          describe={describePasswordError}
          onCancel={() => ask.settle(null)}
          secondary={
            <Button type="button" variant="outline" className="h-11 rounded-control px-4" onClick={() => ask.settle(null)}>
              Quay lại
            </Button>
          }
        />
      )}
      {phase === "expired" && session && (
        <PasswordDialog
          title="Phiên đăng nhập đã hết hạn"
          description="Nhập lại mật khẩu để làm tiếp. Chữ đang gõ vẫn còn nguyên."
          who={session.identity.actorId}
          submitLabel="Đăng nhập lại"
          onSubmit={(password) => signIn(session.identity.actorId, password, session.identity.role)}
          describe={describePasswordError}
          secondary={
            // Tải lại trang: người khác vào thì không được thấy màn hình và chữ của người trước.
            <Button variant="outline" className="h-11 rounded-control px-4" asChild>
              <a href="/dang-nhap">Dùng tài khoản khác</a>
            </Button>
          }
        />
      )}
    </>
  );
}

function describePasswordError(err: unknown) {
  if (err instanceof ApiError && err.status === 401) return { title: "Mật khẩu không đúng", lines: [] };
  if (err instanceof ApiError && err.status === 423) return { title: err.detail, lines: ["Gọi quản trị viên nếu cần vào ngay."] };
  return describeError(err);
}
