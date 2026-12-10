"use client";

import { useQueryClient, type QueryKey } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { toast } from "sonner";
import { qk } from "@/lib/api/queries";
import type { IncidentView } from "@/lib/api/types";
import { API_BASE } from "@/lib/config";
import { stillOverdue } from "@/lib/overdue";
import { StreamCursor, parseStreamHello } from "@/lib/stream";

export type StreamStatus = "connecting" | "open" | "closed";

export interface OverdueAlert {
  incidentId: string;
  receivedAt: number;
}

interface EventState {
  status: StreamStatus;
  /** Cảnh báo P1 quá hạn đã nhận trong phiên backend hiện tại. Cờ hiển thị lọc lại theo dữ liệu: lib/overdue.ts. */
  overdue: OverdueAlert[];
}

const Ctx = createContext<EventState>({ status: "connecting", overdue: [] });

/** Backend cũ không gửi `stream.hello`: coi khoảng đầu sau lần nối đầu là lịch sử phát lại, không báo động lại. */
const HISTORY_WINDOW_MS = 1500;
const RETRY_MS = 3000;

/**
 * Luồng SSE `GET /api/events`. Mỗi sự kiện làm mới đúng các truy vấn liên quan (gộp trong 400 ms để không dồn
 * yêu cầu khi phát lại nhanh). Khi mất kết nối, tự nối lại với `since=<seq cuối>`.
 *
 * Phục hồi (hợp đồng C1, xem lib/stream.ts): `stream.hello` cho biết phiên backend. Phiên đổi (backend khởi động
 * lại) thì xóa trạng thái cục bộ và nối lại từ 0; `stream.reset` (làm mới dữ liệu demo) thì xóa trạng thái cục bộ
 * và đọc tiếp từ 0 trên chính kết nối đó. Sau mỗi lần nối lại, mọi truy vấn được làm mới, nên kể cả backend cũ
 * chưa có hai sự kiện này thì dữ liệu trên màn hình cũng không đứng yên.
 */
export function EventStreamProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [overdue, setOverdue] = useState<OverdueAlert[]>([]);

  useEffect(() => {
    let es: EventSource | null = null;
    const cursor = new StreamCursor();
    let firstConnection = true;
    /** Vừa mất luồng: khi nối lại được thì đọc lại mọi truy vấn. */
    let lostStream = false;
    let openedAt = 0;
    let resyncedAt = 0;
    let retryTimer: number | undefined;
    let flushTimer: number | undefined;
    let disposed = false;
    const pending = new Map<string, QueryKey>();

    const flush = () => {
      flushTimer = undefined;
      pending.forEach((key) => void qc.invalidateQueries({ queryKey: key }));
      pending.clear();
    };
    const schedule = (...keys: QueryKey[]) => {
      keys.forEach((k) => pending.set(JSON.stringify(k), k));
      if (flushTimer === undefined) flushTimer = window.setTimeout(flush, 400);
    };
    const refreshAll = () => {
      window.clearTimeout(flushTimer);
      flushTimer = undefined;
      pending.clear();
      void qc.invalidateQueries();
    };
    /** Kho phía backend đã khác hẳn: cảnh báo cũ thuộc về sự vụ không còn, mọi truy vấn phải đọc lại. */
    const forgetLocalState = () => {
      setOverdue([]);
      refreshAll();
    };
    const isHistory = (seq: number | null) =>
      cursor.isHistory(seq) ?? (firstConnection && Date.now() - openedAt < HISTORY_WINDOW_MS);
    const parse = <T,>(e: MessageEvent): T | null => {
      try {
        return JSON.parse(e.data as string) as T;
      } catch {
        return null;
      }
    };

    const connect = () => {
      if (disposed) return;
      setStatus("connecting");
      const source = new EventSource(`${API_BASE}/api/events?since=${cursor.lastSeq}`);
      es = source;
      source.onopen = () => {
        openedAt = Date.now();
        setStatus("open");
        // Có thể đã lỡ sự kiện, hoặc backend vừa khởi động lại mà không báo được (bản cũ): đọc lại tất cả.
        if (lostStream) refreshAll();
        lostStream = false;
      };
      source.addEventListener("stream.hello", (e) => {
        const h = parseStreamHello(e.data);
        if (!h || cursor.hello(h) === "continue") return;
        // Backend đã khởi động lại: since cũ không còn nghĩa. Nối lại từ 0 (ngay, trừ khi vừa làm thế).
        forgetLocalState();
        source.close();
        es = null;
        setStatus("connecting");
        const now = Date.now();
        window.clearTimeout(retryTimer);
        retryTimer = window.setTimeout(connect, now - resyncedAt < RETRY_MS ? RETRY_MS : 0);
        resyncedAt = now;
      });
      source.addEventListener("stream.reset", (e) => {
        const h = parseStreamHello(e.data);
        if (h) cursor.reset(h);
        else cursor.lastSeq = 0;
        forgetLocalState();
      });
      source.addEventListener("incident.upserted", (e) => {
        cursor.track(e.lastEventId);
        const view = parse<IncidentView>(e);
        if (view) {
          qc.setQueryData<IncidentView[]>(qk.incidents, (old) => {
            if (!old) return old;
            const i = old.findIndex((x) => x.incident_id === view.incident_id);
            if (i < 0) return [...old, view];
            const next = old.slice();
            next[i] = view;
            return next;
          });
          schedule(qk.incident(view.incident_id));
        }
        schedule(qk.incidents, qk.reviews, qk.health, qk.ledger, qk.sitrep);
      });
      source.addEventListener("plan.proposed", (e) => {
        cursor.track(e.lastEventId);
        schedule(qk.plans, qk.teams, qk.incidents, qk.ledger);
      });
      source.addEventListener("plan.decided", (e) => {
        cursor.track(e.lastEventId);
        schedule(qk.plans, qk.teams, qk.incidents, qk.ledger, qk.outbox);
      });
      source.addEventListener("outbox", (e) => {
        cursor.track(e.lastEventId);
        schedule(qk.outbox);
      });
      source.addEventListener("replay", (e) => {
        cursor.track(e.lastEventId);
        schedule(qk.replay, qk.health);
      });
      source.addEventListener("alert", (e) => {
        const seq = cursor.track(e.lastEventId);
        const data = parse<{ kind?: string; incident_id?: string }>(e);
        if (data?.kind === "P1_QUA_HAN" && data.incident_id) {
          const id = data.incident_id;
          setOverdue((prev) =>
            prev.some((a) => a.incidentId === id) ? prev : [...prev, { incidentId: id, receivedAt: Date.now() }],
          );
          const inc = qc.getQueryData<IncidentView[]>(qk.incidents)?.find((x) => x.incident_id === id);
          // Không báo nếu sự vụ đã kịp có đội hoặc đã đóng khi cảnh báo tới.
          if (!isHistory(seq) && (!inc || stillOverdue(inc))) {
            toast.warning("P1 quá hạn chưa có đội", {
              description: `Sự vụ ${inc?.ticket_code ?? id}: cần điều động hoặc đề nghị cấp trên hỗ trợ.`,
            });
          }
        }
        schedule(qk.ledger);
      });
      source.onerror = () => {
        source.close();
        if (es === source) es = null;
        if (disposed) return;
        firstConnection = false;
        lostStream = true;
        setStatus("closed");
        window.clearTimeout(retryTimer);
        retryTimer = window.setTimeout(connect, RETRY_MS);
      };
    };

    connect();
    return () => {
      disposed = true;
      es?.close();
      window.clearTimeout(retryTimer);
      window.clearTimeout(flushTimer);
    };
  }, [qc]);

  const value = useMemo(() => ({ status, overdue }), [status, overdue]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useEventStream(): EventState {
  return useContext(Ctx);
}
