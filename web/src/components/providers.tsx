"use client";

import { QueryClientProvider } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { makeQueryClient as makeClient } from "@/components/query-client";
import { EventStreamProvider } from "@/lib/events";

/** Bao toàn ứng dụng bàn trực: truy vấn, luồng SSE, tooltip, thông báo. */
export function ConsoleProviders({ children }: { children: ReactNode }) {
  const [client] = useState(makeClient);
  return (
    <QueryClientProvider client={client}>
      <EventStreamProvider>
        <TooltipProvider delayDuration={200}>
          {children}
          <Toaster position="bottom-right" closeButton />
        </TooltipProvider>
      </EventStreamProvider>
    </QueryClientProvider>
  );
}
