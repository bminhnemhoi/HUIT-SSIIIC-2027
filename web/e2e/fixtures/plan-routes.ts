import type { Assignment, DispatchPlan, Team } from "../../src/lib/api/types";
import { makeIncident } from "./console";

/**
 * Phương án và tuyến GIẢ LẬP cho kiểm thử F23, đúng dạng `contracts/routing-api.md` mục 5. Đội, sự vụ, tuyến đều là dữ liệu
 * tổng hợp: một tuyến đường bộ dừng ở mép vùng ngập, hai tuyến ca nô, một tuyến phải ước lượng và cắt vùng chặn.
 */
const team = (team_id: string, name: string, mode: Team["mode"], lat: number, lon: number): Team => ({
  team_id,
  name,
  mode,
  capacity: 6,
  skills: ["cuu_nan"],
  lat,
  lon,
  status: "san_sang",
  synthetic: true,
});
export const TEAMS = [
  team("doi-xe", "Đội xe Hòa Mỹ", "duong_bo", 13.0, 109.05),
  team("doi-ca-no", "Đội ca nô Tuy Hòa", "ca_no", 13.09, 109.3),
  team("doi-xe-2", "Đội xe Phú Hòa", "duong_bo", 13.02, 109.32),
  team("doi-ho-tro", "Đội ca nô Đông Hòa", "ca_no", 12.92, 109.35),
];
const at = (id: string, commune: string, lat: number, lon: number) =>
  makeIncident(id, id.toUpperCase(), { state: "PROPOSED", location: { ...makeIncident("x", "x").location, commune, lat, lon } });
export const INCIDENTS = [
  at("inc-xe", "Xã Hòa Mỹ", 13.08, 109.15),
  at("inc-ca-no", "Phường Tuy Hòa", 13.14, 109.22),
  at("inc-uoc", "Xã Phú Hòa", 12.95, 109.24),
];
const order = (incident_id: string, team_id: string, over: Partial<Assignment>): Assignment => ({
  incident_id,
  team_id,
  mode: "duong_bo",
  eta_minutes: 24,
  route_ref: `route:plan-e2e:${incident_id}:${team_id}`,
  route_source: "tranh_ngap",
  access_point_only: false,
  crosses_closure: false,
  ...over,
});
export const PLAN: DispatchPlan = {
  plan_id: "plan-e2e",
  solver: "greedy",
  solver_version: "e2e",
  objective: "e2e",
  closures_snapshot: "lop-chan-S1@3f9a0c1d2e4b",
  fallback_pairs: 1,
  closures_changed: false,
  assignments: [
    order("inc-xe", "doi-xe", { access_point_only: true }),
    order("inc-ca-no", "doi-ca-no", { mode: "ca_no", route_source: "mat_nuoc" }),
    order("inc-uoc", "doi-xe-2", { route_source: "uoc_luong", crosses_closure: true }),
  ],
  // Sự vụ đông người tách thêm một đội: tuyến của đội hỗ trợ cũng phải hiện (AC-F23-12).
  support_assignments: [order("inc-uoc", "doi-ho-tro", { mode: "ca_no", route_source: "mat_nuoc", people_carried: 6 })],
  unassigned: [],
  unassigned_reasons: {},
  held_for_review: [],
  status: "DE_XUAT",
  approver_id: null,
  created_at: new Date().toISOString(),
};
/** Khúc quanh của tuyến đường bộ: đường thẳng hay cung ước lượng đều không đi qua đây. */
export const BEND: [number, number] = [109.13, 13.0];
const EDGE: [number, number] = [109.14, 13.06];
const route = (a: Assignment, coordinates: [number, number][], label_vi: string) => ({
  type: "Feature",
  properties: {
    route_ref: a.route_ref,
    incident_id: a.incident_id,
    team_id: a.team_id,
    mode: a.mode,
    route_source: a.route_source,
    access_point_only: a.access_point_only,
    crosses_closure: a.crosses_closure,
    length_m: 8420,
    duration_s: 1515,
    label_vi,
  },
  geometry: { type: "LineString", coordinates },
});
export const ROUTES = {
  type: "FeatureCollection",
  plan_id: PLAN.plan_id,
  closures_snapshot: PLAN.closures_snapshot,
  features: [
    route(PLAN.assignments[0], [[109.05, 13.0], BEND, EDGE], "Tránh vùng ngập"),
    route(PLAN.assignments[1], [[109.3, 13.09], [109.22, 13.14]], "Ca nô theo đường thẳng trên mặt nước"),
    route(PLAN.assignments[2], [[109.32, 13.02], [109.24, 12.95]], "Ước lượng đường chim bay, chưa tránh vùng ngập"),
    route(PLAN.support_assignments![0], [[109.35, 12.92], [109.24, 12.95]], "Ca nô theo đường thẳng trên mặt nước"),
  ],
};
