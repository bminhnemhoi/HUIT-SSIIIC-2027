"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { ApiError } from "@/lib/api/client";
import { EventStreamProvider } from "@/lib/events";

function makeClient() {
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

/** Bao toàn ứng dụng bàn trực: truy vấn, luồng SSE, tooltip, thông báo. */
export function ConsoleProviders({ children }: { children: ReactNode }) {
  const [client] = useState(makeClient);
  return (
    <QueryClientProvider client={client}>
      <EventStreamProvider>
        <TooltipProvider delayDuration={200}>
          {children}
          <Toaster position="bottom-center" closeButton />
        </TooltipProvider>
      </EventStreamProvider>
    </QueryClientProvider>
  );
}

/** Cổng người dân: không mở luồng SSE, không có danh tính. */
export function PublicProviders({ children }: { children: ReactNode }) {
  const [client] = useState(makeClient);
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}
