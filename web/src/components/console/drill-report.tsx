"use client";

import { useQuery } from "@tanstack/react-query";
import { DownloadIcon, Loader2Icon, LockIcon, RefreshCwIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { REHEARSAL_ROLES } from "@/lib/api/commands";
import {
  CORRECTION_VI,
  describeDrillReportError,
  durationVi,
  fetchDrillReport,
  fetchDrillReportText,
  levelVi,
  type DrillGroups,
  type DrillReportData,
} from "@/lib/api/drill-report";
import { saveFile } from "@/lib/api/file";
import { viewerKey } from "@/lib/api/incident-cache";
import { qk } from "@/lib/api/keys";
import type { ReplayStatus } from "@/lib/api/types";
import { fmtNum } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { ErrorNotice } from "./error-notice";

const CELL = "py-2 pr-4 text-right tabular last:pr-0";
const capital = (text: string) => `${text.charAt(0).toUpperCase()}${text.slice(1)}`;

/**
 * Báo cáo sau diễn tập (F35, bản rút gọn): ai nhận ca và nhanh thế nào, P1 bị xếp thấp, gộp nhầm, người đã sửa gì. Số do
 * backend tính từ nhật ký; màn này chỉ trình bày. Chỉ người điều khiển buổi xem được, vì báo cáo có đáp án của kịch bản.
 */
export function DrillReport({ status }: { status: ReplayStatus | undefined }) {
  const identity = useIdentity();
  const allowed = REHEARSAL_ROLES.includes(identity.role);
  const idle = status?.running === false;
  const report = useQuery({
    queryKey: [...qk.drillReport, ...viewerKey(identity), status?.scenario_id, status?.sent],
    queryFn: ({ signal }) => fetchDrillReport(identity, signal),
    enabled: allowed && idle,
    retry: false,
  });
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<unknown>(null);
  const none = report.error instanceof ApiError && report.error.status === 404;
  const r = report.data;

  const download = async (kind: "md" | "json") => {
    if (!r || saving) return;
    setSaving(true);
    setSaveError(null);
    const name = `bao-cao-dien-tap-${r.scenario_id}`;
    try {
      if (kind === "md") saveFile(`${name}.md`, (await fetchDrillReportText(identity)).text, "text/markdown;charset=utf-8");
      else saveFile(`${name}.json`, JSON.stringify(await fetchDrillReport(identity), null, 2), "application/json");
      toast.success("Đã tải báo cáo sau diễn tập");
    } catch (err) {
      setSaveError(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section aria-labelledby="drill-report" className="space-y-4 border-t border-rule pt-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id="drill-report" className="scroll-mt-16 text-ui-md font-semibold">
            Báo cáo sau diễn tập
          </h2>
          <p className="mt-0.5 max-w-[72ch] text-ui-sm text-ink-soft">
            {r?.header_vi ?? "Có sau khi buổi phát dừng: thời gian tới khi có người nhận ca, P1 bị xếp thấp, lỗi gộp, người đã sửa gì."}
          </p>
        </div>
        {r && idle && (
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" className="h-10" disabled={report.isFetching} onClick={() => void report.refetch()}>
              {report.isFetching ? <Loader2Icon className="animate-spin" aria-hidden /> : <RefreshCwIcon aria-hidden />}
              Tính lại
            </Button>
            <Button type="button" variant="outline" className="h-10" disabled={saving} onClick={() => void download("json")}>
              <DownloadIcon aria-hidden /> Tải số liệu
            </Button>
            <Button type="button" variant="outline" className="h-10" disabled={saving} onClick={() => void download("md")}>
              <DownloadIcon aria-hidden /> Tải báo cáo
            </Button>
          </div>
        )}
      </div>

      {!allowed ? (
        <p className="flex items-start gap-1.5 text-ui-sm text-ink-soft">
          <LockIcon className="mt-0.5 size-3.5 shrink-0" aria-hidden />
          Chỉ chỉ huy hoặc quản trị xem được, vì báo cáo có đáp án của kịch bản.
        </p>
      ) : !idle ? (
        <p className="text-ui-sm text-ink-soft">Buổi đang phát. Báo cáo mở được khi phát hết hoặc sau khi dừng hẳn.</p>
      ) : report.isPending ? (
        <div className="h-24 animate-pulse rounded-control bg-secondary" role="status" aria-label="Đang tính báo cáo" />
      ) : none ? (
        <p className="text-ui-sm text-ink-soft">Chưa có buổi diễn tập nào trong phiên này. Phát một kịch bản rồi quay lại đây.</p>
      ) : report.error && !r ? (
        <div className="space-y-2">
          <ErrorNotice error={report.error} describe={describeDrillReportError} />
          <Button type="button" variant="outline" className="h-10" onClick={() => void report.refetch()}>
            Thử lại
          </Button>
        </div>
      ) : (
        r && <Summary r={r} />
      )}
      <ErrorNotice error={saveError} describe={describeDrillReportError} />
    </section>
  );
}

function Summary({ r }: { r: DrillReportData }) {
  const real = r.tto.operator_seconds;
  const play = r.playback;
  const { wrong, missed } = r.merge_errors;
  const under = r.under_triage;
  const fixes = Object.entries(r.corrections.by_kind)
    .filter(([, n]) => n > 0)
    .map(([k, n]) => `${CORRECTION_VI[k] ?? k} ${n}`)
    .join(", ");
  const facts: [string, string, string][] = [
    [
      "P1 bị xếp thấp khi tin đến",
      `${under.system_on_arrival} trên ${under.label_p1} sự vụ`,
      under.system_not_computable > 0
        ? `${under.system_not_computable} sự vụ không tính được vì máy chủ đã khởi động lại sau khi phát.`
        : `${under.sent_to_person} trong số đó máy chuyển người duyệt. Sau quyết định của người còn ${under.after_person}.`,
    ],
    ["Gộp nhầm hai hộ", `${wrong.n} cặp tin`, `Hệ thống ${wrong.by_system}, người ${wrong.by_person}.`],
    [
      "Bỏ sót tin cùng hộ",
      `${missed.n} cặp tin`,
      `${missed.flagged} cặp đã được gắn cờ có thể trùng mà chưa ai gộp.`,
    ],
    [
      "Người đã sửa",
      `${r.corrections.total} lần`,
      fixes ? `${capital(fixes)}.` : "Chưa có lần sửa nào trong nhật ký của buổi.",
    ],
  ];
  return (
    <div className="space-y-6">
      <div className="space-y-1 text-ui-sm">
        {r.notices_vi.map((n) => (
          <p key={n} className="font-medium text-review-ink">
            {n}
          </p>
        ))}
        <p className="text-ink-soft">
          Đã phát {play.messages_sent} trên {play.messages_total} tin
          {play.speed ? `, tốc độ ${fmtNum(play.speed, 0)}×` : ""}; tạm dừng {play.pauses} lần, tua {play.seeks} lần.
        </p>
      </div>

      <TimesTable groups={real ?? r.tto.scenario_seconds} real={Boolean(real)} />
      <dl aria-label="Lỗi xếp mức, lỗi gộp và lần sửa" className="grid gap-x-10 border-b border-rule text-ui-sm lg:grid-cols-2">
        {facts.map(([k, v, note]) => (
          <div key={k} className="grid grid-cols-[minmax(0,1fr)_auto] content-start gap-x-4 border-t border-rule py-2.5">
            <dt className="font-medium text-ink">{k}</dt>
            <dd className="text-right font-semibold tabular text-ink">{v}</dd>
            <dd className="col-span-2 mt-0.5 text-ink-soft">{note}</dd>
          </div>
        ))}
      </dl>

      {r.cases.length > 0 && <Cases r={r} real={Boolean(real)} />}
      {r.warnings_vi.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-ui-sm text-ink-soft">
          {r.warnings_vi.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

function TimesTable({ groups, real }: { groups: DrillGroups; real: boolean }) {
  const rows = Object.entries(groups.by_priority);
  const o = groups.other_level;
  if (o.n || o.unowned || o.not_computable) rows.push(["Không có nhãn", o]);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-ui-sm">
        <caption className="mb-1 text-left font-medium text-ink">
          Thời gian tới khi có người nhận
          <span className="block font-normal text-ink-soft">
            Theo mức trong nhãn kịch bản, tính bằng {real ? "giây thật của người thao tác" : "giờ kịch bản"}.
          </span>
        </caption>
        <thead>
          <tr className="border-b border-rule text-ink-soft">
            <th scope="col" className="py-2 pr-4 text-left font-medium">
              Mức
            </th>
            {["Có số đo", "Trung vị", "90% nhanh hơn", "Chưa ai nhận", "Không tính được"].map((h) => (
              <th key={h} scope="col" className={`${CELL} font-medium`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-rule">
          {rows.map(([level, t]) => (
            <tr key={level}>
              <th scope="row" className="py-2 pr-4 text-left font-semibold text-ink">
                {level}
              </th>
              <td className={CELL}>{t.n}</td>
              <td className={CELL}>{durationVi(t.median_s)}</td>
              <td className={CELL}>{durationVi(t.p90_s)}</td>
              <td className={CELL}>{t.unowned}</td>
              <td className={CELL}>{t.not_computable}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Từng ca, đóng sẵn: bản đầy đủ có dòng thời gian nằm ở tệp tải về. */
function Cases({ r, real }: { r: DrillReportData; real: boolean }) {
  return (
    <details className="group border-t border-rule pt-3 text-ui-sm">
      <summary className="inline-flex h-10 cursor-pointer items-center rounded-control px-1 font-semibold text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring">
        <span className="group-open:hidden">Xem {r.cases.length} ca</span>
        <span className="hidden group-open:inline">Thu gọn {r.cases.length} ca</span>
      </summary>
      <div className="mt-2 max-h-96 overflow-auto border-y border-rule">
        <table className="w-full">
          <caption className="sr-only">Từng ca của buổi diễn tập</caption>
          <thead className="sticky top-0 bg-background text-ink-soft">
            <tr>
              {["Ca", "Tin của kịch bản", "Mức trong nhãn", "Mức cuối", "Người nhận", "Sau bao lâu"].map((h) => (
                <th key={h} scope="col" className="py-2 pr-4 text-left font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-rule">
            {r.cases.map((c) => (
              <tr key={c.incident_id}>
                <th scope="row" className="py-2 pr-4 text-left font-semibold tabular text-ink">
                  {c.no}
                </th>
                <td className="py-2 pr-4 tabular">{c.messages.join(", ") || "tin gửi trực tiếp"}</td>
                <td className="py-2 pr-4">{c.label_level ? levelVi(c.label_level) : "Không có"}</td>
                <td className="py-2 pr-4">{levelVi(c.final_level)}</td>
                <td className="py-2 pr-4">{c.owner ? `${capital(c.owner.by)}, ${c.owner.kind_vi}` : "Chưa ai nhận"}</td>
                <td className="py-2 pr-4 tabular">
                  {c.owner
                    ? c.tto_not_computable_vi
                      ? "Không tính được"
                      : durationVi(real ? c.tto_operator_s : c.tto_scenario_s)
                    : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  );
}
