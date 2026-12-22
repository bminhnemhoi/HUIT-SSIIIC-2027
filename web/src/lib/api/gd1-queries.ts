"use client";

import { useMutation, useQuery, useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import {
  assessBlind,
  editIncidentFields,
  escalateIncident,
  fetchAutomation,
  fetchBlindMode,
  fetchCommunes,
  fetchDisagreement,
  fetchHandoverCard,
  fetchHouseholdCoverage,
  fetchHouseholdReview,
  finalizeBlind,
  recordHandover,
  requestHouseholdCheck,
  resolveEscalated,
  resumeAutomation,
  returnIncidentToQueue,
  setBlindMode,
  stopAutomation,
} from "./gd1";
import type { BlindFinalIn, EditFieldsIn, HandoverIn } from "./gd1-types";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import { changeMode, fetchMode, type ModeChangeIn } from "./mode";
import type { BlindLevel } from "./types";

/**
 * Hook cho các API GĐ1 của F12/F13. Đọc có danh tính thì đưa vai và người gọi vào khóa, để đổi vai là đọc lại
 * (backend che đề xuất của máy theo từng người ở chế độ đánh giá độc lập). Mẫu theo `queries.ts`.
 */

function useInvalidate() {
  const qc = useQueryClient();
  return (...keys: QueryKey[]) => Promise.all(keys.map((k) => qc.invalidateQueries({ queryKey: k })));
}

/* ------------------------------------------------------------------ đọc */

/** Danh mục xã mới kèm tên cũ. Dữ liệu tĩnh của phiên: `staleTime` vô hạn. */
export function useCommunes(q: string) {
  return useQuery({
    queryKey: [...qk.communes, q],
    queryFn: ({ signal }) => fetchCommunes(q, signal),
    staleTime: Infinity,
  });
}

/** Hàng rà soát hộ trong vùng ngập; đọc lại mỗi 20 giây. */
export function useHouseholdReview(page = 1, size = 20) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.householdReview, ...viewerKey(identity), page, size],
    queryFn: ({ signal }) => fetchHouseholdReview(identity, page, size, signal),
    refetchInterval: 20000,
    retry: false,
  });
}

/** Độ phủ "đã rõ tình trạng" trên số hộ trong vùng ngập; đọc lại mỗi 20 giây. */
export function useHouseholdCoverage() {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.householdCoverage, ...viewerKey(identity)],
    queryFn: ({ signal }) => fetchHouseholdCoverage(identity, signal),
    refetchInterval: 20000,
    retry: false,
  });
}

/** Công tắc tự động hóa; đọc lại mỗi 5 giây. Không cần danh tính. */
export function useAutomation() {
  return useQuery({
    queryKey: qk.automation,
    queryFn: ({ signal }) => fetchAutomation(signal),
    refetchInterval: 5000,
  });
}

/** Chế độ đánh giá độc lập; đọc lại mỗi 5 giây. Không cần danh tính. */
export function useBlindMode() {
  return useQuery({
    queryKey: qk.blindMode,
    queryFn: ({ signal }) => fetchBlindMode(signal),
    refetchInterval: 5000,
  });
}

/** Chế độ vận hành (F19); đọc lại mỗi 5 giây như `/health`. Backend cũ chưa có đường dẫn thì chỉ là không có dữ liệu. */
export function useMode() {
  return useQuery({
    queryKey: qk.mode,
    queryFn: ({ signal }) => fetchMode(signal),
    refetchInterval: 5000,
    retry: false,
  });
}

/**
 * Thống kê bất đồng người–máy (chỉ `chi_huy`, `quan_tri`). `enabled = false` khi người xem không có vai, để không
 * gọi ra 403.
 */
export function useDisagreement(enabled: boolean) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.disagreement, ...viewerKey(identity)],
    queryFn: ({ signal }) => fetchDisagreement(identity, signal),
    enabled,
    retry: false,
  });
}

/** Thẻ chuyển giao của một sự vụ; chỉ gọi khi có `id`. */
export function useHandoverCard(id: string | null) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...qk.handover(id ?? "none"), ...viewerKey(identity)],
    queryFn: ({ signal }) => fetchHandoverCard(identity, id!, signal),
    enabled: Boolean(id),
    retry: false,
  });
}

/* ------------------------------------------------------------------ ghi */

/** Đề nghị cử người kiểm tra một hộ; làm mới cả hai khóa hộ và nhật ký. */
export function useRequestHouseholdCheck() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ householdId, note }: { householdId: string; note?: string }) =>
      requestHouseholdCheck(identity, householdId, note),
    onSettled: () => invalidate(qk.householdReview, qk.householdCoverage, qk.ledger),
  });
}

/** Bật/tắt chế độ đánh giá độc lập; làm mới cả danh sách lẫn chi tiết sự vụ vì phần che đề xuất đổi theo. */
export function useSetBlindMode() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ on, reason }: { on: boolean; reason: string }) => setBlindMode(identity, on, reason),
    onSettled: () =>
      invalidate(qk.blindMode, qk.incidents, ["incident"], qk.reviews, qk.ledger),
  });
}

/** Đổi chế độ vận hành. Trả về sau khi đã đọc lại chế độ, để câu báo 409 nói đúng chế độ đang chạy. */
export function useChangeMode() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (body: ModeChangeIn) => changeMode(identity, body),
    onSettled: () => invalidate(qk.mode, qk.health, qk.ledger),
  });
}

export function useStopAutomation() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (reason: string) => stopAutomation(identity, reason),
    onSettled: () => invalidate(qk.automation, qk.incidents, qk.ledger),
  });
}

export function useResumeAutomation() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: (reason: string) => resumeAutomation(identity, reason),
    onSettled: () => invalidate(qk.automation, qk.incidents, qk.ledger),
  });
}

export function useEditIncidentFields() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: EditFieldsIn }) => editIncidentFields(identity, id, body),
    onSettled: (_d, _e, v) =>
      invalidate(qk.incident(v.id), qk.incidents, qk.reviews, qk.ledger, qk.sitrep),
  });
}

export function useAssessBlind() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, priority }: { id: string; priority: BlindLevel }) => assessBlind(identity, id, priority),
    onSettled: (_d, _e, v) =>
      invalidate(qk.incident(v.id), qk.incidents, qk.reviews, qk.ledger, qk.sitrep),
  });
}

export function useFinalizeBlind() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: BlindFinalIn }) => finalizeBlind(identity, id, body),
    onSettled: (_d, _e, v) =>
      invalidate(qk.incident(v.id), qk.incidents, qk.reviews, qk.ledger, qk.sitrep, qk.disagreement),
  });
}

export function useRecordHandover() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: HandoverIn }) => recordHandover(identity, id, body),
    onSettled: (_d, _e, v) => invalidate(qk.handover(v.id), qk.incident(v.id), qk.ledger),
  });
}

export function useEscalateIncident() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) => escalateIncident(identity, id, reason),
    onSettled: (_d, _e, v) => invalidate(qk.incident(v.id), qk.incidents, qk.ledger, qk.sitrep),
  });
}

export function useReturnToQueue() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) => returnIncidentToQueue(identity, id, reason),
    onSettled: (_d, _e, v) => invalidate(qk.incident(v.id), qk.incidents, qk.ledger, qk.sitrep),
  });
}

export function useResolveEscalated() {
  const identity = useIdentity();
  const invalidate = useInvalidate();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) => resolveEscalated(identity, id, reason),
    onSettled: (_d, _e, v) => invalidate(qk.incident(v.id), qk.incidents, qk.ledger, qk.sitrep),
  });
}
