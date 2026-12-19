/** Định dạng thời gian và số theo kiểu Việt Nam, múi giờ Asia/Ho_Chi_Minh. */
const TZ = "Asia/Ho_Chi_Minh";

const timeFmt = new Intl.DateTimeFormat("vi-VN", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: TZ });
const dateTimeFmt = new Intl.DateTimeFormat("vi-VN", {
  hour: "2-digit",
  minute: "2-digit",
  day: "2-digit",
  month: "2-digit",
  hour12: false,
  timeZone: TZ,
});
const fullFmt = new Intl.DateTimeFormat("vi-VN", {
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour12: false,
  timeZone: TZ,
});

function parse(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function fmtTime(iso: string | null | undefined): string {
  const d = parse(iso);
  return d ? timeFmt.format(d) : "—";
}

/** "14:05 20/11" */
export function fmtDateTime(iso: string | null | undefined): string {
  const d = parse(iso);
  if (!d) return "—";
  const parts = Object.fromEntries(dateTimeFmt.formatToParts(d).map((p) => [p.type, p.value]));
  return `${parts.hour}:${parts.minute} ${parts.day}/${parts.month}`;
}

export function fmtFull(iso: string | null | undefined): string {
  const d = parse(iso);
  return d ? fullFmt.format(d) : "—";
}

/** Số phút giữa hai mốc ISO; null nếu thiếu đồng hồ. */
export function minutesBetween(fromIso: string, toIso: string | null | undefined): number | null {
  const a = parse(fromIso);
  const b = parse(toIso);
  if (!a || !b) return null;
  return Math.max(0, Math.floor((b.getTime() - a.getTime()) / 60000));
}

/** "42 ph", "3 g 05 ph", "2 ngày 4 g" */
export function fmtDuration(min: number | null): string {
  if (min == null) return "—";
  if (min < 60) return `${min} ph`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  if (h < 48) return `${h} g ${String(m).padStart(2, "0")} ph`;
  return `${Math.floor(h / 24)} ngày ${h % 24} g`;
}

export function fmtDurationLong(min: number | null): string {
  if (min == null) return "chưa rõ";
  if (min < 60) return `${min} phút`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `${h} giờ ${m} phút` : `${h} giờ`;
}

const num = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });
export function fmtNum(n: number | null | undefined, digits = 2): string {
  if (n == null || Number.isNaN(n)) return "—";
  return digits === 2 ? num.format(n) : new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(n);
}

const km = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 });
/** Khoảng cách: "50 m", "1 km", "4,5 km" (dưới 1 km làm tròn tới mét, từ 1 km lấy một chữ số thập phân). */
export function fmtMetres(m: number): string {
  const whole = Math.round(m);
  return whole < 1000 ? `${whole} m` : `${km.format(m / 1000)} km`;
}

export function shortHash(h: string | null | undefined, n = 10): string {
  return h ? h.slice(0, n) : "—";
}
