import type { Metadata } from "next";
import { Suspense } from "react";
import "@/components/app-fonts";
import { LoginForm } from "@/components/auth/login-form";

export const metadata: Metadata = { title: "Đăng nhập" };

/** F26 T024. Chỉ có việc khi máy chủ chạy `CUUNAN_AUTH_MODE=login`; ở chế độ demo trang chỉ đường về bàn trực. */
export default function Page() {
  return (
    <main className="grid min-h-dvh place-items-center bg-background px-4 py-8 text-ink">
      <Suspense>
        <LoginForm />
      </Suspense>
    </main>
  );
}
