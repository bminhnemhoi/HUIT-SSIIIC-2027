"use client";

import { useSyncExternalStore } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, useSessionCookies } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import type { Identity } from "@/lib/api/client";
import type { Role } from "@/lib/api/types";

/**
 * Danh tính DEMO (GĐ0): chỉ là hai header X-Actor-Id / X-Actor-Role, lưu ở localStorage.
 * Không phải xác thực. GĐ1 thay bằng đăng nhập + RBAC (docs/FEATURES.md, F26).
 * Backend vẫn là nơi quyết định quyền qua lá chắn chính sách.
 */
const KEY = "ban-truc.demo-identity";

export const DEMO_ROLES: { role: Role; label: string; actorId: string }[] = [
  { role: "truc_xa", label: "Cán bộ trực xã", actorId: "truc-xa-demo" },
  { role: "chi_huy", label: "Người chỉ huy", actorId: "chi-huy-demo" },
  { role: "doi_truong", label: "Đội trưởng", actorId: "doi-truong-demo" },
];

const DEFAULT: Identity = { actorId: "truc-xa-demo", role: "truc_xa" };
const listeners = new Set<() => void>();
let cached: Identity | null = null;

function read(): Identity {
  if (cached) return cached;
  try {
    const raw = window.localStorage.getItem(KEY);
    const parsed = raw ? (JSON.parse(raw) as Partial<Identity>) : null;
    const known = DEMO_ROLES.find((r) => r.role === parsed?.role);
    cached = known && parsed?.actorId ? { actorId: String(parsed.actorId).slice(0, 64), role: known.role } : DEFAULT;
  } catch {
    cached = DEFAULT;
  }
  return cached;
}

export function setIdentity(role: Role): void {
  const entry = DEMO_ROLES.find((r) => r.role === role) ?? DEMO_ROLES[0];
  cached = { actorId: entry.actorId, role: entry.role };
  try {
    window.localStorage.setItem(KEY, JSON.stringify(cached));
  } catch {
    /* chế độ riêng tư: vẫn giữ trong bộ nhớ */
  }
  listeners.forEach((l) => l());
}

function subscribe(cb: () => void): () => void {
  listeners.add(cb);
  const onStorage = (e: StorageEvent) => {
    if (e.key === KEY) {
      cached = null;
      cb();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(cb);
    window.removeEventListener("storage", onStorage);
  };
}

export function useIdentity(): Identity {
  return useSyncExternalStore(subscribe, read, () => DEFAULT);
}

export function useFieldSession() {
  return useQuery({
    queryKey: ["field", "session"],
    queryFn: ({ signal }) => api<components["schemas"]["SessionOut"]>("/api/auth/me", { signal }),
    enabled: useSessionCookies,
    retry: false,
    refetchInterval: 30_000,
  });
}

export function roleLabel(role: Role | string): string {
  return DEMO_ROLES.find((r) => r.role === role)?.label ?? role;
}
