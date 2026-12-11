"use client";

import { cn } from "cn";
import { Loader2Icon, RouteIcon, ShieldCheckIcon, TriangleAlertIcon } from "lucide-react";
import Link from "next/link";
import { Fragment, useMemo, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useDecidePlan, useIncidents, usePlans, useProposeDispatch, useTeams } from "@/lib/api/queries";
import type { DispatchPlan, IncidentView, Priority, Team } from "@/lib/api/types";
import { fmtDateTime, fmtNum } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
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
  unassignedReasonVi,
} from "@/lib/plans";
import { SKILL_VI, STATE_VI, TEAM_MODE_VI, TEAM_STATUS_VI, etaBasisVi, stopOrder } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { Chip, PriorityBadge } from "./marks";

/** Điều động (F14): solver đề xuất, chỉ người chỉ huy phê duyệt từng lệnh (I1). */
export function DispatchView() {
  const plans = usePlans();
  const incidents = useIncidents();
  const teams = useTeams();
  const propose = useProposeDispatch();

  const incById = useMemo(() => new Map((incidents.data ?? []).map((i) => [i.incident_id, i])), [incidents.data]);
  const teamById = useMemo(() => new Map((teams.data ?? []).map((t) => [t.team_id, t])), [teams.data]);
  const priorityOf = (id: string) => incById.get(id)?.priority;
  // Phương án không có lệnh (C7) vào lịch sử, không bao giờ nằm trong danh sách chờ duyệt. Lần đề xuất gần nhất mà
  // không có lệnh thì mở sẵn chi tiết và được nêu ở khối "không có phương án chờ duyệt".
  const { pending, history, latest } = useMemo(() => splitPlans(plans.data ?? []), [plans.data]);
  const latestEmpty = latest && planStatus(latest) === "KHONG_CO_LENH" ? latest : null;

  const ready = (incidents.data ?? []).filter((i) => i.state === "TRIAGED");
  const readyBy = (p: string) => ready.filter((i) => i.priority === p).length;
  const freeTeams = (teams.data ?? []).filter((t) => t.status === "san_sang").length;

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto grid max-w-[90rem] gap-6 px-5 py-5 xl:grid-cols-[minmax(0,1fr)_24rem]">
        <div className="min-w-0 space-y-5">
          <header className="flex flex-wrap items-end justify-between gap-3 border-b border-rule pb-4">
            <div>
              <h1 className="text-lg font-semibold">Điều động</h1>
              <p className="mt-0.5 max-w-[70ch] text-[0.8125rem] text-ink-soft">
                Solver đề xuất phân công cho các sự vụ đã xếp mức. Phương án chỉ là đề xuất cho tới khi người chỉ huy phê
                duyệt từng lệnh; lệnh không được chọn quay về hàng chờ.
              </p>
            </div>
            <div className="flex items-center gap-4">
              <dl className="grid grid-cols-[auto_auto] gap-x-2 gap-y-0.5 text-xs text-ink-soft tabular">
                <dt>Đã xếp mức, chờ đội</dt>
                <dd>
                  <strong className="text-ink">{ready.length}</strong> (P1 {readyBy("P1")} · P2 {readyBy("P2")} · P3 {readyBy("P3")})
                </dd>
                <dt>Đội sẵn sàng</dt>
                <dd>
                  <strong className="text-ink">{freeTeams}</strong>/{teams.data?.length ?? 0}
                </dd>
              </dl>
              <Button
                onClick={() =>
                  propose.mutate(undefined, {
                    onSuccess: (p) =>
                      p.assignments.length === 0
                        ? toast.warning("Phương án không có lệnh nào", {
                            description: `${noOrderSummaryVi(p, priorityOf)}. Chi tiết ở “Lịch sử phương án”.`,
                          })
                        : toast.success("Đã có phương án đề xuất", {
                            description: `${p.assignments.length} lệnh, ${p.unassigned.length} sự vụ chưa có đội phù hợp.`,
                          }),
                  })
                }
                disabled={propose.isPending}
              >
                {propose.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <RouteIcon aria-hidden />}
                Đề xuất phương án
              </Button>
            </div>
          </header>
          <ErrorNotice error={propose.error} />

          {plans.isPending && <div className="h-40 animate-pulse rounded-md bg-secondary" />}
          {!plans.isPending && pending.length === 0 && (
            <div className="rounded-md border border-dashed border-rule-strong/70 px-4 py-6 text-[0.8125rem] text-ink-soft">
              <p className="font-medium text-ink">Không có phương án nào đang chờ duyệt.</p>
              <p className="mt-1 max-w-[70ch]">
                Bấm “Đề xuất phương án” để solver phân công các sự vụ P1, P2 đã xếp mức cho đội đang sẵn sàng. Sự vụ thiếu
                vị trí dùng được hoặc đang chờ duyệt mức sẽ chưa vào phương án.
              </p>
              {latestEmpty && (
                <p className="mt-1 max-w-[70ch]">
                  Lần đề xuất gần nhất (<time className="tabular">{fmtDateTime(latestEmpty.created_at)}</time>) không có
                  lệnh: {lowerFirst(noOrderSummaryVi(latestEmpty, priorityOf))}. Chi tiết ở “Lịch sử phương án” bên dưới.
                </p>
              )}
            </div>
          )}
          {pending.map((p) => (
            <PlanCard key={p.plan_id} plan={p} incById={incById} teamById={teamById} />
          ))}

          {history.length > 0 && (
            <section aria-labelledby="hist">
              <h2 id="hist" className="mb-2 text-[0.9375rem] font-semibold">
                Lịch sử phương án <span className="font-normal text-ink-soft tabular">{history.length}</span>
              </h2>
              <div className="overflow-x-auto rounded-md border border-rule bg-panel">
                <table className="w-full text-[0.8125rem]">
                  <thead className="bg-secondary text-left text-xs text-ink-soft">
                    <tr>
                      <th className="px-3 py-1.5 font-medium">Phương án</th>
                      <th className="px-3 py-1.5 font-medium">Tạo lúc</th>
                      <th className="px-3 py-1.5 font-medium">Kết quả</th>
                      <th className="px-3 py-1.5 font-medium">Số lệnh</th>
                      <th className="px-3 py-1.5 font-medium">Người quyết</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((p) => {
                      const status = planStatus(p);
                      const label = planStatusVi(p);
                      return (
                        <Fragment key={p.plan_id}>
                          <tr className="border-t border-rule first:border-t-0">
                            <td className="px-3 py-1.5 font-mono text-xs">{p.plan_id}</td>
                            <td className="px-3 py-1.5 tabular">{fmtDateTime(p.created_at)}</td>
                            <td className="px-3 py-1.5">
                              <Chip tone={label.tone}>{label.text}</Chip>
                            </td>
                            <td className="px-3 py-1.5 tabular">{p.assignments.length}</td>
                            <td className="px-3 py-1.5 text-xs">
                              {status === "KHONG_CO_LENH" ? (
                                <span className="text-ink-soft">không cần duyệt</span>
                              ) : (
                                <span className="font-mono">{p.approver_id ?? "—"}</span>
                              )}
                            </td>
                          </tr>
                          {status === "KHONG_CO_LENH" && (
                            <tr>
                              <td colSpan={5} className="px-3 pt-0 pb-2">
                                <NoOrderDetail
                                  plan={p}
                                  incById={incById}
                                  priorityOf={priorityOf}
                                  open={p.plan_id === latestEmpty?.plan_id}
                                />
                              </td>
                            </tr>
                          )}
                        </Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </div>

        <TeamsPanel teams={teams.data ?? []} loading={teams.isPending} incidents={incidents.data ?? []} />
      </div>
    </div>
  );
}

function PlanCard({
  plan,
  incById,
  teamById,
}: {
  plan: DispatchPlan;
  incById: Map<string, IncidentView>;
  teamById: Map<string, Team>;
}) {
  const identity = useIdentity();
  const decide = useDecidePlan();
  const [checked, setChecked] = useState<Set<string>>(() => new Set(plan.assignments.map((a) => a.incident_id)));
  const [note, setNote] = useState("");
  const isChief = identity.role === "chi_huy";
  const hasOrders = plan.assignments.length > 0;
  const etaBasis = etaBasisVi(plan.closures_snapshot);
  const stops = stopOrder(plan.assignments);

  // Báo theo lời hứa của lần gửi: `plan.decided` có thể gỡ thẻ này trước khi có phản hồi (xem `sendDecision`).
  const send = (approve: string[]) =>
    void sendDecision(decide.mutateAsync, { planId: plan.plan_id, body: { approve, note: note.trim() } }, (p) => {
      const { title, description } = decisionToastVi(p, approve.length);
      toast.success(title, { description });
    });

  const roleTip = "Chỉ người chỉ huy được phê duyệt điều động (bất biến I1). Đổi vai trò demo ở thanh trên.";

  return (
    <article className="rounded-md border border-rule-strong/60 bg-panel" aria-labelledby={`plan-${plan.plan_id}`}>
      <header className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-rule px-4 py-3">
        <h2 id={`plan-${plan.plan_id}`} className="text-[0.9375rem] font-semibold">
          Phương án <span className="font-mono text-[0.8125rem]">{plan.plan_id}</span>
        </h2>
        <Chip tone={planStatusVi(plan).tone}>{planStatusVi(plan).text}</Chip>
        <span className="ml-auto text-xs text-ink-soft">
          Lập lúc <time className="tabular">{fmtDateTime(plan.created_at)}</time> · solver{" "}
          <span className="font-mono text-ink">{plan.solver}</span>{" "}
          <span className="font-mono">{plan.solver_version}</span>
          {plan.solver === "greedy" && " (phương án dự phòng)"}
        </span>
      </header>

      <div className="space-y-4 px-4 py-3">
        <p
          className="flex items-start gap-2 rounded-sm border border-review bg-review-soft px-3 py-2 text-[0.8125rem] text-review-ink"
          title={`Mã cách tính lưu trong phương án: ${plan.closures_snapshot}`}
        >
          <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
          <span>
            <strong>Thời gian tới nơi (ETA) chỉ để tham khảo.</strong>{" "}
            {etaBasis ?? (
              <>
                Cách tính: <span className="font-mono text-xs">{plan.closures_snapshot}</span>.
              </>
            )}{" "}
            Kiểm tra với đội trước khi duyệt.
          </span>
        </p>

        {hasOrders && (
          <div className="overflow-x-auto">
            <table className="w-full text-[0.8125rem]">
              <caption className="sr-only">Các lệnh phân công đề xuất</caption>
              <thead className="text-left text-xs text-ink-soft">
                <tr className="border-b border-rule">
                  <th className="w-8 py-1.5">
                    <Checkbox
                      aria-label="Chọn tất cả lệnh"
                      checked={checked.size === plan.assignments.length ? true : checked.size === 0 ? false : "indeterminate"}
                      onCheckedChange={(v) =>
                        setChecked(v === true ? new Set(plan.assignments.map((a) => a.incident_id)) : new Set())
                      }
                    />
                  </th>
                  <th className="py-1.5 pr-3 font-medium">Sự vụ</th>
                  <th className="py-1.5 pr-3 font-medium">Đội đề xuất</th>
                  <th className="py-1.5 pr-3 font-medium">Phương tiện</th>
                  <th className="py-1.5 pr-3 text-right font-medium">ETA ước tính</th>
                  <th className="py-1.5 text-right font-medium">U</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-rule">
                {plan.assignments.map((a) => {
                  const inc = incById.get(a.incident_id);
                  const team = teamById.get(a.team_id);
                  const on = checked.has(a.incident_id);
                  const capWarn = capacityWarningVi(a);
                  return (
                    <tr key={a.incident_id} className={cn(on && "bg-select/50")}>
                      <td className="py-1.5">
                        <Checkbox
                          aria-label={`Duyệt lệnh cho ${inc?.ticket_code ?? a.incident_id}`}
                          checked={on}
                          onCheckedChange={(v) =>
                            setChecked((prev) => {
                              const next = new Set(prev);
                              if (v === true) next.add(a.incident_id);
                              else next.delete(a.incident_id);
                              return next;
                            })
                          }
                        />
                      </td>
                      <td className="py-1.5 pr-3">
                        <span className="flex items-center gap-2">
                          <PriorityBadge priority={inc?.priority ?? null} />
                          <Link href={`/?id=${encodeURIComponent(a.incident_id)}`} className="font-mono font-semibold underline-offset-2 hover:underline">
                            {inc?.ticket_code ?? a.incident_id}
                          </Link>
                          <span className="truncate text-ink-soft">{inc?.location.commune ?? ""}</span>
                        </span>
                        {inc && inc.state !== "PROPOSED" && (
                          <span className="text-xs text-review-ink">Trạng thái hiện tại: {STATE_VI[inc.state]}</span>
                        )}
                      </td>
                      <td className="py-1.5 pr-3">
                        {team?.name ?? a.team_id}
                        {capWarn && (
                          <span className="flex items-start gap-1 text-xs font-medium text-ink">
                            <TriangleAlertIcon className="mt-0.5 size-3 shrink-0" aria-hidden />
                            Vượt sức chứa: {capWarn}
                          </span>
                        )}
                      </td>
                      <td className="py-1.5 pr-3">{TEAM_MODE_VI[a.mode] ?? a.mode}</td>
                      <td className="py-1.5 pr-3 text-right tabular">
                        khoảng {Math.round(a.eta_minutes)} phút
                        {stops.has(a.incident_id) && (
                          <span className="block text-xs text-ink-soft">
                            điểm {stops.get(a.incident_id)!.n}/{stops.get(a.incident_id)!.of} của đội
                          </span>
                        )}
                      </td>
                      <td className="py-1.5 text-right tabular">{inc?.urgency != null ? fmtNum(inc.urgency, 0) : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        <UnassignedBlock plan={plan} incById={incById} />

        {canDecide(plan) && (
          <div className="space-y-2 border-t border-rule pt-3">
            <div className="flex flex-wrap items-center gap-2">
              <Input
                value={note}
                onChange={(e) => setNote(e.target.value)}
                maxLength={300}
                placeholder="Ghi chú của chỉ huy (tùy chọn)"
                aria-label="Ghi chú của chỉ huy"
                className="h-8 max-w-sm flex-1"
              />
              <div className="ml-auto flex items-center gap-2">
                <Gate allowed={isChief} tip={roleTip}>
                  <Button variant="outline" disabled={!isChief || decide.isPending} onClick={() => send([])}>
                    Từ chối cả phương án
                  </Button>
                </Gate>
                <Gate allowed={isChief} tip={roleTip}>
                  <Button disabled={!isChief || decide.isPending || checked.size === 0} onClick={() => send([...checked])}>
                    {decide.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <ShieldCheckIcon aria-hidden />}
                    Phê duyệt {checked.size} lệnh
                  </Button>
                </Gate>
              </div>
            </div>
            {!isChief && (
              <p className="flex flex-wrap items-center gap-x-2 text-xs text-ink-soft">
                Bạn đang là {roleLabel(identity.role)}: không phê duyệt được. Backend vẫn là nơi quyết quyền:
                <button
                  type="button"
                  className="font-medium text-primary underline underline-offset-2 disabled:opacity-50"
                  disabled={decide.isPending || checked.size === 0}
                  onClick={() => send([...checked])}
                >
                  gửi thử với vai trò hiện tại để xem lá chắn chính sách
                </button>
              </p>
            )}
            <ErrorNotice error={decide.error} />
          </div>
        )}
      </div>
    </article>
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
function UnassignedBlock({
  plan,
  incById,
  className,
}: {
  plan: DispatchPlan;
  incById: Map<string, IncidentView>;
  className?: string;
}) {
  const alerts = planP1Alerts(plan, (id) => incById.get(id));
  if (plan.unassigned.length === 0 && alerts.length === 0) return null;
  return (
    <div className={cn("space-y-2", className)}>
      {plan.unassigned.length > 0 && (
        <section className="rounded-sm border border-p1/30 bg-p1-soft/60 px-3 py-2">
          <h3 className="text-[0.8125rem] font-semibold text-p1-ink">
            Chưa có đội phù hợp: {plan.unassigned.length} sự vụ
          </h3>
          <p className="text-xs text-ink-soft">
            Sự vụ vẫn ở hàng chờ và được xét lại ở lần đề xuất sau; trạng thái hiện tại ghi cạnh từng mã.
          </p>
          <IncidentChips ids={plan.unassigned} incById={incById} reasonOf={(id) => unassignedReasonVi(plan, id)} />
        </section>
      )}
      {alerts.map((a) => (
        <section key={a.kind} className="rounded-sm border border-p1/50 bg-p1-soft px-3 py-2 text-p1-ink">
          <h3 className="flex items-start gap-1.5 text-[0.8125rem] font-semibold">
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
              className="inline-flex items-center gap-1.5 rounded-sm border border-rule bg-panel px-1.5 py-0.5 text-xs text-ink hover:bg-secondary"
            >
              <PriorityBadge priority={inc?.priority ?? null} />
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

function Gate({ allowed, tip, children }: { allowed: boolean; tip: string; children: React.ReactNode }) {
  if (allowed) return <>{children}</>;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span tabIndex={0} className="inline-flex rounded-md">
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent>{tip}</TooltipContent>
    </Tooltip>
  );
}

function TeamsPanel({ teams, loading, incidents }: { teams: Team[]; loading: boolean; incidents: IncidentView[] }) {
  return (
    <aside aria-labelledby="teams-title" className="xl:sticky xl:top-5 xl:self-start">
      <h2 id="teams-title" className="mb-2 text-[0.9375rem] font-semibold">
        Lực lượng <span className="font-normal text-ink-soft tabular">{teams.length}</span>
      </h2>
      {loading && <div className="h-40 animate-pulse rounded-md bg-secondary" />}
      <ul className="divide-y divide-rule rounded-md border border-rule bg-panel">
        {teams.map((t) => {
          const task = incidents.find((i) => i.assigned_team_id === t.team_id && ["ASSIGNED", "EN_ROUTE"].includes(i.state));
          return (
            <li key={t.team_id} className="px-3 py-2 text-[0.8125rem]">
              <div className="flex items-start gap-2">
                <span
                  className={cn(
                    "mt-1 inline-block size-2.5 shrink-0",
                    t.status === "san_sang" ? "bg-ok" : t.status === "dang_lam_nhiem_vu" ? "bg-primary" : "bg-rule-strong",
                  )}
                  aria-hidden
                />
                <div className="min-w-0 flex-1">
                  <p className="font-medium">{t.name}</p>
                  <p className="text-xs text-ink-soft">
                    {TEAM_MODE_VI[t.mode]} · chở {t.capacity} người · {TEAM_STATUS_VI[t.status]}
                    {task && (
                      <>
                        {" · "}
                        <Link href={`/?id=${encodeURIComponent(task.incident_id)}`} className="font-mono text-ink underline-offset-2 hover:underline">
                          {task.ticket_code}
                        </Link>
                      </>
                    )}
                  </p>
                  {t.skills.length > 0 && (
                    <p className="text-xs text-ink-soft">{t.skills.map((s) => SKILL_VI[s] ?? s.replaceAll("_", " ")).join(", ")}</p>
                  )}
                </div>
                {t.synthetic && <Chip tone="quiet">tổng hợp</Chip>}
              </div>
            </li>
          );
        })}
      </ul>
      <p className="mt-2 text-xs text-ink-soft">Đội và tọa độ căn cứ là dữ liệu tổng hợp cho demo, không đại diện đơn vị thật.</p>
    </aside>
  );
}

/** Chữ đầu viết thường, cho câu tóm tắt đứng sau dấu hai chấm. */
function lowerFirst(s: string): string {
  return s.charAt(0).toLocaleLowerCase("vi") + s.slice(1);
}
