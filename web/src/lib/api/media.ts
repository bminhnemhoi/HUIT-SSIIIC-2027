import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { API_BASE } from "@/lib/config";
import { useIdentity } from "@/lib/identity";
import { api, NetworkError, requestCredentials, toApiError, type Identity } from "./client";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";
import type { components } from "./schema";

/** Ảnh và âm thanh cần tiêu đề vai, nên không đặt thẳng địa chỉ vào thẻ `img`, `audio`: tải bằng `fetch` rồi trả `Blob`. */
async function mediaBlob(path: string, identity: Identity, signal?: AbortSignal): Promise<Blob> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      headers: { "X-Actor-Id": identity.actorId, "X-Actor-Role": identity.role },
      credentials: await requestCredentials(),
      cache: "no-store",
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new NetworkError();
  }
  if (!res.ok) throw await toApiError(res);
  return res.blob();
}

/** Bản quan sát đã xóa EXIF của một ảnh. Khóa có người xem, để đổi vai không thấy ảnh vai trước vừa mở. */
export function useIncidentImage(mediaUrl: string) {
  const identity = useIdentity();
  return useQuery({
    queryKey: ["media", mediaUrl, ...viewerKey(identity)],
    queryFn: ({ signal }) => mediaBlob(mediaUrl, identity, signal),
    staleTime: Infinity, // ảnh đã lưu không đổi
    gcTime: 60_000,
  });
}

/** Chỉ tải khi bấm "Nghe": không tải sẵn giọng người dân của mọi sự vụ. */
export function useVoiceNote() {
  const identity = useIdentity();
  return useMutation({
    mutationFn: ({ msgId, index }: { msgId: string; index: number }) =>
      mediaBlob(`/api/messages/${encodeURIComponent(msgId)}/audio?index=${index}`, identity),
  });
}

export type FlagReview = components["schemas"]["FlagReviewIn"];

export function useReviewImageFlag(incidentId: string) {
  const identity = useIdentity();
  const cache = useQueryClient();
  return useMutation({
    mutationFn: ({ flagId, body }: { flagId: string; body: FlagReview }) =>
      api<{ hint_vi: string }>(`/api/image-flags/${encodeURIComponent(flagId)}/review`, { method: "POST", body, identity }),
    // Cả khi lỗi: 409 nghĩa là người khác vừa ghi kết luận, phải đọc lại để thấy kết luận đó
    onSettled: () =>
      Promise.all(
        [qk.incident(incidentId), qk.incidents, qk.ledger].map((queryKey) => cache.invalidateQueries({ queryKey })),
      ),
  });
}
