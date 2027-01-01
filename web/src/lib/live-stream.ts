import type { QueryKey } from "@tanstack/react-query";
import { qk } from "@/lib/api/keys";
import type { IncidentView } from "@/lib/api/types";
import { stillOverdue } from "@/lib/overdue";
import { StreamCursor, parseStreamHello } from "@/lib/stream";
import { ALERT_TITLE_VI } from "@/lib/vocab";
import { stalePlansVi } from "@/lib/vocab-ban-do";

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
  /** Ghi một lô cập nhật sự vụ vào bộ đệm hàng đợi trong MỘT lần, không chờ đọc lại. */
  upsertIncidents(views: IncidentView[]): void;
  findIncident(id: string): IncidentView | undefined;
  setStatus(status: StreamStatus): void;
  updateOverdue(update: (prev: OverdueAlert[]) => OverdueAlert[]): void;
  /**
   * `overdueId`: cảnh báo P1 quá hạn của sự vụ này, để nơi hiển thị gộp nhiều cái làm một. `incidentId`: cảnh báo phải
   * làm ngay ở một sự vụ, kèm lối mở phiếu.
   */
  warn(title: string, description: string, overdueId?: string, incidentId?: string): void;
}

/** Tiêu đề thông báo cho các cảnh báo backend gửi kèm `message_vi`; loại chưa biết dùng tiêu đề chung. */
const ALERT_TITLES: Record<string, string> = ALERT_TITLE_VI;

/** Backend cũ không gửi `stream.hello`: coi khoảng đầu sau lần nối đầu là lịch sử phát lại, không báo động lại. */
const HISTORY_WINDOW_MS = 1500;
const RETRY_MS = 3000;
const FLUSH_MS = 400;
/** Không có `requestAnimationFrame` (node) hoặc tab đang ẩn: xả bộ đệm cập nhật sự vụ sau ngần này. */
const VIEW_FLUSH_MS = 50;

/**
 * Luồng SSE `GET /api/events`. Mỗi sự kiện làm mới đúng các truy vấn liên quan (gộp trong 400 ms để không dồn
 * yêu cầu khi phát lại nhanh). Cập nhật sự vụ ghi thẳng vào bộ đệm hàng đợi, gộp theo khung hình: một lô sự kiện
 * dồn dập chỉ vẽ lại hàng đợi một lần. Khi mất kết nối, tự nối lại sau 3 giây với `since=<seq cuối>`.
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

  /** Cập nhật sự vụ đang chờ xả: bản sau thay bản trước của cùng một sự vụ. */
  const pendingViews = new Map<string, IncidentView>();
  let viewRaf: number | undefined;
  let viewTimer: ReturnType<typeof setTimeout> | undefined;

  const cancelViewFlush = () => {
    if (viewRaf !== undefined) {
      cancelAnimationFrame(viewRaf);
      viewRaf = undefined;
    }
    if (viewTimer !== undefined) {
      clearTimeout(viewTimer);
      viewTimer = undefined;
    }
  };
  const flushViews = () => {
    cancelViewFlush();
    if (!pendingViews.size) return;
    const views = Array.from(pendingViews.values());
    pendingViews.clear();
    deps.upsertIncidents(views);
  };
  /** Bỏ cập nhật đang chờ mà không ghi: kho đã khác hẳn (làm mới demo) hoặc luồng vừa đứt. */
  const discardViews = () => {
    cancelViewFlush();
    pendingViews.clear();
  };
  const scheduleViews = () => {
    if (viewRaf !== undefined || viewTimer !== undefined) return;
    const hidden = typeof document !== "undefined" && document.hidden === true;
    if (typeof requestAnimationFrame === "function" && !hidden) {
      viewRaf = requestAnimationFrame(() => {
        viewRaf = undefined;
        flushViews();
      });
    } else {
      viewTimer = setTimeout(() => {
        viewTimer = undefined;
        flushViews();
      }, VIEW_FLUSH_MS);
    }
  };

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
    discardViews();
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
        // Sự kiện đã mang dòng đầy đủ: gộp vào bộ đệm hàng đợi thay vì đọc lại cả danh sách. Sự vụ mới và sự vụ
        // vừa lên P1 xả ngay, không chờ khung hình, để dòng ưu tiên cao nhất hiện tức thì.
        const known = deps.findIncident(view.incident_id);
        pendingViews.set(view.incident_id, view);
        if (!known || (view.priority === "P1" && known.priority !== "P1")) flushViews();
        else scheduleViews();
        schedule(qk.incident(view.incident_id));
      } else {
        // Không đọc được dòng: lần đọc lại danh sách là đường duy nhất để không mất sự vụ.
        schedule(qk.incidents);
      }
      schedule(qk.reviews, qk.health, qk.ledger, qk.sitrep);
    });
    source.addEventListener("plan.proposed", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.plans, qk.teams, qk.incidents, qk.ledger);
    });
    source.addEventListener("plan.decided", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.plans, qk.teams, qk.incidents, qk.ledger, qk.outbox);
    });
    // F23: vùng chặn đường vừa thêm hoặc gỡ: phương án chờ duyệt có thể đã mang cờ "nên đề xuất lại".
    source.addEventListener("closures.changed", (e) => {
      const seq = cursor.track(e.lastEventId);
      const flagged = parse<{ pending_plans_flagged?: unknown[] }>(e)?.pending_plans_flagged?.length ?? 0;
      if (flagged > 0 && !isHistory(seq)) deps.warn("Lớp chặn đường vừa đổi", stalePlansVi(flagged));
      schedule(qk.closures, qk.plans, qk.ledger);
    });
    source.addEventListener("outbox", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.outbox);
    });
    // F15: thẻ của đội đổi (cập nhật, thu hồi, đội nhận qua kênh nhắn tin); F18: hàng chờ người có thẩm quyền.
    for (const [name, keys] of [
      ["card.upserted", [qk.teamCards]],
      ["card.revoked", [qk.teamCards]],
      ["policy.pending", [qk.policyPending, qk.ledger]],
      ["policy.decided", [qk.policyPending, qk.ledger, qk.outbox]],
    ] as const) {
      source.addEventListener(name, (e: MessageEvent<string>) => {
        cursor.track(e.lastEventId);
        schedule(...keys);
      });
    }
    source.addEventListener("replay", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.replay, qk.health);
    });
    // Bật/tắt đánh giá độc lập đổi phần che đề xuất của máy trên mọi sự vụ đang có, nên đọc lại cả danh sách lẫn chi tiết.
    source.addEventListener("blind_mode", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.blindMode, qk.incidents, ["incident"]);
    });
    // F19: bàn khác (hoặc bộ theo dõi mạng) vừa đổi chế độ, hay mạng đã ổn định lại.
    for (const name of ["mode.changed", "mode.suggestion"]) {
      source.addEventListener(name, (e: MessageEvent<string>) => {
        cursor.track(e.lastEventId);
        schedule(qk.mode, qk.health, qk.ledger);
      });
    }
    // F21: máy vừa mô tả xong ảnh, hoặc bàn khác vừa ghi kết luận cờ ảnh. Sự kiện chỉ mang mã, khối Ảnh đọc lại chi tiết.
    for (const name of ["image", "image_flag"]) {
      source.addEventListener(name, (e: MessageEvent<string>) => {
        cursor.track(e.lastEventId);
        const id = parse<{ incident_id?: string }>(e)?.incident_id;
        schedule(id ? qk.incident(id) : ["incident"], qk.ledger);
        if (name === "image_flag") schedule(qk.incidents); // cờ "Ảnh cần xem" trên dòng hàng đợi
      });
    }
    // F13 T039: bàn khác vừa dừng hoặc bật lại tự động hóa thì nhãn "ĐÃ DỪNG" phải đổi ngay, không chờ lượt đọc lại.
    source.addEventListener("automation", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.automation, qk.ledger);
    });
    // F32 T044: có câu trả lời, hay một đợt điểm danh vừa đổi trạng thái (AC-F32-20).
    source.addEventListener("checkin", (e) => {
      cursor.track(e.lastEventId);
      schedule(qk.checkins, ["households"], qk.ledger);
    });
    // F36: thẻ gửi bàn 113 mô phỏng vừa đổi trạng thái, hoặc bàn đó vừa trả lời.
    for (const name of ["handoff.state", "handoff.status"]) {
      source.addEventListener(name, (e: MessageEvent<string>) => {
        cursor.track(e.lastEventId);
        schedule(qk.interop);
      });
    }
    source.addEventListener("alert", (e) => {
      const seq = cursor.track(e.lastEventId);
      const data = parse<{ kind?: string; incident_id?: string; message_vi?: string }>(e);
      const inDanger = data?.kind === "DAN_CON_NGUY_HIEM" ? data.incident_id : undefined;
      // Dòng SSE của sự vụ có thể bị che (đánh giá độc lập) nên không tới được hàng đợi: đọc lại để cờ hiện ngay.
      if (inDanger) schedule(qk.incidents, qk.callbackQueue, qk.incident(inDanger));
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
            id,
          );
        }
      } else if (data?.kind && typeof data.message_vi === "string" && data.message_vi && !isHistory(seq)) {
        // Cảnh báo khác của backend (ví dụ khi lập phương án) đã kèm lời tiếng Việt: báo nguyên văn.
        const inc = data.incident_id ? deps.findIncident(data.incident_id) : undefined;
        const who = data.incident_id ? `Sự vụ ${inc?.ticket_code ?? data.incident_id}: ` : "";
        deps.warn(ALERT_TITLES[data.kind] ?? "Cảnh báo từ hệ thống", `${who}${data.message_vi}`, undefined, inDanger);
      }
      schedule(qk.ledger);
    });
    source.onerror = () => {
      source.close();
      if (es === source) es = null;
      discardViews();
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
    discardViews();
  };
}
