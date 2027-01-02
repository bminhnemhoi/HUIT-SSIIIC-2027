/**
 * Kiểu dữ liệu phía giao diện.
 *
 * - Thân yêu cầu (request body) lấy từ OpenAPI sinh tự động (`schema.d.ts`, chạy `pnpm gen:api`).
 * - Phản hồi của các endpoint trả `dict[str, Any]` (incident_view, plan_view, health, ...) không có
 *   schema trong OpenAPI, nên được viết tay ở đây theo `backend/src/cuunan/service/views.py`,
 *   `domain/models.py` và `domain/enums.py`. Khi backend đổi, cập nhật file này.
 */
import type { components } from "./schema";

type Schemas = components["schemas"];

export type MessageIn = Schemas["MessageIn"];
export type TicketReceipt = Schemas["TicketReceiptOut"];
export type MessageReceipt = Schemas["MessageReceiptOut"];
export type PriorityIn = Schemas["PriorityIn"];
export type CallbackIn = Schemas["CallbackIn"];
export type LocationIn = Schemas["LocationIn"];
export type TeamUpdateIn = Schemas["TeamUpdateIn"];
export type ReplayIn = Schemas["ReplayIn"];
export type ReviewDecision = Schemas["ReviewDecision"];
export type PlanDecision = Schemas["PlanDecision"];

/* Vị trí trực tuyến (Goong) và danh bạ địa danh cục bộ: các endpoint này có schema trong OpenAPI. */
export type GeoCandidate = Schemas["GeoCandidateOut"];
export type GeoSuggestion = Schemas["SuggestionOut"];
export type GeoSuggest = Schemas["GeoSuggestOut"];
export type GeoStatus = Schemas["GeoStatusOut"];
export type LocationCandidates = Schemas["LocationCandidatesOut"];
/** Nguồn của một kết quả vị trí: danh bạ cục bộ, bộ đệm đã lưu, hay gọi trực tiếp nhà cung cấp. */
export type GeoSource = GeoCandidate["source"];

export type Priority = Schemas["Priority"];
/** Kênh tin. Không còn trong OpenAPI vì cổng HTTP chỉ nhận "web"; giữ đủ giá trị cho dữ liệu sự vụ (domain/enums.py). */
export type Channel = "zalo" | "sms" | "web" | "hotline" | "telegram" | "replay" | "ra_soat";
export type SenderKind = Schemas["SenderKind"];
export type CallbackResult = Schemas["CallbackResult"];
export type TeamUpdateStatus = TeamUpdateIn["status"];
export type TeamContactResult = Schemas["TeamContactIn"]["result"];
/** F15: thẻ nhiệm vụ của đội. Không bao giờ mang số điện thoại, chỉ mang cờ `has_contact`. */
export type TaskCard = Schemas["TaskCard"];
export type ContactReveal = Schemas["ContactReveal"];
export type ReviewAction = ReviewDecision["action"];

export type IncidentState =
  | "RECEIVED"
  | "NORMALISED"
  | "NEED_INFO"
  | "CLUSTERED"
  | "UNCONFIRMED"
  | "CONFIRMED"
  | "TRIAGED"
  | "REVIEW"
  | "PROPOSED"
  | "ASSIGNED"
  | "EN_ROUTE"
  | "BLOCKED"
  | "ESCALATED"
  | "STALE"
  | "REJECTED"
  | "RESOLVED";

export type ResultSource = "live" | "cached" | "rules";
export type LocationResolution = "toa_do" | "so_nha" | "thon_to" | "xa" | "khong_ro";
export type Hazard = "nuoc_dang" | "mac_ket" | "sat_lo" | "cap_cuu_y_te" | "thieu_nhu_yeu_pham" | "khac";
export type Vulnerable =
  | "tre_so_sinh"
  | "tre_em"
  | "nguoi_gia"
  | "thai_phu"
  | "khuyet_tat"
  | "benh_nen"
  | "nam_liet";
export type WaterTrend = "dang_len" | "dung" | "dang_rut" | "khong_ro";
export type EvidenceType =
  | "bao_cao_doc_lap"
  | "vung_ngap"
  | "mua"
  | "goi_lai"
  | "nhat_quan_noi_tai"
  | "anh"
  | "doi_hien_truong"
  | "mau_thuan"
  | "ho_so_ho"
  | "nguoi_tai_cho";
/** F10: nhãn xác minh tính từ sổ bằng chứng (`fusion/evidence.py:VerificationStatus`), không ai đặt tay. */
export type Verification = "chua_xac_minh" | "da_xac_minh" | "goi_lai_bao_sai" | "da_an_toan";
/** F09: loại nghi trùng của cờ "có thể trùng" (`domain/models.py:DuplicateCandidate`). */
export type DuplicateKind = "VUNG_BIEN" | "KHAC_NGUOI" | "CUNG_SO_KHAC_HO" | "CUNG_HO";
export type ActorKind = "human" | "system" | "model";
export type Role = "truc_xa" | "chi_huy" | "doi_truong" | "quan_tri";
export type TeamMode = "duong_bo" | "ca_no" | "di_bo";
export type TeamStatus = "san_sang" | "dang_lam_nhiem_vu" | "nghi";
export type Verdict = "CHO_PHEP" | "HOI_NGUOI" | "CHAN";

export interface IncidentLocation {
  lat: number | null;
  lon: number | null;
  resolution: LocationResolution;
  confidence: number;
  commune: string | null;
  commune_code: string | null;
  province: string | null;
  old_admin: string | null;
  /**
   * Hợp đồng C2: bán kính (mét) của vùng người dân có thể đang ở, tính trung thực theo nguồn tọa độ (tọa độ là tâm
   * xã thì cỡ xã, dù nhãn là thôn hay số nhà; GPS/link khoảng 50; Plus Code đầy đủ khoảng 15; ghim khoảng 30).
   * Backend cũ không gửi. Luôn đọc qua `uncertaintyMetres()` (lib/api/guards.ts).
   */
  uncertainty_m?: number | null;
  /** Hợp đồng C2: `false` khi tọa độ nằm ngoài tỉnh Đắk Lắk. Backend cũ không gửi. Đọc qua `inAreaFlag()`. */
  in_area?: boolean | null;
  /** F08 T018: Plus Code của tọa độ, chỉ có khi tọa độ đến từ GPS, link bản đồ hay chính Plus Code. Backend cũ không gửi. */
  plus_code?: string | null;
  /** F08 T018: tọa độ đủ chính xác để chỉ đường (không phải tâm xã). Backend cũ không gửi. */
  precise?: boolean | null;
  /** F08 T050: thôn, khu phố tin nêu ("thôn 2"); `resolution` là tin nêu tới đâu, không phải tọa độ đúng tới đâu. */
  hamlet?: string | null;
  /** F08 T050: tọa độ chỉ là tâm xã, kể cả khi nhãn là thôn hay số nhà. */
  commune_centre?: boolean;
  /** F08 T050: câu nói điểm trên bản đồ là gì; `null` khi điểm là tọa độ đo hoặc ghim. */
  place_note_vi?: string | null;
  /** F08 T038: điều còn chưa chắc về vị trí, câu nguyên văn báo người trực; `null` khi không có. */
  doubt_vi?: string | null;
}

/** F09: một sự vụ khác có thể là cùng một nhà. Cờ có ở cả hai sự vụ và không đổi mức hay trạng thái nào. */
export interface PossibleDuplicate {
  incident_id: string;
  ticket_code: string | null;
  /** Điểm gộp trong [0; 1]. */
  score: number;
  kind: DuplicateKind;
  /** Lý do bằng tiếng Việt, chỉ hiện trên bàn trực. */
  reasons: string[];
}

/** F16: câu trả lời về pin gần nhất của người dân. */
export interface LastSeen {
  at: string;
  battery_pct: number;
  low_battery: boolean;
}

/** F07: nơi ra giá trị của một trường: quy tắc, mô hình, cả hai, hay sổ hộ (điểm danh). */
export type FieldOrigin = "quy_tac" | "mo_hinh" | "ca_hai" | "so_ho";
export interface FieldProvenance {
  field: string;
  origin: FieldOrigin;
  /** Có giá trị chỉ do mô hình nêu, quy tắc không thấy trong tin. */
  model_only: boolean;
}

/** Mức của con người trong đánh giá độc lập (F13); `CHO_NGUOI_DUYET` không phải một mức. */
export type BlindLevel = "P1" | "P2" | "P3";

/**
 * Độ chính xác nền (`eval/results/base_accuracy.json`). Khi chưa đo, backend không gửi con số nào (AC-F13-20).
 * Xem `service/blind.py:load_base_accuracy`.
 */
export type BaseAccuracy =
  | { measured: false; label_vi: string }
  | { measured: true; accuracy: number; measured_on: string; n: number; /** Câu phải kèm mỗi khi trích số. */ notice_vi: string };

/**
 * Khối `blind` trong chi tiết sự vụ, chỉ có khi người xem đã đánh giá độc lập (F13 T).
 * Xem `service/blind.py:BlindService.decorate`.
 */
export interface IncidentBlind {
  independent: BlindLevel;
  /** Đề xuất của máy, chỉ hiện sau khi người đã chọn mức của mình. */
  system_proposal: BlindLevel | null;
  final: BlindLevel | null;
  /** `null` khi máy chưa có đề xuất để so. */
  agree: boolean | null;
  base_accuracy: BaseAccuracy;
}

/** `incident_view(i)`: một dòng hàng đợi, cũng là dữ liệu của sự kiện SSE `incident.upserted`. */
export interface IncidentView {
  incident_id: string;
  ticket_code: string | null;
  state: IncidentState;
  priority: Priority | null;
  urgency: number | null;
  credibility: number;
  actionability: number | null;
  abstained: boolean | null;
  decided_by: ActorKind | null;
  rule_hits: string[];
  rationale_vi: string | null;
  location: IncidentLocation;
  people_count: number | null;
  vulnerable: Vulnerable[];
  hazards: Hazard[];
  water_trend: WaterTrend;
  reports: number;
  independent_sources: number;
  result_sources: ResultSource[];
  assigned_team_id: string | null;
  /** F14 T027: đội hỗ trợ đã được duyệt đi cùng đội chính. Backend cũ không gửi. */
  support_team_ids?: string[];
  arrived_at?: string | null;
  first_reported_at: string;
  last_update_at: string;
  /**
   * F13 đánh giá độc lập: `true` khi chế độ đang bật và người xem chưa chọn mức, nên mức/điểm/lý do của máy bị che.
   * Backend cũ không gửi.
   */
  blind_pending?: boolean;
  /** F29 AC-F29-15: lần báo đội im lặng đang mở của lệnh hiện tại. Backend cũ không gửi. */
  team_silence?: TeamSilence | null;
  /** F01 T058: đội vừa bị thu hồi lệnh, chưa được đề xuất lại cho sự vụ này. Backend cũ không gửi. */
  teams_held_off?: string[];
  /** F01: số lần đội của lệnh cũ bấm nút sau khi lệnh đã rút. Backend cũ không gửi. */
  late_report_count?: number;
  /** F32: mọi tin của sự vụ đều từ hộ giả hay kênh giả lập, không phải người dân thật. Backend cũ không gửi. */
  simulated?: boolean;
  /** F10: nhãn xác minh bằng gọi lại. */
  verification?: Verification;
  /** F09: các sự vụ có thể trùng, chưa gộp. */
  possible_duplicates?: PossibleDuplicate[];
  /** F16 T047: lần cuối người dân trả lời về pin; `null` khi chưa trả lời. */
  last_seen?: LastSeen | null;
  /** F07: giá trị chỉ do mô hình nêu, dạng `trường:mã` ("vulnerable:tre_so_sinh"); rỗng khi không có. */
  model_only?: string[];
  /** F16: lần gần nhất người dân bấm "Tôi vẫn còn nguy hiểm" mà chưa ai liên lạc lại. Backend cũ không gửi. */
  citizen_danger_at?: string | null;
  /** F21: số ảnh và số cờ ảnh chưa có người kết luận. Chỉ có khi đọc hàng đợi, dòng SSE không mang. */
  image_count?: number;
  open_image_flags?: number;
}

export interface TeamSilence {
  alert_id: string;
  team_id: string;
  /** `chua_nhan`: chưa bấm Nhận (10 phút); `dang_lam`: đã nhận nhưng không có tin mới (30 phút). */
  stage: "chua_nhan" | "dang_lam";
  silent_since: string;
  raised_at: string;
  checked_at: string | null;
  check_result: TeamContactResult | null;
}

/** Một lần đội của lệnh cũ bấm nút sau khi lệnh đã rút; bàn trực đọc, máy không đổi trạng thái theo lần bấm đó. */
export interface LateReport {
  report_id: string;
  card_id: string;
  team_id: string;
  status: TeamUpdateStatus;
  at: string;
  note: string;
}

export interface EvidenceItem {
  evidence_id: string;
  type: EvidenceType;
  detail: string;
  source: string;
  at: string;
  callback_result: CallbackResult | null;
  weight: number;
  /** Bằng chứng minh họa/tổng hợp (ví dụ lớp ngập demo): hiện để giải thích, không tính vào điểm tin cậy. */
  illustrative?: boolean;
}

/** Một tin đã gộp vào sự vụ (bản trích xuất, không chứa SĐT). */
export interface IncidentRequest {
  report_id: string;
  channel: Channel;
  received_at: string;
  sender_kind: SenderKind;
  people_count: number | null;
  vulnerable: Vulnerable[];
  hazards: Hazard[];
  says_already_safe: boolean;
  missing_fields: string[];
  extraction_confidence: number;
  source: ResultSource;
  model_version: string;
  has_contact: boolean;
  /** F05: tin từ máy chủ bot hay cổng SMS giả lập, hiện nhãn "mô phỏng". Danh sách và backend cũ không gửi. */
  simulated?: boolean;
  /** F05: tin có tệp thoại đính kèm. */
  has_voice?: boolean;
  /** F09: vì sao tin này được gộp vào sự vụ, câu đầy đủ. Rỗng với tin đầu tiên; nhật ký chỉ ghi loại lý do. */
  merge_reasons?: string[];
  /** F20: số tin thoại của tin, nghe lại qua `GET /api/messages/{msg_id}/audio?index=0…`. */
  voice_count?: number;
  /** Nguyên văn tin đã che số điện thoại, chỉ có ở chi tiết sự vụ (F12 T026). Backend cũ không gửi. */
  text?: string | null;
  /** F06 T030: cụm từ khóa đã khôi phục dấu, máy đọc theo quy tắc. Nguyên văn không đổi. Chỉ có ở chi tiết sự vụ. */
  normalised?: { key_phrases: { surface: string; restored: string }[]; source: ResultSource } | null;
  /** F07 T045: nguồn từng trường đọc được từ tin; rỗng khi máy chủ đã khởi động lại. */
  provenance?: FieldProvenance[];
}

export interface LedgerEntry {
  seq: number;
  at: string;
  actor_kind: ActorKind;
  actor_id: string;
  action: string;
  incident_id: string | null;
  payload: Record<string, unknown>;
  ruleset_version: string;
  model_version: string | null;
  /** Người chịu trách nhiệm quyết định của người (F02 D5); `null` ở bản ghi của hệ thống. */
  approver_id?: string | null;
  /** SHA-256 dạng chuẩn hóa của đầu vào quyết định: kế hoạch được duyệt, mức bị ghi đè (F02 D4). */
  inputs_hash?: string | null;
  /** Khóa chống lặp của nút áp dụng có thể chạy lại (F02 D12). */
  idempotency_key?: string | null;
  prev_hash: string;
  hash: string;
}

/** `GET /api/incidents/{id}`: `incident_view(detail=True)` + nhật ký + cờ chờ duyệt. */
export interface IncidentDetail extends IncidentView {
  criteria: Record<string, number>;
  evidence: EvidenceItem[];
  /** Vì sao không có bằng chứng vùng ngập khi đang dùng ảnh vệ tinh thật (F10 AC-F10-16). Backend cũ không gửi. */
  flood_note?: string | null;
  requests: IncidentRequest[];
  override_reason: string | null;
  ledger: LedgerEntry[];
  pending_review: boolean;
  /** Bằng chứng mà quyết định xếp mức trích trong lý do (F12 T026). Backend cũ không gửi; đọc qua lib/provenance.ts. */
  evidence_ids?: string[];
  /** Phiên bản bộ luật và mô hình của quyết định (F12 T026). Backend cũ không gửi. */
  ruleset_version?: string | null;
  model_version?: string | null;
  /** F11 T023: câu lý do do bộ quy tắc viết (`rules`), mô hình viết trực tiếp (`live`) hay lấy từ bản lưu (`cached`). */
  rationale_source?: ResultSource | null;
  /** Khối đánh giá độc lập (F13), chỉ có khi người xem đã chọn mức. Backend cũ không gửi. */
  blind?: IncidentBlind | null;
  /** F01: các lần đội của lệnh cũ báo muộn. Backend cũ không gửi. */
  late_reports?: LateReport[];
  /** F20: dấu của thứ đang hiện ở mỗi trường còn cờ "Đọc lại"; xác nhận phải gửi kèm, lệch thì máy chủ trả 409. */
  reread_marks?: Partial<Record<string, string>>;
}

export interface Team {
  team_id: string;
  name: string;
  mode: TeamMode;
  capacity: number;
  skills: string[];
  lat: number;
  lon: number;
  status: TeamStatus;
  synthetic: boolean;
}

export interface Assignment {
  incident_id: string;
  team_id: string;
  mode: TeamMode;
  eta_minutes: number;
  /** F23: mã tham chiếu `route:<plan_id>:<incident_id>:<team_id>` tới kho tuyến; không chứa hình học. */
  route_ref: string | null;
  /** F23: nguồn thời gian của lệnh. Backend cũ không gửi (coi như `uoc_luong`). */
  route_source?: "tranh_ngap" | "uoc_luong" | "mat_nuoc" | "bang_luu_san";
  /** F23: sự vụ trong vùng ngập, tuyến đường bộ dừng ở mép. */
  access_point_only?: boolean;
  /** F23: lệnh chưa có tuyến tránh mà đường thẳng cắt vùng ngập hoặc vùng chặn: thời gian có thể sai. */
  crosses_closure?: boolean;
  /** Trong các vùng bị cắt có vùng chặn do người trực vẽ. Backend cũ không gửi. */
  crosses_drawn?: boolean;
  /** Xe dừng ở con đường gần nhất, còn chừng này mét tới nơi; thời gian tính quãng đó như đi bộ. Backend cũ không gửi. */
  off_road_m?: number;
  /** Số người thật của sự vụ, không cắt (F14 data-model, GĐ0). Backend cũ không gửi. */
  people_total?: number | null;
  /** Ví dụ "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20" (F14 data-model, GĐ0). Backend cũ không gửi. */
  capacity_warning?: string | null;
  /** F14 T027: số người đội của lệnh này chở khi sự vụ được tách cho nhiều đội; null: đội nhận cả sự vụ. */
  people_carried?: number | null;
}

/** Lý do sự vụ chưa có đội (F14 data-model `UnassignedReason`); `THIEU_KY_NANG` từ GĐ1. */
export type UnassignedReason = "THIEU_DOI" | "NGOAI_DIA_BAN" | "NGOAI_TAM_VOI" | "THIEU_KY_NANG" | "KHONG_TOI_DUOC";

export interface DispatchPlan {
  plan_id: string;
  solver: "vroom" | "greedy";
  solver_version: string;
  objective: string;
  closures_snapshot: string;
  /** F23: số cặp đội–sự vụ đường bộ phải ước lượng vì bộ định tuyến không trả lời. Backend cũ không gửi. */
  fallback_pairs?: number;
  /** F23 T024: lớp chặn đường đổi sau khi lập phương án; người chỉ huy nên đề xuất lại. Backend cũ không gửi. */
  closures_changed?: boolean;
  /** Phiên bản lớp chặn đang dùng khi đã khác lúc lập phương án; `null` khi chưa đổi. Backend cũ không gửi. */
  closures_now?: string | null;
  /** F14 T029, F23: nguồn thời gian, ví dụ `tranh-ngap:<bộ định tuyến>` hay `uoc-luong-duong-chim-bay-x1.4`. */
  travel_time_source?: string;
  assignments: Assignment[];
  /** F14 T027 (AC-F14-15): lệnh của đội hỗ trợ cho sự vụ đông hơn sức chứa đội chính. Backend cũ không gửi. */
  support_assignments?: Assignment[];
  unassigned: string[];
  /** Lý do cho từng sự vụ trong `unassigned`, cùng tập khóa (F14 T013, GĐ0). Backend cũ không gửi. */
  unassigned_reasons?: Record<string, UnassignedReason>;
  /** P1 đang chờ người trực xem lại mà solver đã chọn được đội: đội đó được giữ cho nó. Backend cũ không gửi. */
  held_for_review?: string[];
  /** F14: phiên bản của phương án và dữ kiện các lệnh dựa vào; gửi lại ở `seen_version` khi duyệt. Backend cũ không gửi. */
  version?: string;
  /** Phiên bản lúc lập phương án: khác `version` là dữ kiện đã đổi, dù màn hình mở từ lúc nào. Chỉ có khi còn chờ duyệt. */
  proposed_version?: string;
  /** Sự vụ đã đổi vị trí từ lúc lập phương án → số mét đã dời; `null`: không còn vị trí. */
  moved_m?: Record<string, number | null>;
  /** F14 T034: lời diễn giải, không đổi được lệnh nào; `null` khi chưa viết được. Backend cũ không gửi. */
  explanation?: { text_vi: string; source: ResultSource; model_version?: string | null } | null;
  /** `KHONG_CO_LENH` (hợp đồng C7): solver không giao được lệnh nào; trạng thái cuối, không cần ai duyệt. */
  status: "DE_XUAT" | "DA_DUYET" | "TU_CHOI" | "KHONG_CO_LENH";
  approver_id: string | null;
  created_at: string;
}

export interface Health {
  status: string;
  version: string;
  mode: "ONLINE" | "DEGRADED" | "OFFLINE" | string;
  llm_provider: string;
  llm_cache_entries: number;
  incidents: number;
  /** Mọi tin đã nhận từ đầu phiên, kể cả tin đã gộp (F12 T018). Backend cũ không gửi. */
  messages?: number;
  teams: number;
  ledger_entries: number;
  ledger_valid: boolean;
  /** Số thứ tự sự kiện cuối, như trong `stream.hello` (hợp đồng C1). Backend cũ không gửi. */
  last_seq?: number;
  flood_layer: string;
  /** Đồng hồ hệ thống; là giờ kịch bản khi đang phát lại. */
  now?: string;
  /** Phiên backend (hợp đồng C1): đổi khi backend khởi động lại hoặc làm mới dữ liệu demo. */
  boot_id?: string;
  /** Dịch vụ địa chỉ (không bao giờ chứa khóa). Backend cũ không có khối này. */
  geo?: HealthGeo;
}

/** Khối `geo` của `/health`: tóm tắt của `GET /api/geo/status`, làm mới cùng nhịp với `/health`. */
export interface HealthGeo {
  provider: GeoStatus["provider"];
  active: boolean;
  reason: string;
  quota_remaining: number | null;
  calls_today: number;
  cache_entries: number;
}

export interface Meta {
  ruleset_version: string;
  policy_version: string;
  states: IncidentState[];
  priorities: Priority[];
  hazards: Hazard[];
  vulnerable: Vulnerable[];
  roles: Role[];
  callback_results: CallbackResult[];
  urgency_weights: Record<string, number>;
  criteria_vi: Record<string, string>;
  templates: Record<string, string>;
}

export interface ReplayStatus {
  scenario_id: string | null;
  running: boolean;
  sent: number;
  total: number;
  speed: number;
  scenario_time: string | null;
  errors: string[];
  available?: string[];
  /** F04 T014: đã nhận lệnh dừng nhưng luồng phát còn xử lý nốt một tin. Backend cũ không gửi. */
  stopping?: boolean;
  /** F04 T049: đang tạm dừng; giây trễ lớn nhất so với lịch; số tin trễ quá 1 giây; giờ kịch bản đang chạy. */
  paused?: boolean;
  max_lag_s?: number;
  late_count?: number;
  clock_now?: string | null;
}

export interface SitrepNumbers {
  at: string;
  incidents_total: number;
  incidents_open: number;
  resolved: number;
  rejected: number;
  reports_total: number;
  by_priority: Partial<Record<Priority, number>>;
  by_state: Partial<Record<IncidentState, number>>;
  by_commune: Record<string, number>;
  people_waiting_known: number;
  vulnerable: Partial<Record<Vulnerable, number>>;
  p1_unassigned: number;
  oldest_p1_wait_min: number;
  need_location: number;
  escalated: number;
  teams_total: number;
  teams_busy: number;
}

export interface Sitrep {
  numbers: SitrepNumbers;
  text_vi: string;
}

export interface OutboxMessage {
  ticket_code: string;
  contact_ref: string | null;
  channel: Channel;
  template_id: string;
  body_vi: string;
  automated: true;
  /** Chỉ có trong sự kiện SSE `outbox`. */
  incident_id?: string;
}

export interface LedgerVerify {
  valid: boolean;
  entries?: number;
  head?: string;
  error?: string;
  /** Số thứ tự đứt đầu tiên khi `valid` là `false` (F02 T015, contracts/ledger-api.md mục 2). */
  broken_seq?: number;
  reason?: "seq_gap" | "prev_mismatch" | "hash_mismatch" | "column_mismatch" | "parse_error";
}

export interface TicketStatus {
  ticket_code: string;
  status_vi: string;
  updated_at: string;
}

/** Trả lời của người báo theo mã phiếu (F16, POST /api/tickets/{code}/reply). */
export interface CitizenReplyOut {
  ticket_code: string;
  status_vi: string;
  message_vi: string;
  closed: boolean;
}
export type CitizenReplyKind = "an_toan" | "con_nguy_hiem";

export interface FloodZoneProps {
  zone_id: string;
  source: string;
  depth_class: string;
  old_unit?: string;
  new_unit?: string;
  note?: string;
}
