import type { Channel, OutboxMessage } from "@/lib/api/types";

/**
 * Trạng thái gửi của từng tin cho người dân (F16 T042, AC-F16-19). `GET /api/outbox` có lời tin, `GET /api/outbox/delivery`
 * có trạng thái mà không có lời; hàm ở đây ghép hai danh sách và đặt nhãn. Hàm thuần, kiểm bằng node.
 */
export type DeliveryStatus = "cho_gui" | "dang_gui" | "da_gui" | "chua_gui_duoc" | "da_thay";

export interface DeliveryItem {
  item_id: string;
  incident_id: string | null;
  ticket_code: string;
  template_id: string;
  channel: Channel;
  status: DeliveryStatus;
  attempts: number;
  /** Đã chuyển sang SMS vì kênh đầu không nhận. */
  fallback_used: boolean;
  next_attempt_at: string;
  /** Lượt gửi gần nhất đi qua bộ nối giả lập. */
  simulated: boolean;
}

export interface DeliveryList {
  counts: Partial<Record<DeliveryStatus, number>>;
  items: DeliveryItem[];
}

export type DeliveryTone = "ok" | "warn" | "danger" | "quiet";

export interface DeliveryLabel {
  text: string;
  /** Câu giải thích hay việc nên làm tiếp; `null` khi nhãn đã đủ nghĩa. */
  note: string | null;
  tone: DeliveryTone;
}

const STATUS_VI: Record<DeliveryStatus, DeliveryLabel> = {
  cho_gui: { text: "Chờ gửi", note: null, tone: "quiet" },
  dang_gui: { text: "Đang gửi", note: null, tone: "quiet" },
  da_gui: { text: "Đã gửi", note: null, tone: "ok" },
  chua_gui_duoc: { text: "Chưa gửi được", note: "Người dân chưa nhận được tin này. Gọi điện báo cho họ.", tone: "danger" },
  da_thay: { text: "Đã có tin mới hơn thay", note: "Tin này không gửi nữa.", tone: "quiet" },
};

/**
 * Nhãn trạng thái của một tin. Tin phát lại nằm ở `da_gui` trong hàng đợi để không ai gửi nó, nhưng nó chưa hề rời hệ
 * thống: nói "Đã gửi" ở đây là sai sự thật. Không có dòng trong hàng đợi là tin không có kênh đẩy.
 */
export function deliveryLabel(channel: Channel, item: DeliveryItem | null): DeliveryLabel {
  if (channel === "replay") return { text: "Diễn tập, không gửi ra ngoài", note: null, tone: "quiet" };
  if (!item) return { text: "Hiện ở trang tra mã", note: "Tin này không có kênh gửi tới máy người dân.", tone: "quiet" };
  const known = STATUS_VI[item.status];
  return known ?? { text: "Chưa rõ trạng thái gửi", note: null, tone: "warn" };
}

export interface OutboxRow {
  key: string;
  ticket_code: string;
  template_id: string;
  channel: Channel;
  /** `null` khi tin nằm ngoài khoảng tin gần nhất đã đọc: chỉ còn trạng thái, không còn lời. */
  message: OutboxMessage | null;
  delivery: DeliveryItem | null;
}

/**
 * Ghép theo mã phiếu và mẫu tin, đếm từ tin MỚI NHẤT ngược về: hai danh sách cùng thứ tự vào hàng và cùng bị cắt ở đầu
 * cũ, nên lần thứ k tính từ cuối là cùng một tin. Không ghép theo kênh: tin chuyển sang SMS thì hàng đợi đã đổi kênh.
 */
export function joinDelivery(messages: readonly OutboxMessage[], items: readonly DeliveryItem[]): OutboxRow[] {
  const queue = new Map<string, DeliveryItem[]>();
  for (const it of items) {
    const k = `${it.ticket_code}|${it.template_id}`;
    queue.set(k, [...(queue.get(k) ?? []), it]);
  }
  const rows: OutboxRow[] = [];
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const m = messages[i]!;
    const delivery = queue.get(`${m.ticket_code}|${m.template_id}`)?.pop() ?? null;
    rows.push({
      key: delivery?.item_id ?? `${m.ticket_code}-${m.template_id}-${i}`,
      ticket_code: m.ticket_code,
      template_id: m.template_id,
      channel: delivery?.channel ?? m.channel,
      message: m,
      delivery,
    });
  }
  return rows;
}

/** Lọc "Chưa gửi được": lấy từ hàng đợi chứ không từ danh sách tin gần nhất, để tin kẹt lâu không rơi khỏi màn. */
export function failedRows(rows: readonly OutboxRow[], items: readonly DeliveryItem[]): OutboxRow[] {
  const byItem = new Map(rows.filter((r) => r.delivery).map((r) => [r.delivery!.item_id, r]));
  return items
    .filter((it) => it.status === "chua_gui_duoc")
    .map(
      (it) =>
        byItem.get(it.item_id) ?? {
          key: it.item_id,
          ticket_code: it.ticket_code,
          template_id: it.template_id,
          channel: it.channel,
          message: null,
          delivery: it,
        },
    )
    .reverse();
}
