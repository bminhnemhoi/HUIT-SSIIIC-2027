"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { makeQueryClient } from "@/components/query-client";

/**
 * Cổng người dân: không mở luồng SSE, không có danh tính. Tách khỏi providers.tsx để trang người dân không kéo theo
 * tooltip, thông báo và luồng sự kiện của bàn trực (F05 T039, ngân sách tải trang).
 */
export function PublicProviders({ children }: { children: ReactNode }) {
  const [client] = useState(makeQueryClient);
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
