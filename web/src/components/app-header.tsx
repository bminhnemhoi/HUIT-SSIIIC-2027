"use client";

import { cn } from "cn";
import { CircleAlertIcon, CircleCheckIcon, ExternalLinkIcon, MapPinnedIcon, RadioTowerIcon, UserRoundIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useGeoStatus, useHealth, useReplay } from "@/lib/api/queries";
import type { GeoStatus, Health, Role } from "@/lib/api/types";
import { API_BASE } from "@/lib/config";
import { useEventStream } from "@/lib/events";
import { fmtDateTime } from "@/lib/format";
import { DEMO_ROLES, setIdentity, useIdentity } from "@/lib/identity";

const NAV = [
  { href: "/", label: "Bàn trực" },
  { href: "/dieu-dong", label: "Điều động" },
  { href: "/doi", label: "Hiện trường" },
  { href: "/bao-cao", label: "Báo cáo" },
  { href: "/dien-tap", label: "Diễn tập" },
];

const LLM_VI: Record<string, string> = {
  none: "không dùng mô hình, chỉ bộ quy tắc",
  ollama: "Ollama cục bộ",
  anthropic: "mô hình đám mây (văn bản đã che PII)",
};

function StatusItem({ children, tip }: { children: React.ReactNode; tip: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span tabIndex={0} className="inline-flex items-center gap-1.5 rounded-sm outline-offset-2">
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent side="bottom">{tip}</TooltipContent>
    </Tooltip>
  );
}

const count = new Intl.NumberFormat("vi-VN");

/**
 * Dịch vụ địa chỉ: trạng thái chính đi theo `/health` (5 giây), hạn mức ngày và khóa lấy từ
 * `/api/geo/status` (30 giây). Lượt còn lại = trần của mình trừ lượt đã gọi, không vượt số Goong báo về.
 */
function GeoStatusItem({ health, apiDown }: { health: Health | undefined; apiDown: boolean }) {
  const status = useGeoStatus();
  const g = health?.geo;
  const s: GeoStatus | undefined = status.data;
  if (apiDown || !health) {
    return (
      <StatusItem tip="Chưa đọc được trạng thái dịch vụ địa chỉ.">
        <MapPinnedIcon className="size-3.5" aria-hidden />
        <span>Địa chỉ: —</span>
      </StatusItem>
    );
  }
  const provider = g?.provider ?? s?.provider ?? "none";
  const active = g?.active ?? s?.active ?? false;
  const reason = g?.reason ?? s?.reason_vi ?? "";
  const calls = g?.calls_today ?? s?.calls_today ?? 0;
  const ours = s ? Math.max(0, s.daily_limit - calls) : null;
  const goongLeft = g ? g.quota_remaining : (s?.quota_remaining ?? null);
  const left = ours != null && goongLeft != null ? Math.min(ours, goongLeft) : (ours ?? goongLeft);
  // Đang ONLINE mà Goong không dùng được (thiếu khóa, ngắt mạch, hết lượt): tô màu cảnh báo.
  const degraded = provider === "goong" && !active && health.mode === "ONLINE";

  let text = "Địa chỉ: cục bộ";
  if (provider === "goong") {
    text = active
      ? `Địa chỉ: Goong · trực tiếp${left != null ? ` · còn ${count.format(left)} lượt` : ""}`
      : "Địa chỉ: Goong · chỉ bộ đệm";
  }
  const tip = (
    <span className="block space-y-0.5">
      <span className="block font-semibold">{reason || "Dịch vụ địa chỉ"}</span>
      {s && provider === "goong" && (
        <span className="block">
          Khóa Goong: {s.key_status} · hôm nay đã gọi {count.format(calls)}/{count.format(s.daily_limit)} lượt
          {goongLeft != null ? ` · Goong báo còn ${count.format(goongLeft)}` : ""}
        </span>
      )}
      {s && (
        <span className="block">
          Bộ đệm địa chỉ: {count.format(g?.cache_entries ?? s.cache_entries)} mục · gửi tọa độ ra ngoài:{" "}
          {s.coords_online ? "cho phép" : "không"}
        </span>
      )}
      <span className="block">Danh bạ xã/phường cũ và mới luôn có sẵn, không cần mạng.</span>
    </span>
  );
  return (
    <StatusItem tip={tip}>
      <MapPinnedIcon className={cn("size-3.5", degraded && "text-review")} aria-hidden />
      <span className={cn(degraded && "font-semibold text-review")}>{text}</span>
    </StatusItem>
  );
}

export function AppHeader() {
  const pathname = usePathname();
  const identity = useIdentity();
  const health = useHealth();
  const replay = useReplay();
  const { status } = useEventStream();
  const h = health.data;
  const apiDown = health.isError;
  const mode = apiDown ? "MẤT API" : (h?.mode ?? "…");
  const scenario = replay.data?.scenario_id;

  return (
    <header className="sticky top-0 z-40 bg-chrome text-chrome-foreground">
      {/* Dưới md: hàng 1 = tên + vai trò, hàng 2 = điều hướng cuộn ngang. */}
      <div className="flex min-h-11 flex-wrap items-center gap-x-4 px-3">
        <Link href="/" className="flex items-baseline gap-2 font-semibold whitespace-nowrap">
          <span className="text-[0.9375rem]">[Tên dự án]</span>
          <span className="hidden text-xs font-normal text-chrome-muted lg:inline">Bàn điều hành xã</span>
        </Link>
        <nav
          aria-label="Màn hình"
          className="order-last -mx-3 flex h-9 basis-[calc(100%+1.5rem)] items-center gap-0.5 overflow-x-auto border-t border-white/10 px-2 md:order-none md:mx-0 md:h-auto md:min-w-0 md:basis-auto md:border-0 md:px-0"
        >
          {NAV.map((n) => {
            const active = n.href === "/" ? pathname === "/" : pathname.startsWith(n.href);
            return (
              <Link
                key={n.href}
                href={n.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "rounded-sm px-2.5 py-1 text-[0.8125rem] whitespace-nowrap transition-colors",
                  active ? "bg-chrome-foreground text-chrome font-semibold" : "text-chrome-foreground/85 hover:bg-white/10",
                )}
              >
                {n.label}
              </Link>
            );
          })}
          <Link
            href="/gui-yeu-cau"
            target="_blank"
            className="inline-flex items-center gap-1 rounded-sm px-2.5 py-1 text-[0.8125rem] whitespace-nowrap text-chrome-foreground/85 hover:bg-white/10"
          >
            Cổng người dân <ExternalLinkIcon className="size-3.5" aria-hidden />
          </Link>
        </nav>
        <div className="ml-auto flex h-11 items-center gap-2">
          <UserRoundIcon className="size-4 text-chrome-muted" aria-hidden />
          <div className="flex flex-col leading-tight">
            <Select value={identity.role} onValueChange={(v) => setIdentity(v as Role)}>
              <SelectTrigger
                size="sm"
                aria-label="Vai trò demo"
                className="h-7 min-w-40 border-white/25 bg-white/5 text-chrome-foreground hover:bg-white/10 [&_svg]:text-chrome-muted!"
              >
                <SelectValue />
              </SelectTrigger>
              <SelectContent align="end">
                {DEMO_ROLES.map((r) => (
                  <SelectItem key={r.role} value={r.role}>
                    {r.label} <span className="font-mono text-xs text-ink-soft">{r.role}</span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </div>
      <div
        className="flex h-7 items-center gap-4 overflow-x-auto border-t border-white/10 bg-[oklch(0.25_0.024_250)] px-3 text-xs whitespace-nowrap text-chrome-muted"
        aria-label="Trạng thái hệ thống"
      >
        <StatusItem tip="Chế độ vận hành của backend (F19). OFFLINE: trích xuất bằng mô hình cục bộ, bộ đệm hoặc bộ quy tắc.">
          <span
            className={cn(
              "rounded-[3px] px-1.5 py-px font-semibold tracking-wide",
              apiDown && "bg-p1-ink text-white",
              !apiDown && h?.mode === "ONLINE" && "bg-ok text-white",
              !apiDown && h?.mode === "DEGRADED" && "bg-review text-ink",
              !apiDown && h?.mode === "OFFLINE" && "bg-chrome-foreground text-chrome",
            )}
          >
            {mode}
          </span>
        </StatusItem>
        <StatusItem tip={`Nhà cung cấp mô hình: ${h?.llm_provider ?? "chưa rõ"}`}>
          <span>Mô hình: {h ? (LLM_VI[h.llm_provider] ?? h.llm_provider) : "—"}</span>
        </StatusItem>
        <GeoStatusItem health={h} apiDown={apiDown} />
        <StatusItem tip="Kiểm tra chuỗi băm của nhật ký quyết định ở mỗi lần đọc /health. Xem chi tiết ở Báo cáo.">
          {!h || apiDown ? (
            <span>Nhật ký: chưa kiểm tra được</span>
          ) : h.ledger_valid === false ? (
            <span className="inline-flex items-center gap-1 font-semibold text-[oklch(0.8_0.12_27)]">
              <CircleAlertIcon className="size-3.5" aria-hidden /> Nhật ký: chuỗi băm lỗi
            </span>
          ) : (
            <span className="inline-flex items-center gap-1">
              <CircleCheckIcon className="size-3.5 text-[oklch(0.78_0.12_152)]" aria-hidden />
              Nhật ký hợp lệ · {h.ledger_entries} bản ghi
            </span>
          )}
        </StatusItem>
        <StatusItem tip={`Luồng sự kiện SSE từ ${API_BASE}/api/events`}>
          <RadioTowerIcon
            className={cn(
              "size-3.5",
              status === "open" ? "text-[oklch(0.78_0.12_152)]" : status === "connecting" ? "text-review" : "text-[oklch(0.75_0.14_27)]",
            )}
            aria-hidden
          />
          <span>
            {status === "open" ? "Cập nhật trực tiếp" : status === "connecting" ? "Đang kết nối luồng…" : "Mất luồng, đang nối lại"}
          </span>
        </StatusItem>
        <StatusItem
          tip={
            scenario
              ? `Đồng hồ hệ thống chạy theo giờ của kịch bản ${scenario}. Thời gian chờ tính theo đồng hồ này.`
              : "Đồng hồ của backend. Thời gian chờ tính theo đồng hồ này."
          }
        >
          <span>
            {scenario ? "Giờ kịch bản" : "Giờ hệ thống"}{" "}
            <time className="font-semibold text-chrome-foreground">{fmtDateTime(h?.now)}</time>
          </span>
        </StatusItem>
        <span className="ml-auto pl-4 text-chrome-muted/90" title="Danh tính demo — GĐ1 thay bằng đăng nhập">
          Danh tính demo<span className="hidden 2xl:inline"> — GĐ1 thay bằng đăng nhập</span> ·{" "}
          <span className="font-mono">{identity.actorId}</span>
        </span>
      </div>
    </header>
  );
}
