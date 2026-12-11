import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/client";

/** Cấu hình truy vấn dùng chung cho bàn trực và cổng người dân. */
export function makeQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 2000,
        refetchOnWindowFocus: false,
        retry: (count, err) => !(err instanceof ApiError && err.status < 500) && count < 2,
      },
    },
  });
}
