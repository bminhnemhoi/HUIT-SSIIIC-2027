"use client";

import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { toast } from "sonner";
import { mergeIncident } from "@/lib/api/incident-cache";
import { qk } from "@/lib/api/keys";
import type { IncidentView } from "@/lib/api/types";
import { API_BASE } from "@/lib/config";
import { startEventStream, type OverdueAlert, type StreamStatus } from "@/lib/live-stream";

export type { OverdueAlert, StreamStatus };

interface EventState {
  status: StreamStatus;
  /** Cảnh báo P1 quá hạn đã nhận trong phiên backend hiện tại. Cờ hiển thị lọc lại theo dữ liệu: lib/overdue.ts. */
  overdue: OverdueAlert[];
}

const Ctx = createContext<EventState>({ status: "connecting", overdue: [] });

/** Nối luồng SSE (lib/live-stream.ts) với bộ đệm truy vấn, thanh trạng thái, cờ quá hạn và thông báo. */
export function EventStreamProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [overdue, setOverdue] = useState<OverdueAlert[]>([]);

  useEffect(
    () =>
      startEventStream({
        open: (since) =>
          new EventSource(since === null ? `${API_BASE}/api/events` : `${API_BASE}/api/events?since=${since}`),
        invalidate: (key) => void qc.invalidateQueries(key ? { queryKey: key } : undefined),
        upsertIncidents: (views) =>
          qc.setQueriesData<IncidentView[]>({ queryKey: qk.incidents }, (old) =>
            views.reduce<IncidentView[] | undefined>((rows, view) => mergeIncident(rows, view), old),
          ),
        findIncident: (id) => {
          for (const [, rows] of qc.getQueriesData<IncidentView[]>({ queryKey: qk.incidents })) {
            const hit = rows?.find((x) => x.incident_id === id);
            if (hit) return hit;
          }
          return undefined;
        },
        setStatus,
        updateOverdue: setOverdue,
        warn: (title, description) => toast.warning(title, { description }),
      }),
    [qc],
  );

  const value = useMemo(() => ({ status, overdue }), [status, overdue]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useEventStream(): EventState {
  return useContext(Ctx);
}
