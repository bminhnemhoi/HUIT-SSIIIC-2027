"use client";

import { useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { api, type Identity } from "./client";
import { qk } from "./keys";
import type { components } from "./schema";

/**
 * Hook cho vòng đời báo cáo nhanh (F17 T016): lập nháp, đọc bản đã lưu, duyệt bằng dấu vết nội dung và xuất bản đã
 * duyệt. Mẫu theo `queries.ts`; backend là nơi kiểm quyền (`report.draft`, `report.approve`, POL-006).
 */

/** `SitRep` đầy đủ trong OpenAPI: có trạng thái duyệt, dấu vết nội dung, neo nhật ký và CAP. */
export type ReportFull = components["schemas"]["SitRep"];
export type ReportApprovalOut = components["schemas"]["ReportApproval"];

/** Khóa truy vấn của báo cáo đã lưu. */
export const reportKeys = {
  report: (id: string) => ["report", id] as const,
};

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: QueryKey[]) => Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
}

/** Đọc một bản báo cáo đã lưu (`GET /api/reports/{report_id}`), kèm danh tính như các lời gọi GĐ1 khác. */
export function useReport(id: string | null) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...reportKeys.report(id ?? "none"), identity.role, identity.actorId],
    queryFn: ({ signal }) => api<ReportFull>(`/api/reports/${encodeURIComponent(id!)}`, { signal, identity }),
    enabled: Boolean(id),
    retry: false,
  });
}

/** Lập bản nháp từ kho lúc gọi (`POST /api/reports/drafts`): ảnh chụp bảng số, văn, neo nhật ký và CAP. */
export function useCreateReport() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: () => api<ReportFull>("/api/reports/drafts", { method: "POST", identity }),
    onSettled: () => invalidate(qk.ledger, qk.sitrep, qk.health),
  });
}

/** Chỉ huy duyệt đúng bản đang xem (`POST /api/reports/{report_id}/approve`), gửi kèm dấu vết nội dung. */
export function useApproveReport() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, fingerprint }: { id: string; fingerprint: string }) =>
      api<ReportApprovalOut>(`/api/reports/${encodeURIComponent(id)}/approve`, {
        method: "POST",
        body: { fingerprint },
        identity,
      }),
    onSettled: (_d, _e, v) => invalidate(reportKeys.report(v.id), qk.ledger, qk.sitrep, qk.health),
  });
}

/**
 * Tải bản đã duyệt ra tệp trên máy (`GET /api/reports/{report_id}/export?format=cap&audience=cap_tren`). Ra ngoài
 * đi qua POL-006: chỉ chỉ huy và chỉ bản đã duyệt; lỗi 403/409 ném lên để màn hình hiện câu của máy chủ.
 */
export async function exportApprovedReport(
  identity: Identity,
  report: ReportFull,
  format: "cap" | "sitrep" = "cap",
): Promise<void> {
  const qs = new URLSearchParams({ format, audience: "cap_tren" });
  const content = await api<string>(`/api/reports/${encodeURIComponent(report.report_id)}/export?${qs.toString()}`, {
    identity,
  });
  const filename =
    format === "cap"
      ? `cap-${report.cap.identifier}-da-duyet.xml`
      : `bao-cao-nhanh-${report.report_id}-da-duyet.txt`;
  const blob = new Blob([content], {
    type: format === "cap" ? "application/xml" : "text/plain;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
