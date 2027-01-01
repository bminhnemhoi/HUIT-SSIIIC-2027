import { ApiError, api, describeError, type Identity } from "./client";
import { fetchFile, type ApiFile } from "./file";
import type { Priority } from "./types";

/** F35: báo cáo của buổi diễn tập gần nhất (`backend/src/cuunan/drills/report.py`). Chỉ khai những trường màn hình đọc. */
export interface DrillTimes {
  n: number;
  median_s: number | null;
  p90_s: number | null;
  unowned: number;
  not_computable: number;
}

export interface DrillGroups {
  by_priority: Record<string, DrillTimes>;
  other_level: DrillTimes;
}

export interface DrillCase {
  no: number;
  incident_id: string;
  messages: string[];
  label_level: string | null;
  final_level: string | null;
  owner: { kind_vi: string; by: string } | null;
  tto_scenario_s: number | null;
  tto_operator_s: number | null;
  tto_not_computable_vi: string | null;
}

export interface DrillReportData {
  header_vi: string;
  notices_vi: string[];
  scenario_id: string;
  playback: { speed: number | null; messages_sent: number; messages_total: number; pauses: number; seeks: number };
  /** `operator_seconds` là `null` khi không có giây thật của người thao tác (phát hết một lượt, hoặc máy bấm). */
  tto: { scenario_seconds: DrillGroups; operator_seconds: DrillGroups | null };
  under_triage: {
    label_p1: number;
    system_on_arrival: number;
    sent_to_person: number;
    system_not_computable: number;
    after_person: number;
    after_person_no_owner: number;
  };
  merge_errors: {
    wrong: { n: number; by_system: number; by_person: number };
    missed: { n: number; by_system: number; by_person: number; flagged: number };
  };
  corrections: { total: number; by_kind: Record<string, number>; kept_level: number };
  cases: DrillCase[];
  warnings_vi: string[];
}

const PATH = "/api/drill/reports/latest";

export function fetchDrillReport(identity: Identity, signal?: AbortSignal): Promise<DrillReportData> {
  return api<DrillReportData>(PATH, { identity, signal });
}

/** Bản đọc và in được (`.md`) do backend dựng từ cùng số liệu. */
export function fetchDrillReportText(identity: Identity): Promise<ApiFile> {
  return fetchFile(`${PATH}.md`, identity);
}

/** 404: chưa có buổi nào; 409: đang phát, không diễn tập, hoặc còn ca chưa chốt mức độc lập. Lời của backend nói rõ. */
export function describeDrillReportError(err: unknown): { title: string; lines: string[] } {
  if (err instanceof ApiError && err.status === 409) return { title: "Chưa mở được báo cáo", lines: [err.detail] };
  return describeError(err);
}

/** Giây thành chữ như bản in của backend: 95 là "1 phút 35 giây". */
export function durationVi(seconds: number | null): string {
  if (seconds == null) return "không có";
  if (seconds < 60) return `${seconds.toLocaleString("vi-VN", { maximumFractionDigits: 1 })} giây`;
  const s = Math.round(seconds);
  const parts: [number, string][] = [
    [Math.floor(s / 3600), "giờ"],
    [Math.floor((s % 3600) / 60), "phút"],
    [s % 60, "giây"],
  ];
  return parts
    .filter(([n]) => n)
    .map(([n, unit]) => `${n} ${unit}`)
    .join(" ");
}

export function levelVi(level: string | null): string {
  if (level == null) return "Chưa xếp";
  return level === ("CHO_NGUOI_DUYET" satisfies Priority) ? "Chờ người duyệt" : level;
}

export const CORRECTION_VI: Record<string, string> = {
  DOI_MUC: "đổi mức ưu tiên",
  BAC_BO: "bác bỏ tin",
  SUA_TRUONG: "sửa trường đã đọc",
  TACH: "tách tin khỏi sự vụ",
  GOP: "gộp tay hai sự vụ",
};
