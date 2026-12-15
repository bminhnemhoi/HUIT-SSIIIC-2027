/**
 * Phục hồi luồng sự kiện SSE `GET /api/events?since=N` (hợp đồng C1).
 *
 * Mỗi kết nối, backend gửi trước sự kiện `stream.hello` (không có id) với `{boot_id, last_seq}`. Khi backend
 * khởi động lại hoặc dữ liệu demo được làm mới, số thứ tự sự kiện đếm lại từ đầu; backend khi đó gửi
 * `stream.reset` rồi phát lại từ 0. Nếu web vẫn giữ `since` cũ, nó sẽ đứng im mà thanh trạng thái vẫn ghi
 * "Cập nhật trực tiếp". Con trỏ dưới đây giữ `since`, phiên backend và ranh giới lịch sử; thuần TypeScript để
 * kiểm thử bằng `node --test` (test/stream.test.mjs).
 */

export interface StreamHello {
  bootId: string;
  lastSeq: number;
}

/** Đọc dữ liệu của `stream.hello` / `stream.reset`. Sai dạng thì trả `null`, không ném lỗi. */
export function parseStreamHello(raw: string): StreamHello | null {
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch {
    return null;
  }
  if (typeof data !== "object" || data === null) return null;
  const { boot_id: bootId, last_seq: lastSeq } = data as Record<string, unknown>;
  if (typeof bootId !== "string" || bootId === "") return null;
  if (typeof lastSeq !== "number" || !Number.isInteger(lastSeq) || lastSeq < 0) return null;
  return { bootId, lastSeq };
}

/**
 * - `continue`: cùng phiên backend, đọc tiếp trên kết nối này.
 * - `resync`: backend đã đổi phiên mà `since` cũ không còn nghĩa; web xóa trạng thái cục bộ và nối lại từ 0.
 *   Không chờ backend tự gửi `stream.reset`, vì backend chỉ nhận ra khi `since` lớn hơn số thứ tự mới nhất.
 */
export type HelloOutcome = "continue" | "resync";

export class StreamCursor {
  /** Số thứ tự sự kiện cuối đã nhận; gửi lại làm `since` khi nối lại. */
  lastSeq = 0;
  /** Có vị trí trong dòng sự kiện: kết nối mở với `since=<lastSeq>`, không có thì mở KHÔNG có `since`. */
  positioned = false;
  /** Phiên backend nhận từ `stream.hello`; đổi khi backend khởi động lại hoặc làm mới dữ liệu demo. */
  bootId: string | null = null;
  /** Sự kiện có số thứ tự tới mốc này là lịch sử phát lại: cập nhật dữ liệu nhưng không báo động lại. */
  private historyUntil: number | null = null;

  hello(h: StreamHello): HelloOutcome {
    if (this.bootId !== null && this.bootId !== h.bootId) {
      this.positioned = false;
      this.bootId = h.bootId;
      this.historyUntil = null;
      return "resync";
    }
    this.bootId = h.bootId;
    if (!this.positioned) {
      // Kết nối mở không có `since`: `stream.hello` cho biết bắt đầu đọc từ đâu; các sự kiện tới mốc này là lịch sử.
      this.lastSeq = h.lastSeq;
      this.positioned = true;
      this.historyUntil = h.lastSeq;
    }
    return "continue";
  }

  /** `stream.reset` trên kết nối đang mở: backend phát lại từ 0 ngay trên kết nối này. */
  reset(h: StreamHello): void {
    this.lastSeq = 0;
    this.positioned = true;
    this.bootId = h.bootId;
    this.historyUntil = h.lastSeq;
  }

  /** Ghi nhận id của một sự kiện; trả số thứ tự, hoặc `null` nếu id không phải số. */
  track(lastEventId: string): number | null {
    if (!/^\d+$/.test(lastEventId)) return null;
    const seq = Number(lastEventId);
    if (seq > this.lastSeq) this.lastSeq = seq;
    this.positioned = true;
    return seq;
  }

  /** `null` khi backend chưa gửi `stream.hello` (bản cũ): nơi gọi tự đoán bằng cửa sổ thời gian. */
  isHistory(seq: number | null): boolean | null {
    if (this.historyUntil === null) return null;
    return seq !== null && seq <= this.historyUntil;
  }
}
