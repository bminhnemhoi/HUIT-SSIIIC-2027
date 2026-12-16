import type { QueryKey } from "@tanstack/react-query";
import { qk } from "@/lib/api/keys";
import type { IncidentView } from "@/lib/api/types";
import { stillOverdue } from "@/lib/overdue";
import { StreamCursor, parseStreamHello } from "@/lib/stream";
import { ALERT_TITLE_VI } from "@/lib/vocab";

export type StreamStatus = "connecting" | "open" | "closed";

export interface OverdueAlert {
  incidentId: string;
  receivedAt: number;
}

/** Phần của EventSource mà luồng dùng. Kiểm thử thay bằng bản giả (test/live-stream.test.mjs). */
export interface EventSourceLike {
  onopen: ((ev: Event) => unknown) | null;
  onerror: ((ev: Event) => unknown) | null;
  addEventListener(type: string, listener: (e: MessageEvent) => void): void;
  close(): void;
}

export interface StreamDeps {
  /** Mở `GET /api/events?since=<since>`; `null` là kết nối không có `since`, bắt đầu từ số cuối. */
  open(since: number | null): EventSourceLike;
  /** Làm mới truy vấn theo khóa; không có khóa thì làm mới mọi truy vấn. */
  invalidate(key?: QueryKey): void;
  /** Cập nhật ngay dòng sự vụ trong bộ đệm hàng đợi, không chờ đọc lại. */
  upsertIncident(view: IncidentView): void;
  findIncident(id: string): IncidentView | undefined;
  setStatus(status: StreamStatus): void;
  updateOverdue(update: (prev: OverdueAlert[]) => OverdueAlert[]): void;
  warn(title: string, description: string): void;
}

/** Tiêu đề thông báo cho các cảnh báo backend gửi kèm `message_vi`; loại chưa biết dùng tiêu đề chung. */
const ALERT_TITLES: Record<string, string> = ALERT_TITLE_VI;

/** Backend cũ không gửi `stream.hello`: coi khoảng đầu sau lần nối đầu là lịch sử phát lại, không báo động lại. */
const HISTORY_WINDOW_MS = 1500;
const RETRY_MS = 3000;
const FLUSH_MS = 400;

/**
 * Luồng SSE `GET /api/events`. Mỗi sự kiện làm mới đúng các truy vấn liên quan (gộp trong 400 ms để không dồn
 * yêu cầu khi phát lại nhanh). Khi mất kết nối, tự nối lại sau 3 giây với `since=<seq cuối>`.
 *
 * Phục hồi (hợp đồng C1, xem lib/stream.ts): `stream.hello` cho biết phiên backend. Phiên đổi (backend khởi động
 * lại) thì xóa trạng thái cục bộ và nối lại từ 0; `stream.reset` (làm mới dữ liệu demo) thì xóa trạng thái cục bộ
 * và đọc tiếp từ 0 trên chính kết nối đó. Sau mỗi lần nối lại, mọi truy vấn được làm mới, nên kể cả backend cũ
 * chưa có hai sự kiện này thì dữ liệu trên màn hình cũng không đứng yên.
 *
 * Trả về hàm dừng luồng.
 */
export function startEventStream(deps: StreamDeps): () => void {
  let es: EventSourceLike | null = null;
  const cursor = new StreamCursor();
  let firstConnection = true;
  /** Vừa mất luồng: khi nối lại được thì đọc lại mọi truy vấn. */
  let lostStream = false;
  let openedAt = 0;
  let resyncedAt = -Infinity;
  let retryTimer: ReturnType<typeof setTimeout> | undefined;
  let flushTimer: ReturnType<typeof setTimeout> | undefined;
  let disposed = false;
  const pending = new Map<string, QueryKey>();

  const flush = () => {
    flushTimer = undefined;
    pending.forEach((key) => deps.invalidate(key));
    pending.clear();
  };
  const schedule = (...keys: QueryKey[]) => {
    keys.forEach((k) => pending.set(JSON.stringify(k), k));
    if (flushTimer === undefined) flushTimer = setTimeout(flush, FLUSH_MS);
  };
  const refreshAll = () => {
    clearTimeout(flushTimer);
    flushTimer = undefined;
    pending.clear();
    deps.invalidate();
  };
  /** Kho phía backend đã khác hẳn: cảnh báo cũ thuộc về sự vụ không còn, mọi truy vấn phải đọc lại. */
  const forgetLocalState = () => {
    deps.updateOverdue(() => []);
    refreshAll();
  };
  const reconnectIn = (ms: number) => {
    clearTimeout(retryTimer);
    retryTimer = setTimeout(connect, ms);
  };
  const isHistory = (seq: number | null) =>
    cursor.isHistory(seq) ?? (firstConnection && Date.now() - openedAt < HISTORY_WINDOW_MS);
  const parse = <T>(e: MessageEvent): T | null => {
    try {
      return JSON.parse(e.data as string) as T;
    } catch {
      return null;
    }
  };

  function connect() {
    if (disposed) return;
    deps.setStatus("connecting");
    const source = deps.open(cursor.positioned ? cursor.lastSeq : null);
    es = source;
    source.onopen = () => {
      openedAt = Date.now();
      deps.setStatus("open");
      // Có thể đã lỡ sự kiện, hoặc backend vừa khởi động lại mà không báo được (bản cũ): đọc lại tất cả.
      if (lostStream) refreshAll();
      lostStream = false;
    };
    source.addEventListener("stream.hello", (e) => {
      const h = parseStreamHello(e.data as string);
      if (!h) return;
      const wasUnpositioned = !cursor.positioned;
      if (cursor.hello(h) === "continue") {
        // Kết nối mở KHÔNG có `since`: giờ mới biết vị trí, đọc lại mọi truy vấn để không lỡ sự kiện nào giữa lần
        // đọc ban đầu và luồng. Kết nối đã có `since` không cần đọc lại chỉ vì `hello`.
        if (wasUnpositioned) refreshAll();
        return;
      }
      // Backend đã khởi động lại: since cũ không còn nghĩa. Con trỏ hết vị trí nên lần nối lại mở không có `since`
      // (ngay, trừ khi vừa làm thế).
      forgetLocalState();
      source.close();
      es = null;
      deps.setStatus("connecting");
      const now = Date.now();
      reconnectIn(now - resyncedAt < RETRY_MS ? RETRY_MS : 0);
      resyncedAt = now;
    });
    source.addEventListener("stream.reset", (e) => {
      const h = parseStreamHello(e.data as string);
      if (h) cursor.reset(h);
      else {
        cursor.lastSeq = 0;
        cursor.positioned = true;
      }
      forgetLocalState();
    });
    source.addEventListener("incident.upserted", (e) => {
      cursor.track(e.lastEventId);
      const view = parse<IncidentView>(e);
      if (view) {
        deps.upsertIncident(view);
        schedule(qk.incident(view.incident_id));
      }
      schedule(qk.incidents, qk.reviews, qk.health, qk.ledger, qk.sitrep);
    });
    source.addEventListener("plan.proposed", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.plans, qk.teams, qk.incidents, qk.ledger);
    });
    source.addEventListener("plan.decided", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.plans, qk.teams, qk.incidents, qk.ledger, qk.outbox);
    });
    source.addEventListener("outbox", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.outbox);
    });
    source.addEventListener("replay", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.replay, qk.health);
    });
    // Bật/tắt đánh giá độc lập đổi phần che đề xuất của máy trên mọi sự vụ đang có, nên đọc lại cả danh sách lẫn chi tiết.
    source.addEventListener("blind_mode", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.blindMode, qk.incidents, ["incident"]);
    });
    source.addEventListener("alert", (e) => {
      const seq = cursor.track(e.lastEventId);
      const data = parse<{ kind?: string; incident_id?: string; message_vi?: string }>(e);
      if (data?.kind === "P1_QUA_HAN" && data.incident_id) {
        const id = data.incident_id;
        deps.updateOverdue((prev) =>
          prev.some((a) => a.incidentId === id) ? prev : [...prev, { incidentId: id, receivedAt: Date.now() }],
        );
        const inc = deps.findIncident(id);
        // Không báo nếu sự vụ đã kịp có đội hoặc đã đóng khi cảnh báo tới.
        if (!isHistory(seq) && (!inc || stillOverdue(inc))) {
          deps.warn(
            "P1 quá hạn chưa có đội",
            `Sự vụ ${inc?.ticket_code ?? id}: cần điều động hoặc đề nghị cấp trên hỗ trợ.`,
          );
        }
      } else if (data?.kind && typeof data.message_vi === "string" && data.message_vi && !isHistory(seq)) {
        // Cảnh báo khác của backend (ví dụ khi lập phương án) đã kèm lời tiếng Việt: báo nguyên văn.
        const inc = data.incident_id ? deps.findIncident(data.incident_id) : undefined;
        const who = data.incident_id ? `Sự vụ ${inc?.ticket_code ?? data.incident_id}: ` : "";
        deps.warn(ALERT_TITLES[data.kind] ?? "Cảnh báo từ hệ thống", `${who}${data.message_vi}`);
      }
      schedule(qk.ledger);
    });
    source.onerror = () => {
      source.close();
      if (es === source) es = null;
      if (disposed) return;
      firstConnection = false;
      lostStream = true;
      deps.setStatus("closed");
      reconnectIn(RETRY_MS);
    };
  }

  connect();
  return () => {
    disposed = true;
    es?.close();
    clearTimeout(retryTimer);
    clearTimeout(flushTimer);
  };
}
