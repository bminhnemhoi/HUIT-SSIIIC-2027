"use client";

import { useQuery, useQueryClient, type UseMutationResult } from "@tanstack/react-query";
import { CheckIcon, CopyIcon, DownloadIcon, Loader2Icon, ShieldCheckIcon, ShieldXIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api/client";
import { saveFile } from "@/lib/api/file";
import { qk } from "@/lib/api/keys";
import {
  LEDGER_EXPORT_ROLES,
  checkAnchor,
  describeExportError,
  exportLedger,
  type AnchorCheck,
  type LedgerExport,
} from "@/lib/api/ledger-export";
import type { LedgerVerify } from "@/lib/api/types";
import { useAuth } from "@/lib/auth";
import { useIdentity } from "@/lib/identity";
import { ErrorNotice } from "./error-notice";

type Exported = Omit<LedgerExport, "text"> & { anchor: AnchorCheck | null };

/**
 * Đầu sổ nhật ký (F02 T037): kết quả kiểm tra chuỗi, đầu chuỗi đầy đủ 64 ký tự sao chép được, và nút "Xuất nhật ký" chỉ
 * hiện với vai được xuất. Xuất xong thì hiện đầu chuỗi đọc từ chính tệp vừa lưu và đối chiếu lại với nhật ký.
 */
export function LedgerChain({ verify }: { verify: UseMutationResult<LedgerVerify, Error, void, unknown> }) {
  const identity = useIdentity();
  const { phase, session } = useAuth();
  const qc = useQueryClient();
  const mayExport = LEDGER_EXPORT_ROLES.includes(identity.role);
  // Có đăng nhập thì máy chủ chỉ cho hai vai này kiểm chuỗi, và ghi mỗi lần vai khác gọi là một lần vượt quyền vào chính
  // sổ này. Nên không tự gọi khi chưa biết chế độ, và không để nút cho vai không dùng được. Demo thì ai cũng xem được.
  const mayVerify = session === null || mayExport;
  // Đọc một lần khi mở màn để đầu chuỗi có sẵn mà không phải bấm. Bấm "Kiểm tra chuỗi" thì dùng kết quả mới.
  const opened = useQuery({
    queryKey: qk.ledgerHead,
    queryFn: ({ signal }) => api<LedgerVerify>("/api/ledger/verify", { signal }),
    enabled: phase === "demo" || (session !== null && mayExport),
    retry: false,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [done, setDone] = useState<Exported | null>(null);
  const v = verify.data;
  const head = (v ?? opened.data)?.valid ? (v ?? opened.data) : null;

  const run = async () => {
    if (busy) return;
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      const { text, ...file } = await exportLedger(identity);
      saveFile(file.filename, text, "application/x-ndjson");
      // Đối chiếu hỏng không làm hỏng việc xuất: tệp đã lưu, chỉ thiếu dòng xác nhận.
      const anchor = file.to_seq == null ? null : await checkAnchor(file.to_seq, file.head).catch(() => null);
      setDone({ ...file, anchor });
      toast.success("Đã xuất nhật ký về máy này", { description: `${file.entries} bản ghi` });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
      void qc.invalidateQueries({ queryKey: qk.ledger });
    }
  };

  return (
    <div className="space-y-3 px-6 pt-4 pb-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p role="status" className="text-ui-sm text-ink-soft">
          {v ? (
            v.valid ? (
              <span className="inline-flex items-center gap-1.5 font-medium text-ok-ink">
                <ShieldCheckIcon className="size-4" aria-hidden /> Chuỗi hợp lệ, {v.entries} dòng
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 font-medium text-p1-ink">
                <ShieldXIcon className="size-4" aria-hidden /> Chuỗi KHÔNG hợp lệ{v.error ? `: ${v.error}` : ""}
              </span>
            )
          ) : (
            "Chỉ ghi thêm. Mỗi dòng chứa băm của dòng trước; sửa một dòng là đứt chuỗi."
          )}
          {!mayVerify && " Người chỉ huy và quản trị kiểm tra được chuỗi."}
        </p>
        <div className="flex flex-wrap gap-2">
          {mayVerify && (
            <Button variant="outline" className="h-10" onClick={() => verify.mutate()} disabled={verify.isPending}>
              {verify.isPending && <Loader2Icon className="animate-spin" aria-hidden />}
              Kiểm tra chuỗi
            </Button>
          )}
          {mayExport && (
            <Button variant="outline" className="h-10" onClick={() => void run()} disabled={busy} aria-busy={busy}>
              {busy ? <Loader2Icon className="animate-spin" aria-hidden /> : <DownloadIcon aria-hidden />}
              Xuất nhật ký
            </Button>
          )}
        </div>
      </div>
      {head?.head && <HeadHash label={`Đầu chuỗi sau ${head.entries} bản ghi`} hash={head.head} />}
      {done && (
        <div role="status" className="space-y-2 rounded-control border border-ok/50 px-3 py-2 text-ui-sm">
          <p className="font-medium text-ink">
            Đã xuất {done.entries} bản ghi vào tệp <span className="font-mono text-xs break-all">{done.filename}</span>
          </p>
          <HeadHash label="Đầu chuỗi trong tệp" hash={done.head} />
          {done.anchor ? (
            <p className={done.anchor.status === "ok" ? "text-ok-ink" : "font-medium text-p1-ink"}>
              {done.anchor.status === "ok" ? "Đầu chuỗi trong tệp khớp với nhật ký đang chạy." : done.anchor.message_vi}
            </p>
          ) : (
            <p className="text-ink-soft">Chưa đối chiếu được tệp với nhật ký hiện tại; bấm “Kiểm tra chuỗi” để kiểm lại.</p>
          )}
        </div>
      )}
      <ErrorNotice error={error} describe={describeExportError} />
    </div>
  );
}

/** Đầu chuỗi đủ 64 ký tự: chọn được bằng chuột, và có nút sao chép nói rõ đã sao chép. */
function HeadHash({ label, hash }: { label: string; hash: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(hash);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Trình duyệt không cho sao chép", { description: "Chọn dòng đầu chuỗi rồi nhấn Ctrl+C." });
    }
  };
  return (
    <div className="flex items-start gap-2 text-ui-sm">
      <p className="min-w-0 flex-1 text-ink-soft">
        {label}
        <span className="block font-mono text-xs break-all text-ink select-all">{hash}</span>
      </p>
      <Button type="button" variant="outline" className="h-10 shrink-0" onClick={() => void copy()} aria-label={`Sao chép: ${label.toLowerCase()}`}>
        {copied ? <CheckIcon aria-hidden /> : <CopyIcon aria-hidden />}
        {copied ? "Đã chép" : "Sao chép"}
      </Button>
    </div>
  );
}
