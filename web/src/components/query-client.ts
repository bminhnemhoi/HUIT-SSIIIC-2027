import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/client";

/**
 * Cấu hình truy vấn dùng chung cho bàn trực và cổng người dân.
 *
 * `networkMode: "always"`: máy chủ nằm trên chính máy này hoặc trong mạng nội bộ, nên việc trình duyệt báo mất Internet không
 * nói gì về việc với tới máy chủ. Để mặc định thì rút mạng giữa ca là mọi lượt đọc và mọi nút đứng chờ không báo lỗi, rồi tự
 * gửi đi khi có mạng lại.
 */
export function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      mutations: { networkMode: "always" },
      queries: {
        networkMode: "always",
        staleTime: 2000,
        refetchOnWindowFocus: false,
        refetchOnReconnect: true, // `always` tắt việc này theo mặc định của thư viện
        retry: (count, err) => !(err instanceof ApiError && err.status < 500) && count < 2,
      },
    },
  });
}
