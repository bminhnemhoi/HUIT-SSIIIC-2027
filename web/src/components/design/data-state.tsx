"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { Button } from "@/components/ui/button";
import type { describeError } from "@/lib/api/client";
import { ErrorNotice } from "@/components/console/error-notice";
import { fmtTime } from "@/lib/format";
import { cn } from "@/lib/utils";

/** Bốn trạng thái của một khối dữ liệu dùng chung (F41 T054, AC-F41-24). */
export type DataStatus = "loading" | "empty" | "error" | "ready";

interface Props {
  status: DataStatus;
  /** Khung xương đúng cỡ nội dung thật; chỉ hiện sau 180 ms và giữ tối thiểu 300 ms để khỏi nháy. */
  skeleton: ReactNode;
  /** Rỗng: nói vì sao và làm gì tiếp; `action` là nút hoặc liên kết gợi ý. */
  empty: { text: string; action?: ReactNode };
  /** Lỗi lần đọc gần nhất. */
  error?: unknown;
  /** Nút "Thử lại" của trạng thái lỗi; bỏ trống thì không có nút. */
  onRetry?: () => void;
  describe?: typeof describeError;
  /** Mất kết nối nhưng còn dữ liệu cũ: vẫn hiện nội dung, kèm dòng "dữ liệu lúc HH:MM". */
  staleAt?: string | null;
  className?: string;
  children?: ReactNode;
}

function useDelayedFlag(active: boolean, delayMs = 180, minShowMs = 300): boolean {
  const [shown, setShown] = useState(false);
  const shownAt = useRef<number | null>(null);
  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    if (active) {
      if (shown) return;
      timer = setTimeout(() => {
        shownAt.current = Date.now();
        setShown(true);
      }, delayMs);
    } else if (shown) {
      const left = Math.max(0, minShowMs - (Date.now() - (shownAt.current ?? 0)));
      timer = setTimeout(() => {
        shownAt.current = null;
        setShown(false);
      }, left);
    }
    return () => clearTimeout(timer);
  }, [active, shown, delayMs, minShowMs]);
  return shown;
}

/**
 * Khung trạng thái dùng chung: đang tải (khung xương, không vòng xoay toàn màn), rỗng (lời hướng dẫn), lỗi
 * (`ErrorNotice` kèm "Thử lại"), và mất kết nối nhưng còn dữ liệu cũ (vẫn hiện dữ liệu, ghi giờ dữ liệu).
 */
export function DataState({
  status,
  skeleton,
  empty,
  error,
  onRetry,
  describe,
  staleAt,
  className,
  children,
}: Props) {
  const loading = status === "loading";
  const showSkeleton = useDelayedFlag(loading);
  // Chờ dưới 180 ms thì chưa hiện gì; đã hiện khung xương thì giữ tối thiểu 300 ms để khỏi nháy.
  if (loading || showSkeleton) {
    return (
      <div className={cn("space-y-3", className)} aria-busy="true" role="status" aria-label="Đang tải dữ liệu">
        {showSkeleton ? skeleton : <div className="min-h-24" aria-hidden />}
      </div>
    );
  }
  if (status === "error" && !staleAt) {
    return (
      <div className={className}>
        <ErrorNotice error={error} describe={describe} />
        {onRetry && (
          <Button variant="outline" className="mt-2 h-10" onClick={onRetry}>
            Thử lại
          </Button>
        )}
      </div>
    );
  }
  if (status === "empty") {
    return (
      <div className={cn("space-y-2 text-ui-sm text-ink-soft", className)}>
        <p>{empty.text}</p>
        {empty.action}
      </div>
    );
  }
  return (
    <div className={className}>
      {staleAt && (
        <p role="status" className="mb-2 flex flex-wrap items-center gap-2 rounded-control border border-rule bg-secondary px-3 py-2 text-xs text-ink-soft">
          <span>Mất kết nối máy chủ, đang hiện dữ liệu lúc {fmtTime(staleAt)}.</span>
          {onRetry && (
            <button type="button" onClick={onRetry} className="font-medium text-primary underline underline-offset-2">
              Thử lại
            </button>
          )}
        </p>
      )}
      {children}
    </div>
  );
}
