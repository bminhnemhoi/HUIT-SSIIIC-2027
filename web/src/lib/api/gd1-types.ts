/**
 * Kiểu phản hồi của các API GĐ1 (F12, F13) chưa có trong OpenAPI.
 *
 * - Thân yêu cầu (request body) lấy từ `schema.d.ts` (sinh tự động bằng `pnpm gen:api`).
 * - Phản hồi của các endpoint trả `dict[str, Any]` được viết tay ở đây theo mã Python ghi ở đầu mỗi kiểu,
 *   đối chiếu với phản hồi THẬT của máy chủ ở PR #109 (cổng 8017, 14/12/2026). Khi backend đổi, cập nhật file này.
 */
import type { components } from "./schema";
import type { BaseAccuracy, Hazard, Role } from "./types";

type Schemas = components["schemas"];

/* ------------------------------------------------------------------ thân yêu cầu (từ OpenAPI) */

/** `PATCH /api/incidents/{id}/fields` — `api/routes_fields.py:EditFieldsIn`. */
export type EditFieldsIn = Schemas["EditFieldsIn"];
/** `POST /api/incidents/{id}/blind-assessment` — `api/routes_blind.py:BlindAssessmentIn`. */
export type BlindAssessmentIn = Schemas["BlindAssessmentIn"];
/** `POST /api/incidents/{id}/blind-assessment/final` — `api/routes_blind.py:BlindFinalIn`. */
export type BlindFinalIn = Schemas["BlindFinalIn"];
/** `POST /api/households/{id}/check-request` — `api/routes_households.py:CheckRequestIn`. */
export type CheckRequestIn = Schemas["CheckRequestIn"];
/** `POST /api/incidents/{id}/handover` — `api/main.py:HandoverIn`. */
export type HandoverIn = Schemas["HandoverIn"];
/**
 * `POST /api/automation/stop` và `/resume` — `api/routes_human_override.py:ReasonIn`.
 * OpenAPI đổi tên vì trùng tên với `api/schemas.py:ReasonIn` (leo thang/trả hàng chờ/đóng).
 */
export type AutomationReasonIn = Schemas["cuunan__api__routes_human_override__ReasonIn"];
/** `POST /api/incidents/{id}/escalate`, `/return-to-queue`, `/resolve` — `api/schemas.py:ReasonIn`. */
export type IncidentReasonIn = Schemas["cuunan__api__schemas__ReasonIn"];

/* ------------------------------------------------------------------ danh mục xã */

/** `GET /api/reference/communes` — `geo/communes.py:CommuneEntry.view`. */
export interface CommuneEntry {
  /** Mã đơn vị hành chính MỚI. */
  commune_code: string;
  /** Tên đầy đủ của đơn vị mới, ví dụ "Xã Hòa Thịnh". */
  name: string;
  province: string;
  /** Tên ngắn các xã CŨ đã gộp vào đơn vị này, ví dụ ["Hòa Thịnh", "Hòa Đồng"]. */
  old_names: string[];
}

/* ------------------------------------------------------------------ hàng rà soát hộ */

/** Một dòng hàng rà soát — `domain/households.py:ReviewRow`. Không có họ tên, SĐT hay khóa liên lạc. */
export interface HouseholdReviewRow {
  household_id: string;
  commune_code: string;
  thon: string;
  members: number;
  /** Nhãn tiếng Việt của các cờ yếu thế, theo thứ tự xếp hàng. */
  flags: string[];
  state: "chua_ro" | "mat_lien_lac";
  /** Số phút im lặng; `null` khi chưa từng liên lạc được. */
  silent_minutes: number | null;
  reason_vi: string;
  /** `goi_xac_minh` khi hộ có khóa liên lạc, ngược lại `di_kiem_tra`. */
  suggestion: "goi_xac_minh" | "di_kiem_tra";
  /** Đề nghị cử người đang chờ người chỉ huy, nếu có. */
  open_check_request_id: string | null;
  /** `mo_phong`: hộ của danh sách theo dõi từ sa bàn nước dâng, chưa ở vùng ngập thật (F40). `ngoai_anh`: hộ nằm ngoài
   *  ảnh vệ tinh, chưa biết có ngập hay không. */
  basis?: "vung_ngap" | "mo_phong" | "ngoai_anh";
  /** Độ lệch mực nước lúc chốt danh sách; chỉ có ở dòng `mo_phong`. */
  simulated_stage_delta_cm?: number | null;
}

/** `GET /api/households/review` — `service/households.py:review_page`. */
export interface HouseholdReviewPage {
  rows: HouseholdReviewRow[];
  /** Tổng số hộ trong cả hàng, không chỉ trang này. */
  total: number;
  computed_at: string;
}

/** `GET /api/households/coverage` — `domain/households.py:Coverage`. */
export interface HouseholdCoverage {
  /** Số hộ trong vùng ngập đã rõ tình trạng. */
  known: number;
  /** Số hộ trong vùng ngập. */
  in_flood: number;
  /** Hộ ngoài ảnh vệ tinh của lớp ngập: chưa biết có ngập hay không. Backend cũ không gửi. */
  outside_image?: number;
  /** `known / in_flood`; `null` khi chưa có hộ trong vùng. */
  ratio: number | null;
  has_registry: boolean;
  flood_layer_version: string;
  computed_at: string;
}

/** `POST /api/households/{id}/check-request` — `domain/households.py:CheckRequest` + cờ `created`. */
export interface HouseholdCheckRequest {
  request_id: string;
  household_id: string;
  status: "CHO_CHI_HUY";
  decider_role: Role;
  requested_by: string;
  requested_role: Role | null;
  requested_at: string;
  note: string;
  /** `false` khi hộ đã có đề nghị đang chờ và backend trả lại đề nghị đó. */
  created: boolean;
}

/* ------------------------------------------------------------------ tự động hóa */

/** `GET/POST /api/automation*` — `service/automation.py:AutomationControl.state`. */
export interface AutomationState {
  state: "DANG_CHAY" | "DA_DUNG";
  /** Lúc đổi công tắc; `null` khi chưa từng đổi. */
  since: string | null;
  /** Vai của người đổi công tắc lần cuối; `null` khi chưa từng đổi. */
  changed_by_role: Role | null;
}

/* ------------------------------------------------------------------ đánh giá độc lập */

/** `GET/POST /api/blind-assessment/mode` — `service/blind.py:BlindService.mode`. */
export interface BlindModeState {
  on: boolean;
  /** Lúc đổi công tắc; `null` khi bật bằng cấu hình hoặc chưa từng đổi. */
  since: string | null;
  /** Vai của người đổi công tắc lần cuối; `null` khi bật bằng cấu hình. */
  changed_by_role: Role | null;
  /** `cau_hinh`: bật bằng `CUUNAN_BLIND_ASSESSMENT`; `cong_tac`: bật lúc đang chạy; `null`: đang tắt. */
  source: "cau_hinh" | "cong_tac" | null;
}

/** `POST /api/blind-assessment/mode` — `api/routes_blind.py:BlindModeIn`. */
export interface BlindModeIn {
  on: boolean;
  reason: string;
}

/** `GET /api/stats/disagreement` — `service/blind.py:BlindService.stats`. Chỉ tổng hợp, không theo cán bộ. */
export interface DisagreementStats {
  /** Cỡ mẫu: số lần đánh giá mà máy có đề xuất để so. */
  n: number;
  agree: number;
  /** Tỷ lệ bất đồng; `null` khi `n = 0`. */
  rate: number | null;
  /** Số lần người chọn mức thấp hơn (nhẹ hơn) máy. */
  human_lower: number;
  /** Số lần người chọn mức cao hơn (nặng hơn) máy. */
  human_higher: number;
  base_accuracy: BaseAccuracy;
}

/* ------------------------------------------------------------------ chuyển giao */

export type HandoverTargetCode = "115" | "114" | "113" | "UBND_XA";

/** Một nơi nhận đã duyệt — `dispatch/handover.py:HandoverTarget`. */
export interface HandoverTarget {
  target: HandoverTargetCode;
  name_vi: string;
  /** Số điện thoại để cán bộ gọi; không phải số của người dân. */
  call: string;
  /** Loại nguy hiểm được gợi ý nơi này; rỗng nghĩa là chỉ người chọn. */
  hazards: Hazard[];
  note_vi: string;
}

/** Một lần đã chuyển, đọc lại từ nhật ký — `dispatch/handover.py:HandoverRecord`. */
export interface HandoverRecord {
  target: string;
  target_name_vi: string;
  handed_over_by: string;
  at: string;
}

/** `GET/POST /api/incidents/{id}/handover` — `dispatch/handover.py:HandoverCard`. */
export interface HandoverCard {
  incident_id: string;
  /** Nơi gợi ý; `null` khi bảng không có nơi khớp nhu cầu. */
  target: HandoverTargetCode | null;
  target_name_vi: string | null;
  call: string | null;
  /** Tóm tắt dựng từ trường có cấu trúc, không chép văn bản người dân. */
  summary_vi: string;
  /** Mọi nơi nhận đã duyệt, để người chọn nơi khác gợi ý. */
  targets: HandoverTarget[];
  table_version: string;
  /** Chỉ có trong câu trả lời của lần bấm "Đã chuyển". */
  handed_over_by: string | null;
  at: string | null;
  /** Mọi lần đã chuyển của sự vụ, cũ trước mới sau. */
  handed_over: HandoverRecord[];
}
