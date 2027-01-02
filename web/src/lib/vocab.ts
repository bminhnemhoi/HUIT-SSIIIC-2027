/** Từ vựng tiếng Việt cho mã nghiệp vụ của backend (domain/enums.py). */
import type {
  ActorKind,
  CallbackResult,
  Channel,
  EvidenceItem,
  EvidenceType,
  Hazard,
  IncidentState,
  LedgerEntry,
  LocationResolution,
  Priority,
  ResultSource,
  SenderKind,
  TeamMode,
  TeamStatus,
  UnassignedReason,
  Verification,
  Vulnerable,
  WaterTrend,
} from "@/lib/api/types";
import { fmtDateTime, fmtNum } from "@/lib/format";

export const PRIORITY_VI: Record<Priority, string> = {
  P1: "P1",
  P2: "P2",
  P3: "P3",
  CHO_NGUOI_DUYET: "Chờ người duyệt",
};

export const PRIORITY_LONG_VI: Record<Priority, string> = {
  P1: "P1 · nguy hiểm tính mạng",
  P2: "P2 · khẩn",
  P3: "P3 · cần hỗ trợ",
  CHO_NGUOI_DUYET: "Hệ thống không tự quyết, chờ người duyệt",
};

export const STATE_VI: Record<IncidentState, string> = {
  RECEIVED: "Đã tiếp nhận",
  NORMALISED: "Đã chuẩn hóa",
  NEED_INFO: "Thiếu thông tin",
  CLUSTERED: "Đã gộp cụm",
  UNCONFIRMED: "Chưa xác minh",
  CONFIRMED: "Đã xác minh",
  TRIAGED: "Đã xếp mức",
  REVIEW: "Chờ người duyệt",
  PROPOSED: "Đề xuất điều động",
  ASSIGNED: "Đã giao đội",
  EN_ROUTE: "Đội đang tới",
  BLOCKED: "Không tiếp cận được",
  ESCALATED: "Đề nghị cấp trên",
  STALE: "Quá hạn, cần xác nhận",
  REJECTED: "Đã bác bỏ",
  RESOLVED: "Đã an toàn",
};

/** Nhóm trạng thái cho bộ lọc hàng đợi. */
export const STATE_GROUPS: { id: string; label: string; states: IncidentState[] | null }[] = [
  { id: "open", label: "Đang mở", states: null },
  { id: "waiting", label: "Chờ xử lý", states: ["NEED_INFO", "UNCONFIRMED", "CONFIRMED", "TRIAGED", "REVIEW", "STALE", "BLOCKED"] },
  { id: "dispatch", label: "Điều động", states: ["PROPOSED", "ASSIGNED", "EN_ROUTE", "ESCALATED"] },
  { id: "closed", label: "Đã đóng", states: ["RESOLVED", "REJECTED"] },
  { id: "all", label: "Tất cả", states: [] },
];
export const CLOSED_STATES: IncidentState[] = ["RESOLVED", "REJECTED"];

export const HAZARD_VI: Record<Hazard, string> = {
  nuoc_dang: "nước dâng",
  mac_ket: "mắc kẹt",
  sat_lo: "sạt lở",
  cap_cuu_y_te: "cấp cứu y tế",
  thieu_nhu_yeu_pham: "thiếu nhu yếu phẩm",
  khac: "khác",
};

/**
 * Mã loại thiên tai theo Quyết định 18/2021/QĐ-TTg Điều 3 (22 loại; các mục trùng như sạt lở đất do mưa lũ và do
 * hạn hán gộp một mã). Dùng cho trường `hazard` của `web/src/design/atlas/province-risk.json`; mã tiếng Việt không
 * dấu, nhãn là chữ hiện trên giao diện. Khác `HAZARD_VI` ở trên: đó là loại sự vụ của bàn trực, không phải loại
 * thiên tai phân cấp rủi ro.
 */
export const HAZARD_CODES = {
  bao: "bão",
  ap_thap_nhiet_doi: "áp thấp nhiệt đới",
  mua_lon: "mưa lớn",
  lu: "lũ",
  ngap_lut: "ngập lụt",
  lu_quet: "lũ quét",
  sat_lo_dat: "sạt lở đất",
  sut_lun_dat: "sụt lún đất",
  nang_nong: "nắng nóng",
  han_han: "hạn hán",
  xam_nhap_man: "xâm nhập mặn",
  gio_manh_bien: "gió mạnh trên biển",
  suong_mu: "sương mù",
  nuoc_dang: "nước dâng",
  loc: "lốc",
  set: "sét",
  mua_da: "mưa đá",
  ret_hai: "rét hại",
  suong_muoi: "sương muối",
  chay_rung: "cháy rừng",
  dong_dat: "động đất",
  song_than: "sóng thần",
} as const;

export type HazardCode = keyof typeof HAZARD_CODES;

export const VULNERABLE_VI: Record<Vulnerable, string> = {
  tre_so_sinh: "trẻ sơ sinh",
  tre_em: "trẻ em",
  nguoi_gia: "người già",
  thai_phu: "thai phụ",
  khuyet_tat: "người khuyết tật",
  benh_nen: "bệnh nền",
  nam_liet: "nằm liệt",
};

export const WATER_VI: Record<WaterTrend, string> = {
  dang_len: "nước đang lên",
  dung: "nước đứng",
  dang_rut: "nước đang rút",
  khong_ro: "chưa rõ mực nước",
};

export const RESOLUTION_VI: Record<LocationResolution, string> = {
  toa_do: "tọa độ",
  so_nha: "số nhà",
  thon_to: "cấp thôn/tổ (ước lượng)",
  xa: "cấp xã (ước lượng)",
  khong_ro: "chưa rõ vị trí",
};

/** Nhãn sự vụ có tọa độ ngoài tỉnh Đắk Lắk (hợp đồng C2); backend dùng câu "Vị trí ngoài địa bàn — cần xác minh". */
export const OUT_OF_AREA_VI = "Ngoài địa bàn — cần xác minh";

/**
 * Bán kính bất định (km) theo độ phân giải, khớp backend reports/cap.py. Chỉ dùng khi backend chưa gửi
 * `location.uncertainty_m` (hợp đồng C2): nhãn thôn hay số nhà không có nghĩa là tọa độ chính xác tới thôn.
 */
export const RESOLUTION_RADIUS_KM: Record<LocationResolution, number> = {
  toa_do: 0.1,
  so_nha: 0.2,
  thon_to: 1.0,
  xa: 3.0,
  khong_ro: 0,
};

export const CHANNEL_VI: Record<Channel, string> = {
  zalo: "Zalo",
  sms: "SMS",
  web: "Web",
  hotline: "Tổng đài",
  telegram: "Telegram",
  replay: "Phát lại",
  ra_soat: "Rà soát hộ",
};

export const SENDER_VI: Record<SenderKind, string> = {
  nan_nhan: "nạn nhân",
  nguoi_than: "người thân báo hộ",
  tinh_nguyen: "tình nguyện viên",
  khong_ro: "chưa rõ người báo",
};

export const EVIDENCE_VI: Record<EvidenceType, string> = {
  bao_cao_doc_lap: "Tin báo",
  vung_ngap: "Vùng ngập",
  mua: "Lượng mưa",
  goi_lai: "Gọi lại",
  nhat_quan_noi_tai: "Nhất quán nội tại",
  anh: "Ảnh",
  doi_hien_truong: "Đội hiện trường",
  mau_thuan: "Mâu thuẫn",
  ho_so_ho: "Rà soát, không phải tin báo",
  nguoi_tai_cho: "Người tại chỗ xác nhận",
};

/** Nhãn xác minh của sự vụ (F10 T011), khớp `VERIFICATION_LABEL_VI` ở backend/src/cuunan/fusion/evidence.py. */
export const VERIFICATION_VI: Record<Verification, string> = {
  chua_xac_minh: "chưa xác minh",
  da_xac_minh: "đã xác minh bằng gọi lại",
  goi_lai_bao_sai: "gọi lại báo sai thông tin",
  da_an_toan: "gọi lại: đã an toàn",
};

/**
 * Câu tóm tắt bàn giao do máy chủ dựng có mã bằng chứng ("bao_cao_doc_lap ev-25d…"). Người trực đọc câu này qua điện
 * thoại cho 113/114/115, nên đổi mã loại thành tên tiếng Việt và bỏ mã số; mã đầy đủ vẫn ở tab Bằng chứng và nhật ký.
 */
export function plainSummaryVi(text: string): string {
  return text
    .replace(/\s+ev-[0-9a-z]+/gi, "")
    .replace(/\b[a-z]+(?:_[a-z]+)+\b|\bmua\b(?=[,.])/g, (code) => EVIDENCE_VI[code as EvidenceType]?.toLowerCase() ?? code);
}

export const CALLBACK_VI: Record<CallbackResult, string> = {
  xac_nhan: "Liên lạc được, còn nguy hiểm",
  da_an_toan: "Người dân đã an toàn",
  chua_lien_lac_duoc: "Chưa liên lạc được",
  sai_thong_tin: "Thông tin sai",
};

function known<T extends string>(map: Record<T, string>, code: string): code is T {
  return Object.hasOwn(map, code);
}

/**
 * Câu bằng chứng để hiện cho người trực. Backend ghi mã vào câu (fusion/evidence.py): tin báo là
 * "Tin {report_id} qua {kênh} ({loại người báo})", gọi lại không có ghi chú thì chỉ có mã kết quả. Đổi các mã đó sang
 * nhãn ở trên (ví dụ "qua web (khong_ro)" thành "qua kênh Web (chưa rõ người báo)"); câu khác dạng hay mã lạ giữ nguyên.
 * Gọi lại không có ghi chú thì kết quả đã hiện ở thẻ cạnh tiêu đề (incident-detail.tsx), nên dòng này ghi
 * "Không có ghi chú" thay vì lặp lại nhãn.
 */
export function evidenceDetailVi(e: Pick<EvidenceItem, "type" | "detail" | "callback_result">): string {
  const m = /^Tin (\S+) qua ([a-z_]+) \(([a-z_]+)\)$/.exec(e.detail);
  if (m && known(CHANNEL_VI, m[2]) && known(SENDER_VI, m[3])) {
    return `Tin ${m[1]} qua kênh ${CHANNEL_VI[m[2]]} (${SENDER_VI[m[3]]})`;
  }
  if (e.type === "goi_lai" && known(CALLBACK_VI, e.detail)) {
    return e.detail === e.callback_result ? "Không có ghi chú" : CALLBACK_VI[e.detail];
  }
  return e.detail;
}

/** Nguồn của bằng chứng: "kênh web" thành "kênh Web"; nguồn khác giữ nguyên. */
export function evidenceSourceVi(source: string): string {
  const m = /^kênh ([a-z_]+)$/.exec(source);
  return m && known(CHANNEL_VI, m[1]) ? `kênh ${CHANNEL_VI[m[1]]}` : source;
}

export const ACTOR_VI: Record<ActorKind, string> = {
  human: "Người",
  system: "Hệ thống",
  model: "Mô hình",
};

export const SOURCE_VI: Record<ResultSource, string> = {
  live: "Kết quả mô hình chạy trực tiếp",
  cached: "Kết quả mô hình lấy từ bộ đệm đã lưu",
  rules: "Kết quả của bộ quy tắc, không dùng mô hình",
};

/** F11 T023: ai viết câu lý do xếp mức; mức vẫn do bộ quy tắc xếp. */
export const RATIONALE_SOURCE_VI: Record<ResultSource, string> = {
  rules: "viết theo quy tắc",
  live: "do mô hình viết, chạy trực tiếp",
  cached: "do mô hình viết, lấy từ bản lưu sẵn",
};

export const TEAM_MODE_VI: Record<TeamMode, string> = {
  duong_bo: "Đường bộ",
  ca_no: "Ca nô",
  di_bo: "Đi bộ",
};

/** Tốc độ giả định (km/h) để ước tính ETA, khớp `SPEED_KMH` của backend dispatch/solver.py (test/eta-basis.test.mjs). */
export const ETA_SPEED_KMH: Record<TeamMode, number> = {
  ca_no: 12,
  duong_bo: 20,
  di_bo: 3.5,
};

/** Thời gian xử lý (đưa người lên xuồng/xe) ở mỗi điểm, phút; khớp `SERVICE_S` của solver (test/eta-basis.test.mjs). */
export const ETA_SERVICE_MIN = 15;

/**
 * Câu giải thích cách tính ETA từ mã `closures_snapshot` của phương án. Ca nô: đường chim bay nhân 1,4. Xe: theo đường
 * OpenStreetMap lưu sẵn, tốc độ giả định, chưa tránh vùng ngập; nơi không có trong bảng thì vẫn chim bay nhân 1,4. Mã
 * lạ thì trả `null` để giao diện hiện nguyên mã, không đoán.
 */
export function etaBasisVi(snapshot: string, travelSource = ""): string | null {
  const stops =
    `Đội nhận nhiều điểm thì ETA của điểm sau đã cộng các chặng trước và ${ETA_SERVICE_MIN} phút xử lý ở mỗi điểm ` +
    "trước đó (thứ tự điểm ghi cạnh ETA). Vị trí chỉ biết tới cấp xã thì ETA tính tới tâm xã, không phải tới chỗ " +
    "người cần cứu.";
  // F14 T028, F23 (ADR-0010): đội đường bộ đi theo đường OpenStreetMap lưu trên máy; phương tiện khác vẫn ước tính.
  const avoids = travelSource.startsWith("tranh-ngap:local:");
  if (avoids || snapshot.startsWith("bang-theo-duong:")) {
    return (
      "Đội đường bộ: theo đường thật trên bản đồ OpenStreetMap lưu trong máy, tốc độ giả định theo loại đường" +
      (avoids ? ", tránh vùng ngập đang có. " : ". Chưa tính đường ngập hay đường bị chia cắt. ") +
      `Quãng từ đường tới chỗ người cần cứu tính như đi bộ thẳng ${fmtNum(ETA_SPEED_KMH.di_bo, 1)} km/h, có nơi dài ` +
      "vài km; xe có thể không vào tới nơi. " +
      `Ca nô: ước tính theo đường chim bay × 1,4 với ${ETA_SPEED_KMH.ca_no} km/h. ` +
      `Lệnh xe có ghi “ước lượng” cũng tính theo đường chim bay × 1,4, với ${ETA_SPEED_KMH.duong_bo} km/h. ` +
      "Bản đồ có thể thiếu đường hỏng, cầu yếu. " +
      stops
    );
  }
  // Phương án chưa áp dụng được vùng ngập thì mã cách tính nằm ở nguồn thời gian, không ở ghi chú lớp chặn.
  const m = [snapshot, travelSource].map((s) => /duong-chim-bay-x(\d+(?:\.\d+)?)/.exec(s)).find(Boolean);
  if (!m) return null;
  const speeds = (Object.keys(ETA_SPEED_KMH) as TeamMode[])
    .map((mode) => `${TEAM_MODE_VI[mode].toLowerCase()} ${fmtNum(ETA_SPEED_KMH[mode], 1)} km/h`)
    .join(", ");
  return (
    `Ước tính theo đường chim bay × ${fmtNum(Number(m[1]), 1)} (bù cho đường vòng) với tốc độ giả định: ${speeds}; ` +
    "chưa tính đường ngập hay đường bị chia cắt. " +
    stops
  );
}

/**
 * Thứ tự điểm của từng đội trong một phương án: điểm có ETA nhỏ hơn đến trước. Chỉ đánh số đội nhận từ hai điểm
 * trở lên, để người duyệt hiểu vì sao điểm gần mà ETA lớn (đã cộng chặng trước và thời gian xử lý).
 */
export function stopOrder(
  assignments: readonly { incident_id: string; team_id: string; eta_minutes: number }[],
): Map<string, { n: number; of: number }> {
  const byTeam = new Map<string, { incident_id: string; eta_minutes: number }[]>();
  for (const a of assignments) {
    const list = byTeam.get(a.team_id) ?? [];
    list.push(a);
    byTeam.set(a.team_id, list);
  }
  const out = new Map<string, { n: number; of: number }>();
  for (const list of byTeam.values()) {
    if (list.length < 2) continue;
    [...list]
      .sort((x, y) => x.eta_minutes - y.eta_minutes)
      .forEach((a, i) => out.set(a.incident_id, { n: i + 1, of: list.length }));
  }
  return out;
}

/** Nhãn lý do chưa có đội, đúng bảng `UnassignedReason` của F14 data-model. */
export const UNASSIGNED_REASON_VI: Record<UnassignedReason, string> = {
  THIEU_DOI: "thiếu đội",
  NGOAI_DIA_BAN: "ngoài địa bàn, cần kiểm lại vị trí",
  NGOAI_TAM_VOI: "ngoài tầm với của đội xã",
  THIEU_KY_NANG: "thiếu đội đủ kỹ năng",
  KHONG_TOI_DUOC: "không đội nào tới được",
};

/**
 * Tiêu đề cho các cảnh báo P1 backend phát khi lập phương án điều động (sự kiện `alert` kèm `message_vi`). Dùng chung
 * cho thông báo của luồng SSE và khối cảnh báo trên màn Điều động, để hai nơi gọi cùng một tên.
 */
export const ALERT_TITLE_VI = {
  P1_KHONG_DU_DOI: "P1 chưa có đội phù hợp",
  P1_CHO_DUYET: "P1 chờ người trực xem lại",
  DOI_IM_LANG: "Đội im lặng",
  DOI_BAO_MUON: "Đội cũ báo muộn",
  DAN_CON_NGUY_HIEM: "Dân báo còn nguy hiểm",
} as const;

export const TEAM_STATUS_VI: Record<TeamStatus, string> = {
  san_sang: "Sẵn sàng",
  dang_lam_nhiem_vu: "Đang làm nhiệm vụ",
  nghi: "Nghỉ",
};

export const SKILL_VI: Record<string, string> = {
  cuu_nan_duong_thuy: "cứu nạn đường thủy",
  so_cap_cuu: "sơ cấp cứu",
  cuu_ho_ban_dem: "cứu hộ ban đêm",
  cham_soc_tre_so_sinh: "chăm sóc trẻ sơ sinh",
  dan_duong_dia_phuong: "dẫn đường địa phương",
  ho_tro_tam_ly: "hỗ trợ tâm lý",
  mo_duong: "mở đường",
  tiep_te: "tiếp tế",
  van_chuyen_nguoi_benh: "vận chuyển người bệnh",
  van_chuyen_so_tan: "vận chuyển sơ tán",
  xe_loi_nuoc: "xe lội nước",
  xu_ly_sat_lo: "xử lý sạt lở",
  van_chuyen: "vận chuyển",
  y_te: "y tế",
};

export const MISSING_VI: Record<string, string> = {
  location: "vị trí",
  contact: "liên lạc",
  people_count: "số người",
};

export const TEMPLATE_VI: Record<string, string> = {
  TIEP_NHAN: "Đã tiếp nhận",
  HOI_VI_TRI: "Hỏi vị trí",
  DA_GIAO_DOI: "Đã giao đội",
  DOI_DANG_DEN: "Đội đang tới",
  XAC_NHAN_AN_TOAN: "Xác nhận an toàn",
  CON_NGUY_HIEM: "Hỏi còn nguy hiểm",
  HUONG_DAN_CHO: "Hướng dẫn trong lúc chờ",
  HOI_PIN: "Hỏi pin điện thoại",
  DOI_DANG_DEN_ETA: "Đội đang tới, có ước lượng giờ",
  DA_XAC_MINH: "Đã xác minh yêu cầu",
  PHAN_CONG_LAI: "Đang phân công lại đội",
  CHON_MA: "Hỏi mã phiếu cần trả lời",
  XIN_NHAN_CHU: "Xin nhắn lại bằng chữ",
  KHONG_DOC_DUOC: "Không đọc được tin",
  PHAN_ANH_DA_NHAN: "Đã nhận phản ánh dữ liệu cá nhân",
};

export const DEPTH_VI: Record<string, string> = {
  duoi_0_5m: "dưới 0,5 m",
  "0_5_1m": "0,5–1 m",
  "1_2m": "1–2 m",
  tren_2m: "trên 2 m",
};

/** Độ sâu để hiện cho người trực; mã lạ thì nói chưa rõ, không in mã ra màn hình. */
export function depthVi(code: string | null | undefined): string {
  const known = code ? DEPTH_VI[code] : undefined;
  return known ? `sâu ${known}` : "chưa rõ độ sâu";
}

/**
 * Luật xếp mức: giữ mã gốc để đối chiếu nhật ký, thêm mô tả ngắn (cùng ý với backend `triage/scoring.py`; kiểm thử
 * `test/rule-vocab.test.mjs` đòi mọi mã ở đó có mô tả).
 */
export const RULE_VI: Record<string, string> = {
  R_TINH_MANG_MAC_KET_NUOC_LEN: "tính mạng: mắc kẹt khi nước chưa rút",
  R_TINH_MANG_TRE_SO_SINH_NUOC: "tính mạng: có trẻ sơ sinh trong vùng nước",
  R_TINH_MANG_KHONG_TU_DI_CHUYEN: "tính mạng: người không tự di chuyển được trong vùng nước",
  R_TINH_MANG_CAP_CUU_Y_TE: "tính mạng: cần cấp cứu y tế",
  R_TINH_MANG_SAT_LO: "tính mạng: sạt lở, sập nhà có người ở hiện trường",
  R_TINH_MANG_NGUOI_GIA_NUOC_LEN: "tính mạng: người già khi nước đang lên",
  R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP: "tính mạng: mất liên lạc với người khó tự sơ tán trong vùng nước",
  R_KEU_CUU: "kêu cứu nhưng chưa rõ nguy hiểm cụ thể: người trực gọi lại",
  R_BAO_DA_AN_TOAN: "có tin báo đã an toàn",
  R_AN_TOAN_CON_THIEU: "đã an toàn nhưng người yếu còn thiếu thuốc men hoặc đồ dùng",
  R_TIN_LAN_TRUYEN: "chỉ có tin chia sẻ lại, chưa có tin báo trực tiếp",
  R_THIEU_VI_TRI: "thiếu vị trí",
  R_NGOAI_DIA_BAN: "vị trí ngoài địa bàn phụ trách",
  R_VUNG_NGAP_MINH_HOA: "dựa trên vùng ngập minh họa: gọi lại xác minh",
  R_VUNG_NGAP_GAN_DUNG: "ảnh vệ tinh thấy nước quanh vị trí gần đúng: gọi lại xác minh",
  R_CHI_DO_MO_HINH: "chỉ mô hình đọc ra nguy hiểm, tin không nhắc tới: gọi lại hỏi rõ",
  R_TRU_TREN_GAC: "người đang trú trên gác hoặc tầng trên của nhà ngập",
  R_DAU_HIEU_SAT_LO: "có dấu hiệu sắp sạt lở phía trên nhà dân",
  R_MAT_LIEN_LAC_CHO_NGAP: "mất liên lạc với người ở vùng ngập",
  R_TINH_MANG_NOI_THANG: "tin nói thẳng có người nguy hiểm tính mạng",
  R_NGUY_HIEM_CHUA_RO: "có nhắc nguy hiểm tính mạng, chưa rõ có thật không: gọi lại hỏi ngay",
  R_NGUOI_DOC_THU_HAI: "bộ soát chữ thứ hai nghi có người gặp nguy: đọc lại cả tin",
  R_CAN_THUOC_Y_TE: "cần thuốc hoặc y tế",
  R_CAN_DUA_DI: "người khó tự đi cần được đưa đi",
  R_BI_CAT_DUONG_RA: "bị nước hoặc sạt lở cắt đường ra",
  R_KE_CHUYEN_DA_XONG: "từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong",
  R_DIEM_TRANH_TRU: "người đang ở điểm tránh trú",
  R_THONG_BAO_CHUNG: "thông báo chung, không nêu ai cần giúp",
  R_CONFORMAL_NHIEU_MUC: "tin có thể thuộc nhiều mức: chờ người xem",
  R_CHI_NHU_YEU_PHAM: "chỉ cần nhu yếu phẩm",
  R_U_VUOT_NGUONG: "điểm khẩn cấp vượt ngưỡng θ1, không có luật tính mạng: xem xét P1",
};

export function ruleLabel(code: string): string {
  if (RULE_VI[code]) return RULE_VI[code];
  if (code.startsWith("R_TINH_MANG_")) {
    return "tính mạng: " + code.slice("R_TINH_MANG_".length).toLowerCase().replaceAll("_", " ");
  }
  return code;
}

export function label<T extends string>(map: Record<T, string>, key: T | null | undefined, fallback = "—"): string {
  if (key == null) return fallback;
  return map[key] ?? key;
}

function asText(v: unknown): string {
  if (v == null) return "";
  if (typeof v === "number") return fmtNum(v);
  return typeof v === "string" ? v : JSON.stringify(v);
}

/** Loại lý do gộp và gắn cờ trong nhật ký, khớp ReasonCode ở backend (fusion/reasons.py). */
export const MERGE_REASON_VI: Record<string, string> = {
  cung_so_lien_lac: "cùng số liên lạc",
  gan_nhau: "hai vị trí gần nhau",
  cung_xa: "cùng xã",
  cung_thon: "cùng thôn",
  cung_so_nha: "cùng số nhà",
  cung_hem: "cùng hẻm",
  cung_moc: "cùng mốc gần nhà",
  cung_nguoi_duoc_neu: "cùng người được nêu",
  cung_tuoi: "cùng tuổi được nêu",
  cung_quan_he: "cùng quan hệ gia đình được nêu",
  cung_so_nguoi: "cùng số người",
  cung_nhom_de_ton_thuong: "cùng nhóm dễ tổn thương",
  cung_ho_trong_so: "cùng một hộ trong sổ hộ",
  van_ban_giong: "lời báo giống nhau",
  giong_nghia: "lời báo giống nghĩa",
  tin_cap_nhat: "tin cập nhật, số này chỉ có một sự vụ đang mở",
  bo_sung_vi_tri: "tin bổ sung vị trí còn thiếu",
  sua_vi_tri: "tin sửa lại vị trí",
  bao_tiep: "tin nói là báo tiếp",
  bao_an_toan: "tin báo đã an toàn",
  nhieu_su_vu_cung_so: "số này có nhiều sự vụ đang mở",
  thieu_bang_chung: "chưa có bằng chứng cùng hộ",
  xa_nhau: "hai vị trí xa nhau",
  khac_xa: "khác xã",
  khac_thon: "khác thôn",
  khac_so_nha: "khác số nhà",
  khac_duong: "khác tên đường",
  khac_nguoi_duoc_neu: "khác người được nêu",
  khac_tuoi: "khác tuổi được nêu",
  khac_so_nguoi: "số người lệch nhau",
  khac_pham_vi: "một bên là tin cả nhóm hộ, một bên là tin một hộ",
  neu_ho_khac: "tin nêu một hộ khác",
  tin_truoc_da_lau: "tin trước cách đã lâu",
  mo_hinh_cung_ho: "mô hình gợi ý cùng hộ, chờ người trực quyết",
  mo_hinh_khac_ho: "mô hình cho là không cùng hộ",
  mo_hinh_khong_chac: "mô hình không chắc có cùng hộ",
  mo_hinh_loi: "mô hình không phân xử được",
  khac: "lý do khác",
};

/**
 * Lý do gộp tin trong nhật ký. Nhật ký chỉ ghi loại lý do (F02 T049); câu đầy đủ ở `requests[].merge_reasons` và
 * `possible_duplicates[].reasons`. Nhật ký cũ còn ghi cả câu, trong đó "cùng nhóm nguoi_gia, benh_nen" mang mã nhóm
 * dễ tổn thương: đổi sang nhãn của VULNERABLE_VI, còn lại giữ nguyên.
 */
function mergeReasonVi(reason: string): string {
  if (known(MERGE_REASON_VI, reason)) return MERGE_REASON_VI[reason];
  const m = /^cùng nhóm (.+)$/.exec(reason);
  if (!m) return reason;
  return "cùng nhóm " + m[1].split(", ").map((c) => (known(VULNERABLE_VI, c) ? VULNERABLE_VI[c] : c)).join(", ");
}

function mergeReasonsVi(reasons: unknown): string {
  return Array.isArray(reasons) ? reasons.map((r) => mergeReasonVi(asText(r))).join("; ") : "";
}

/** Tên tiếng Việt của các bản ghi chỉ cần một câu; mã chưa có ở đây hiện "Bản ghi hệ thống" kèm mã. */
const LEDGER_TITLE_VI: Record<string, string> = {
  AUDIO_PURGED: "Xóa âm thanh gốc của tin thoại",
  "AUTH:TU_CHOI": "Từ chối vì không đủ quyền",
  "AUTH:DANG_NHAP_SAI": "Đăng nhập sai",
  "AUTH:KHOA_TAM": "Tạm khóa đăng nhập vì sai nhiều lần",
  "AUTH:TAI_KHOAN": "Tài khoản thay đổi",
  "AUTH:XAC_THUC_LAI": "Nhập lại mật khẩu trước khi duyệt",
  AUTOMATION_STOP: "Dừng tự động hóa",
  AUTOMATION_RESUME: "Bật lại tự động hóa",
  BLIND_MODE_ON: "Bật đánh giá độc lập",
  BLIND_MODE_OFF: "Tắt đánh giá độc lập",
  BLIND_ASSESSMENT: "Người trực tự xếp mức trước khi xem đề xuất",
  BLIND_REVEAL: "Mở đề xuất của máy sau khi tự xếp mức",
  "CALL:ENTERED": "Nhập tin từ cuộc gọi",
  "CARD:TAO": "Tạo thẻ nhiệm vụ cho đội",
  "CARD:CAP_NHAT": "Cập nhật thẻ nhiệm vụ",
  "CARD:THU_HOI": "Thu hồi thẻ nhiệm vụ",
  "CHANNEL:HEALTH": "Tình trạng kênh nhắn tin",
  "CHANNEL:SUPERSEDED": "Bỏ tin cũ chưa gửi vì đã có tin mới hơn",
  "CHECKIN:DRAFT": "Soạn đợt điểm danh",
  "CHECKIN:APPROVED": "Duyệt đợt điểm danh",
  "CHECKIN:SENT": "Gửi tin điểm danh",
  "CHECKIN:REPLY": "Trả lời điểm danh",
  "CHECKIN:CANCELLED": "Hủy đợt điểm danh",
  "CHECKIN:CLOSED": "Đóng đợt điểm danh",
  "CHECKIN:SIMULATOR": "Chạy câu trả lời điểm danh giả lập",
  "CITIZEN:REPLY": "Người dân trả lời",
  "CLOSURE:THEM": "Thêm đoạn đường bị chặn",
  "CLOSURE:GO": "Gỡ đoạn đường bị chặn",
  "CONTACT:XEM": "Xem số liên lạc trên thẻ",
  DEMO_RESET: "Làm mới dữ liệu trình diễn",
  "DEMO_RESET:THAT_BAI": "Làm mới dữ liệu trình diễn không thành công",
  "DSR:RECEIVED": "Nhận phản ánh về dữ liệu cá nhân",
  "DSR:RESPONDED": "Trả lời phản ánh về dữ liệu cá nhân",
  "DSR:CONTACT_REVEALED": "Xem số liên lạc của người phản ánh",
  "DSR:CLOSED": "Đóng phản ánh về dữ liệu cá nhân",
  EDIT_FIELDS: "Người trực sửa thông tin sự vụ",
  EXPORT: "Xuất nhật ký hoặc nhãn vận hành",
  "EXTRACT:LOAI": "Loại kết quả đọc tin không hợp lệ của mô hình",
  HANDOVER: "Bàn giao sự vụ",
  "HOUSEHOLD:STATUS": "Ghi tình trạng hộ",
  "HOUSEHOLD:LINK": "Gắn hộ vào sự vụ",
  "HOUSEHOLD:UNLINK": "Gỡ hộ khỏi sự vụ",
  "HOUSEHOLD:CHECK_REQUESTED": "Đề nghị cử người kiểm tra hộ",
  "HOUSEHOLD:KIEM_TRA_DE_NGHI": "Đề nghị kiểm tra hộ",
  "HOUSEHOLD:EPISODE_CLOSED": "Kết thúc đợt rà soát hộ",
  "SANDBOX:WATCH_CREATED": "Đưa hộ theo mô phỏng vào rà soát",
  "SANDBOX:WATCH_REPLACED": "Thay danh sách hộ theo mô phỏng",
  "SANDBOX:WATCH_CLEARED": "Xóa danh sách hộ theo mô phỏng",
  "SANDBOX:WATCH_EXPIRED": "Hết hạn danh sách hộ theo mô phỏng",
  "IMAGE:RECEIVED": "Nhận ảnh kèm tin",
  "IMAGE:DESCRIBED": "Mô hình mô tả ảnh",
  "IMAGE:FLAG": "Ảnh cần người xem",
  "IMAGE:FLAG_REVIEWED": "Người trực đã xem ảnh",
  "INTEROP:SIM_MODE": "Đổi cách trả lời của bàn 113 mô phỏng",
  "INTEROP:HANDOFF_PROPOSED": "Đề nghị chuyển bàn 113 mô phỏng",
  "INTEROP:HANDOFF_APPROVED": "Duyệt chuyển bàn 113 mô phỏng",
  "INTEROP:HANDOFF_SENT": "Đã chuyển bàn 113 mô phỏng",
  "INTEROP:HANDOFF_ACK": "Bàn 113 mô phỏng xác nhận đã nhận",
  "INTEROP:HANDOFF_STATUS": "Bàn 113 mô phỏng báo tiến độ",
  "INTEROP:DELIVERY_ATTEMPT": "Lần gửi sang bàn 113 mô phỏng",
  "INTEROP:DELIVERY_FAILED": "Không gửi được sang bàn 113 mô phỏng",
  "LEDGER:CHUOI_MOI": "Bắt đầu chuỗi nhật ký mới",
  MANUAL_MERGE: "Người trực gộp hai sự vụ",
  "MODE:KHOI_DONG": "Hệ thống khởi động",
  "MODE:DOI": "Đổi chế độ vận hành",
  "MODE:XUNG_DOT": "Không đổi chế độ vì có người vừa đổi trước",
  "MODE:MO_PHONG": "Mô phỏng mất mạng khi diễn tập",
  "MSG:DUPLICATE": "Tin gửi lặp, không tính lại",
  "MSG:IDEMPOTENCY_MISMATCH": "Trùng mã gửi nhưng khác nội dung",
  "MSG:TRUNCATED": "Tin quá dài, chỉ đọc phần đầu",
  "MSG:FLAGGED_FLOOD": "Một nguồn gửi dồn dập",
  "MSG:PROCESS_FAILED": "Xử lý tin không thành công, cần làm tay",
  "MSG:ATTACHMENT_REJECTED": "Không nhận được tệp kèm tin",
  "MSG:CHANNEL_ERROR": "Kênh nhận tin bị lỗi",
  "NEEDS_REVIEW:THEM": "Tin cần người xem",
  "NEEDS_REVIEW:CHAY_LAI": "Cho máy đọc lại tin",
  ON_SITE: "Xác nhận tại chỗ",
  "OUTBOX:FAILED": "Chưa gửi được tin cho người dân",
  PLAN_EXPLANATION: "Mô hình viết lời giải thích phương án",
  "POLICY_QUEUE:CHO": "Việc chờ người có thẩm quyền",
  "POLICY_QUEUE:DA_DUYET": "Người có thẩm quyền đồng ý",
  "POLICY_QUEUE:TU_CHOI": "Người có thẩm quyền từ chối",
  "POLICY_QUEUE:HET_HAN": "Việc chờ duyệt đã hết hạn",
  RATIONALE_FALLBACK: "Dùng lý do theo mẫu thay lời mô hình",
  "REPLAY:BAT_DAU": "Bắt đầu phát lại kịch bản",
  "REPLAY:DUNG": "Dừng phát lại kịch bản",
  "REPLAY:TAM_DUNG": "Tạm dừng phát lại kịch bản",
  "REPLAY:CHAY_TIEP": "Phát tiếp kịch bản",
  "REPLAY:TUA": "Tua kịch bản phát lại",
  "REPLAY:TU_CHOI": "Từ chối lệnh phát lại kịch bản",
  "REPORT:NHAP": "Lưu báo cáo nháp",
  "REPORT:DUYET": "Duyệt báo cáo",
  "REPORT:SITREP": "Lập báo cáo nhanh",
  "REPORT:XUAT_CAP": "Xuất bản tin CAP",
  "RETENTION:PURGED": "Xóa dữ liệu theo hạn lưu",
  RISK_SNAPSHOT_LOADED: "Nạp lớp nguy cơ",
  RISK_SNAPSHOT_REJECTED: "Không nhận lớp nguy cơ",
  SOURCE_FLAG: "Gắn cờ nguồn tin",
  SPLIT: "Tách một tin khỏi sự vụ",
  "STORE:KHOI_PHUC": "Khôi phục dữ liệu",
  "TEAM:DA_TOI": "Đội báo đã tới nơi",
  "TEAM:BAO_MUON": "Đội cũ bấm nút sau khi lệnh đã rút",
  "TEAM:SILENT": "Cảnh báo đội im lặng",
  "TEAM:SILENT_CHECKED": "Bàn trực gọi đội im lặng",
  TRANSCRIBE: "Chuyển tin thoại thành chữ",
};

/**
 * Một dòng nhật ký quyết định → câu tiếng Việt ngắn. Giữ mã gốc ở `code` để đối chiếu.
 *
 * `mergeReasons` (mã tin → câu lý do gộp trong chi tiết sự vụ): có thì dòng gộp tin hiện câu đầy đủ cho người trực,
 * không có thì hiện loại lý do của nhật ký. Báo cáo xuất ra ngoài không truyền, vì câu đầy đủ nêu thôn, mốc, tuổi.
 * `teamNames` (mã đội → tên): bản ghi chỉ giữ mã đội, màn hình thay mã bằng tên để người trực đọc được.
 */
export function describeLedger(
  e: LedgerEntry,
  mergeReasons: Readonly<Record<string, string[]>> = {},
  teamNames: Readonly<Record<string, string>> = {},
): { title: string; detail: string } {
  const { title, detail } = ledgerLine(e, mergeReasons);
  return { title, detail: Object.entries(teamNames).reduce((text, [id, name]) => text.replaceAll(id, name), detail) };
}

function ledgerLine(
  e: LedgerEntry,
  mergeReasons: Readonly<Record<string, string[]>>,
): { title: string; detail: string } {
  const p = e.payload ?? {};
  const a = e.action;
  if (a.startsWith("STATE:")) {
    const [from, to] = a.slice(6).split("->") as [IncidentState, IncidentState];
    return { title: `${label(STATE_VI, from)} → ${label(STATE_VI, to)}`, detail: asText(p.reason) };
  }
  if (a.startsWith("POLICY:")) {
    const rules = Array.isArray(p.rules) ? (p.rules as { rule_id?: string; reason_vi?: string }[]) : [];
    return {
      title: `Lá chắn chính sách: ${a.slice(7) === "CHAN" ? "chặn" : "hỏi người có thẩm quyền"}`,
      detail: rules.map((r) => `${r.rule_id}: ${r.reason_vi}`).join("; ") || asText(p.requested),
    };
  }
  if (a.startsWith("PLAN:")) {
    const kind = a.slice(5);
    const t = kind === "DE_XUAT" ? "Đề xuất phương án điều động" : kind === "DA_DUYET" ? "Phê duyệt phương án" : "Từ chối phương án";
    return { title: t, detail: asText(p.plan_id) + (p.note ? ` · ${asText(p.note)}` : "") };
  }
  switch (a) {
    case "MSG:RECEIVED": {
      const channel = asText(p.channel);
      return { title: "Nhận tin", detail: `kênh ${known(CHANNEL_VI, channel) ? CHANNEL_VI[channel] : channel} · ${asText(p.msg_id)}` };
    }
    case "EXTRACT":
      return { title: "Trích xuất", detail: `nguồn ${asText(p.source)}, độ tin cậy ${asText(p.confidence)}` };
    case "MERGE":
      // Lý do ngăn bằng "; " vì lý do "cùng nhóm …" tự chứa dấu phẩy
      return { title: "Gộp tin vào sự vụ", detail: mergeReasonsVi(mergeReasons[asText(p.msg_id)] ?? p.reasons) };
    case "TRIAGE":
      return {
        title: `Xếp mức ${label(PRIORITY_VI, p.category as Priority)}`,
        detail: `U=${asText(p.urgency)} · C=${asText(p.credibility)}${p.abstained ? " · không tự quyết" : ""}`,
      };
    case "PRIORITY_OVERRIDE":
      return {
        title: `Người đổi mức ${asText(p.from)} → ${asText(p.to)}`,
        detail: asText(p.reason),
      };
    case "CALLBACK":
      return {
        title: `Gọi lại: ${label(CALLBACK_VI, p.result as CallbackResult)}`,
        detail: asText(p.note),
      };
    case "SET_LOCATION": {
      // AC-F02-10: bản ghi chỉ mang mức phân giải, mã xã và băm vị trí; dòng này không bao giờ hiện tọa độ.
      const res = (code: string) => (known(RESOLUTION_VI, code) ? RESOLUTION_VI[code] : code);
      const from = asText(p.from);
      const to = asText(p.to);
      const change = from && to ? `${res(from)} → ${res(to)}` : res(to || from);
      const commune = p.commune_code ? `mã xã ${asText(p.commune_code)}` : "";
      if (p.source === "goi_y_dia_chi") {
        // Cán bộ chọn một ứng viên của dịch vụ địa chỉ (#16): ghi nguồn, vẫn không hiện tọa độ.
        const who = p.provider === "goong" ? "Goong" : p.provider === "local" ? "danh bạ cục bộ" : asText(p.provider);
        return {
          title: "Đặt vị trí theo gợi ý địa chỉ",
          detail: [change, commune, who && `nguồn ${who}`].filter(Boolean).join(" · "),
        };
      }
      return { title: "Ghim vị trí", detail: [change, commune].filter(Boolean).join(" · ") };
    }
    case "GEO:CANDIDATES": {
      const sources = Array.isArray(p.sources) ? (p.sources as string[]) : [];
      const named = sources.map((s) => ({ live: "trực tiếp", cached: "bộ đệm", local: "cục bộ" })[s] ?? s);
      const live = Number(p.live_calls ?? 0);
      return {
        title: "Tìm ứng viên vị trí",
        detail: [
          `${asText(p.result_count)} ứng viên`,
          named.length ? `nguồn ${named.join(", ")}` : "",
          live ? `${live} lượt gọi Goong` : "",
        ]
          .filter(Boolean)
          .join(" · "),
      };
    }
    case "OUTBOX":
      return { title: "Tin tự động cho người dân", detail: TEMPLATE_VI[asText(p.template_id)] ?? asText(p.template_id) };
    case "ALERT:P1_QUA_HAN":
      return { title: "Cảnh báo P1 quá hạn chưa có đội", detail: `ngưỡng ${asText(p.minutes)} phút` };
    case "ALERT:P1_KHONG_DU_DOI":
      return { title: "Cảnh báo P1 chưa có đội phù hợp", detail: `phương án ${asText(p.plan_id)}` };
    case "ALERT:P1_CHO_DUYET":
      return {
        title: "Cảnh báo P1 chờ người trực xem lại",
        detail: `giữ đội ${asText(p.reserved_team_id)} · phương án ${asText(p.plan_id)}`,
      };
    case "MODE:MO_PHONG":
      return { title: "Mô phỏng mất mạng khi diễn tập", detail: p.on ? "bắt đầu, mạng thật không bị ngắt" : "kết thúc" };
    case "REPLAY:TUA":
      return { title: "Tua kịch bản phát lại", detail: `tới ${fmtDateTime(asText(p.to))}, ${asText(p.injected)} tin vào ngay` };
    case "DEDUP_FLAG":
      return {
        title: "Nghi trùng, chưa gộp",
        detail: mergeReasonsVi(p.reasons),
      };
    default: {
      // Không in JSON ra màn (DESIGN.md, luật 7). Bản ghi đầy đủ vẫn nằm trong tệp nhật ký xuất ra.
      const household = p.household_id ? `hộ ${asText(p.household_id)}` : "";
      const reason = asText(p.reason ?? p.note);
      const title = LEDGER_TITLE_VI[a];
      return { title: title ?? "Bản ghi hệ thống", detail: [title ? "" : a, household, reason].filter(Boolean).join(" · ") };
    }
  }
}

/* ------------------------------------------------------------------ ảnh kèm tin và tin thoại (F21, F20) */

export const IMAGE_WATER_VI: Record<string, string> = {
  khong_thay_nuoc: "không thấy nước",
  duoi_dau_goi: "dưới đầu gối",
  ngang_hong: "ngang hông",
  ngang_nguc_tro_len: "ngang ngực trở lên",
  ngap_toi_mai: "ngập tới mái",
  khong_ro: "không rõ",
};

export const TRI_STATE_VI: Record<string, string> = { co: "có", khong: "không", khong_ro: "không rõ" };

export const REPOST_SIGN_VI: Record<string, string> = {
  khung_chup_man_hinh: "khung chụp màn hình",
  chu_chen: "chữ chèn",
  bieu_trung_chen: "biểu trưng chèn",
  vien_hoac_ghep_anh: "viền hoặc ảnh ghép",
  dau_thoi_gian_chen: "dấu thời gian chèn",
};

export const IMAGE_FLAG_VI: Record<string, string> = {
  dau_hieu_tinh_mang_trong_anh: "Dấu hiệu nguy hiểm tính mạng trong ảnh",
  co_the_dang_lai: "Có thể là ảnh đăng lại",
  trung_anh_su_vu_khac: "Trùng ảnh của sự vụ khác",
  anh_chup_truoc_su_vu: "Ảnh chụp trước sự vụ",
  khong_khop_loi_ke: "Không khớp lời kể",
  anh_cung_tin_khong_khop: "Hai ảnh cùng tin không khớp nhau",
  chua_mo_ta_duoc: "Máy chưa mô tả được",
  dinh_dang_khong_doc_duoc: "Không đọc được định dạng ảnh",
  anh_vuot_co: "Ảnh quá cỡ, máy không mô tả",
};

export const IMAGE_CONCLUSION_VI = {
  dung_hien_truong: "Đúng hiện trường",
  anh_cu_hoac_noi_khac: "Ảnh cũ hoặc nơi khác",
  khong_ket_luan_duoc: "Không kết luận được",
} as const;

export const SPEAKER_VI = {
  nguoi_goi: "Người gọi",
  tong_dai_vien: "Người trực",
  khong_ro: "Chưa rõ ai nói",
} as const;
