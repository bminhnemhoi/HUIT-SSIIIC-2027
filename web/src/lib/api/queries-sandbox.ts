"use client";

/** Hook cho các điểm của sa bàn nước dâng (F40, `specs/040-flood-sandbox-3d/contracts/sandbox-api.md`). */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import type { SandboxCurves, SandboxHomes, SandboxMeta, Watch, WatchPreview } from "@/lib/sandbox";
import { api } from "./client";
import { viewerKey } from "./incident-cache";
import { qk } from "./keys";

const ROOT = ["sandbox"] as const;
/** Mực nền đổi khi lớp ngập đổi, tình trạng hộ đổi khi cán bộ ghi sổ: đọc lại cùng nhịp với hàng rà soát. */
const REFRESH_MS = 20_000;

function useSandboxRead<T>(path: string, key: readonly unknown[] = [], enabled = true, refetchInterval: number | false = REFRESH_MS) {
  const identity = useIdentity();
  return useQuery({
    queryKey: [...ROOT, path, ...viewerKey(identity), ...key],
    queryFn: ({ signal }) => api<T>(`/api/sandbox/${path}`, { identity, signal }),
    enabled,
    refetchInterval,
    retry: false,
  });
}

export const useSandboxMeta = () => useSandboxRead<SandboxMeta>("meta");
export const useSandboxHomes = () => useSandboxRead<SandboxHomes>("households");
export const useSandboxWatch = () => useSandboxRead<Watch | null>("watch");

/** Hai đường cong chỉ đổi khi gói dữ liệu hoặc mực nền đổi. */
export function useSandboxCurves(meta: SandboxMeta | undefined) {
  const key = [meta?.dataset.version, meta?.baseline.stage_abs_cm];
  return useSandboxRead<SandboxCurves>("curves", key, meta !== undefined, false);
}

export function useWatchPreview() {
  const identity = useIdentity();
  return useMutation({
    mutationFn: (deltaCm: number) =>
      api<WatchPreview>("/api/sandbox/watch:preview", { method: "POST", body: { delta_cm: deltaCm }, identity }),
  });
}

/** Chốt danh sách (có bản xem trước) hoặc xóa danh sách (`null`). */
export function useSaveWatch() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (preview: WatchPreview | null) => {
      const body = preview && { delta_cm: preview.delta_cm, preview_token: preview.preview_token };
      return api<unknown>("/api/sandbox/watch", body ? { method: "POST", body, identity } : { method: "DELETE", identity });
    },
    onSettled: () =>
      Promise.all(
        [[...ROOT, "watch"], qk.householdReview, qk.ledger].map((queryKey) => qc.invalidateQueries({ queryKey })),
      ),
  });
}
