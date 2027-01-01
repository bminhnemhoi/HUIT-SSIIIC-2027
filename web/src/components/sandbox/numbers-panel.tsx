import type { ReactNode } from "react";
import { bandText, type SandboxMeta, type StageNumbers } from "@/lib/sandbox";

function Row({ label, note, children }: { label: string; note?: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[1fr_auto] items-baseline gap-x-3 py-2 text-ui-sm text-ink">
      <dt>{label}</dt>
      <dd className="text-right font-semibold tabular">{children}</dd>
      {note && <dd className="col-span-2 text-ui-xs text-ink-faint">{note}</dd>}
    </div>
  );
}

/** Bảng số ở mực đang chọn (F40 T025): mỗi số kèm khoảng theo sai số độ cao, không có số nào đứng một mình. */
export function NumbersPanel({ numbers: n, meta }: { numbers: StageNumbers; meta: SandboxMeta }) {
  const count = (band: StageNumbers["households"]) => (band ? bandText(band) : "Chưa có sổ hộ");
  return (
    <section aria-label="Con số ở mực đang chọn">
      <div className="flex items-baseline justify-between gap-2">
        <h2 className="text-ui-sm font-semibold text-ink">Ở mực này</h2>
        <span className="rounded-control bg-secondary px-2 py-1 text-ui-xs font-semibold text-ink-soft">Mô phỏng ước tính</span>
      </div>
      <dl className="mt-1 divide-y divide-rule">
        <Row label="Hộ trong sổ bị ảnh hưởng">{count(n.households)}</Row>
        <Row label="Hộ có người yếu thế">{count(n.vulnerable_households)}</Row>
        <Row label="Nhà có thể ngập tới mái" note="nhà một tầng, sâu từ 1,5 m">
          {count(n.roof_risk_houses)}
        </Row>
        <Row label="Hộ còn chưa rõ tình trạng">{n.unknown_households ?? "Chưa có sổ hộ"}</Row>
        <Row label="Nóc nhà" note={`ước tính theo ô 200 m${meta.buildings_source === "tong_hop" ? ", số tổng hợp của kịch bản" : ""}`}>
          {bandText(n.roofs_est)}
        </Row>
        <Row label="Diện tích ngập" note="cả khu vực mô hình, gồm lòng sông">
          {bandText(n.area_km2)} km²
        </Row>
      </dl>
      {n.outside_model > 0 && (
        <p className="mt-1 text-ui-xs text-ink-soft">{n.outside_model} hộ nằm ngoài dữ liệu độ cao, không tính vào các số trên.</p>
      )}
      <p className="mt-2 text-ui-xs text-ink-faint">
        Số trong ngoặc là khoảng khi độ cao sai {String(meta.dataset.vertical_error_cm / 100).replace(".", ",")} m.
      </p>
    </section>
  );
}

/** Nguồn dữ liệu và câu giới hạn: luôn hiện, không giấu sau nút bấm (AC-F40-12). */
export function SourceNote({ meta }: { meta: SandboxMeta }) {
  const d = meta.dataset;
  return (
    <section aria-label="Nguồn và giới hạn" className="space-y-2 text-ui-xs text-ink-soft">
      <p className="font-medium text-ink">
        Không mô phỏng dòng chảy, đê, cống, nước biển dâng; chỉ để hình dung xu hướng, không phải căn cứ sơ tán từng hộ.
      </p>
      <p>
        Độ cao: {d.source_name} ({d.source_release}), lưới {d.resolution_m} m, sai số {String(d.vertical_error_cm / 100).replace(".", ",")} m. Bản dữ
        liệu {d.version}.
      </p>
      <p lang="en">
        {d.attribution}. {d.disclaimer}
      </p>
    </section>
  );
}
