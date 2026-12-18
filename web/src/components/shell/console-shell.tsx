"use client";

import { cn } from "cn";
import {
  CircleAlertIcon,
  FileTextIcon,
  GlobeIcon,
  HexagonIcon,
  HistoryIcon,
  MapPinnedIcon,
  MegaphoneIcon,
  MoonIcon,
  RadarIcon,
  RouteIcon,
  ShieldCheckIcon,
  SunIcon,
  UsersRoundIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef, type ReactNode } from "react";
import { usePageEntrance } from "@/lib/motion";
import { useLightTheme } from "@/lib/console-theme";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useGeoStatus, useHealth, useReplay } from "@/lib/api/queries";
import type { GeoStatus, Health, Role } from "@/lib/api/types";
import { PRODUCT_NAME } from "@/lib/config";
import { useEventStream } from "@/lib/events";
import { fmtTime } from "@/lib/format";
import { DEMO_ROLES, roleLabel, setIdentity, useIdentity } from "@/lib/identity";

type NavItem = { href: string; label: string; short: string; icon: typeof RadarIcon; mobile?: boolean };

const NAV: NavItem[] = [
  { href: "/", label: "Bàn trực", short: "Bàn trực", icon: RadarIcon, mobile: true },
  { href: "/dieu-dong", label: "Điều động", short: "Điều động", icon: RouteIcon, mobile: true },
  { href: "/doi", label: "Thẻ nhiệm vụ của đội", short: "Đội", icon: UsersRoundIcon, mobile: true },
  { href: "/bao-cao", label: "Báo cáo và nhật ký", short: "Báo cáo", icon: FileTextIcon, mobile: true },
  { href: "/dien-tap", label: "Diễn tập và phát lại", short: "Diễn tập", icon: HistoryIcon, mobile: true },
  { href: "/ca-nuoc", label: "Atlas cả nước (mô phỏng)", short: "Cả nước", icon: GlobeIcon },
  { href: "/tinh", label: "Trung tâm tỉnh (mô phỏng)", short: "Tỉnh", icon: HexagonIcon },
];

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

/** Ngữ cảnh của từng màn, hiện ở góc trên trái thay cho thanh tiêu đề dày. */
const CONTEXT: Record<string, string> = {
  "/": "Bàn trực xã",
  "/dieu-dong": "Điều động",
  "/doi": "Hiện trường",
  "/bao-cao": "Báo cáo",
  "/dien-tap": "Diễn tập",
  "/ca-nuoc": "Toàn quốc",
  "/tinh": "Trung tâm tỉnh",
};

/** Chế độ sáng/tối của bàn trực: đọc thẳng thuộc tính mà script đầu trang đặt trước khi vẽ. */
function useConsoleTheme() {
  const light = useLightTheme();
  const toggle = () => {
    const next = !light;
    if (next) document.documentElement.dataset.theme = "light";
    else delete document.documentElement.dataset.theme;
    try {
      localStorage.setItem("theme.console", next ? "light" : "dark");
    } catch {
      /* trình duyệt chặn bộ nhớ: chỉ đổi trong phiên này */
    }
  };
  return { light, toggle };
}

function RailLink({ item, active }: { item: NavItem; active: boolean }) {
  const Icon = item.icon;
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <Link
          href={item.href}
          aria-label={item.label}
          aria-current={active ? "page" : undefined}
          className={cn(
            "relative grid size-10 place-items-center rounded-full transition-[background-color,color] duration-150",
            active ? "bg-ink text-background" : "text-ink-soft hover:bg-secondary hover:text-ink",
          )}
        >
          {active && <span className="absolute top-1/2 -left-[13px] h-5 w-[3px] -translate-y-1/2 rounded-full bg-ink" aria-hidden />}
          <Icon className="size-[18px]" strokeWidth={1.75} aria-hidden />
        </Link>
      </TooltipTrigger>
      <TooltipContent side="right">{item.label}</TooltipContent>
    </Tooltip>
  );
}

function SideRail({ pathname }: { pathname: string }) {
  const { light, toggle } = useConsoleTheme();
  return (
    <nav
      aria-label="Màn hình"
      className="chrome-surface fixed top-4 bottom-4 left-4 z-40 hidden w-14 flex-col items-center rounded-[28px] py-3 md:flex"
    >
      <Link
        href="/"
        aria-label={`${PRODUCT_NAME}, về bàn trực`}
        className="grid size-10 place-items-center rounded-full border border-rule-strong font-display text-lg text-ink italic"
      >
        {PRODUCT_NAME.startsWith("[") ? "K" : PRODUCT_NAME.slice(0, 1)}
      </Link>
      <div className="mt-6 flex flex-col items-center gap-2">
        {NAV.slice(0, 5).map((n) => (
          <RailLink key={n.href} item={n} active={isActive(pathname, n.href)} />
        ))}
        <span className="my-1 h-px w-6 bg-rule" aria-hidden />
        {NAV.slice(5).map((n) => (
          <RailLink key={n.href} item={n} active={isActive(pathname, n.href)} />
        ))}
      </div>
      <div className="mt-auto flex flex-col items-center gap-2">
        <Tooltip>
          <TooltipTrigger asChild>
            <a
              href="/gui-yeu-cau"
              target="_blank"
              rel="noreferrer"
              aria-label="Mở cổng người dân trong thẻ mới"
              className="grid size-10 place-items-center rounded-full text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
            >
              <MegaphoneIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />
            </a>
          </TooltipTrigger>
          <TooltipContent side="right">Cổng người dân</TooltipContent>
        </Tooltip>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              onClick={toggle}
              aria-label={light ? "Chuyển sang chế độ tối" : "Chuyển sang chế độ sáng"}
              className="grid size-10 place-items-center rounded-full text-ink-soft transition-colors hover:bg-secondary hover:text-ink"
            >
              {light ? <MoonIcon className="size-[18px]" strokeWidth={1.75} aria-hidden /> : <SunIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />}
            </button>
          </TooltipTrigger>
          <TooltipContent side="right">{light ? "Chế độ tối" : "Chế độ sáng"}</TooltipContent>
        </Tooltip>
      </div>
    </nav>
  );
}

function BottomNav({ pathname }: { pathname: string }) {
  return (
    <nav
      aria-label="Màn hình"
      className="chrome-surface fixed inset-x-3 bottom-3 z-40 grid grid-cols-5 rounded-[22px] p-1 md:hidden"
    >
      {NAV.filter((n) => n.mobile).map((n) => {
        const Icon = n.icon;
        const active = isActive(pathname, n.href);
        return (
          <Link
            key={n.href}
            href={n.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex min-h-12 flex-col items-center justify-center gap-0.5 rounded-[18px] text-[0.6875rem] font-medium transition-colors",
              active ? "bg-ink text-background" : "text-ink-soft",
            )}
          >
            <Icon className="size-[18px]" strokeWidth={1.75} aria-hidden />
            {n.short}
          </Link>
        );
      })}
    </nav>
  );
}

const LLM_VI: Record<string, string> = {
  none: "chỉ bộ quy tắc, không dùng mô hình",
  ollama: "mô hình cục bộ (Ollama)",
  anthropic: "mô hình đám mây, văn bản đã che PII",
  openai: "mô hình đám mây, văn bản đã che PII",
};

function Pill({ children, hint, className }: { children: ReactNode; hint: ReactNode; className?: string }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          tabIndex={0}
          className={cn(
            "inline-flex h-full items-center gap-2 px-3.5 text-[0.8125rem] outline-none transition-colors hover:bg-secondary/60 focus-visible:bg-secondary/60",
            className,
          )}
        >
          {children}
        </span>
      </TooltipTrigger>
      <TooltipContent side="bottom" className="max-w-72">
        {hint}
      </TooltipContent>
    </Tooltip>
  );
}

const count = new Intl.NumberFormat("vi-VN");

/**
 * Dịch vụ địa chỉ (#16): trạng thái chính đi theo `/health` (5 giây), hạn mức ngày và khóa lấy từ `/api/geo/status`
 * (30 giây). Lượt còn lại = trần của hệ thống trừ lượt đã gọi, không vượt số Goong báo về.
 */
function GeoPill({ health, apiDown }: { health: Health | undefined; apiDown: boolean }) {
  const status = useGeoStatus();
  const g = health?.geo;
  const s: GeoStatus | undefined = status.data;
  if (apiDown || !health) {
    return (
      <Pill hint="Chưa đọc được trạng thái dịch vụ địa chỉ." className="max-xl:hidden">
        <MapPinnedIcon className="size-4 text-ink-faint" aria-hidden />
        <span className="text-ink-faint">địa chỉ —</span>
      </Pill>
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
  let text = "địa chỉ cục bộ";
  if (provider === "goong") {
    text = active ? `Goong${left != null ? ` · còn ${count.format(left)}` : ""}` : "Goong · bộ đệm";
  }
  return (
    <Pill
      hint={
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
      }
      className="max-xl:hidden"
    >
      <MapPinnedIcon className={cn("size-4", degraded ? "text-review-ink" : "text-ink-faint")} aria-hidden />
      <span className={cn(degraded ? "font-semibold text-review-ink" : "text-ink-faint")}>{text}</span>
    </Pill>
  );
}

/** Trạng thái luôn hiện (bất biến 7): chế độ, nguồn kết quả, nhật ký, luồng trực tiếp, dịch vụ địa chỉ, giờ hệ thống. */
function StatusCluster() {
  const health = useHealth();
  const replay = useReplay();
  const { status } = useEventStream();
  const identity = useIdentity();
  const h = health.data;
  const apiDown = health.isError;
  const scenario = replay.data?.scenario_id;
  const modeLabel = apiDown ? "Mất kết nối" : h?.mode === "ONLINE" ? "Trực tuyến" : h?.mode === "DEGRADED" ? "Suy giảm" : h?.mode === "OFFLINE" ? "Offline" : "…";
  const modeDot = apiDown ? "bg-destructive" : h?.mode === "ONLINE" ? "bg-ok" : h?.mode === "DEGRADED" ? "bg-review" : "bg-review";
  const streamOk = status === "open";

  return (
    <div className="pointer-events-auto flex items-center gap-2" role="group" aria-label="Trạng thái hệ thống">
      <div className="chrome-surface flex h-9 items-stretch divide-x divide-rule overflow-hidden rounded-full">
        <Pill
          hint={
            <>
              Chế độ vận hành {h?.mode ?? "chưa rõ"}. Trích xuất bằng {h ? (LLM_VI[h.llm_provider] ?? h.llm_provider) : "chưa rõ"}.{" "}
              {streamOk ? "Đang nhận cập nhật trực tiếp." : "Mất luồng cập nhật, đang nối lại."}
            </>
          }
          className={cn(apiDown && "text-p1-ink")}
        >
          <span className="relative grid size-2.5 place-items-center" aria-hidden>
            {streamOk && <span className={cn("absolute inset-0 animate-ping rounded-full opacity-60", modeDot)} />}
            <span className={cn("relative size-2 rounded-full", modeDot)} />
          </span>
          <span className="font-medium">{modeLabel}</span>
          <span className="sr-only">
            {apiDown ? "MẤT API" : (h?.mode ?? "")}. {streamOk ? "Luồng trực tiếp đang mở" : "Đang nối lại luồng"}
          </span>
        </Pill>
        <Pill
          hint={
            !h || apiDown
              ? "Chưa kiểm tra được chuỗi băm của nhật ký quyết định."
              : h.ledger_valid === false
                ? "Chuỗi băm của nhật ký bị lỗi. Xem chi tiết ở Báo cáo."
                : `Nhật ký quyết định hợp lệ, ${h.ledger_entries} bản ghi nối chuỗi SHA-256.`
          }
          className="max-lg:hidden"
        >
          {h?.ledger_valid === false ? (
            <CircleAlertIcon className="size-4 text-p1-ink" aria-label="Nhật ký lỗi" />
          ) : (
            <ShieldCheckIcon className={cn("size-4", h ? "text-ok-ink" : "text-ink-faint")} aria-label="Nhật ký hợp lệ" />
          )}
          <span className="tabular">{h?.ledger_entries ?? "—"}</span>
          <span className="text-ink-faint">nhật ký</span>
        </Pill>
        <GeoPill health={h} apiDown={apiDown} />
        <Pill
          hint={scenario ? `Giờ của kịch bản ${scenario}. Thời gian chờ tính theo đồng hồ này.` : "Giờ hệ thống. Thời gian chờ tính theo đồng hồ này."}
        >
          <time className="font-mono text-[0.8125rem] tabular">{h?.now ? fmtTime(h.now) : "--:--"}</time>
          {scenario && <span className="text-ink-faint max-sm:hidden">kịch bản</span>}
        </Pill>
      </div>
      <Select value={identity.role} onValueChange={(v) => setIdentity(v as Role)}>
        <SelectTrigger
          size="sm"
          aria-label="Vai trò demo"
          className="chrome-surface h-9! min-w-0 rounded-full border-0 px-3 text-[0.8125rem] text-ink"
        >
          <SelectValue />
        </SelectTrigger>
        <SelectContent align="end">
          {DEMO_ROLES.map((r) => (
            <SelectItem key={r.role} value={r.role}>
              {r.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

function TopBar({ pathname }: { pathname: string }) {
  const identity = useIdentity();
  const key = Object.keys(CONTEXT).find((k) => isActive(pathname, k) && k !== "/") ?? (pathname === "/" ? "/" : "");
  return (
    <>
    {/* Dải mờ nền phía trên: nhãn bản đồ không lọt ra sau tiêu đề và cụm trạng thái. */}
    <div
      aria-hidden
      className="pointer-events-none fixed inset-x-0 top-0 z-20 h-20 bg-gradient-to-b from-background/90 via-background/55 to-transparent"
    />
    <header className="pointer-events-none fixed top-4 right-4 left-4 z-30 flex items-start justify-between gap-3 md:left-[88px]">
      <div className="pointer-events-auto min-w-0 leading-tight max-sm:hidden">
        <p className="text-xs text-ink-soft">{CONTEXT[key] ?? PRODUCT_NAME}</p>
        <p className="truncate text-[0.8125rem] font-semibold">
          {roleLabel(identity.role)}
          <span className="font-normal text-ink-faint"> · danh tính demo</span>
        </p>
      </div>
      <StatusCluster />
    </header>
    </>
  );
}

/** Khung bàn trực Kairos: thanh bên nổi (máy tính), thanh dưới (điện thoại), cụm trạng thái nổi phía trên. */
export function ConsoleShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const main = useRef<HTMLElement>(null);
  usePageEntrance(main, pathname);
  return (
    <div className="desk-surface relative min-h-dvh">
      <SideRail pathname={pathname} />
      <TopBar pathname={pathname} />
      <main ref={main} className="min-h-dvh pt-[72px] pb-24 md:pb-4 md:pl-[88px]">{children}</main>
      <BottomNav pathname={pathname} />
    </div>
  );
}
