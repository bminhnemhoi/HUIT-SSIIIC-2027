"use client";

import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ManualCallDialog } from "@/components/manual-call-dialog";
import { IncidentMap } from "@/components/map/incident-map";
import { useFailedIntake, useFloodZones, useHealth, useIncidents, useReviews, useTeams } from "@/lib/api/queries";
import { useEventStream } from "@/lib/events";
import { activeOverdueIds } from "@/lib/overdue";
import { IncidentDetailPanel } from "./incident-detail";
import { DEFAULT_FILTERS, Queue, applyFilters, type QueueFilters } from "./queue";

/** Bàn trực xã (F12): hàng đợi – bản đồ – chi tiết sự vụ, cập nhật trực tiếp qua SSE. */
export function DeskView() {
  const params = useSearchParams();
  const incidents = useIncidents();
  const failedIntake = useFailedIntake();
  const teams = useTeams();
  const reviews = useReviews();
  const health = useHealth();
  const flood = useFloodZones();
  const { overdue } = useEventStream();

  const [selectedId, setSelectedId] = useState<string | null>(() => params.get("id"));
  const [filters, setFilters] = useState<QueueFilters>(DEFAULT_FILTERS);
  const [pinActive, setPinActive] = useState(false);
  const [callOpen, setCallOpen] = useState(false);
  const [pendingPin, setPendingPin] = useState<[number, number] | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const all = useMemo(() => incidents.data ?? [], [incidents.data]);
  const rows = useMemo(() => applyFilters(all, filters), [all, filters]);
  const pendingSet = useMemo(() => new Set(reviews.data ?? []), [reviews.data]);
  // Cờ tắt khi sự vụ đã có đội hoặc đã đóng, và hiện lại nếu đội báo không tiếp cận được (lib/overdue.ts).
  const overdueSet = useMemo(() => activeOverdueIds(overdue, all), [overdue, all]);
  const now = health.data?.now;
  const selected = all.find((i) => i.incident_id === selectedId) ?? null;

  const cancelPin = useCallback(() => {
    setPinActive(false);
    setPendingPin(null);
  }, []);
  const select = useCallback(
    (id: string) => {
      setSelectedId(id);
      cancelPin();
    },
    [cancelPin],
  );
  const pick = useCallback((p: [number, number]) => {
    setPendingPin(p);
    setPinActive(false);
  }, []);

  // Phím tắt: J/K (và ↑/↓ khi đang ở hàng đợi) chuyển sự vụ, / tìm, G ghim vị trí, Esc hủy.
  const state = useRef({ rows, selectedId, pinActive, pendingPin });
  useEffect(() => {
    state.current = { rows, selectedId, pinActive, pendingPin };
  });
  useEffect(() => {
    const move = (delta: number) => {
      const { rows: list, selectedId: cur } = state.current;
      if (!list.length) return;
      const i = list.findIndex((r) => r.incident_id === cur);
      const next = i < 0 ? (delta > 0 ? 0 : list.length - 1) : Math.min(list.length - 1, Math.max(0, i + delta));
      select(list[next].incident_id);
      return list[next].incident_id;
    };
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (e.key === "Escape" && (state.current.pinActive || state.current.pendingPin)) {
        e.preventDefault();
        cancelPin();
        return;
      }
      const typing = target?.closest("input, textarea, select, [contenteditable='true'], [role='combobox'], [role='radio']");
      if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
      const inQueue = Boolean(target?.closest("[role='listbox']"));
      if (e.key === "j" || e.key === "k" || (inQueue && (e.key === "ArrowDown" || e.key === "ArrowUp"))) {
        e.preventDefault();
        const id = move(e.key === "j" || e.key === "ArrowDown" ? 1 : -1);
        if (inQueue && id) {
          requestAnimationFrame(() =>
            document.querySelector<HTMLElement>(`[data-id="${CSS.escape(id)}"] button`)?.focus({ preventScroll: true }),
          );
        }
      } else if (e.key === "c" || e.key === "C") {
        e.preventDefault();
        setCallOpen(true);
      } else if (e.key === "/") {
        e.preventDefault();
        searchRef.current?.focus();
      } else if ((e.key === "g" || e.key === "G") && state.current.selectedId) {
        e.preventDefault();
        setPendingPin(null);
        setPinActive(true);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [select, cancelPin]);

  return (
    <>
    <div className="h-full min-h-0 max-lg:overflow-y-auto lg:grid lg:grid-cols-[minmax(19rem,23rem)_minmax(0,1fr)_minmax(23rem,29rem)]">
      <div className="flex min-h-0 flex-col max-lg:h-[45vh]">
        {!!failedIntake.data?.length && (
          <section aria-label="Tin cần xử lý tay" className="max-h-48 shrink-0 overflow-y-auto border-b border-border bg-muted/60 p-3">
            <h2 className="text-sm font-semibold">Tin cần xử lý tay ({failedIntake.data.length})</h2>
            <ul className="mt-2 space-y-2 text-sm">
              {failedIntake.data.map((report) => (
                <li key={report.msg_id} className="break-words">
                  <p className="text-xs text-muted-foreground">{report.msg_id} · {report.attempts} lần thử</p>
                  <p>{report.text_redacted}</p>
                </li>
              ))}
            </ul>
          </section>
        )}
        <div className="min-h-0 flex-1">
          <Queue
            rows={rows}
            all={all}
            loading={incidents.isPending}
            error={incidents.isError}
            filters={filters}
            onFilters={setFilters}
            selectedId={selectedId}
            onSelect={select}
            pending={pendingSet}
            overdue={overdueSet}
            now={now}
            searchRef={searchRef}
          />
        </div>
      </div>
      <div className="min-h-0 max-lg:h-[55vh]">
        <IncidentMap
          incidents={all}
          teams={teams.data ?? []}
          flood={flood.data}
          selectedId={selectedId}
          onSelect={select}
          pinMode={pinActive}
          pendingPin={pendingPin}
          onPick={pick}
          pinTarget={selected?.ticket_code ?? null}
        />
      </div>
      <div className="min-h-0 max-lg:min-h-[60vh]">
        <IncidentDetailPanel
          key={selectedId ?? "none"}
          id={selectedId}
          now={now}
          overdue={selectedId ? overdueSet.has(selectedId) : false}
          pin={{
            active: pinActive,
            pending: pendingPin,
            start: () => {
              setPendingPin(null);
              setPinActive(true);
            },
            cancel: cancelPin,
          }}
        />
      </div>
    </div>
    <ManualCallDialog open={callOpen} onOpenChange={setCallOpen} />
    </>
  );
}
