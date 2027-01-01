import type { Role, TaskCard } from "@/lib/api/types";
import { CARD_NOT_REACHED } from "@/lib/order-watch";

/** Thẻ nhiệm vụ trên màn Đội (F15): phần nào vừa đổi, thẻ nào đã hết hiệu lực, ai xem được số người báo. */

const FIELD_VI: Record<string, string> = {
  lat: "vị trí",
  lon: "vị trí",
  plus_code: "Plus Code",
  address_new: "địa chỉ mới",
  address_old: "địa chỉ cũ",
  place_note_vi: "chỉ dẫn đường",
  people_count: "số người",
  vulnerable: "người cần giúp đỡ thêm",
  hazards: "nguy hiểm",
};

/** Tên các phần vừa đổi, không lặp; trường chưa có tên thì gọi chung, không in mã. */
export function changedVi(fields: readonly string[] | undefined): string[] {
  return [...new Set((fields ?? []).map((f) => FIELD_VI[f] ?? "thông tin khác"))];
}

/** Lý do xếp mức của máy chủ kèm công thức điểm ("U=80/100 (...). C=0.35."); thẻ của đội chỉ cần câu giải thích đứng trước. */
export function reasonForTeam(rationale: string | null): string {
  return rationale?.split(/\s*U\s*=\s*\d/)[0].trim() || "chưa có lý do xếp mức";
}

/** Lý do máy chủ ghi khi đội tự báo xong; đội đã biết nên không nhắc lại. */
const DONE_BY_TEAM: ReadonlySet<string | null | undefined> = new Set(["đã xong", CARD_NOT_REACHED]);

/** Lệnh bị rút khỏi đội mà không do đội bấm: đội phải dừng. Đã được giao lại đúng sự vụ đó thì thôi báo. */
export function withdrawnCards(cards: readonly TaskCard[]): TaskCard[] {
  const active = new Set(cards.filter((c) => c.status === "hieu_luc").map((c) => c.incident_id));
  const seen = new Set<string>();
  return cards.filter((c) => {
    if (c.status !== "thu_hoi" || DONE_BY_TEAM.has(c.revoked_reason)) return false;
    if (active.has(c.incident_id) || seen.has(c.incident_id)) return false;
    seen.add(c.incident_id);
    return true;
  });
}

/**
 * Lối lấy số người báo (F15 T020). Máy chủ chỉ cho đội trưởng xem số khi đăng nhập bằng tài khoản của đội; danh tính tự
 * khai thì gọi qua bàn trực. Bàn trực bấm xem được. Đăng nhập nhầm đội thì máy chủ vẫn từ chối.
 */
export function contactAccess(
  role: Role,
  card: Pick<TaskCard, "has_contact">,
  signedIn: boolean,
): "xem" | "qua_ban_truc" | "khong_co_so" {
  if (!card.has_contact) return "khong_co_so";
  if (role === "truc_xa" || role === "chi_huy") return "xem";
  return role === "doi_truong" && signedIn ? "xem" : "qua_ban_truc";
}
