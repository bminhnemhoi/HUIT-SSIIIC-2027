"use client";

import { cn } from "cn";
import { Loader2Icon, RouteIcon, ShieldCheckIcon, TriangleAlertIcon } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useDecidePlan, useIncidents, usePlans, useProposeDispatch, useTeams } from "@/lib/api/queries";
import type { DispatchPlan, IncidentView, Team } from "@/lib/api/types";
import { fmtDateTime, fmtNum } from "@/lib/format";
import { roleLabel, useIdentity } from "@/lib/identity";
import { describeTravelSource } from "@/lib/travel-source";
import { SKILL_VI, STATE_VI, TEAM_MODE_VI, TEAM_STATUS_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { Chip, PriorityBadge } from "./marks";

const PLAN_STATUS: Record<DispatchPlan["status"], { text: string; tone: "warn" | "ok" | "quiet" }> = {
  DE_XUAT: { text: "Đề xuất, chờ chỉ huy duyệt", tone: "warn" },
  DA_DUYET: { text: "Đã duyệt", tone: "ok" },
  TU_CHOI: { text: "Đã từ chối", tone: "quiet" },
};

/** Điều động (F14): solver đề xuất, chỉ người chỉ huy phê duyệt từng lệnh (I1). */
export function DispatchView() {
  const plans = usePlans();
  const incidents = useIncidents();
  const teams = useTeams();
  const propose = useProposeDispatch();

  const incById = useMemo(() => new Map((incidents.data ?? []).map((i) => [i.incident_id, i])), [incidents.data]);
  const teamById = useMemo(() => new Map((teams.data ?? []).map((t) => [t.team_id, t])), [teams.data]);
  const sorted = useMemo(
    () => [...(plans.data ?? [])].sort((a, b) => b.created_at.localeCompare(a.created_at)),
    [plans.data],
  );
  const pending = sorted.filter((p) => p.status === "DE_XUAT");
  const decided = sorted.filter((p) => p.status !== "DE_XUAT");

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
                      toast.success("Đã có phương án đề xuất", {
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
            </div>
          )}
          {pending.map((p) => (
            <PlanCard key={p.plan_id} plan={p} incById={incById} teamById={teamById} />
          ))}

          {decided.length > 0 && (
            <section aria-labelledby="hist">
              <h2 id="hist" className="mb-2 text-[0.9375rem] font-semibold">
                Phương án đã quyết <span className="font-normal text-ink-soft tabular">{decided.length}</span>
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
                  <tbody className="divide-y divide-rule">
                    {decided.map((p) => (
                      <tr key={p.plan_id}>
                        <td className="px-3 py-1.5 font-mono text-xs">{p.plan_id}</td>
                        <td className="px-3 py-1.5 tabular">{fmtDateTime(p.created_at)}</td>
                        <td className="px-3 py-1.5">
                          <Chip tone={PLAN_STATUS[p.status].tone}>{PLAN_STATUS[p.status].text}</Chip>
                        </td>
                        <td className="px-3 py-1.5 tabular">{p.assignments.length}</td>
                        <td className="px-3 py-1.5 font-mono text-xs">{p.approver_id ?? "—"}</td>
                      </tr>
                    ))}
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
  const travel = describeTravelSource(plan.closures_snapshot);
  // "theo đường bộ bình thường" chỉ đúng khi MỌI phương tiện lấy thời gian từ Goong; trộn lẫn thì nói chung chung.
  const modeLines = travel.lines.filter((l) => l.mode !== null);
  const routedModes = modeLines.filter((l) => l.routed).length;
  const etaBasis =
    routedModes === 0
      ? " theo khoảng cách"
      : routedModes === modeLines.length
        ? " theo đường bộ bình thường"
        : " (nguồn theo từng phương tiện bên dưới)";

  const send = (approve: string[]) =>
    decide.mutate(
      { planId: plan.plan_id, body: { approve, note: note.trim() } },
      {
        onSuccess: (p) =>
          p.status === "DA_DUYET"
            ? toast.success(`Đã phê duyệt ${approve.length} lệnh`, {
                description: "Sự vụ chuyển sang Đã giao đội; tin tự động cho người báo đã vào hộp thư đi.",
              })
            : toast.success("Đã từ chối phương án", { description: "Các sự vụ quay về hàng chờ điều động." }),
      },
    );

  const roleTip = "Chỉ người chỉ huy được phê duyệt điều động (bất biến I1). Đổi vai trò demo ở thanh trên.";

  return (
    <article className="rounded-md border border-rule-strong/60 bg-panel" aria-labelledby={`plan-${plan.plan_id}`}>
      <header className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-rule px-4 py-3">
        <h2 id={`plan-${plan.plan_id}`} className="text-[0.9375rem] font-semibold">
          Phương án <span className="font-mono text-[0.8125rem]">{plan.plan_id}</span>
        </h2>
        <Chip tone={PLAN_STATUS[plan.status].tone}>{PLAN_STATUS[plan.status].text}</Chip>
        <span className="ml-auto text-xs text-ink-soft">
          Lập lúc <time className="tabular">{fmtDateTime(plan.created_at)}</time> · solver{" "}
          <span className="font-mono text-ink">{plan.solver}</span>{" "}
          <span className="font-mono">{plan.solver_version}</span>
          {plan.solver === "greedy" && " (phương án dự phòng)"}
        </span>
      </header>

      <div className="space-y-4 px-4 py-3">
        <div className="flex items-start gap-2 rounded-sm border border-review bg-review-soft px-3 py-2 text-[0.8125rem] text-review-ink">
          <TriangleAlertIcon className="mt-0.5 size-4 shrink-0" aria-hidden />
          <div className="min-w-0 space-y-1">
            <p>
              Thời gian tới nơi (ETA) chỉ là <strong>ước tính</strong>
              {etaBasis}
              {travel.floodIgnored ? ", chưa tính đường ngập hay sạt lở lúc này" : ""}. Kiểm tra với đội trước khi duyệt.
            </p>
            <dl
              aria-label="Nguồn thời gian di chuyển theo phương tiện"
              className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-2 text-xs"
              title={travel.raw}
            >
              {travel.lines.map((l) => (
                <div key={`${l.label}-${l.text}`} className="contents">
                  <dt className="font-semibold">{l.label}</dt>
                  <dd className="text-ink">{l.text}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>

        {hasOrders ? (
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
                      <td className="py-1.5 pr-3">{team?.name ?? a.team_id}</td>
                      <td className="py-1.5 pr-3">{TEAM_MODE_VI[a.mode] ?? a.mode}</td>
                      <td className="py-1.5 pr-3 text-right tabular">khoảng {Math.round(a.eta_minutes)} phút</td>
                      <td className="py-1.5 text-right tabular">{inc?.urgency != null ? fmtNum(inc.urgency, 0) : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-[0.8125rem] text-ink-soft">Phương án không có lệnh nào để duyệt.</p>
        )}

        {plan.unassigned.length > 0 && (
          <section className="rounded-sm border border-p1/30 bg-p1-soft/60 px-3 py-2">
            <h3 className="text-[0.8125rem] font-semibold text-p1-ink">
              Chưa có đội phù hợp: {plan.unassigned.length} sự vụ
            </h3>
            <p className="text-xs text-ink-soft">Sự vụ P1 trong danh sách này đã được chuyển “Đề nghị cấp trên hỗ trợ”.</p>
            <ul className="mt-1.5 flex flex-wrap gap-1.5">
              {plan.unassigned.map((id) => {
                const inc = incById.get(id);
                return (
                  <li key={id}>
                    <Link
                      href={`/?id=${encodeURIComponent(id)}`}
                      className="inline-flex items-center gap-1.5 rounded-sm border border-rule bg-panel px-1.5 py-0.5 text-xs hover:bg-secondary"
                    >
                      <PriorityBadge priority={inc?.priority ?? null} />
                      <span className="font-mono">{inc?.ticket_code ?? id}</span>
                      {inc && <span className="text-ink-soft">{STATE_VI[inc.state]}</span>}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>
        )}

        {hasOrders && (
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
