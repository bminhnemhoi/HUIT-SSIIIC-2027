"use client";

import { useQueryClient, type QueryKey } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { toast } from "sonner";
import { qk } from "@/lib/api/queries";
import type { IncidentView } from "@/lib/api/types";
import { API_BASE } from "@/lib/config";

export type StreamStatus = "connecting" | "open" | "closed";

export interface OverdueAlert {
  incidentId: string;
  receivedAt: number;
}

interface EventState {
  status: StreamStatus;
  lastEventAt: number | null;
  overdue: OverdueAlert[];
}

const Ctx = createContext<EventState>({ status: "connecting", lastEventAt: null, overdue: [] });

/** Khoảng đầu tiên sau lần nối đầu: backend phát lại toàn bộ sự kiện cũ (since=0), không báo động lại. */
const HISTORY_WINDOW_MS = 1500;

/**
 * Luồng SSE `GET /api/events`. Mỗi sự kiện làm mới đúng các truy vấn liên quan (gộp trong 400 ms để
 * không dồn yêu cầu khi phát lại nhanh). Khi mất kết nối, tự nối lại với `since=<seq cuối>` để không
 * nhận lại lịch sử (backend dùng tham số `since`, chưa đọc header Last-Event-ID).
 */
export function EventStreamProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient();
  const [status, setStatus] = useState<StreamStatus>("connecting");
  const [lastEventAt, setLastEventAt] = useState<number | null>(null);
  const [overdue, setOverdue] = useState<OverdueAlert[]>([]);

  useEffect(() => {
    let es: EventSource | null = null;
    let lastSeq = 0;
    let firstConnection = true;
    let openedAt = 0;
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
    const track = (e: MessageEvent) => {
      const seq = Number(e.lastEventId);
      if (Number.isFinite(seq) && seq > lastSeq) lastSeq = seq;
      setLastEventAt(Date.now());
    };
    const isHistory = () => firstConnection && Date.now() - openedAt < HISTORY_WINDOW_MS;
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
      es = new EventSource(`${API_BASE}/api/events?since=${lastSeq}`);
      es.onopen = () => {
        openedAt = Date.now();
        setStatus("open");
      };
      es.addEventListener("incident.upserted", (e) => {
        track(e);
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
      es.addEventListener("plan.proposed", (e) => {
        track(e);
        schedule(qk.plans, qk.teams, qk.incidents, qk.ledger);
      });
      es.addEventListener("plan.decided", (e) => {
        track(e);
        schedule(qk.plans, qk.teams, qk.incidents, qk.ledger, qk.outbox);
      });
      es.addEventListener("outbox", (e) => {
        track(e);
        schedule(qk.outbox);
      });
      es.addEventListener("replay", (e) => {
        track(e);
        schedule(qk.replay, qk.health);
      });
      es.addEventListener("alert", (e) => {
        track(e);
        const data = parse<{ kind?: string; incident_id?: string }>(e);
        if (data?.kind === "P1_QUA_HAN" && data.incident_id) {
          const id = data.incident_id;
          setOverdue((prev) =>
            prev.some((a) => a.incidentId === id) ? prev : [...prev, { incidentId: id, receivedAt: Date.now() }],
          );
          if (!isHistory()) {
            const inc = qc.getQueryData<IncidentView[]>(qk.incidents)?.find((x) => x.incident_id === id);
            toast.warning("P1 quá hạn chưa có đội", {
              description: `Sự vụ ${inc?.ticket_code ?? id}: cần điều động hoặc đề nghị cấp trên hỗ trợ.`,
            });
          }
        }
        schedule(qk.ledger);
      });
      es.onerror = () => {
        es?.close();
        es = null;
        if (disposed) return;
        firstConnection = false;
        setStatus("closed");
        retryTimer = window.setTimeout(connect, 3000);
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

  const value = useMemo(() => ({ status, lastEventAt, overdue }), [status, lastEventAt, overdue]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useEventStream(): EventState {
  return useContext(Ctx);
}
