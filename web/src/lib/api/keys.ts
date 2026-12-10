/** Khóa bộ đệm truy vấn. Tách riêng để mã không phụ thuộc React (luồng SSE, kiểm thử node) dùng được. */
export const qk = {
  health: ["health"] as const,
  meta: ["meta"] as const,
  incidents: ["incidents"] as const,
  incident: (id: string) => ["incident", id] as const,
  reviews: ["reviews"] as const,
  teams: ["teams"] as const,
  plans: ["plans"] as const,
  outbox: ["outbox"] as const,
  ledger: ["ledger"] as const,
  sitrep: ["sitrep"] as const,
  replay: ["replay"] as const,
  flood: ["flood-zones"] as const,
};
