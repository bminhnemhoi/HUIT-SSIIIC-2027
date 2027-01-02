"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { SessionGate } from "@/components/auth/session-gate";
import { makeQueryClient } from "@/components/query-client";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { EventStreamProvider } from "@/lib/events";

/** Bao toàn ứng dụng bàn trực: truy vấn, luồng SSE, tooltip, thông báo. */
export function ConsoleProviders({ children }: { children: ReactNode }) {
  const [client] = useState(makeQueryClient);
  return (
    <QueryClientProvider client={client}>
      <EventStreamProvider>
        <TooltipProvider delayDuration={200}>
          <SessionGate>{children}</SessionGate>
          <Toaster />
        </TooltipProvider>
      </EventStreamProvider>
    </QueryClientProvider>
  );
}
