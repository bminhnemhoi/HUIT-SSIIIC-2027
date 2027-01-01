"use client";

import Link from "next/link";
import { useId, useMemo, useState, type FormEvent } from "react";
import { ErrorNotice } from "@/components/console/error-notice";
import { PanelHeader } from "@/components/console/household-review";
import { QUIET, ReasonField, Submit } from "@/components/console/incident-actions";
import { CLOSURE_ROLES, useAddClosure, useClosures, useRemoveClosure, type ClosureCollection } from "@/lib/api/queries-ban-do";
import { usePlans } from "@/lib/api/queries";
import { fmtDateTime, fmtNum } from "@/lib/format";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";
import { closureVersion, stalePlansVi } from "@/lib/vocab-ban-do";
import { AreaDrawPanel, useAreaDraw, type AreaDraw } from "./area-draw";
import { areaKm2, inVietnam, type LonLat } from "./area-geometry";
import { drawnClosures } from "./closure-layer";

const MIN_REASON = 3;

/** Bản nháp vùng chặn, giữ ở bàn trực: đóng thẻ rồi mở lại thì hình và lý do đang gõ vẫn còn. */
export interface ClosureDraft {
  draw: AreaDraw;
  reason: string;
  setReason: (reason: string) => void;
}

export function useClosureDraft(): ClosureDraft {
  const draw = useAreaDraw();
  const [reason, setReason] = useState("");
  return useMemo(() => ({ draw, reason, setReason }), [draw, reason]);
}

/**
 * Đọc liên kết mở sẵn công cụ: `/?ve=chan&lat=13.05&lng=109.2`. Trả `null` khi không phải liên kết này. Tọa độ hỏng hay
 * nằm ngoài Việt Nam thì vẫn mở công cụ, chỉ không có điểm.
 */
export function closureLink(params: { get(name: string): string | null }): { at: LonLat | null } | null {
  if (params.get("ve") !== "chan") return null;
  const read = (name: string) => {
    const raw = params.get(name)?.trim();
    return raw ? Number(raw) : NaN;
  };
  const at: LonLat = [read("lng"), read("lat")];
  return { at: at.every(Number.isFinite) && inVietnam(at) ? at : null };
}

/**
 * Thẻ "Vùng chặn đường" của bàn trực (F23 T027, AC-F23-11): vẽ vùng, ghi lý do, lưu; xem và gỡ vùng đang áp dụng. Chỉ cán bộ
 * trực và người chỉ huy vẽ được, máy chủ chặn thật. Hệ thống không tự thêm vùng nào.
 */
export function ClosurePanel({
  draft,
  onClose,
  onShow,
}: {
  draft: ClosureDraft;
  onClose: () => void;
  /** Đưa bản đồ tới một vùng đang áp dụng. */
  onShow: (at: LonLat) => void;
}) {
  const identity = useIdentity();
  const allowed = CLOSURE_ROLES.includes(identity.role);
  const closures = useClosures(true);
  return (
    <>
      <PanelHeader title="Vùng chặn đường" onClose={onClose} />
      <div className="min-h-0 space-y-5 overflow-y-auto overscroll-contain px-5 pt-1 pb-5">
        {allowed ? (
          <DrawForm draft={draft} />
        ) : (
          <p className="text-ui-sm text-ink-soft">Chỉ cán bộ trực xã và người chỉ huy vẽ được vùng chặn đường.</p>
        )}
        <StalePlans />
        {closures.data ? (
          <ActiveClosures data={closures.data} editable={allowed} onShow={onShow} />
        ) : (
          closures.isError && <p className="text-ui-sm text-ink-soft">Không tải được các vùng đang áp dụng.</p>
        )}
      </div>
    </>
  );
}

function DrawForm({ draft: { draw, reason, setReason } }: { draft: ClosureDraft }) {
  const add = useAddClosure();
  const id = useId();
  const polygon = draw.area?.polygon;
  const ready = Boolean(polygon) && reason.trim().length >= MIN_REASON;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!polygon || !ready || add.isPending) return;
    add.mutate(
      { polygon, reason: reason.trim() },
      {
        onSuccess: () => {
          // Nạp hình rỗng thay vì xóa: "Hoàn tác" không được dựng lại vùng vừa lưu.
          draw.dispatch({ type: "load", points: [] });
          setReason("");
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <p className="text-ui-sm text-ink-soft [text-wrap:pretty]">
        Vẽ chỗ xe không qua được. Phương án lập sau khi lưu sẽ cảnh báo lệnh đường bộ nào cắt qua vùng này. Máy có thể
        chưa tìm được đường tránh, nên hỏi đội trước khi duyệt.
      </p>
      <AreaDrawPanel draw={draw} />
      <ReasonField id={id} label="Lý do chặn đường" value={reason} onChange={setReason} />
      <ErrorNotice error={add.error} />
      <Submit pending={add.isPending} disabled={!ready}>
        Lưu vùng chặn
      </Submit>
      {add.isSuccess && draw.points.length === 0 && (
        <p role="status" className="text-ui-sm font-medium text-ink">
          Đã lưu vùng chặn đường.
        </p>
      )}
    </form>
  );
}

/** Phương án đang chờ duyệt lập trước khi lớp chặn đổi. Đọc từ chính phương án nên tải lại trang vẫn còn báo. */
function StalePlans() {
  const plans = usePlans();
  const stale = (plans.data ?? []).filter((p) => p.status === "DE_XUAT" && p.closures_changed).length;
  if (stale === 0) return null;
  return (
    <div role="status" className="space-y-2 rounded-control border border-rule-strong bg-secondary px-3 py-2 text-ui-sm text-ink">
      <p>{stalePlansVi(stale)}</p>
      <Link href="/dieu-dong" className="inline-flex min-h-6 items-center font-semibold underline underline-offset-4">
        Mở Điều động
      </Link>
    </div>
  );
}

function ActiveClosures({ data, editable, onShow }: { data: ClosureCollection; editable: boolean; onShow: (at: LonLat) => void }) {
  const drawn = drawnClosures(data);
  const flood = data.features.length - drawn.length;
  // Lệnh gỡ nằm ở đây, không ở từng dòng: dòng của vùng vừa gỡ biến mất nhưng câu báo kết quả phải còn.
  const remove = useRemoveClosure();
  const version = closureVersion(data.closures_snapshot);
  return (
    <section aria-labelledby="closures-active" className="space-y-2 border-t border-rule pt-4 text-ui-sm">
      <h3 id="closures-active" className="font-semibold">
        Đang áp dụng
      </h3>
      {remove.isSuccess && (
        <p role="status" className="font-medium text-ink">
          Đã gỡ vùng chặn đường.
        </p>
      )}
      {!data.restored && (
        <p className="font-medium text-ink">Chưa khôi phục được vùng chặn đã lưu trước lần khởi động này. Kiểm lại từng vùng.</p>
      )}
      {drawn.length === 0 ? (
        <p className="text-ink-soft">Chưa có vùng nào do người vẽ.</p>
      ) : (
        <ul className="divide-y divide-rule" aria-label="Vùng chặn do người vẽ">
          {drawn.map((f) => (
            <ClosureRow key={f.properties.closure_id} feature={f} editable={editable} remove={remove} onShow={onShow} />
          ))}
        </ul>
      )}
      {flood > 0 && <p className="text-ink-soft">Cùng {flood} vùng ngập lưu sẵn.</p>}
      {version && (
        <p className="text-xs text-ink-soft">
          Phiên bản lớp chặn: <span className="font-mono break-all">{version}</span>
        </p>
      )}
    </section>
  );
}

function ClosureRow({
  feature,
  editable,
  remove,
  onShow,
}: {
  feature: ClosureCollection["features"][number];
  editable: boolean;
  remove: ReturnType<typeof useRemoveClosure>;
  onShow: (at: LonLat) => void;
}) {
  const [removing, setRemoving] = useState(false);
  const [reason, setReason] = useState("");
  const reasonId = useId();
  const { closure_id: id, captured_at: at, label_vi: label } = feature.properties;
  const ring = (feature.geometry.coordinates[0] ?? []) as LonLat[];
  const km2 = areaKm2(ring.slice(0, -1));
  const name = `${label} lúc ${at ? fmtDateTime(at) : "chưa rõ giờ"}`;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (reason.trim().length < MIN_REASON || remove.isPending) return;
    remove.mutate({ id, reason: reason.trim() });
  };
  return (
    <li className="space-y-2 py-2">
      <div className="flex items-center gap-2">
        <p className="min-w-0 flex-1">
          <span className="block font-medium">{at ? fmtDateTime(at) : "Chưa rõ giờ vẽ"}</span>
          <span className="block text-ink-soft">{fmtNum(km2, km2 < 1 ? 3 : 1)} km²</span>
        </p>
        <button type="button" aria-label={`Xem ${name} trên bản đồ`} onClick={() => onShow(centroid(ring))} className={QUIET}>
          Xem
        </button>
        {editable && (
          <button type="button" aria-expanded={removing} aria-label={`Gỡ ${name}`} onClick={() => setRemoving((v) => !v)} className={QUIET}>
            Gỡ
          </button>
        )}
      </div>
      {removing && (
        <form onSubmit={submit} className="space-y-3">
          <ReasonField id={reasonId} label="Lý do gỡ" value={reason} onChange={setReason} />
          <ErrorNotice error={remove.variables?.id === id ? remove.error : null} />
          <button type="submit" disabled={remove.isPending || reason.trim().length < MIN_REASON} className={cn(QUIET, "disabled:opacity-50")}>
            {remove.isPending && remove.variables?.id === id ? "Đang gỡ…" : "Gỡ vùng chặn này"}
          </button>
        </form>
      )}
    </li>
  );
}

function centroid(ring: readonly LonLat[]): LonLat {
  const pts = ring.slice(0, -1);
  return [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length];
}
