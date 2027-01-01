"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { toast } from "sonner";
import { useAuth } from "@/lib/auth";
import { mergeIncident, noteLiveIncidents } from "@/lib/api/incident-cache";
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
  const router = useRouter();
  /** Sự vụ quá hạn đang nằm chung trong một thông báo; thông báo tắt thì đếm lại từ đầu. */
  const grouped = useRef(new Set<string>());
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [overdue, setOverdue] = useState<OverdueAlert[]>([]);
  // F12 T059: biết chế độ xác thực rồi mới mở luồng. Ở chế độ đăng nhập luồng mang cookie phiên, đóng khi hết phiên và mở
  // lại khi có phiên mới; đổi người (`viewer`) cũng mở lại, vì máy chủ lọc sự kiện theo xã của người xem.
  const { phase, session } = useAuth();
  const withCredentials = phase === "signedIn";
  const live = withCredentials || phase === "demo";
  const viewer = session ? `${session.identity.actorId}/${session.identity.role}` : null;

  useEffect(
    () =>
      live ? startEventStream({
        open: (since) =>
          new EventSource(since === null ? `${API_BASE}/api/events` : `${API_BASE}/api/events?since=${since}`, { withCredentials }),
        invalidate: (key) => {
          // `invalidateQueries` không đọc lại lượt đọc ĐẦU còn dở, mà lượt đó có thể chụp trước khi nối luồng: bỏ nó, đọc mới.
          if (!key) void qc.cancelQueries({ queryKey: qk.incidents });
          void qc.invalidateQueries(key ? { queryKey: key } : undefined);
        },
        upsertIncidents: (views) => {
          noteLiveIncidents(views);
          qc.setQueriesData<IncidentView[]>({ queryKey: qk.incidents }, (old) =>
            views.reduce<IncidentView[] | undefined>((rows, view) => mergeIncident(rows, view), old),
          );
        },
        findIncident: (id) => {
          for (const [, rows] of qc.getQueriesData<IncidentView[]>({ queryKey: qk.incidents })) {
            const hit = rows?.find((x) => x.incident_id === id);
            if (hit) return hit;
          }
          return undefined;
        },
        setStatus,
        updateOverdue: setOverdue,
        warn: (title, description, overdueId, incidentId) => {
          const open = (id: string) => router.push(`/?id=${encodeURIComponent(id)}`);
          if (!overdueId) {
            toast.warning(
              title,
              incidentId
                ? { description, duration: 10_000, action: { label: "Xem", onClick: () => open(incidentId) } }
                : { description },
            );
            return;
          }
          const ids = grouped.current.add(overdueId);
          const one = ids.size === 1;
          const forget = () => ids.clear();
          toast.warning(one ? "Nơi cần cứu ngay chưa có đội" : `${ids.size} nơi cần cứu ngay chưa có đội`, {
            id: "p1-qua-han",
            duration: 10_000,
            action: { label: "Xem", onClick: () => (one ? open(overdueId) : router.push("/")) },
            onDismiss: forget,
            onAutoClose: forget,
          });
        },
      }) : undefined,
    [qc, router, live, withCredentials, viewer],
  );

  const value = useMemo(() => ({ status, overdue }), [status, overdue]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useEventStream(): EventState {
  return useContext(Ctx);
}
