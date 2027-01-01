"use client";

import { SearchSwatch } from "@/components/map/search-overlay";
import { useSearchArea } from "@/lib/api/queries-ban-do";
import type { IncidentView } from "@/lib/api/types";
import { fmtNum } from "@/lib/format";
import { CLOSED_STATES } from "@/lib/vocab";
import { HOUSE_COUNT_SOURCE_VI } from "@/lib/vocab-ban-do";

/**
 * Nên tìm ở đâu trước khi tin mới chỉ nêu xã (F08 T048, AC-F08-34). Câu giới hạn của máy chủ hiện nguyên văn, cạnh nguồn số
 * nhà. `share` của từng nơi không hiện: nó chỉ để so các nơi với nhau, chưa phải xác suất đã kiểm.
 */
export function SearchArea({ incident }: { incident: IncidentView }) {
  const open = !CLOSED_STATES.includes(incident.state);
  const { data, isError } = useSearchArea(open ? incident : null);
  if (isError) return <p className="px-5 pb-4 text-ui-sm text-ink-soft">Không tải được vùng nên tìm trước.</p>;
  if (!data) return null;
  if (!data.available) return data.why_not_vi ? <p className="px-5 pb-4 text-ui-sm text-ink-soft">{data.why_not_vi}</p> : null;
  const places = data.places ?? [];
  return (
    <section className="space-y-2 border-t border-rule px-5 py-4 text-ui-sm" aria-labelledby="search-area-title">
      <h3 id="search-area-title" className="text-ui-base font-semibold">
        Nên tìm ở đâu trước
      </h3>
      <p className="flex flex-wrap gap-x-4 gap-y-1">
        <span className="inline-flex items-center gap-2">
          <SearchSwatch part="tim_truoc" /> Tìm trước {fmtNum(data.first_km2 ?? 0)} km²
        </span>
        <span className="inline-flex items-center gap-2">
          <SearchSwatch part="tim_tiep" /> Tìm tiếp {fmtNum(data.next_km2 ?? 0)} km²
        </span>
      </p>
      <ol className="divide-y divide-rule" aria-label="Nơi nên tìm trước">
        {places.map((p, i) => (
          <li key={p.plus_code} className="flex items-start gap-3 py-2">
            <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-control bg-ink text-xs font-bold text-background tabular">
              {i + 1}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block font-medium">{p.name_vi}</span>
              <span className="block text-ink-soft">
                {fmtNum(p.houses)} nhà trong {fmtNum(p.area_km2)} km² · <span className="font-mono text-xs">{p.plus_code}</span>
              </span>
            </span>
          </li>
        ))}
      </ol>
      {data.ask_vi && <p className="font-medium">{data.ask_vi}</p>}
      <p className="text-ink-soft">{data.note_vi}</p>
      <p className="text-xs text-ink-soft">
        {data.clue_vi} {HOUSE_COUNT_SOURCE_VI}
      </p>
    </section>
  );
}
