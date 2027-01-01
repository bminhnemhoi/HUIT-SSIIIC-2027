"use client";

import { useState } from "react";
import { DataState } from "@/components/design/data-state";
import { useAreaDraw } from "@/components/map/area-draw";
import { IncidentMap } from "@/components/map/incident-map";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { useFloodZones, useIncidents, useTeams } from "@/lib/api/queries";
import { CHECKIN_ROLES, useCheckInRounds } from "@/lib/api/queries-checkin";
import { useIdentity } from "@/lib/identity";
import { useMedia } from "@/lib/use-media";
import { cn } from "@/lib/utils";
import { ComposeRound, RoundList, RoundSheet, type AreaKind } from "./checkin-panel";

/** Màn Điểm danh (F32 T044): bản đồ phía sau, một khung bên trái nói về đúng một đợt. */
export function CheckInView() {
  const allowed = CHECKIN_ROLES.includes(useIdentity().role);
  const rounds = useCheckInRounds(allowed);
  const incidents = useIncidents();
  const teams = useTeams();
  const flood = useFloodZones();
  const narrow = useMedia(NARROW_QUERY);
  const draw = useAreaDraw();
  const [kind, setKind] = useState<AreaKind>("thon");
  /** Mã đợt đang mở, "soan" hoặc "danh-sach"; `null`: chưa bấm gì, tự mở đợt mới nhất còn đang chạy. */
  const [view, setView] = useState<string | null>(null);

  const open = [...(rounds.data ?? [])].reverse().find((d) => ["nhap", "da_duyet", "dang_cho"].includes(d.round.state));
  // Ghim đợt vừa tự mở: đóng đợt xong thì màn hiện tổng kết của chính nó, không nhảy về danh sách.
  if (view === null && open) setView(open.round.round_id);
  const shown = view ?? "danh-sach";
  const detail = rounds.data?.find((d) => d.round.round_id === shown);
  const composing = shown === "soan";
  const back = () => setView("danh-sach");

  const panel = !allowed ? (
    <p className="px-5 py-4 text-ui-md text-ink-soft">Cán bộ trực và người chỉ huy mới xem được đợt điểm danh.</p>
  ) : composing ? (
    <ComposeRound
      kind={kind}
      onKind={setKind}
      draw={draw}
      onBack={rounds.data?.length ? back : undefined}
      onDrafted={(id) => {
        draw.dispatch({ type: "clear" });
        setView(id); // lệnh soạn chỉ báo xong sau khi danh sách đợt đã đọc lại
      }}
    />
  ) : (
    <DataState
      status={rounds.isPending ? "loading" : rounds.isError && !rounds.data ? "error" : "ready"}
      skeleton={<div className="h-40 animate-pulse rounded-control bg-secondary" />}
      empty={{ text: "" }}
      error={rounds.error}
      onRetry={() => void rounds.refetch()}
      staleAt={rounds.isError && rounds.data ? new Date(rounds.dataUpdatedAt).toISOString() : null}
      className={rounds.data ? undefined : "px-5 py-4"}
    >
      {detail ? (
        <RoundSheet key={detail.round.round_id} detail={detail} onBack={back} />
      ) : (
        <RoundList rounds={rounds.data ?? []} onOpen={setView} onNew={() => setView("soan")} />
      )}
    </DataState>
  );

  const map = (
    <IncidentMap
      incidents={incidents.data ?? []}
      teams={teams.data ?? []}
      flood={flood.data}
      selectedId={null}
      onSelect={() => {}}
      pinMode={false}
      pendingPin={null}
      onPick={() => {}}
      inset={narrow ? { top: 0, right: 0, bottom: 0, left: 0 } : { top: 0, right: 0, bottom: 40, left: 348 }}
      areaDraw={composing && kind === "ve" ? draw : null}
      deskControls
    />
  );

  if (narrow) {
    return (
      <>
        <div className="fixed inset-x-0 top-11 bottom-13 z-0">{map}</div>
        <div className={cn(DOCK_RIGHT, "left-0")}>
          <StatusCluster strip />
        </div>
        <div className={cn(DOCK_LEFT, DOCK_SHEET, "max-h-[62dvh] overflow-y-auto")}>{panel}</div>
      </>
    );
  }
  return (
    <>
      <div className="fixed inset-y-0 right-0 left-14 z-0">{map}</div>
      <div className={cn(DOCK_LEFT, DOCK_LEFT_WIDE)}>
        <div className="min-h-0 overflow-y-auto overscroll-contain">{panel}</div>
      </div>
      <div className={cn(DOCK_RIGHT, DOCK_RIGHT_WIDE)}>
        <StatusCluster strip />
      </div>
    </>
  );
}
