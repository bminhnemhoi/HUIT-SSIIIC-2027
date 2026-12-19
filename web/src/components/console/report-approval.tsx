"use client";

import { CheckIcon, DownloadIcon, FilePlusIcon, Loader2Icon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ApiError, describeError } from "@/lib/api/client";
import { exportApprovedReport, useApproveReport, useCreateReport, type ReportFull } from "@/lib/api/queries-reports";
import { roleLabel, useIdentity } from "@/lib/identity";
import {
  canApproveReport,
  canDraftReport,
  canExportApproved,
  modeFromText,
  reportModeText,
  reportStatusView,
} from "@/lib/report-state";
import { ErrorNotice } from "./error-notice";
import { Chip, SourceLabel } from "./marks";

/**
 * Trạng thái, duyệt và xuất báo cáo nhanh (F17 T016, FR-012): ghi rõ "Nháp nội bộ" hay "Đã duyệt" (ai duyệt, lúc
 * nào) và chế độ vận hành lúc tạo; chỉ huy lưu nháp, duyệt đúng bản đang xem bằng dấu vết nội dung rồi xuất bản
 * đã duyệt. Không thêm hộp xác nhận mới: "Tải CAP 1.2" và hộp của nó nằm ở `reports-view`.
 */
export function ReportApproval({
  report,
  previewText,
  applyReport,
}: {
  /** Bản đã lưu (nháp hoặc đã duyệt); `null` khi đang xem bản xem nhanh từ kho, chưa lưu. */
  report: ReportFull | null;
  /** Văn bản xem nhanh từ kho (chưa lưu), để đọc chế độ vận hành đã ghi trong văn. */
  previewText: string | null;
  /** Nhận bản báo cáo mới sau khi lưu nháp hoặc duyệt xong. */
  applyReport: (r: ReportFull) => void;
}) {
  const identity = useIdentity();
  const create = useCreateReport();
  const approve = useApproveReport();
  const [exporting, setExporting] = useState(false);
  const [actionError, setActionError] = useState<unknown>(null);
  const status = report?.status ?? null;
  const view = reportStatusView(report);
  const mayDraft = canDraftReport(identity.role);
  const mayApprove = canApproveReport(identity.role, status);
  const showApprove = identity.role === "chi_huy";
  // Ra ngoài (POL-006) chỉ người chỉ huy; máy chủ vẫn chặn thật, đây chỉ là để vai khác không thấy nút mình không dùng được.
  const mayExport = identity.role === "chi_huy";
  const approved = status === "da_duyet";
  const mode = report?.mode ?? modeFromText(previewText);
  // Một câu chỉ việc kế tiếp để nháp không trông như bản đã duyệt và người trực biết còn thiếu gì.
  const nextStep = approved
    ? null
    : !report
      ? mayDraft
        ? "Chưa lưu: bấm “Lưu bản nháp” để chốt ảnh chụp số liệu này; sau khi lưu, người chỉ huy mới duyệt được."
        : null
      : mayApprove
        ? "Bản nháp chưa được duyệt: bấm “Duyệt báo cáo” để ký đúng bản này; sau đó nút xuất mới bật."
        : "Bản nháp chưa được duyệt: chỉ người chỉ huy xem và duyệt được bản này trước khi xuất ra ngoài.";

  const save = () => {
    setActionError(null);
    create.mutate(undefined, {
      onSuccess: (r) => {
        applyReport(r);
        toast.success("Đã lưu bản nháp", { description: `Mã báo cáo ${r.report_id}.` });
      },
      onError: (err) => setActionError(err),
    });
  };
  const doApprove = async () => {
    if (!report) return;
    setActionError(null);
    try {
      const approval = await approve.mutateAsync({ id: report.report_id, fingerprint: report.fingerprint });
      toast.success("Đã duyệt báo cáo", { description: "Bản này giờ có thể xuất ra ngoài." });
      // Dùng đúng bản ghi duyệt máy chủ trả về: người duyệt, lúc duyệt, dấu vết nội dung.
      applyReport({ ...report, status: "da_duyet", approval });
    } catch (err) {
      setActionError(err);
    }
  };
  const doExport = async () => {
    if (!report) return;
    setExporting(true);
    setActionError(null);
    try {
      await exportApprovedReport(identity, report, "cap");
      toast.success("Đã tải bản CAP 1.2 đã duyệt");
    } catch (err) {
      setActionError(err);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Chip tone={view.tone} className="h-6 px-2.5 text-ui-sm">
          {approved && <CheckIcon className="size-3.5" aria-hidden />}
          {view.text}
        </Chip>
        <span className="flex items-center gap-2 text-xs text-ink-soft">
          Số liệu đếm từ kho <SourceLabel source="rules" />
        </span>
      </div>
      <p className="text-ui-sm text-ink-soft [text-wrap:pretty]">{view.detail}</p>
      <p className="text-xs text-ink-soft">{reportModeText(mode)}</p>
      {approved && report?.approval && (
        <p className="text-ui-sm font-medium text-ok-ink [text-wrap:pretty]">
          Bản đã duyệt, dấu vết nội dung {report.fingerprint.slice(0, 12)}…; số liệu trên tờ này đứng yên như lúc duyệt.
        </p>
      )}
      {!approved && report && (
        <p className="text-xs text-ink-soft [text-wrap:pretty]">
          Bản nháp chưa được duyệt, không xuất ra ngoài được. Dấu vết nội dung {report.fingerprint.slice(0, 12)}…
        </p>
      )}
      <div className="flex flex-wrap items-center gap-2 pt-1 print:hidden">
        <Button variant="outline" className="h-10" onClick={save} disabled={!mayDraft || create.isPending}>
          {create.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <FilePlusIcon aria-hidden />}
          Lưu bản nháp
        </Button>
        {showApprove && !approved && (
          <Button
            variant="outline"
            className="h-10 border-primary text-primary"
            onClick={doApprove}
            disabled={!mayApprove || approve.isPending}
          >
            {approve.isPending ? <Loader2Icon className="animate-spin" aria-hidden /> : <CheckIcon aria-hidden />}
            Duyệt báo cáo
          </Button>
        )}
        <Button
          variant="outline"
          className="h-10"
          onClick={doExport}
          disabled={!mayExport || !canExportApproved(status, exporting)}
          aria-describedby={mayExport ? undefined : "report-export-role"}
        >
          {exporting ? <Loader2Icon className="animate-spin" aria-hidden /> : <DownloadIcon aria-hidden />}
          Xuất bản đã duyệt
        </Button>
        <span className="ml-auto text-xs text-ink-soft">Bạn là {roleLabel(identity.role)}</span>
      </div>
      {nextStep && <p className="text-xs text-ink-soft [text-wrap:pretty]">{nextStep}</p>}
      <div className="space-y-1 print:hidden">
        {!mayDraft && (
          <p className="text-xs text-ink-soft">Vai {roleLabel(identity.role)} không lập được báo cáo; chỉ xem.</p>
        )}
        {!showApprove && (
          <p id="report-export-role" className="text-xs text-ink-soft">
            Chỉ người chỉ huy thấy nút duyệt báo cáo và tải được bản gửi ra ngoài.
          </p>
        )}
        <ErrorNotice error={actionError} describe={describeReportError} />
      </div>
    </div>
  );
}

/** 409 khi duyệt: câu của máy chủ đã nói rõ (lệch dấu vết hoặc đã được duyệt), hiện nguyên văn. */
export function describeReportError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) {
    return { title: "Chưa duyệt được báo cáo này", lines: [err.detail] };
  }
  return describeError(err);
}
