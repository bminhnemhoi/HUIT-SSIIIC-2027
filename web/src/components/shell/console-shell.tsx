"use client";

import { cn } from "@/lib/utils";
import {
  BoxIcon,
  CircleAlertIcon,
  FileTextIcon,
  GlobeIcon,
  HistoryIcon,
  KeyboardIcon,
  MapPinnedIcon,
  MegaphoneIcon,
  MoonIcon,
  RadarIcon,
  RouteIcon,
  ShieldCheckIcon,
  ShieldQuestionMarkIcon,
  SunIcon,
  UsersRoundIcon,
  WavesIcon,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { usePageEntrance } from "@/lib/motion";
import { useLightTheme } from "@/lib/console-theme";
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useGeoStatus, useHealth, useReplay } from "@/lib/api/queries";
import { useAutomation } from "@/lib/api/gd1-queries";
import { usePolicyWaiting } from "@/lib/api/queries-policy";
import type { GeoStatus, Health, Role } from "@/lib/api/types";
import { AccountMenu } from "@/components/auth/account-menu";
import { AutomationSwitch } from "@/components/console/automation-switch";
import { MoreMenu } from "@/components/shell/more-menu";
import { useAuth } from "@/lib/auth";
import { ModeNotice } from "@/components/console/mode-notice";
import { WaitingBubble, waitingVi } from "@/components/console/policy-queue";
import { PRODUCT_NAME } from "@/lib/config";
import { useEventStream } from "@/lib/events";
import { fmtTime } from "@/lib/format";
import { DEMO_ROLES, setIdentity, useIdentity } from "@/lib/identity";

type NavItem = { href: string; label: string; short: string; icon: typeof RadarIcon; mobile?: boolean };

const NAV: NavItem[] = [
  { href: "/", label: "Bàn trực", short: "Bàn trực", icon: RadarIcon, mobile: true },
  { href: "/dieu-dong", label: "Điều động", short: "Điều động", icon: RouteIcon, mobile: true },
  { href: "/doi", label: "Thẻ nhiệm vụ của đội", short: "Đội", icon: UsersRoundIcon, mobile: true },
  { href: "/bao-cao", label: "Báo cáo và nhật ký", short: "Báo cáo", icon: FileTextIcon, mobile: true },
  { href: "/dien-tap", label: "Diễn tập và phát lại", short: "Diễn tập", icon: HistoryIcon, mobile: true },
  { href: "/sa-ban", label: "Sa bàn nước dâng (mô phỏng)", short: "Sa bàn", icon: WavesIcon },
  { href: "/toan-canh", label: "Toàn cảnh 3D Đông Hòa", short: "Toàn cảnh", icon: BoxIcon },
  { href: "/ca-nuoc", label: "Atlas cả nước (mô phỏng)", short: "Cả nước", icon: GlobeIcon },
];

/** Từ 860 px trở xuống thanh icon nằm ở đáy (H-05). Giữ đúng một mốc cho cả khung và Bàn trực. */
export const NARROW_QUERY = "(max-width: 860px)";

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href);
}

/** Ngữ cảnh của từng màn, hiện ở góc trên trái (trừ Bàn trực: ở đó bản đồ và hàng đợi đã nói đủ). */
const CONTEXT: Record<string, string> = {
  "/dieu-dong": "Điều động",
  "/doi": "Hiện trường",
  "/bao-cao": "Báo cáo",
  "/dien-tap": "Diễn tập",
  "/sa-ban": "Sa bàn nước dâng",
  "/toan-canh": "Toàn cảnh 3D",
  "/ca-nuoc": "Toàn quốc",
  "/tinh": "Tổng quan theo xã",
  "/diem-danh": "Điểm danh an toàn",
  "/ban-113": "Bàn 113 (mô phỏng)",
  "/phan-anh": "Phản ánh về dữ liệu cá nhân",
};

/** Chế độ sáng/tối của bàn trực: đọc thẳng thuộc tính mà script đầu trang đặt trước khi vẽ. */
function useConsoleTheme() {
  const light = useLightTheme();
  const toggle = () => {
    const next = !light;
    const root = document.documentElement;
    // Giữ lớp dark/light khớp thuộc tính data-theme: biến thể dark của Tailwind đọc theo lớp (F41 T044).
    root.classList.toggle("light", next);
    root.classList.toggle("dark", !next);
    if (next) root.dataset.theme = "light";
    else delete root.dataset.theme;
    try {
      localStorage.setItem("theme.console", next ? "light" : "dark");
    } catch {
      /* trình duyệt chặn bộ nhớ: chỉ đổi trong phiên này */
    }
  };
  return { light, toggle };
}

const RAIL_BUTTON =
  "grid size-10 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink";

function RailTip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>{children}</TooltipTrigger>
      <TooltipContent side="right">{label}</TooltipContent>
    </Tooltip>
  );
}

/** Màn Điều động có hàng "Chờ người có thẩm quyền" (F18 T045): số việc đang chờ hiện ngay trên lối vào. */
const DISPATCH = "/dieu-dong";

function RailLink({ item, active, waiting }: { item: NavItem; active: boolean; waiting: number }) {
  const Icon = item.icon;
  return (
    <RailTip label={item.label}>
      <Link
        href={item.href}
        aria-label={item.label + waitingVi(waiting)}
        aria-current={active ? "page" : undefined}
        className={cn(RAIL_BUTTON, "relative", active && "bg-ink text-background hover:bg-ink hover:text-background")}
      >
        <Icon className="size-[18px]" strokeWidth={1.75} aria-hidden />
        <WaitingBubble n={waiting} />
      </Link>
    </RailTip>
  );
}

const SHORTCUTS: [string, string][] = [
  ["↑ ↓ hoặc J K", "chuyển sự vụ"],
  ["/", "tìm mã, xã, tên cũ"],
  ["G", "ghim vị trí"],
  ["C", "nhập cuộc gọi"],
  ["M", "ẩn hoặc hiện các khối"],
  ["Esc", "lùi một bước"],
  ["?", "mở bảng này"],
];

/** Bảng phím tắt của Bàn trực (F12 T063): mở bằng icon cuối thanh icon hoặc phím "?", Esc đóng và trả tiêu điểm. */
function ShortcutHelp({ open, onClose }: { open: boolean; onClose: () => void }) {
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (open) panel.current?.focus();
  }, [open]);
  if (!open) return null;
  return (
    <div
      ref={panel}
      role="dialog"
      aria-label="Phím tắt"
      tabIndex={-1}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) onClose();
      }}
      className="fixed bottom-2 left-16 z-50 w-64 rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink shadow-float max-[860px]:bottom-16 max-[860px]:left-2"
    >
      <p className="mb-2 font-semibold">Phím tắt</p>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
        {SHORTCUTS.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="font-semibold whitespace-nowrap tabular">{k}</dt>
            <dd className="text-ink-soft">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function useShortcutHelp(enabled: boolean) {
  const [open, setOpen] = useState(false);
  const back = useRef<HTMLElement | null>(null);
  const show = () => {
    back.current = document.activeElement as HTMLElement | null;
    setOpen(true);
  };
  const close = () => {
    setOpen(false);
    back.current?.focus({ preventScroll: true });
  };
  useEffect(() => {
    if (!enabled) return;
    // Pha bắt (capture): khi bảng đang mở, Esc chỉ đóng bảng, không lùi bước ở Bàn trực.
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t?.closest("input, textarea, select, [contenteditable='true']")) return;
      if (e.key === "?" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        e.stopImmediatePropagation();
        setOpen((v) => {
          if (!v) back.current = document.activeElement as HTMLElement | null;
          return !v;
        });
      } else if (e.key === "Escape" && open) {
        e.preventDefault();
        e.stopImmediatePropagation();
        setOpen(false);
        back.current?.focus({ preventScroll: true });
      }
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [enabled, open]);
  return { open, show, close, toggle: () => (open ? close() : show()) };
}

/** Biểu tượng Kairos (hướng B của `design/logo/`): vòng trực hở một góc cho đúng một điểm cần chốt. */
function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden>
      <path d="M28 16A12 12 0 1 1 16 4v4a8 8 0 1 0 8 8h4Z" fill="currentColor" />
      <circle cx="24" cy="8" r="4" className="fill-primary" />
    </svg>
  );
}

function SideRail({ pathname, onKeys, keysOpen }: { pathname: string; onKeys?: () => void; keysOpen: boolean }) {
  const { light, toggle } = useConsoleTheme();
  const waiting = usePolicyWaiting();
  return (
    <nav
      aria-label="Màn hình"
      className="fixed inset-y-0 left-0 z-40 hidden w-14 flex-col items-center border-r border-rule bg-panel py-2 min-[861px]:flex"
    >
      <Link
        href="/"
        aria-label={`${PRODUCT_NAME}, về bàn trực`}
        className="mb-3 grid size-10 place-items-center rounded-control text-ink transition-colors hover:bg-secondary"
      >
        <BrandMark className="size-8" />
      </Link>
      <div className="flex flex-col items-center gap-1">
        {NAV.slice(0, 5).map((n) => (
          <RailLink key={n.href} item={n} active={isActive(pathname, n.href)} waiting={n.href === DISPATCH ? waiting : 0} />
        ))}
        <span className="my-2 h-px w-6 bg-rule-strong" aria-hidden />
        {NAV.slice(5).map((n) => (
          <RailLink key={n.href} item={n} active={isActive(pathname, n.href)} waiting={0} />
        ))}
        <MoreMenu side="right" className={RAIL_BUTTON} />
      </div>
      <div className="mt-auto flex flex-col items-center gap-1">
        {onKeys && (
          <RailTip label="Phím tắt (?)">
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={onKeys}
              aria-label="Phím tắt"
              aria-expanded={keysOpen}
              className={cn(RAIL_BUTTON, keysOpen && "bg-secondary text-ink")}
            >
              <KeyboardIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />
            </button>
          </RailTip>
        )}
        <RailTip label="Cổng người dân">
          <a href="/gui-yeu-cau" target="_blank" rel="noreferrer" aria-label="Mở cổng người dân trong thẻ mới" className={RAIL_BUTTON}>
            <MegaphoneIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />
          </a>
        </RailTip>
        <RailTip label={light ? "Chế độ tối" : "Chế độ sáng"}>
          <button
            type="button"
            onClick={toggle}
            aria-label={light ? "Chuyển sang chế độ tối" : "Chuyển sang chế độ sáng"}
            className={RAIL_BUTTON}
          >
            {light ? <MoonIcon className="size-[18px]" strokeWidth={1.75} aria-hidden /> : <SunIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />}
          </button>
        </RailTip>
      </div>
    </nav>
  );
}

/** Rộng theo chữ của từng mục: chia đều sáu cột thì "Điều động" xuống hai dòng và bị cắt ở màn 390. */
const BOTTOM_ITEM =
  "flex min-w-11 flex-auto flex-col items-center justify-center gap-0.5 rounded-control text-xs font-medium whitespace-nowrap transition-colors";

function BottomNav({ pathname }: { pathname: string }) {
  const waiting = usePolicyWaiting();
  return (
    <nav
      aria-label="Màn hình"
      className="fixed inset-x-0 bottom-0 z-40 flex h-13 gap-0.5 border-t border-rule bg-panel px-1 pt-0.5 pb-1 min-[861px]:hidden"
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
              BOTTOM_ITEM,
              "relative",
              active ? "bg-ink text-background" : "text-ink-soft",
            )}
          >
            <Icon className="size-[18px]" strokeWidth={1.75} aria-hidden />
            {n.short}
            {n.href === DISPATCH && waiting > 0 && (
              <>
                <span className="sr-only">{waitingVi(waiting)}</span>
                <WaitingBubble n={waiting} />
              </>
            )}
          </Link>
        );
      })}
      <MoreMenu
        side="top"
        className={cn(BOTTOM_ITEM, "text-ink-soft")}
      >
        Khác
      </MoreMenu>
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
            "inline-flex h-full items-center gap-2 px-2 text-ui-sm whitespace-nowrap transition-colors hover:bg-secondary/60 focus-visible:bg-secondary/60",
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
  if (apiDown || !health) return null;
  const provider = g?.provider ?? s?.provider ?? "none";
  const active = g?.active ?? s?.active ?? false;
  const reason = g?.reason ?? s?.reason_vi ?? "";
  const calls = g?.calls_today ?? s?.calls_today ?? 0;
  const ours = s ? Math.max(0, s.daily_limit - calls) : null;
  const goongLeft = g ? g.quota_remaining : (s?.quota_remaining ?? null);
  const left = ours != null && goongLeft != null ? Math.min(ours, goongLeft) : (ours ?? goongLeft);
  // Đang ONLINE mà Goong không dùng được (thiếu khóa, ngắt mạch, hết lượt): tô màu cảnh báo.
  const degraded = provider === "goong" && !active && health.mode === "ONLINE";
  // Dải trạng thái giữ gọn (H-06): chỉ hiện mục này khi dịch vụ địa chỉ có trục trặc.
  if (!degraded) return null;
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

/**
 * Trạng thái luôn hiện (bất biến 7): chế độ, nhật ký, giờ hệ thống và menu tài khoản.
 * `strip`: dải phẳng cao 44 px, dính đầu khối chi tiết của Bàn trực (H-05). Mặc định: viên nổi ở thanh trên các màn khác.
 */
export function StatusCluster({ strip = false }: { strip?: boolean }) {
  const health = useHealth();
  const replay = useReplay();
  const { status } = useEventStream();
  const identity = useIdentity();
  const { session } = useAuth();
  const automation = useAutomation();
  const h = health.data;
  const apiDown = health.isError;
  const scenario = replay.data?.scenario_id;
  const automationStopped = automation.data?.state === "DA_DUNG";
  const modeLabel = apiDown ? "Mất kết nối" : h?.mode === "ONLINE" ? "Trực tuyến" : h?.mode === "DEGRADED" ? "Suy giảm" : h?.mode === "OFFLINE" ? "Offline" : "…";
  const modeDot = apiDown ? "bg-destructive" : h?.mode === "ONLINE" ? "bg-ok" : "bg-review";
  const streamOk = status === "open";

  const pills = (
    <>
      <AutomationSwitch
        hint={
          <>
            Trích xuất bằng {h ? (LLM_VI[h.llm_provider] ?? h.llm_provider) : "chưa rõ"}.{" "}
            {streamOk ? "Đang nhận cập nhật trực tiếp." : "Mất luồng cập nhật, đang nối lại."}
          </>
        }
        className={cn(apiDown && "text-p1-ink")}
      >
        <span className="relative grid size-2.5 place-items-center" aria-hidden>
          {streamOk && <span className={cn("absolute inset-0 animate-ping rounded-full opacity-60 motion-reduce:hidden", modeDot)} />}
          <span className={cn("relative size-2 rounded-full", modeDot)} />
        </span>
        <span data-design-component="mode" className="font-semibold forced-colors:px-1">
          {modeLabel}
        </span>
        <span className="sr-only">
          {apiDown ? "MẤT API" : (h?.mode ?? "")}. {streamOk ? "Luồng trực tiếp đang mở" : "Đang nối lại luồng"}
        </span>
      </AutomationSwitch>
      <Pill
        hint={
          h?.ledger_valid === false
            ? "Chuỗi băm của nhật ký bị lỗi. Xem chi tiết ở Báo cáo."
            : !h || apiDown
              ? "Chưa kiểm tra được chuỗi băm của nhật ký quyết định."
              : `Nhật ký quyết định hợp lệ, ${h.ledger_entries} bản ghi nối chuỗi SHA-256.`
        }
        className={cn(!strip && "max-lg:hidden", strip && "max-[420px]:hidden")}
      >
        {h?.ledger_valid === false ? (
          <CircleAlertIcon className="size-4 text-p1-ink" aria-label="Nhật ký lỗi" />
        ) : !h || apiDown ? (
          <ShieldQuestionMarkIcon className="size-4 text-ink-faint" aria-label="Chưa kiểm tra được nhật ký" />
        ) : (
          <ShieldCheckIcon className="size-4 text-ok-ink" aria-label="Nhật ký hợp lệ" />
        )}
        <span>
          <span className="font-semibold tabular">{h?.ledger_entries ?? "—"}</span> <span
            className={cn("text-ink-soft", strip && "max-[1180px]:sr-only", strip && (scenario || (h?.ledger_entries ?? 0) > 999) && "sr-only")}
          >
            nhật ký
          </span>
        </span>
      </Pill>
      <GeoPill health={h} apiDown={apiDown} />
      <Pill
        hint={scenario ? `Giờ của kịch bản ${scenario}. Thời gian chờ tính theo đồng hồ này.` : "Giờ hệ thống. Thời gian chờ tính theo đồng hồ này."}
      >
        <time className="font-mono text-ui-sm tabular">{h?.now ? fmtTime(h.now) : "--:--"}</time>
        {scenario && <span className="text-ink-faint max-sm:hidden">kịch bản</span>}
      </Pill>
    </>
  );

  const account = session ? (
    <AccountMenu session={session} className={strip ? "ml-auto h-full pr-1.5 pl-2" : "chrome-surface h-9 rounded-full px-3"} />
  ) : (
    <Select value={identity.role} onValueChange={(v) => setIdentity(v as Role)}>
      <SelectTrigger
        size="sm"
        aria-label="Vai trò demo"
        className={cn(
          "min-w-0 border-0 text-ui-sm font-semibold text-ink shadow-none",
          strip ? "ml-auto h-full! gap-1 rounded-none bg-transparent pr-1.5 pl-2 hover:bg-secondary" : "chrome-surface h-9! rounded-full px-3",
        )}
      >
        <SelectValue />
      </SelectTrigger>
      <SelectContent align="end">
        <SelectGroup>
          <SelectLabel>Danh tính demo</SelectLabel>
          {DEMO_ROLES.map((r) => (
            <SelectItem key={r.role} value={r.role}>
              {r.label}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );

  // Nhãn dừng nằm ở dòng riêng để không chèn mất tên vai, nhật ký hay giờ.
  const stoppedLabel = automationStopped && (
    <p role="status" className="shrink-0 bg-review-soft px-3 py-1.5 text-ui-sm font-semibold text-review-ink">
      Tự động hóa: ĐÃ DỪNG
    </p>
  );

  if (strip) {
    return (
      <div className="shrink-0">
        <div className="flex h-11 items-stretch divide-x divide-rule" role="group" aria-label="Trạng thái hệ thống">
          {pills}
          {account}
        </div>
        {stoppedLabel}
        <ModeNotice />
      </div>
    );
  }
  return (
    <div className="pointer-events-auto flex items-center gap-2" role="group" aria-label="Trạng thái hệ thống">
      <div className="chrome-surface flex h-9 items-stretch divide-x divide-rule overflow-hidden rounded-full">{pills}</div>
      {account}
      {stoppedLabel}
      <ModeNotice />
    </div>
  );
}

/**
 * Khối dính mép dùng chung (H-05, H-06). Cột phải: dải trạng thái 44 px ở trên, nội dung bên dưới, bo góc dưới trái.
 * Khối trái: sát thanh icon, bo góc dưới phải. Màn hẹp (≤ 860 px): khối trái thành tấm ở nửa dưới, bo hai góc trên.
 */
export const DOCK_RIGHT = "fixed top-0 right-0 z-30 flex flex-col overflow-hidden border-b border-rule bg-panel shadow-float";
export const DOCK_RIGHT_WIDE = "max-h-[calc(100dvh-56px)] w-[400px] rounded-bl-frame border-l max-[1180px]:w-[372px]";
export const DOCK_LEFT = "fixed z-20 flex flex-col overflow-hidden border-rule bg-panel shadow-float";
export const DOCK_LEFT_WIDE =
  "top-0 left-14 max-h-[calc(100dvh-44px)] w-[348px] rounded-br-frame border-r border-b max-[1180px]:w-[300px]";
export const DOCK_SHEET = "inset-x-0 bottom-13 max-h-[46dvh] rounded-t-frame border-t";

/** Các màn có bản đồ phủ kín: tự dựng cột phải (có dải trạng thái) như Bàn trực. */
const MAP_ROUTES = ["/", "/dieu-dong", "/doi", "/tinh", "/diem-danh"];

/** Màn không có bản đồ: dải trạng thái dính mép trên phải; tên màn chỉ cho trình đọc màn hình. */
function TopBar({ pathname, onHeight }: { pathname: string; onHeight: (px: number) => void }) {
  const key = Object.keys(CONTEXT).find((k) => isActive(pathname, k)) ?? "";
  const bar = useRef<HTMLElement>(null);
  // Dải này cao thêm khi có dòng "ĐÃ DỪNG" hay dòng chế độ (F19 T021): đo thật để nội dung bên dưới không bị che.
  useEffect(() => {
    if (!bar.current) return;
    const seen = new ResizeObserver(([e]) => e && onHeight(Math.round(e.borderBoxSize[0]?.blockSize ?? 44)));
    seen.observe(bar.current);
    return () => seen.disconnect();
  }, [onHeight]);
  return (
    <header
      ref={bar}
      className={cn(
        DOCK_RIGHT,
        "w-[424px] rounded-bl-frame border-l max-[1180px]:w-[372px] max-[860px]:left-0 max-[860px]:w-auto max-[860px]:rounded-none max-[860px]:border-l-0",
      )}
    >
      <p className="sr-only">{CONTEXT[key] ?? PRODUCT_NAME}</p>
      <StatusCluster strip />
    </header>
  );
}

/**
 * Khung bàn trực: thanh icon dính mép trái (máy tính) hoặc dính đáy (≤ 860 px). Bàn trực tự dựng dải trạng thái trong
 * khối chi tiết; các màn khác dùng thanh trên nổi.
 */
export function ConsoleShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const desk = pathname === "/";
  const fullMap = MAP_ROUTES.some((r) => (r === "/" ? pathname === "/" : isActive(pathname, r)));
  const main = useRef<HTMLElement>(null);
  const keys = useShortcutHelp(desk);
  const [barHeight, setBarHeight] = useState(44);
  usePageEntrance(main, pathname);
  return (
    <div className="relative min-h-dvh bg-background">
      <SideRail pathname={pathname} onKeys={desk ? keys.toggle : undefined} keysOpen={keys.open} />
      {!fullMap && <TopBar pathname={pathname} onHeight={setBarHeight} />}
      <main
        ref={main}
        className={cn("min-h-dvh", fullMap ? "min-[861px]:pl-14" : "pb-24 min-[861px]:pb-0 min-[861px]:pl-14")}
        // `--bar-h`: phần tử dính (`sticky`) trong màn đứng ngay dưới thanh trên, thanh cao thêm thì nó xuống theo.
        style={fullMap ? undefined : ({ paddingTop: barHeight, "--bar-h": `${barHeight}px` } as CSSProperties)}
      >
        {children}
      </main>
      <BottomNav pathname={pathname} />
      <ShortcutHelp open={keys.open} onClose={keys.close} />
    </div>
  );
}
