// Tuyến của phương án trên bản đồ (F23 T026): nét theo nguồn tuyến, cờ cắt vùng chặn, chặng cuối. Chạy: pnpm test.
import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { midpoint, routeFeatures, routeKind, routeLayers, withPlanRoutes } from "@/components/map/route-layers";
import { closureVersion } from "@/lib/vocab-ban-do";

const A = [109.1, 13];
const B = [109.2, 13.1];
const base = { id: "inc-1", team: "doi-1", from: A, to: B, on: true, focus: false };
const served = (over = {}, coordinates = [A, [109.15, 13], B]) => ({
  features: [
    {
      properties: { incident_id: "inc-1", team_id: "doi-1", mode: "duong_bo", route_source: "tranh_ngap", access_point_only: false, crosses_closure: false, ...over },
      geometry: { type: "LineString", coordinates },
    },
  ],
});
const lines = (routes) => routeFeatures(routes).features.filter((f) => f.geometry.type === "LineString");

describe("loại nét theo nguồn tuyến", () => {
  test("chỉ đường bộ do bộ định tuyến trả mới là nét liền", () => {
    assert.equal(routeKind("duong_bo", "tranh_ngap"), "duong_bo");
    assert.equal(routeKind("duong_bo", "uoc_luong"), "uoc_luong");
    assert.equal(routeKind("duong_bo", "bang_luu_san"), "uoc_luong");
    assert.equal(routeKind("di_bo", "uoc_luong"), "uoc_luong");
    assert.equal(routeKind("ca_no", "mat_nuoc"), "ca_no");
  });

  test("lớp đường bộ không có nét đứt; lớp ca nô và ước lượng có nét đứt khác nhau", () => {
    const dash = (id) => routeLayers().find((l) => l.id === id).paint["line-dasharray"];
    assert.equal(dash("routes-road"), undefined);
    assert.ok(dash("routes-boat"));
    assert.ok(dash("routes"));
    assert.notDeepEqual(dash("routes-boat"), dash("routes"));
  });
});

describe("ghép hình học của máy chủ", () => {
  test("đúng cặp sự vụ và đội thì vẽ theo hình học máy chủ", () => {
    const [r] = withPlanRoutes([base], served());
    assert.equal(r.kind, "duong_bo");
    assert.deepEqual(lines([r])[0].geometry.coordinates, [A, [109.15, 13], B]);
  });

  test("tuyến của đội khác không được gắn vào lệnh này", () => {
    const [r] = withPlanRoutes([base], served({ team_id: "doi-2" }));
    assert.equal(r.path, undefined);
    assert.equal(lines([r])[0].properties.kind, "uoc_luong");
  });

  test("sự vụ tách cho hai đội: mỗi đội một tuyến riêng, đúng hình học của đội đó", () => {
    const two = { features: [...served().features, ...served({ team_id: "doi-2", mode: "ca_no", route_source: "mat_nuoc" }, [B, A]).features] };
    const [main, support] = withPlanRoutes([base, { ...base, team: "doi-2" }], two);
    assert.deepEqual([main.kind, support.kind], ["duong_bo", "ca_no"]);
    assert.deepEqual(support.path, [B, A]);
  });

  test("chưa có tuyến thì giữ cung ước lượng nối đội với sự vụ", () => {
    const [r] = withPlanRoutes([base], undefined);
    const [line] = lines([r]);
    assert.equal(line.properties.kind, "uoc_luong");
    assert.deepEqual(line.geometry.coordinates[0], A);
    assert.ok(Math.hypot(line.geometry.coordinates.at(-1)[0] - B[0], line.geometry.coordinates.at(-1)[1] - B[1]) < 1e-9);
  });
});

describe("cờ và chặng cuối", () => {
  test("cắt vùng chặn thì có cờ nằm trên tuyến; không cắt thì không có cờ", () => {
    const flags = (over) => routeFeatures(withPlanRoutes([base], served({ route_source: "uoc_luong", ...over }, [A, B]))).features.filter((f) => f.properties.crosses);
    const [flag] = flags({ crosses_closure: true });
    assert.deepEqual(flag.geometry.coordinates.map((x) => +x.toFixed(3)), [109.15, 13.05]);
    assert.equal(flags({ crosses_closure: false }).length, 0);
  });

  test("đường bộ chỉ tới mép vùng ngập: đoạn còn lại là ước lượng, không phải nét liền", () => {
    const edge = [109.17, 13.05];
    const parts = lines(withPlanRoutes([base], served({ access_point_only: true }, [A, edge])));
    assert.deepEqual(parts.map((f) => f.properties.kind), ["duong_bo", "uoc_luong"]);
    assert.deepEqual(parts[1].geometry.coordinates, [edge, B]);
  });

  test("điểm giữa tính theo chiều dài, không theo số đỉnh", () => {
    assert.deepEqual(midpoint([[0, 0], [1, 0], [2, 0], [10, 0]]), [5, 0]);
  });
});

test("phiên bản lớp chặn: chuỗi 'chưa áp dụng' không được coi là phiên bản", () => {
  assert.equal(closureVersion("lop-chan-S1@3f9a0c1d2e4b"), "lop-chan-S1@3f9a0c1d2e4b");
  assert.equal(closureVersion("chưa áp dụng vùng ngập: lớp chặn rỗng"), null);
  assert.equal(closureVersion(null), null);
});
