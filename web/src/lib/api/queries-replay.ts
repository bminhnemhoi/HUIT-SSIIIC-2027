"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useIdentity } from "@/lib/identity";
import { qk } from "./keys";
import { controlReplay, fetchScenarios, seekReplay, simulateOutage, type ReplayCommand } from "./replay";

/** Hook của màn Diễn tập (F04 T049, F19 T022). Trạng thái phát lại vẫn đọc bằng `useReplay` ở `queries.ts`. */

/** Danh mục kịch bản: tệp trên máy chủ, không đổi trong một phiên mở trang. */
export function useScenarios() {
  return useQuery({
    queryKey: qk.scenarios,
    queryFn: ({ signal }) => fetchScenarios(signal),
    staleTime: Infinity,
    retry: 1,
  });
}

function useAfterReplayCommand() {
  const qc = useQueryClient();
  return () => Promise.all([qk.replay, qk.health].map((queryKey) => qc.invalidateQueries({ queryKey })));
}

export function useReplayControl() {
  const identity = useIdentity();
  const after = useAfterReplayCommand();
  return useMutation({ mutationFn: (command: ReplayCommand) => controlReplay(identity, command), onSettled: after });
}

export function useReplaySeek() {
  const identity = useIdentity();
  const after = useAfterReplayCommand();
  return useMutation({ mutationFn: (to: string) => seekReplay(identity, to), onSettled: after });
}

/** Bật hoặc tắt mô phỏng mất mạng; đọc lại chế độ ngay để nhãn "mô phỏng" hiện cùng lúc ở mọi chỗ. */
export function useSimulateOutage() {
  const identity = useIdentity();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (on: boolean) => simulateOutage(identity, on),
    onSettled: () =>
      Promise.all([qk.mode, qk.health, qk.ledger].map((queryKey) => qc.invalidateQueries({ queryKey }))),
  });
}
