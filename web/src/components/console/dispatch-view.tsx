"use client";

import { CountUp } from "@/lib/count-up";
import { cn } from "@/lib/utils";
import { ChevronDownIcon, Loader2Icon, RouteIcon, TriangleAlertIcon } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { MapSwitch } from "@/components/desk3d/map-switch";
import { withDrives } from "@/components/desk3d/drive";
import { approvedRoutes, type DeskRoute } from "@/components/desk3d/plan-lines";
import { useDeskMap } from "@/components/desk3d/use-desk-map";
import { DataState } from "@/components/design/data-state";
import { roughPlaceVi } from "@/components/map/geo";
import { IncidentMap, type MapInset, type MapRoute } from "@/components/map/incident-map";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { ESCALATION_ROLES, HANDOVER_ROLES } from "@/lib/api/gd1";
import { useEscalateIncident } from "@/lib/api/gd1-queries";
import { useDecidePlan, useFloodZones, useIncidents, usePlans, useProposeDispatch, useReplay, useTeams } from "@/lib/api/queries";
import type { DispatchPlan, IncidentView, Priority, Team } from "@/lib/api/types";
import { fmtDateTime, fmtTime } from "@/lib/format";
import { roleHint, roleLabel, useIdentity } from "@/lib/identity";
import {
  canDecide,
  capacityWarningVi,
  decisionToastVi,
  noOrderSummaryVi,
  planP1Alerts,
  planStatus,
  planStatusVi,
  sendDecision,
  splitPlans,
  splitSummaryVi,
  supportOf,
  swapConflicts,
  swapNoteVi,
  swapOptions,
  swapsFor,
  floodAware,
  floodNotesVi,
  noDetourVi,
  routeNoteVi,
  unassignedReasonVi,
  usesRoadTable,
} from "@/lib/plans";
import { fillFacts, openingFacts, planChanges, planFacts, rememberSeen, seenBefore } from "@/lib/plan-change";
import { describeTravelSource } from "@/lib/travel-source";
import { useMedia } from "@/lib/use-media";
import { DOCK_LEFT, DOCK_LEFT_WIDE, DOCK_RIGHT, DOCK_RIGHT_WIDE, DOCK_SHEET, NARROW_QUERY, StatusCluster } from "@/components/shell/console-shell";
import { CLOSED_STATES, STATE_VI, TEAM_MODE_VI, TEAM_STATUS_VI, etaBasisVi, stopOrder } from "@/lib/vocab";
import { ConfirmDialog } from "./confirm-dialog";
import {
  dispatchConfirmCopy,
  dispatchConfirmSnapshot,
  dispatchSnapshotValid,
  type ConfirmCopy,
  type DispatchConfirmSnapshot,
} from "./confirm-copy";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { HandoffCard } from "./handoff-card";
import { QUIET, ReasonField, Submit } from "./incident-actions";
import { Chip, PriorityBadge, PriorityGlyph, SourceLabel } from "./marks";
import { OrderWatch } from "./order-watch";
import { PlanChangedNotice, PlanExplanation } from "./plan-notices";
import { PolicyQueue } from "./policy-queue";
import { PlanRouteKey, usePlanMapRoutes } from "./plan-routes";
import { TeamSwap, teamDisplayName } from "./team-swap";

/** Thẻ nổi che bản đồ: cột trái 88 + 352 + 12, cột phải 16 + 432 + 12, thanh trên 72, dải đội 72. */
/** Phần bản đồ bị khối dính mép che (H-06): khối trái 348 px, cột phải 400 px khi có tờ lệnh, thanh nút đáy 40 px. */
const insetFor = (narrow: boolean, sheet: boolean): MapInset =>
  narrow ? { top: 0, right: 0, bottom: 0, left: 0 } : { top: 0, right: sheet ? 400 : 0, bottom: 40, left: 348 };

/** Cảnh 3D nặng (three.js): chỉ tải khi Điều động thật sự mở ở 3D. */
const DeskMap3D = dynamic(() => import("@/components/desk3d/desk-map-3d").then((m) => m.DeskMap3D), { ssr: false });
const noop = () => {};
const NO_INCIDENTS: IncidentView[] = [];
const NO_TEAMS: Team[] = [];

const NO_SWAPS: Readonly<Record<string, string>> = {};

/** Điều động (F14): solver đề xuất, chỉ người chỉ huy phê duyệt từng lệnh (I1). Bản đồ vẽ tuyến đề xuất. */
export function DispatchView() {
  const plans = usePlans();
  const incidents = useIncidents();
  const teams = useTeams();
  const flood = useFloodZones();
  const propose = useProposeDispatch();
  const narrow = useMedia(NARROW_QUERY);
  const [focus, setFocus] = useState<string | null>(null);
  const [checked, setChecked] = useState<Record<string, Set<string>>>({});
  // F14 T022: đội chỉ huy đổi trước khi duyệt (plan_id → incident_id → team_id). Nằm ở đây vì bản đồ cũng phải vẽ theo.
  const [swaps, setSwaps] = useState<Record<string, Record<string, string>>>({});
  const [stamp, setStamp] = useState<number | null>(null);
  // Mốc đội bắt đầu chạy mô phỏng, chỉ cho phương án duyệt ngay trên màn này. Mở lại trang thì đội đứng ở vị trí đã báo.
  const [approvedAt, setApprovedAt] = useState<Record<string, number>>({});
  const drill = useReplay().data?.scenario_id != null;

  const incById = useMemo(() => new Map((incidents.data ?? []).map((i) => [i.incident_id, i])), [incidents.data]);
  const teamById = useMemo(() => new Map((teams.data ?? []).map((t) => [t.team_id, t])), [teams.data]);
  const priorityOf = (id: string) => incById.get(id)?.priority;
  // Phương án không có lệnh (C7) vào lịch sử, không bao giờ nằm trong danh sách chờ duyệt.
  const { pending, history, latest } = useMemo(() => splitPlans(plans.data ?? []), [plans.data]);
  const latestEmpty = latest && planStatus(latest) === "KHONG_CO_LENH" ? latest : null;
  const plan = pending[0] ?? null;
  const picked = useMemo(
    () => (plan ? (checked[plan.plan_id] ?? new Set(plan.assignments.map((a) => a.incident_id))) : new Set<string>()),
    [plan, checked],
  );
  const swapped = plan ? swaps[plan.plan_id] : undefined;
  const setPicked = (next: Set<string>) => plan && setChecked((c) => ({ ...c, [plan.plan_id]: next }));

  useEffect(() => {
    if (stamp == null) return;
    const t = setTimeout(() => setStamp(null), 1900);
    return () => clearTimeout(t);
  }, [stamp]);

  const ready = (incidents.data ?? []).filter((i) => i.state === "TRIAGED");
  const freeTeams = (teams.data ?? []).filter((t) => t.status === "san_sang").length;

  // F41 T054: bốn trạng thái của khối điều động — đang tải, lỗi (thử lại), rỗng, và mất kết nối nhưng còn dữ liệu cũ.
  const plansPending = plans.isPending && !plans.data;
  const plansFailed = plans.isError && !plans.data;
  const plansStale = plans.isError && plans.data && plans.dataUpdatedAt ? new Date(plans.dataUpdatedAt).toISOString() : null;
  const listStatus = plansPending ? "loading" : plansFailed ? "error" : "ready";
  // Lỗi đọc phương án đã hiện một lần ở khối danh sách kèm "Thử lại"; tờ lệnh không lặp lại cùng lỗi đó.
  const sheetStatus = plansPending ? "loading" : plan ? "ready" : plansFailed ? "ready" : "empty";
  const listSkeleton = (
    <>
      <div className="h-6 w-40 animate-pulse rounded-control bg-secondary" />
      <div className="mt-3 h-16 animate-pulse rounded-control bg-secondary" />
      <div className="mt-3 h-28 animate-pulse rounded-control bg-secondary" />
    </>
  );
  const sheetSkeleton = (
    <>
      <div className="h-7 w-48 animate-pulse rounded-control bg-secondary" />
      <div className="mt-3 h-24 animate-pulse rounded-control bg-secondary" />
      <div className="mt-3 h-24 animate-pulse rounded-control bg-secondary" />
    </>
  );
  const emptySheet = {
    text: "Chưa có lệnh nào để duyệt. Bấm “Đề xuất phương án” để máy ghép đội sẵn sàng với các sự vụ P1, P2. Mỗi lệnh chỉ chạy khi chỉ huy duyệt.",
  };
  // Tờ lệnh tự có lề và đường kẻ; chỉ khung rỗng/đang tải cần lề của khối.
  const sheetPad = plan ? undefined : "px-5 py-4";

  const routes = useMemo<MapRoute[]>(() => {
    if (!plan) return [];
    // Đội hỗ trợ của sự vụ tách nhiều đội (F14 T027) cũng có tuyến riêng.
    // Lệnh đã đổi đội vẽ từ căn cứ đội mới. Tuyến và cờ của máy chủ là của đội cũ nên không mang theo.
    return [
      ...plan.assignments.map((a) => ({ a, teamId: swapped?.[a.incident_id] ?? a.team_id })),
      ...(plan.support_assignments ?? []).map((a) => ({ a, teamId: a.team_id })),
    ].flatMap(({ a, teamId }) => {
      const inc = incById.get(a.incident_id);
      const team = teamById.get(teamId);
      if (!inc || !team || inc.location.lat == null || inc.location.lon == null) return [];
      return [
        {
          id: a.incident_id,
          team: teamId,
          from: [team.lon, team.lat] as [number, number],
          to: [inc.location.lon, inc.location.lat] as [number, number],
          on: picked.has(a.incident_id),
          focus: focus === a.incident_id,
          crosses: teamId === a.team_id && a.crosses_closure === true,
          outdated: plan.closures_changed === true,
          moved: plan.moved_m?.[a.incident_id] !== undefined,
        },
      ];
    });
  }, [plan, swapped, incById, teamById, picked, focus]);
  const mapRoutes = usePlanMapRoutes(plan, routes);
  // Duyệt xong phương án rời danh sách chờ. Bản đồ 3D vẫn giữ tuyến của phương án duyệt gần nhất khi đội còn đang đi.
  const deskMap = useDeskMap(narrow);
  const on3d = deskMap.mode === "3d";
  const approvedPlan = useMemo(() => (on3d ? (history.find((p) => p.status === "DA_DUYET") ?? null) : null), [on3d, history]);
  const approvedBase = useMemo(() => approvedRoutes(approvedPlan, incById, teamById), [approvedPlan, incById, teamById]);
  const approvedMap = usePlanMapRoutes(approvedPlan, approvedBase) as DeskRoute[];
  const startedAt = drill && approvedPlan ? approvedAt[approvedPlan.plan_id] : undefined;
  const routes3d = useMemo<DeskRoute[]>(() => [...withDrives(approvedPlan, approvedMap, startedAt), ...mapRoutes], [approvedPlan, approvedMap, startedAt, mapRoutes]);
  const inset = useMemo(() => insetFor(narrow, Boolean(plan)), [narrow, plan]);

  const doPropose = () =>
    propose.mutate(undefined, {
      onSuccess: (p) =>
        p.assignments.length === 0
          ? toast.warning("Phương án không có lệnh nào", {
              description: `${noOrderSummaryVi(p, priorityOf)}. Chi tiết ở “Lịch sử phương án”.`,
            })
          : toast.success("Đã có phương án đề xuất", {
              description: `${p.assignments.length} lệnh, ${p.unassigned.length} sự vụ chưa có đội phù hợp.`,
            }),
    });

  const summary = (
    <PlanSummary
      plan={plan}
      ready={ready}
      freeTeams={freeTeams}
      totalTeams={teams.data?.length ?? 0}
      incById={incById}
      proposing={propose.isPending}
      onPropose={doPropose}
      latestEmpty={latestEmpty}
      priorityOf={priorityOf}
    />
  );
  const sheet = plan ? (
    <PlanSheet
      key={plan.plan_id}
      plan={plan}
      routes={mapRoutes}
      on3d={on3d}
      otherPlans={plans.data ?? []}
      incById={incById}
      teamById={teamById}
      teams={teams.data ?? []}
      picked={picked}
      onPicked={setPicked}
      swapped={swapped ?? NO_SWAPS}
      onSwap={(incidentId, teamId) =>
        setSwaps((all) => {
          const next = { ...all[plan.plan_id] };
          if (teamId === null) delete next[incidentId];
          else next[incidentId] = teamId;
          return { ...all, [plan.plan_id]: next };
        })
      }
      focus={focus}
      onFocus={setFocus}
      reloading={plans.isFetching}
      onReload={() => void plans.refetch()}
      onApproved={(n) => {
        if (n <= 0) return;
        setStamp(n);
        setApprovedAt((all) => ({ ...all, [plan.plan_id]: Date.now() }));
      }}
    />
  ) : null;
  const historyCard = (
    <HistoryCard history={history} incById={incById} priorityOf={priorityOf} latestEmptyId={latestEmpty?.plan_id ?? null} />
  );
  const map = on3d ? (
    <>
      <DeskMap3D
        incidents={incidents.data ?? NO_INCIDENTS}
        teams={teams.data ?? NO_TEAMS}
        selectedId={focus}
        onSelect={setFocus}
        hoverId={null}
        onHover={noop}
        pinMode={false}
        pendingPin={null}
        onPick={noop}
        inset={inset}
        refocus={0}
        onFail={deskMap.fail}
        routes={routes3d}
      />
      <MapSwitch mode="3d" onChoose={deskMap.choose} left={inset.left} />
    </>
  ) : deskMap.mode === null ? null : (
    <>
    <IncidentMap
      incidents={incidents.data ?? []}
      teams={teams.data ?? []}
      flood={flood.data}
      selectedId={focus}
      onSelect={setFocus}
      pinMode={false}
      pendingPin={null}
      onPick={() => {}}
      inset={inset}
      routes={mapRoutes}
      deskControls
    />
    {!narrow && <MapSwitch mode="2d" onChoose={deskMap.choose} left={inset.left} />}
    </>
  );

  const teamLine = <TeamStrip teams={teams.data ?? []} incidents={incidents.data ?? []} />;
  const watch = (
    <>
      <PolicyQueue />
      <OrderWatch incidents={incidents.data ?? []} teams={teams.data ?? []} />
    </>
  );

  if (narrow) {
    return (
      <>
        <div className="fixed inset-x-0 top-11 bottom-13 z-0">{map}</div>
        <div className={cn(DOCK_RIGHT, "left-0")}>
          <StatusCluster strip />
        </div>
        <div className={cn(DOCK_LEFT, DOCK_SHEET, "max-h-[62dvh] overflow-y-auto")}>
          <DataState
            status={listStatus}
            skeleton={listSkeleton}
            empty={{ text: "Chưa đọc được phương án nào từ kho." }}
            error={plans.error}
            onRetry={() => void plans.refetch()}
            staleAt={plansStale}
          >
            {summary}
          </DataState>
          <ErrorNotice error={propose.error} />
          <DataState
            status={sheetStatus}
            skeleton={sheetSkeleton}
            empty={emptySheet}
            error={plans.error}
            onRetry={() => void plans.refetch()}
            className={sheetPad}
          >
            {sheet}
          </DataState>
          {watch}
          {teamLine}
          {historyCard}
        </div>
        {stamp != null && <ApprovedStamp count={stamp} />}
      </>
    );
  }

  return (
    <>
      <div className="fixed inset-y-0 right-0 left-14 z-0">{map}</div>
      <div className={cn(DOCK_LEFT, DOCK_LEFT_WIDE)}>
        <div className="min-h-0 overflow-y-auto overscroll-contain">
          <DataState
            status={listStatus}
            skeleton={listSkeleton}
            empty={{ text: "Chưa đọc được phương án nào từ kho." }}
            error={plans.error}
            onRetry={() => void plans.refetch()}
            staleAt={plansStale}
          >
            {summary}
          </DataState>
          <ErrorNotice error={propose.error} />
          {sheetStatus === "empty" && (
            <DataState status="empty" skeleton={null} empty={emptySheet} className={sheetPad} />
          )}
          {watch}
          {teamLine}
          {historyCard}
        </div>
      </div>
      <div className={cn(DOCK_RIGHT, DOCK_RIGHT_WIDE)}>
        <StatusCluster strip />
        {sheet && <div className="min-h-0 overflow-y-auto overscroll-contain border-t border-rule">{sheet}</div>}
      </div>
      {stamp != null && <ApprovedStamp count={stamp} />}
    </>
  );
}

/** Thẻ tóm tắt: một câu lớn và bốn con số; khi chưa có phương án thì là nút đề xuất. */
/** "17/19": mẫu số nhỏ hơn để bốn con số đứng trọn trên một hàng. */
function Ratio({ value }: { value: string }) {
  const [part, whole] = value.split("/");
  return (
    <>
      {part}
      {whole && <span className="text-ui-sm text-ink-soft">/{whole}</span>}
    </>
  );
}

function PlanSummary({
  plan,
  ready,
  freeTeams,
  totalTeams,
  incById,
  proposing,
  onPropose,
  latestEmpty,
  priorityOf,
}: {
  plan: DispatchPlan | null;
  ready: IncidentView[];
  freeTeams: number;
  totalTeams: number;
  incById: Map<string, IncidentView>;
  proposing: boolean;
  onPropose: () => void;
  latestEmpty: DispatchPlan | null;
  priorityOf: (id: string) => Priority | null | undefined;
}) {
  const readyP1 = ready.filter((i) => i.priority === "P1").length;
  let stats: [string, string][];
  if (plan) {
    const p1Ids = plan.assignments.filter((a) => incById.get(a.incident_id)?.priority === "P1");
    const p1Total = p1Ids.length + plan.unassigned.filter((id) => incById.get(id)?.priority === "P1").length;
    const avg = plan.assignments.length
      ? Math.round(plan.assignments.reduce((s, a) => s + a.eta_minutes, 0) / plan.assignments.length)
      : 0;
    const teamsUsed = new Set(plan.assignments.map((a) => a.team_id)).size;
    stats = [
      [`${p1Ids.length}/${p1Total}`, "P1 có đội"],
      [`${avg}′`, "đi trung bình"],
      [`${teamsUsed}/${totalTeams}`, "đội được giao"],
      [String(plan.unassigned.length), "chưa có đội"],
    ];
  } else {
    stats = [
      [String(ready.length), "chờ ghép đội"],
      [String(readyP1), "trong đó P1"],
      [`${freeTeams}/${totalTeams}`, "đội sẵn sàng"],
      ["0", "chờ duyệt"],
    ];
  }
  return (
    <section aria-label="Tóm tắt điều động" className="px-5 pt-4 pb-5">
      {plan && (
        <p className="mb-1 flex items-center gap-2 text-xs text-ink-soft">
          Máy đề xuất lúc <time className="tabular">{fmtTime(plan.created_at)}</time>
          <SourceLabel source="rules" />
        </p>
      )}
      <h1 className="font-display text-ui-xl leading-tight [text-wrap:balance]">
        {plan ? (
          <>
            {plan.assignments.length} lệnh <em className="text-primary">chờ chỉ huy duyệt</em>
          </>
        ) : (
          <>
            {ready.length} sự vụ <em className="text-primary">chờ phân công</em>
          </>
        )}
      </h1>
      <dl className="mt-4 flex justify-between gap-3 border-t border-rule pt-4">
        {stats.map(([v, l]) => (
          <div key={l} className="min-w-0">
            <dd className="num text-ui-2xl whitespace-nowrap">
              {/^\d+$/.test(v) ? <CountUp value={Number(v)} /> : <Ratio value={v} />}
            </dd>
            <dt className="mt-1.5 text-xs leading-tight whitespace-nowrap text-ink-soft">{l}</dt>
          </div>
        ))}
      </dl>
      {!plan && (
        <>
          <Button className="mt-4 h-10 w-full" onClick={onPropose} disabled={proposing}>
            {proposing ? <Loader2Icon className="animate-spin" aria-hidden /> : <RouteIcon aria-hidden />}
            Đề xuất phương án
          </Button>
          {latestEmpty && (
            <p className="mt-2 text-xs text-ink-soft">
              Lần trước ({fmtTime(latestEmpty.created_at)}) không có lệnh: {lowerFirst(noOrderSummaryVi(latestEmpty, priorityOf))}.
            </p>
          )}
        </>
      )}
    </section>
  );
}

/** Tờ lệnh: mỗi lệnh một dòng giấy với thời gian đi viết to; chỉ huy chọn rồi phê duyệt. */
function PlanSheet({
  plan,
  routes,
  on3d,
  otherPlans,
  incById,
  teamById,
  teams,
  picked,
  onPicked,
  swapped,
  onSwap,
  focus,
  onFocus,
  reloading,
  onReload,
  onApproved,
}: {
  plan: DispatchPlan;
  routes: MapRoute[];
  on3d: boolean;
  otherPlans: DispatchPlan[];
  incById: Map<string, IncidentView>;
  teamById: Map<string, Team>;
  teams: Team[];
  picked: Set<string>;
  onPicked: (s: Set<string>) => void;
  /** Đội đã đổi trước khi duyệt (incident_id → team_id). Giữ nguyên qua các lần danh sách đội tự cập nhật. */
  swapped: Readonly<Record<string, string>>;
  /** `null`: dùng lại đội máy đề xuất. */
  onSwap: (incidentId: string, teamId: string | null) => void;
  focus: string | null;
  onFocus: (id: string | null) => void;
  reloading: boolean;
  onReload: () => void;
  onApproved: (n: number) => void;
}) {
  const identity = useIdentity();
  const decide = useDecidePlan();
  const [note, setNote] = useState("");
  // F41 T053: duyệt điều động mở hộp xác nhận; hộp chốt sẵn lệnh, đổi đội, ghi chú đang hiển thị để gửi đúng nội dung đó.
  const [confirm, setConfirm] = useState<{ snap: DispatchConfirmSnapshot; copy: ConfirmCopy } | null>(null);
  // F14 T040: bảng leo thang/chuyển giao đang mở cho một sự vụ chưa có đội; mở bảng đó thì ẩn hàng nút duyệt để chỉ
  // còn một nút chính trên tờ lệnh.
  const [panel, setPanel] = useState<PanelState | null>(null);
  const panelInc = panel ? incById.get(panel.id) : undefined;
  const panelOpen = panel != null && plan.unassigned.includes(panel.id) && panelInc != null && !CLOSED_STATES.includes(panelInc.state);
  const isChief = identity.role === "chi_huy";
  const deciding = planStatus(plan) === "DE_XUAT";
  const canSwapRows = isChief && deciding;
  const etaBasis = etaBasisVi(plan.closures_snapshot ?? "", plan.travel_time_source);
  // Ma trận Goong (#16): nguồn thời gian ghi theo từng phương tiện ("duong_bo: Goong car (live) · ca_no: …").
  // F23 T031: nguồn tuyến từng lệnh và câu chung về lớp chặn
  const aware = floodAware(plan);
  const byTable = usesRoadTable(plan);
  const floodNotes = floodNotesVi(plan);
  const noDetour = noDetourVi(plan);
  const travel =
    !etaBasis && /(^|· )(duong_bo|ca_no|di_bo): /.test(plan.closures_snapshot ?? "")
      ? describeTravelSource(plan.closures_snapshot)
      : null;
  const chosen = useMemo(() => {
    const out: Record<string, string> = {};
    for (const a of plan.assignments) out[a.incident_id] = swapped[a.incident_id] ?? a.team_id;
    return out;
  }, [plan.assignments, swapped]);
  // Lệnh đã đổi đội không còn nằm trên tuyến của đội cũ, nên không tính vào "điểm 2/2".
  const stops = stopOrder(plan.assignments.filter((a) => chosen[a.incident_id] === a.team_id));
  const conflicts = useMemo(() => new Set(swapConflicts(plan, picked, chosen)), [plan, picked, chosen]);
  // Đội đã đổi không còn trong danh sách chọn được (vừa nhận nhiệm vụ khác): giữ lựa chọn, khóa nút duyệt cho tới khi
  // chọn lại. Lệnh bỏ tick không xét trùng hay khóa.
  const stalePicked = plan.assignments.some((a) => {
    const chosenId = chosen[a.incident_id];
    if (!picked.has(a.incident_id) || chosenId === a.team_id) return false;
    if (supportOf(plan, a.incident_id).length > 0) return false;
    return !swapOptions(plan, a.incident_id, teams, otherPlans).some((t) => t.team_id === chosenId);
  });
  // F14 (`seen_version`): dữ kiện người chỉ huy đã xem, hoặc dữ kiện lúc lập nếu phương án đã đổi trước khi mở. Khác bản đang
  // có thì khóa nút duyệt cho tới khi người đó bấm đã xem lại; quyết định của chính mình đang gửi thì không tính là bị đổi.
  const facts = planFacts(plan, (id) => incById.get(id));
  const [seen, setSeen] = useState(() => seenBefore(plan.plan_id, identity.actorId) ?? openingFacts(plan, facts));
  const filled = fillFacts(seen, seen.asProposed ? openingFacts(plan, facts) : facts);
  if (filled !== seen) setSeen(filled);
  const changes = planChanges(filled, facts);
  const outdated = canSwapRows && !decide.isPending && (changes.length > 0 || filled.version !== facts.version);
  // Sự vụ đổi qua luồng sự kiện mà phương án chưa đọc lại: lấy phiên bản mới để lần duyệt sau không bị từ chối oan.
  const changeKey = JSON.stringify(changes);
  useEffect(() => {
    if (changeKey !== "[]") onReload();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- chỉ đọc lại khi có thay đổi mới, không theo từng lần vẽ
  }, [changeKey]);
  const markSeen = () => {
    decide.reset();
    rememberSeen(plan.plan_id, identity.actorId, facts);
    setSeen(facts);
  };
  const changedIds = new Set(changes.map((c) => c.incidentId));
  const locked = conflicts.size > 0 || stalePicked || outdated;

  const setSwap = (incidentId: string, teamId: string) => {
    const proposed = plan.assignments.find((a) => a.incident_id === incidentId)?.team_id;
    onSwap(incidentId, teamId === proposed ? null : teamId);
  };

  // Báo theo lời hứa của lần gửi: `plan.decided` có thể gỡ thẻ này trước khi có phản hồi (xem `sendDecision`).
  const send = (approve: string[]) =>
    void sendDecision(
      decide.mutateAsync,
      {
        planId: plan.plan_id,
        body: { approve, note: note.trim(), swaps: swapsFor(plan, approve, chosen), seen_version: plan.version },
      },
      (p) => {
        const { title, description } = decisionToastVi(p, approve.length);
        toast.success(title, { description });
        onApproved(approve.length);
      },
    );

  // Hộp xác nhận gửi đúng nội dung đã chốt lúc mở; lỗi ném ra để hộp hiện ngay bên trong và thử lại được.
  const sendConfirmed = async (snap: DispatchConfirmSnapshot) => {
    const p = await decide.mutateAsync({
      planId: snap.planId,
      body: { approve: snap.approve, note: snap.note, swaps: snap.swaps, seen_version: snap.seenVersion },
    });
    const { title, description } = decisionToastVi(p, snap.approve.length);
    toast.success(title, { description });
    onApproved(snap.approve.length);
  };
  const snapshotValid = (snap: DispatchConfirmSnapshot) =>
    dispatchSnapshotValid(snap, {
      planId: plan.plan_id,
      status: planStatus(plan),
      assignments: plan.assignments,
      support: plan.support_assignments,
      stateOf: (id) => incById.get(id)?.state,
      locked,
      version: plan.version,
    });
  // Phương án hoặc sự vụ đổi tới mức nội dung trong hộp không còn đúng (dữ liệu tự làm mới) thì đóng hộp, không gửi.
  const confirmLive = confirm != null && snapshotValid(confirm.snap);
  if (confirm && !confirmLive) setConfirm(null);
  const askApprove = () => {
    const approve = [...picked];
    const snap = dispatchConfirmSnapshot(plan, picked, chosen, note);
    const copy = dispatchConfirmCopy({
      assignments: plan.assignments,
      support: plan.support_assignments,
      approve,
      chosen,
      note,
      role: identity.role,
    });
    setConfirm({ snap, copy });
  };

  const roleTip = `Chỉ người chỉ huy được phê duyệt điều động (bất biến I1). ${roleHint()}`;
  const toggle = (id: string, on: boolean) => {
    const next = new Set(picked);
    if (on) next.add(id);
    else next.delete(id);
    onPicked(next);
  };

  return (
    <>
    <article aria-labelledby={`plan-${plan.plan_id}`}>
      <header className="flex items-start justify-between gap-3 px-6 pt-5">
        <div>
          <h2 id={`plan-${plan.plan_id}`} className="font-display text-ui-xl leading-tight whitespace-nowrap">
            Duyệt từng lệnh
          </h2>
        </div>
        <Chip tone={planStatusVi(plan).tone}>{planStatusVi(plan).text}</Chip>
      </header>
      {outdated && (
        <PlanChangedNotice
          changes={changes}
          nameOf={(id) => incById.get(id)?.location.commune ?? incById.get(id)?.ticket_code ?? id}
          reloading={reloading}
          sinceProposed={filled.asProposed === true}
          onSeen={markSeen}
        />
      )}
      <PlanExplanation explanation={plan.explanation} />

      <ul className="mt-3" aria-label="Các lệnh phân công đề xuất">
        {plan.assignments.map((a, i) => {
          const inc = incById.get(a.incident_id);
          const team = teamById.get(a.team_id);
          const on = picked.has(a.incident_id);
          const stop = stops.get(a.incident_id);
          const capWarn = capacityWarningVi(a);
          // F14 T027: sự vụ tách cho nhiều đội: đội hỗ trợ đi cùng lệnh này, duyệt chung một ô.
          const support = supportOf(plan, a.incident_id);
          const split = splitSummaryVi(a, support);
          // F14 T022: chỉ huy đổi đội cho lệnh (trừ sự vụ đã tách cho nhiều đội).
          const chosenId = chosen[a.incident_id] ?? a.team_id;
          const changed = chosenId !== a.team_id;
          const chosenTeam = teamById.get(chosenId);
          const route = changed ? swapNoteVi(chosenTeam?.mode) : routeNoteVi(a, aware, byTable);
          const options = canSwapRows && support.length === 0 ? swapOptions(plan, a.incident_id, teams, otherPlans) : [];
          const stale = canSwapRows && changed && !options.some((t) => t.team_id === chosenId);
          const clash = conflicts.has(a.incident_id);
          const people = inc?.people_count ?? a.people_total ?? null;
          const shortCapacity = changed && chosenTeam && people != null && chosenTeam.capacity < people;
          return (
            <li
              key={a.incident_id}
              onMouseEnter={() => onFocus(a.incident_id)}
              onMouseLeave={() => onFocus(null)}
              className={cn(
                "relative grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 border-t border-rule px-6 py-3 transition-colors duration-150",
                i === 0 && "border-t-0",
                focus === a.incident_id && "bg-select/40",
                !on && "opacity-55",
              )}
            >
              <Checkbox
                aria-label={`Duyệt lệnh cho ${inc?.ticket_code ?? a.incident_id}`}
                checked={on}
                onCheckedChange={(v) => toggle(a.incident_id, v === true)}
              />
              <div className="min-w-0">
                <p className="flex items-center gap-2 text-ui-md font-semibold">
                  <PriorityGlyph priority={inc?.priority ?? null} size={11} />
                  <span className="min-w-0 break-words">{inc?.location.commune ?? inc?.ticket_code ?? a.incident_id}</span>
                  {outdated && changedIds.has(a.incident_id) && <Chip tone="info">vừa đổi</Chip>}
                </p>
                {!(canSwapRows && support.length === 0) && (
                  <>
                    <p className="mt-0.5 break-words text-xs text-ink-soft">
                      {teamDisplayName(team, a.team_id)} · {TEAM_MODE_VI[a.mode] ?? a.mode}
                      {stop && ` · điểm ${stop.n}/${stop.of}`}
                    </p>
                    {canSwapRows && support.length > 0 && (
                      <p className="text-xs text-ink-soft">Sự vụ đã chia cho nhiều đội nên chưa đổi được đội.</p>
                    )}
                  </>
                )}
                {clash && (
                  <p className="mt-1 flex items-start gap-1 text-xs font-medium text-p1-ink">
                    <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />
                    Đội này đã nhận một lệnh khác trong phương án
                  </p>
                )}
                {inc && inc.state !== "PROPOSED" && (
                  <p className="text-xs text-review-ink">Hiện: {STATE_VI[inc.state]}</p>
                )}
                {split && (
                  <div className="mt-0.5 text-xs text-ink-soft">
                    <p className="font-medium text-ink">{split}</p>
                    <ul aria-label={`Đội hỗ trợ cho ${inc?.ticket_code ?? a.incident_id}`}>
                      {support.map((s) => (
                        <li key={s.teamId} className="break-words">
                          Hỗ trợ: {teamDisplayName(teamById.get(s.teamId), s.teamId)}
                          {s.carried !== null && ` · chở ${s.carried} người`}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {shortCapacity && (
                  <p className="flex items-start gap-1 text-xs font-medium text-ink">
                    <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />
                    Đội chở {chosenTeam.capacity} người, sự vụ có {people} người
                  </p>
                )}
                {inc && roughPlaceVi(inc.location) && <p className="text-xs text-ink-soft">{roughPlaceVi(inc.location)}</p>}
                {!changed && capWarn && (
                  <p className="flex items-start gap-1 text-xs font-medium text-ink">
                    <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />
                    Vượt sức chứa: {capWarn}
                  </p>
                )}
                {route && (
                  <p className={cn("flex items-start gap-1 text-xs", route.warn ? "font-medium text-ink" : "text-ink-soft")}>
                    {route.warn && <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />}
                    {route.text}
                  </p>
                )}
              </div>
              {changed ? (
                <p className="max-w-28 text-right text-xs text-ink-soft">Thời gian tới sẽ tính lại khi duyệt</p>
              ) : (
                <p className="text-right">
                  <span className="num text-[2rem]">{Math.round(a.eta_minutes)}′</span>
                  <span className="block text-[0.6875rem] text-ink-soft">ước tính</span>
                </p>
              )}
              {canSwapRows && support.length === 0 && (
              <div className="col-span-2 col-start-2 mt-2">
                <TeamSwap
                  incidentId={a.incident_id}
                  options={options}
                  value={chosenId}
                  chosenTeam={chosenTeam}
                  onChange={(teamId) => setSwap(a.incident_id, teamId)}
                  stale={stale}
                />
                {!changed && stop && (
                  <p className="mt-0.5 text-xs text-ink-soft">
                    Điểm {stop.n}/{stop.of} của đội này
                  </p>
                )}
                {changed && (
                  <p className="mt-1 flex flex-wrap items-center gap-x-2 text-xs text-ink-soft">
                    <span>Máy đề xuất: {teamDisplayName(team, a.team_id)}</span>
                    <button
                      type="button"
                      onClick={() => setSwap(a.incident_id, a.team_id)}
                      className="font-medium text-primary underline underline-offset-2"
                    >
                      Dùng lại đội đề xuất
                    </button>
                  </p>
                )}
              </div>
              )}
            </li>
          );
        })}
      </ul>

      <div className="tear mx-6 my-1" aria-hidden />

      <div className="space-y-3 px-6 pt-3 pb-5">
        <div className="flex items-start gap-2 text-xs text-ink-soft">
          <TriangleAlertIcon className="mt-0.5 size-3.5 shrink-0 text-review" aria-hidden />
          <div>
            Thời gian đi chỉ để tham khảo. Hỏi đội trước khi duyệt.
            {noDetour ? ` ${noDetour}` : travel?.floodIgnored && " Chưa tính đường ngập hay sạt lở lúc này."}
            {etaBasis && (
              <details className="mt-1">
                <summary className="cursor-pointer font-medium text-ink">Cách tính thời gian</summary>
                <span className="mt-1 block">{etaBasis}</span>
              </details>
            )}
          </div>
        </div>
        {travel && (
          <dl
            aria-label="Nguồn thời gian di chuyển theo phương tiện"
            className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2 pl-5.5 text-xs text-ink-soft"
            title={travel.raw}
          >
            {travel.lines.map((l) => (
              <div key={`${l.label}-${l.text}`} className="contents">
                <dt className="font-semibold text-ink">{l.label}</dt>
                <dd>{l.text}</dd>
              </div>
            ))}
          </dl>
        )}

        {floodNotes.length > 0 && (
          <ul aria-label="Lớp chặn đường" className="space-y-0.5 pl-5.5 text-xs font-medium text-ink">
            {floodNotes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        )}

        <PlanRouteKey plan={plan} routes={routes} on3d={on3d} />
        <UnassignedBlock plan={plan} incById={incById} panel={panel} onPanel={setPanel} />

        {canDecide(plan) && (
          <>
            {!panelOpen && (
              <>
                <Input
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  maxLength={300}
                  placeholder="Ghi chú của chỉ huy (tùy chọn)"
                  aria-label="Ghi chú của chỉ huy"
                  className="h-9"
                />
                <div className="flex items-center gap-2">
                  <Gate allowed={isChief} tip={roleTip}>
                    <Button
                      className="h-11 flex-1 rounded-control"
                      disabled={!isChief || decide.isPending || picked.size === 0 || locked}
                      onClick={askApprove}
                    >
                      {decide.isPending && <Loader2Icon className="animate-spin" aria-hidden />}
                      Phê duyệt {picked.size} lệnh
                    </Button>
                  </Gate>
                  <Gate allowed={isChief} tip={roleTip}>
                    <Button variant="outline" className="h-11 rounded-control" disabled={!isChief || decide.isPending} onClick={() => send([])}>
                      Từ chối
                    </Button>
                  </Gate>
                </div>
              </>
            )}
            {!isChief && (
              <p className="text-xs text-ink-soft">
                Bạn đang là {roleLabel(identity.role)}, không phê duyệt được.{" "}
                <button
                  type="button"
                  className="font-medium text-primary underline underline-offset-2 disabled:opacity-50"
                  disabled={decide.isPending || picked.size === 0 || outdated}
                  onClick={() => send([...picked])}
                >
                  Gửi thử để xem lá chắn chính sách
                </button>
              </p>
            )}
            {locked && (
              <p role="status" className="text-xs font-medium text-p1-ink">
                {outdated
                  ? "Chưa phê duyệt được: phương án vừa đổi, xem lại phần đã đổi ở đầu tờ lệnh."
                  : conflicts.size > 0
                    ? "Chưa phê duyệt được: có đội trùng giữa các lệnh được duyệt."
                    : "Chưa phê duyệt được: đội đã chọn không còn sẵn sàng."}
              </p>
            )}
            {/* Phương án đã đổi thì thông báo ở đầu tờ lệnh nói đủ, không lặp lại lỗi 409 ở đây. */}
            {!outdated && <ErrorNotice error={decide.error} />}
          </>
        )}
      </div>
    </article>
    {confirm && confirmLive && (
      <ConfirmDialog
        open
        onOpenChange={(next) => !next && setConfirm(null)}
        title={confirm.copy.title}
        confirmLabel={confirm.copy.confirmLabel}
        tone={confirm.copy.destructive ? "destructive" : "default"}
        owner={confirm.copy.owner}
        entered={confirm.copy.entered}
        onConfirm={async () => {
          if (!snapshotValid(confirm.snap)) {
            setConfirm(null);
            return;
          }
          await sendConfirmed(confirm.snap);
        }}
      >
        <p>{confirm.copy.consequence}</p>
      </ConfirmDialog>
    )}
    </>
  );
}

/** Con dấu "ĐÃ DUYỆT": khoảnh khắc chuyển động duy nhất của màn Điều động. */
function ApprovedStamp({ count }: { count: number }) {
  return (
    <div className="pointer-events-none fixed inset-0 z-50 grid place-items-center" role="status" aria-live="polite">
      <div className="grid size-56 animate-[stamp-in_520ms_cubic-bezier(0.23,1,0.32,1)_both] place-items-center rounded-full border-[5px] border-double border-p1 text-center text-p1 opacity-90 mix-blend-screen">
        <div>
          <p className="font-display text-[2rem] leading-none tracking-wide">ĐÃ DUYỆT</p>
          <p className="mt-2 font-mono text-xs">{count} lệnh · chỉ huy ký</p>
        </div>
      </div>
    </div>
  );
}

/** Dải đội ở đáy màn: mỗi đội một chấm trạng thái, ô vuông là ký hiệu đội như trên bản đồ. */
function TeamStrip({ teams, incidents }: { teams: Team[]; incidents: IncidentView[] }) {
  return (
    <section aria-label="Lực lượng" className="flex items-center gap-1 overflow-x-auto border-t border-rule px-3 py-2">
      <span className="shrink-0 px-2 text-xs text-ink-soft">Đội</span>
      {teams.map((t) => {
        // F14 T027: đội hỗ trợ cũng đang có việc
        const task = incidents.find(
          (i) =>
            (i.assigned_team_id === t.team_id || i.support_team_ids?.includes(t.team_id)) &&
            ["ASSIGNED", "EN_ROUTE"].includes(i.state),
        );
        return (
          <Tooltip key={t.team_id}>
            <TooltipTrigger asChild>
              <span
                tabIndex={0}
                className="flex shrink-0 items-center gap-2 rounded-control px-2.5 py-1.5 text-xs whitespace-nowrap hover:bg-secondary"
              >
                <span className="size-2 border border-ink/70 bg-ink/80" aria-hidden />
                {shortTeam(t.name)}
                <span
                  className={cn(
                    "size-1.5 rounded-full",
                    t.status === "san_sang" ? "bg-ok" : t.status === "dang_lam_nhiem_vu" ? "bg-primary" : "bg-rule-strong",
                  )}
                  aria-hidden
                />
                <span className="sr-only">{TEAM_STATUS_VI[t.status]}</span>
              </span>
            </TooltipTrigger>
            <TooltipContent>
              {t.name} · {TEAM_MODE_VI[t.mode]}, chở {t.capacity} người · {TEAM_STATUS_VI[t.status]}
              {task ? ` · ${task.ticket_code}` : ""}
            </TooltipContent>
          </Tooltip>
        );
      })}
    </section>
  );
}

/** Tên đội ngắn cho dải đội: bỏ phần "(TỔNG HỢP)" và cụm mô tả dài. */
function shortTeam(name: string): string {
  return name
    .replace(/\s*\(TỔNG HỢP\)/i, "")
    .replace(/^(Đội|Nhóm|Tổ)\s+/i, "")
    .replace(/mô phỏng.*$/i, "")
    .replace(/tình nguyện\s*/i, "")
    .trim();
}

/** Lịch sử phương án: danh sách gọn, phương án không có lệnh mở được chi tiết. */
function HistoryCard({
  history,
  incById,
  priorityOf,
  latestEmptyId,
}: {
  history: DispatchPlan[];
  incById: Map<string, IncidentView>;
  priorityOf: (id: string) => Priority | null | undefined;
  latestEmptyId: string | null;
}) {
  if (history.length === 0) return null;
  // Thu gọn sẵn (H-06); mở sẵn khi lần đề xuất gần nhất không có lệnh, để thấy ngay vì sao.
  return (
    <details aria-labelledby="hist" className="group border-t border-rule" open={latestEmptyId != null}>
      <summary className="flex cursor-pointer list-none items-center gap-2 px-5 py-3 hover:bg-secondary [&::-webkit-details-marker]:hidden">
        <h2 id="hist" className="text-ui-sm font-semibold">
          Lịch sử phương án <span className="font-normal text-ink-soft tabular">{history.length}</span>
        </h2>
        <ChevronDownIcon className="ml-auto size-4 text-ink-soft transition-transform group-open:rotate-180" aria-hidden />
      </summary>
      <ul className="divide-y divide-rule px-4 pb-2">
        {history.map((p) => {
          const status = planStatus(p);
          const label = planStatusVi(p);
          return (
            <li key={p.plan_id} className="px-1 py-2 text-ui-sm">
              <div className="flex items-center gap-2">
                <time className="font-mono text-xs text-ink-soft tabular">{fmtDateTime(p.created_at)}</time>
                <span className="ml-auto">
                  <Chip tone={label.tone}>{label.text}</Chip>
                </span>
              </div>
              <p className="mt-0.5 text-xs text-ink-soft">
                {p.assignments.length} lệnh
                {status !== "KHONG_CO_LENH" && p.approver_id && (
                  <>
                    {" · "}
                    <span className="font-mono">{p.approver_id}</span>
                  </>
                )}
              </p>
              {status === "KHONG_CO_LENH" && (
                <NoOrderDetail plan={p} incById={incById} priorityOf={priorityOf} open={p.plan_id === latestEmptyId} />
              )}
            </li>
          );
        })}
      </ul>
    </details>
  );
}

/** Chi tiết một phương án không có lệnh trong lịch sử: sự vụ chưa có đội và cảnh báo P1, không có nút quyết. */
function NoOrderDetail({
  plan,
  incById,
  priorityOf,
  open,
}: {
  plan: DispatchPlan;
  incById: Map<string, IncidentView>;
  priorityOf: (id: string) => Priority | null | undefined;
  open: boolean;
}) {
  const summary = noOrderSummaryVi(plan, priorityOf);
  const held = plan.held_for_review ?? [];
  if (plan.unassigned.length === 0 && held.length === 0) {
    return <p className="text-xs text-ink-soft">{summary}.</p>;
  }
  return (
    <details open={open} className="text-xs">
      <summary className="cursor-pointer text-ink-soft select-none hover:text-ink">{summary}</summary>
      <UnassignedBlock plan={plan} incById={incById} className="mt-1.5" />
    </details>
  );
}

/** Sự vụ chưa có đội phù hợp và lời cảnh báo P1 của một phương án (cả phương án chờ duyệt lẫn không có lệnh). */
type PanelState = { id: string; kind: "escalate" | "handover" };

function UnassignedBlock({
  plan,
  incById,
  className,
  panel,
  onPanel,
}: {
  plan: DispatchPlan;
  incById: Map<string, IncidentView>;
  className?: string;
  panel?: PanelState | null;
  onPanel?: (p: PanelState | null) => void;
}) {
  const alerts = planP1Alerts(plan, (id) => incById.get(id));
  if (plan.unassigned.length === 0 && alerts.length === 0) return null;
  return (
    <div className={cn("space-y-2", className)}>
      {plan.unassigned.length > 0 && (
        <section className="rounded-control border border-p1/30 bg-p1-soft/60 px-3 py-2">
          <h3 className="text-ui-sm font-semibold text-p1-ink">
            Chưa có đội phù hợp: {plan.unassigned.length} sự vụ
          </h3>
          <p className="text-xs text-ink-soft">
            Sự vụ vẫn ở hàng chờ và được xét lại ở lần đề xuất sau; trạng thái hiện tại ghi cạnh từng mã.
          </p>
          <IncidentChips ids={plan.unassigned} incById={incById} reasonOf={(id) => unassignedReasonVi(plan, id)} />
          <UnassignedActions ids={plan.unassigned} incById={incById} panel={panel} onPanel={onPanel} />
        </section>
      )}
      {alerts.map((a) => (
        <section key={a.kind} className="rounded-control border border-p1/50 bg-p1-soft px-3 py-2 text-p1-ink">
          <h3 className="flex items-start gap-1.5 text-ui-sm font-semibold">
            <TriangleAlertIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />
            <span>
              Cảnh báo {a.title}:{" "}
              <span className="font-mono">{a.incidentIds.map((id) => incById.get(id)?.ticket_code ?? id).join(", ")}</span>
            </span>
          </h3>
          <p className="text-xs">{a.text}</p>
          {/* P1 chờ xem lại không nằm trong danh sách chưa có đội ở trên: cho mở thẳng từ đây. */}
          {a.kind === "P1_CHO_DUYET" && <IncidentChips ids={a.incidentIds} incById={incById} />}
        </section>
      ))}
    </div>
  );
}

function IncidentChips({
  ids,
  incById,
  reasonOf,
}: {
  ids: readonly string[];
  incById: Map<string, IncidentView>;
  /** Lý do chưa có đội (F14 T014); không có thì không hiện. */
  reasonOf?: (incidentId: string) => string | null;
}) {
  return (
    <ul className="mt-1.5 flex flex-wrap gap-1.5">
      {ids.map((id) => {
        const inc = incById.get(id);
        const reason = reasonOf?.(id);
        return (
          <li key={id}>
            <Link
              href={`/?id=${encodeURIComponent(id)}`}
              className="inline-flex items-center gap-1.5 rounded-control border border-rule bg-panel px-1.5 py-0.5 text-xs text-ink hover:bg-secondary"
            >
              <PriorityBadge priority={inc?.priority ?? null} focusable={false} />
              <span className="font-mono">{inc?.ticket_code ?? id}</span>
              {inc && <span className="text-ink-soft">{STATE_VI[inc.state]}</span>}
              {reason && <span className="text-ink-soft">· {reason}</span>}
            </Link>
          </li>
        );
      })}
    </ul>
  );
}

/**
 * Hai lối đi cho sự vụ chưa có đội phù hợp (F14 T040, US6): người chỉ huy "Chuyển lên cấp trên" (có lý do, qua
 * `useEscalateIncident`), cán bộ trực xã hoặc người chỉ huy mở thẻ chuyển giao 113/114/115 (`HandoffCard`). Hệ thống
 * không tự chuyển: người phải bấm. Chỉ hiện khi trạng thái sự vụ cho phép và vai có quyền (`ESCALATION_ROLES`,
 * `HANDOVER_ROLES` của máy chủ).
 */
function UnassignedActions({
  ids,
  incById,
  panel,
  onPanel,
}: {
  ids: readonly string[];
  incById: Map<string, IncidentView>;
  /** Mở bảng do tờ lệnh giữ (để ẩn hàng nút duyệt); bỏ trống thì tự giữ ở lịch sử phương án. */
  panel?: PanelState | null;
  onPanel?: (p: PanelState | null) => void;
}) {
  const identity = useIdentity();
  const canEscalate = ESCALATION_ROLES.includes(identity.role);
  const canHandover = HANDOVER_ROLES.includes(identity.role);
  const [local, setLocal] = useState<PanelState | null>(null);
  const open = panel !== undefined ? panel : local;
  const setOpen = (p: PanelState | null) => (onPanel ? onPanel(p) : setLocal(p));
  if (!canEscalate && !canHandover) return null;
  const rows = ids.filter((id) => {
    const inc = incById.get(id);
    if (!inc) return false;
    const closed = CLOSED_STATES.includes(inc.state);
    return (canEscalate && inc.state === "TRIAGED") || (canHandover && !closed);
  });
  if (rows.length === 0) return null;
  return (
    <ul aria-label="Leo thang và chuyển giao sự vụ chưa có đội" className="mt-2 space-y-2">
      {rows.map((id) => {
        const inc = incById.get(id);
        const ticket = inc?.ticket_code ?? id;
        const mayEscalate = canEscalate && inc?.state === "TRIAGED";
        const mayHandover = canHandover && inc != null && !CLOSED_STATES.includes(inc.state);
        const isHere = (kind: "escalate" | "handover") => open?.id === id && open.kind === kind;
        const toggle = (kind: "escalate" | "handover") => setOpen(isHere(kind) ? null : { id, kind });
        return (
          <li key={id} className="border-t border-rule/70 pt-2 first:border-t-0 first:pt-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs font-semibold">{ticket}</span>
              {inc && <span className="text-xs text-ink-soft">{STATE_VI[inc.state]}</span>}
              <span className="ml-auto flex flex-wrap items-center gap-2">
                {mayEscalate && !isHere("escalate") && (
                  <button type="button" className={cn(QUIET, "px-3 text-ui-sm")} onClick={() => toggle("escalate")}>
                    Chuyển lên cấp trên
                  </button>
                )}
                {mayHandover && !isHere("handover") && (
                  <button type="button" className={cn(QUIET, "px-3 text-ui-sm")} onClick={() => toggle("handover")}>
                    Chuyển giao 113/114/115
                  </button>
                )}
              </span>
            </div>
            {isHere("escalate") && <EscalateForm id={id} ticket={ticket} done={() => setOpen(null)} />}
            {isHere("handover") && (
              <div className="mt-2">
                <HandoffCard id={id} done={() => setOpen(null)} />
                <div className="mt-2 flex justify-end">
                  <button type="button" className={cn(QUIET, "px-3 text-ui-sm")} onClick={() => setOpen(null)}>
                    Đóng thẻ chuyển giao
                  </button>
                </div>
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}

/** Ô lý do bắt buộc rồi gửi đề nghị cấp trên hỗ trợ (TRIAGED → ESCALATED, chỉ người chỉ huy). */
function EscalateForm({ id, ticket, done }: { id: string; ticket: string; done: () => void }) {
  const m = useEscalateIncident();
  const [reason, setReason] = useState("");
  const valid = reason.trim().length >= 3;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!valid || m.isPending) return;
    send(
      m,
      { id, reason: reason.trim() },
      {
        confirm: () =>
          toast.success("Đã chuyển lên cấp trên", { description: `Sự vụ ${ticket} đang chờ cấp trên hỗ trợ.` }),
        close: done,
      },
    );
  };
  return (
    <form onSubmit={submit} className="mt-2 space-y-2">
      <ReasonField
        id={`esc-reason-${id}`}
        label="Lý do chuyển lên cấp trên (bắt buộc)"
        value={reason}
        onChange={setReason}
      />
      <div className="flex justify-end gap-2">
        <button type="button" className={cn(QUIET, "px-3 text-ui-sm")} onClick={done}>
          Quay lại
        </button>
        <Submit pending={m.isPending} disabled={!valid}>
          Chuyển lên cấp trên
        </Submit>
      </div>
      <ErrorNotice error={m.error} />
    </form>
  );
}

function Gate({ allowed, tip, children }: { allowed: boolean; tip: string; children: React.ReactNode }) {
  if (allowed) return <>{children}</>;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span tabIndex={0} className="inline-flex rounded-control">
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent>{tip}</TooltipContent>
    </Tooltip>
  );
}

/** Chữ đầu viết thường, cho câu tóm tắt đứng sau dấu hai chấm. */
function lowerFirst(s: string): string {
  return s.charAt(0).toLocaleLowerCase("vi") + s.slice(1);
}
