import assert from "node:assert/strict";
import { test } from "node:test";
import { LINE_TONE } from "../src/components/province3d/palette.ts";
import { approvedRoutes, planLines, routesInside } from "../src/components/desk3d/plan-lines.ts";

const road = { id: "i1", team: "t1", from: [109.3, 13], to: [109.35, 13.02], on: true, focus: false, kind: "duong_bo", path: [[109.3, 13], [109.32, 13.01], [109.35, 13.02]] };
const inc = (more) => ({ incident_id: "i1", state: "ASSIGNED", assigned_team_id: "t1", location: { lon: 109.35, lat: 13.02 }, ...more });
const teams = new Map([["t1", { team_id: "t1", lon: 109.3, lat: 13 }]]);
const plan = { status: "DA_DUYET", assignments: [{ incident_id: "i1", team_id: "t1" }] };

test("a road order is a short dash while proposed and solid once approved", () => {
  assert.equal(planLines([road])[0].stroke, "short");
  assert.equal(planLines([{ ...road, approved: true }])[0].stroke, "solid");
});

test("an estimate, a boat line and an outdated road never become solid, only a long dash", () => {
  const ok = { ...road, approved: true };
  for (const r of [{ ...ok, path: undefined }, { ...ok, kind: "ca_no" }, { ...ok, outdated: true }]) assert.equal(planLines([r])[0].stroke, "long");
});

test("the last leg from the flood edge is a separate dashed estimate", () => {
  const [main, last] = planLines([{ ...road, approved: true, edge: true }]);
  assert.equal(main.stroke, "solid");
  assert.deepEqual([last.stroke, last.color], ["long", LINE_TONE.uoc_luong]);
});

test("an unticked order is drawn grey", () => assert.equal(planLines([{ ...road, on: false }])[0].color, LINE_TONE.off));

test("only orders the team still holds count as approved routes", () => {
  const run = (i, p = plan) => approvedRoutes(p, new Map([["i1", i]]), teams).length;
  assert.equal(run(inc()), 1);
  assert.equal(run(inc({ state: "RESOLVED" })), 0);
  assert.equal(run(inc({ assigned_team_id: "t2" })), 0);
  assert.equal(run(inc(), { ...plan, status: "TU_CHOI" }), 0);
});

test("a route with one end outside the 3D area is not drawn", () => {
  assert.equal(routesInside([road, { ...road, from: [108, 13] }], [109, 12.8, 109.5, 13.2]).length, 1);
});
