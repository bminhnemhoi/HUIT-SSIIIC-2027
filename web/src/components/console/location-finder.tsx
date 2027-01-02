"use client";

import { cn } from "@/lib/utils";
import { CircleCheckIcon, Loader2Icon, MapPinnedIcon, SearchIcon, TriangleAlertIcon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { AddressCombobox } from "@/components/address-combobox";
import { GeoSourceBadge } from "@/components/geo-source-badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { communeKey, fmtDistanceKm, fmtUncertainty, haversineKm, sameCommune } from "@/lib/address";
import { ApiError, describeError } from "@/lib/api/client";
import { useGeoPlace, useHealth, useLocationAction, useLocationCandidates } from "@/lib/api/queries";
import type { GeoCandidate, IncidentDetail } from "@/lib/api/types";
import { RESOLUTION_VI } from "@/lib/vocab";
import { send } from "@/lib/late-reply";
import { ErrorNotice } from "./error-notice";
import { Chip } from "./marks";

/** Độ phân giải ngắn cho dòng ứng viên. */
const RES_SHORT: Record<GeoCandidate["resolution"], string> = {
  toa_do: "tọa độ",
  so_nha: "số nhà/đường",
  thon_to: "cấp thôn",
  xa: "cấp xã",
  khong_ro: "chưa rõ",
};

function candidateKey(c: GeoCandidate): string {
  return c.place_ref ?? `${c.lat.toFixed(5)},${c.lon.toFixed(5)}`;
}

/**
 * “Tìm vị trí chi tiết” trong tab Ghim vị trí: ứng viên dựng từ tên thôn/xã trong tin (backend chỉ gửi thẻ
 * địa danh ra ngoài, không gửi nguyên văn tin) và ô tra cứu thủ công. Không có gì tự áp dụng: người trực
 * bấm “Dùng vị trí này” rồi xác nhận, vị trí mới được ghi nhật ký kèm nguồn gốc.
 */
export function LocationFinder({ detail, onApplied }: { detail: IncidentDetail; onApplied?: () => void }) {
  const id = detail.incident_id;
  const health = useHealth();
  const cands = useLocationCandidates(id);
  const place = useGeoPlace();
  const setLoc = useLocationAction();
  const [search, setSearch] = useState("");
  const [confirming, setConfirming] = useState<string | null>(null);

  const geo = health.data?.geo;
  const data = cands.data;
  const loc = detail.location;
  const here = loc.lat != null && loc.lon != null && loc.resolution !== "khong_ro" ? { lat: loc.lat, lon: loc.lon } : null;
  const manual = place.data ?? null;
  const items = data?.items ?? [];
  const inactiveReason = data ? (data.geo_active ? null : data.geo_reason_vi) : geo && !geo.active ? geo.reason : null;

  const use = (c: GeoCandidate) =>
    send(
      setLoc,
      {
        id,
        body: {
          lat: c.lat,
          lon: c.lon,
          note: "",
          source: "goi_y_dia_chi",
          provider: c.provider,
          label: c.label.slice(0, 200),
          place_ref: c.place_ref ?? null,
          resolution: c.resolution === "khong_ro" ? null : c.resolution,
        },
      },
      {
        confirm: () =>
          toast.success("Đã đặt vị trí theo gợi ý", {
            description: `${c.label} · ${RESOLUTION_VI[c.resolution]}. Sự vụ được xếp lại mức.`,
          }),
        close: () => {
          onApplied?.();
          setConfirming(null);
          place.reset();
          setSearch("");
        },
      },
    );

  const row = (c: GeoCandidate, kind: "auto" | "manual") => {
    const key = `${kind}:${candidateKey(c)}`;
    return (
      <CandidateRow
        key={key}
        c={c}
        here={here}
        inCommune={c.in_commune ?? sameCommune(loc, c)}
        confirming={confirming === key}
        pending={setLoc.isPending && confirming === key}
        onUse={() => setConfirming(key)}
        onCancel={() => setConfirming(null)}
        onConfirm={() => use(c)}
      />
    );
  };

  return (
    <section aria-labelledby={`tim-vi-tri-${id}`} className="mt-3 space-y-2 border-t border-rule pt-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 id={`tim-vi-tri-${id}`} className="text-ui-sm font-semibold">
          Tìm vị trí chi tiết
        </h4>
        <Button type="button" size="sm" variant="outline" onClick={() => void cands.refetch()} disabled={cands.isFetching}>
          {cands.isFetching ? <Loader2Icon className="animate-spin" aria-hidden /> : <MapPinnedIcon aria-hidden />}
          {data ? "Tìm lại" : "Tìm ứng viên từ tin báo"}
        </Button>
      </div>

      <div className="space-y-1">
        <Label htmlFor={`tra-cuu-${id}`} className="text-xs">
          <SearchIcon className="size-3.5" aria-hidden /> Tra cứu thủ công: tên thôn, xã (tên cũ cũng được)
        </Label>
        <AddressCombobox
          id={`tra-cuu-${id}`}
          size="sm"
          live
          verbose
          value={search}
          maxLength={120}
          describedBy={`tim-vi-tri-note-${id}`}
          placeholder="ví dụ: Mỹ Xuân Hòa Thịnh"
          onChange={(t) => {
            setSearch(t);
            if (place.data || place.error) place.reset();
          }}
          onPick={(s) => {
            setSearch(s.secondary ? `${s.label}, ${s.secondary}` : s.label);
            if (s.place_ref) place.mutate(s.place_ref);
          }}
        />
        <p id={`tim-vi-tri-note-${id}`} className="text-xs text-ink-soft">
          Chỉ tên thôn, xã, tỉnh được gửi đi tra, không gửi nguyên văn tin. Bạn chọn; hệ thống không tự đổi vị trí.
        </p>
      </div>

      <div aria-live="polite" className="space-y-1.5">
        {inactiveReason && (items.length > 0 || !data) && (
          <p className="rounded-sm bg-secondary px-2 py-1 text-xs text-ink-soft">
            <span className="font-medium text-ink">Bản đồ trực tuyến chưa dùng:</span> {inactiveReason}
          </p>
        )}
        {place.isPending && (
          <p className="flex items-center gap-1.5 text-xs text-ink-soft">
            <Loader2Icon className="size-3.5 animate-spin" aria-hidden /> Đang lấy tọa độ của địa điểm đã chọn…
          </p>
        )}
        {place.error && <PlaceError error={place.error} />}
        {manual && (
          <div>
            <p className="mb-1 text-xs font-medium text-ink-soft">Kết quả tra cứu</p>
            <ul>{row(manual, "manual")}</ul>
          </div>
        )}

        {cands.error && <ErrorNotice error={cands.error} />}
        {data && (
          <div>
            <p className="mb-1 flex flex-wrap items-baseline gap-x-2 text-xs text-ink-soft">
              <span className="font-medium">Ứng viên từ tin báo · {items.length}</span>
              {data.live_calls > 0 && <span>{data.live_calls} lượt gọi Goong</span>}
              {data.cache_hits > 0 && <span>{data.cache_hits} lấy từ bộ đệm</span>}
            </p>
            {items.length > 0 ? (
              <ul className="space-y-1.5">{items.map((c) => row(c, "auto"))}</ul>
            ) : (
              <p className="rounded-sm border border-dashed border-rule-strong/70 px-2.5 py-2 text-xs text-ink-soft">
                Không có ứng viên. {inactiveReason ?? data.note_vi ?? "Tin chưa nêu xã hoặc thôn dùng được."}
              </p>
            )}
          </div>
        )}
        {data?.note_vi && items.length > 0 && <p className="text-xs text-ink-soft">{data.note_vi}</p>}
        <ErrorNotice error={setLoc.error} />
      </div>
    </section>
  );
}

function PlaceError({ error }: { error: Error }) {
  if (error instanceof ApiError && error.status === 404) {
    return <p className="text-xs text-p1-ink">Không tìm thấy địa điểm này hoặc địa điểm nằm ngoài địa bàn.</p>;
  }
  if (error instanceof ApiError && error.status === 503) {
    return <p className="text-xs text-review-ink">Chưa lấy được tọa độ: {error.detail}</p>;
  }
  const { title, lines } = describeError(error);
  return (
    <p className="text-xs text-p1-ink">
      {title}
      {lines[0] ? `: ${lines[0]}` : ""}
    </p>
  );
}

function CandidateRow({
  c,
  here,
  inCommune,
  confirming,
  pending,
  onUse,
  onCancel,
  onConfirm,
}: {
  c: GeoCandidate;
  here: { lat: number; lon: number } | null;
  inCommune: boolean | null;
  confirming: boolean;
  pending: boolean;
  onUse: () => void;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  const distance = c.distance_km ?? (here ? haversineKm(here.lat, here.lon, c.lat, c.lon) : null);
  // Dòng phụ chỉ nêu điều nhãn chưa nói: tâm xã CŨ (cục bộ) → xã mới hiện nay; ứng viên khác → địa chỉ cũ.
  const localOld = c.provider === "local" && Boolean(c.commune_old);
  const label = communeKey(c.label);
  const now = [c.commune_new, c.province].filter(Boolean).join(", ");
  const province = c.province && !label.includes(communeKey(c.province)) ? c.province : "";
  const where = localOld ? (now ? `nay thuộc ${now}` : "") : label.includes(communeKey(c.commune_new)) ? province : now;
  const oldText = !localOld && c.old_label ? c.old_label : null;
  return (
    <li
      className={cn(
        "rounded-md border bg-panel px-2.5 py-2 text-ui-sm",
        inCommune === false ? "border-p1/40" : "border-rule",
        confirming && "border-primary ring-1 ring-primary/30",
      )}
    >
      <div className="flex items-start gap-2">
        <div className="min-w-0 flex-1">
          <p className="leading-snug font-medium text-ink">{c.label}</p>
          {(where || oldText) && (
            <p className="text-xs leading-snug text-ink-soft">
              {where}
              {oldText ? `${where ? " · " : ""}tên cũ: ${oldText}` : ""}
            </p>
          )}
          <div className="mt-1 flex flex-wrap items-center gap-1">
            <GeoSourceBadge source={c.source} provider={c.provider} />
            <Tooltip><TooltipTrigger asChild><Chip tone="quiet">{RES_SHORT[c.resolution]} · {fmtUncertainty(c.uncertainty_m)}</Chip></TooltipTrigger><TooltipContent>Độ phân giải: {RESOLUTION_VI[c.resolution]}; bán kính bất định ước tính</TooltipContent></Tooltip>
            {distance != null && (
              <Tooltip><TooltipTrigger asChild><Chip tone="quiet">cách điểm hiện tại {fmtDistanceKm(distance)}</Chip></TooltipTrigger><TooltipContent>Khoảng cách đường chim bay từ vị trí hiện tại của sự vụ</TooltipContent></Tooltip>
            )}
            {inCommune === true && (
              <Chip tone="ok">
                <CircleCheckIcon className="size-3" aria-hidden /> trong xã đã xác định
              </Chip>
            )}
            {inCommune === false && (
              <Tooltip><TooltipTrigger asChild><Chip tone="danger"><TriangleAlertIcon className="size-3" aria-hidden /> khác xã — kiểm tra lại</Chip></TooltipTrigger><TooltipContent>Xã của ứng viên khác xã đã giải từ tin báo</TooltipContent></Tooltip>
            )}
          </div>
        </div>
        {!confirming && (
          <Button type="button" size="sm" variant="outline" className="shrink-0" onClick={onUse}>
            Dùng vị trí này
          </Button>
        )}
      </div>
      {confirming && (
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-rule pt-2">
          <p className="min-w-0 flex-1 text-xs text-ink">
            Đặt vị trí sự vụ tại đây ({RES_SHORT[c.resolution]}, {fmtUncertainty(c.uncertainty_m)})? Thao tác ghi nhật ký với
            danh tính của bạn.
            {inCommune === false && <strong className="block text-p1-ink">Ứng viên ở xã khác: chỉ chọn khi đã gọi lại xác nhận.</strong>}
          </p>
          <div className="flex gap-1.5">
            <Button type="button" size="sm" variant="ghost" onClick={onCancel} disabled={pending}>
              Hủy
            </Button>
            <Button type="button" size="sm" onClick={onConfirm} disabled={pending}>
              {pending && <Loader2Icon className="animate-spin" aria-hidden />}
              Xác nhận vị trí
            </Button>
          </div>
        </div>
      )}
    </li>
  );
}
