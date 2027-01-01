"use client";

import { ImageOffIcon, Loader2Icon } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { toast } from "sonner";
import { ApiError, describeError } from "@/lib/api/client";
import { useIncidentImage, useReviewImageFlag, type FlagReview } from "@/lib/api/media";
import type { IncidentDetail } from "@/lib/api/types";
import { roleLabel, useIdentity } from "@/lib/identity";
import { flagsInOrder, imagesOf, type ImageFlag, type ImageObservation, type IncidentImage } from "@/lib/media-evidence";
import { canDecidePriority, REASON_PII_HINT } from "@/lib/permissions";
import { cn } from "@/lib/utils";
import { IMAGE_CONCLUSION_VI, IMAGE_FLAG_VI, IMAGE_WATER_VI, REPOST_SIGN_VI, TRI_STATE_VI } from "@/lib/vocab";
import { ErrorNotice } from "./error-notice";
import { FIELD, LABEL, QUIET, Submit } from "./incident-actions";
import { SourceLabel } from "./marks";

/**
 * Khối Ảnh trong tab Bằng chứng (F21 T033): ảnh đã xóa EXIF, bản quan sát của máy, cờ cần người xem và nút ghi kết luận.
 * Ghi kết luận không đổi mức hay trạng thái sự vụ (AC-F21-15). Chỉ cán bộ trực xã và người chỉ huy xem được (FR-021).
 */
export function ImageEvidence({ detail }: { detail: IncidentDetail }) {
  const identity = useIdentity();
  const images = imagesOf(detail);
  if (!images.length) return null;
  return (
    <section aria-labelledby="image-evidence">
      <h3 id="image-evidence" className="mb-2 text-ui-sm font-semibold text-ink-soft">
        Ảnh kèm tin ({images.length})
      </h3>
      {canDecidePriority(identity.role) ? (
        <ol className="space-y-4">
          {images.map((image, i) => (
            <ImageCard key={image.image_id} image={image} no={i + 1} incidentId={detail.incident_id} />
          ))}
        </ol>
      ) : (
        <p className="text-ui-sm text-ink-soft">Chỉ cán bộ trực xã và người chỉ huy xem được ảnh của người dân.</p>
      )}
    </section>
  );
}

const STATUS_VI: Record<Exclude<IncidentImage["status"], "da_mo_ta">, string> = {
  cho_mo_ta: "Máy đang xem ảnh, phần mô tả sẽ hiện ở đây.",
  chua_mo_ta_duoc: "Máy chưa mô tả được ảnh này. Hãy tự xem ảnh.",
  khong_mo_ta: "Ảnh này không đưa cho máy mô tả. Hãy tự xem ảnh.",
};

function ImageCard({ image, no, incidentId }: { image: IncidentImage; no: number; incidentId: string }) {
  const [reviewing, setReviewing] = useState<string | null>(null);
  const flags = flagsInOrder(image.flags);
  return (
    <li className="overflow-hidden rounded-control border border-rule bg-panel" aria-label={`Ảnh ${no}`}>
      <Picture image={image} no={no} />
      <div className="space-y-3 px-3 py-3 text-ui-sm">
        <p className="text-ink-soft">
          {image.captured_at ? `Chụp lúc ${image.captured_at_vi}` : "Không rõ thời điểm chụp"}
          {image.geo_hint_vi && <span className="block">{upper(image.geo_hint_vi)}</span>}
        </p>
        {image.observation ? (
          <Observation obs={image.observation} />
        ) : (
          image.status !== "da_mo_ta" && <p className="text-ink">{STATUS_VI[image.status]}</p>
        )}
        {flags.length > 0 && (
          <ul className="space-y-2" aria-label={`Cờ cần người xem của ảnh ${no}`}>
            {flags.map((flag) => (
              <FlagRow
                key={flag.flag_id}
                flag={flag}
                incidentId={incidentId}
                open={reviewing === flag.flag_id}
                onOpen={(on) => setReviewing(on ? flag.flag_id : null)}
              />
            ))}
          </ul>
        )}
      </div>
    </li>
  );
}

const upper = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

const serverFault = (err: unknown) => err instanceof ApiError && err.status >= 500;

/** Lỗi khi mở ảnh, nói bằng việc phải làm tiếp thay cho mã lỗi. */
function imageErrorVi(err: unknown): string {
  if (err instanceof ApiError && err.status === 415) return "Không mở được định dạng ảnh này. Hỏi lại người gửi khi gọi.";
  if (err instanceof ApiError && err.status === 404) return "Không còn tệp ảnh trong kho.";
  if (serverFault(err)) return "Máy chủ gặp lỗi khi mở ảnh.";
  return describeError(err).lines[0] ?? "Không tải được ảnh.";
}

function Picture({ image, no }: { image: IncidentImage; no: number }) {
  const { data, error, isFetching, refetch } = useIncidentImage(image.media_url);
  const [url, setUrl] = useState<string | null>(null);
  // Địa chỉ tạm sống cùng khối này; tạo khi vẽ thì không thu hồi được
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!data) return;
    const next = URL.createObjectURL(data);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [data]);
  /* eslint-enable react-hooks/set-state-in-effect */

  if (data && url) {
    return (
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        aria-label={`Mở ảnh ${no} cỡ lớn ở thẻ mới`}
        className="block bg-secondary focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={url} alt={`Ảnh ${no} người dân gửi`} className="mx-auto max-h-72 w-full object-contain" />
      </a>
    );
  }
  const retry = !(error instanceof ApiError) || serverFault(error); // vai không được xem, tệp hỏng: tải lại cũng thế
  return (
    <div className="grid h-36 place-items-center bg-secondary px-4 text-center text-ui-sm text-ink-soft" aria-busy={isFetching}>
      {error && !isFetching ? (
        <div role="alert" className="space-y-2">
          <p className="flex items-center justify-center gap-1.5">
            <ImageOffIcon className="size-4 shrink-0" aria-hidden />
            {imageErrorVi(error)}
          </p>
          {retry && (
            <button type="button" onClick={() => void refetch()} className="font-semibold text-ink underline">
              Tải lại ảnh
            </button>
          )}
        </div>
      ) : (
        <p className="flex items-center gap-1.5">
          <Loader2Icon className="size-4 animate-spin" aria-hidden />
          Đang tải ảnh
        </p>
      )}
    </div>
  );
}

function Observation({ obs }: { obs: ImageObservation }) {
  const rows: [string, string][] = [
    ["Mức nước", IMAGE_WATER_VI[obs.water_level] ?? obs.water_level],
    ["Số người thấy", obs.people_visible == null ? "không rõ" : String(obs.people_visible)],
    ["Có người trên mái", TRI_STATE_VI[obs.on_roof] ?? obs.on_roof],
    ["Có xuồng, ghe", TRI_STATE_VI[obs.boat_visible] ?? obs.boat_visible],
    ["Nhà hư hại", TRI_STATE_VI[obs.structural_damage] ?? obs.structural_damage],
  ];
  if (obs.repost_signs.length)
    rows.push(["Dấu hiệu đăng lại", obs.repost_signs.map((s) => REPOST_SIGN_VI[s] ?? s).join(", ")]);
  return (
    <div className="space-y-2">
      <p className="flex flex-wrap items-center gap-2 font-semibold">
        {obs.disclaimer_vi}
        <SourceLabel source={obs.source} />
      </p>
      <p className="text-ink">{obs.scene_vi}</p>
      <dl className="grid grid-cols-[8.5rem_1fr] gap-x-3 gap-y-1">
        {rows.map(([name, value]) => (
          <div key={name} className="contents">
            <dt className="text-ink-soft">{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

type Conclusion = keyof typeof IMAGE_CONCLUSION_VI;
const CONCLUSIONS = Object.keys(IMAGE_CONCLUSION_VI) as Conclusion[];

function FlagRow({
  flag,
  incidentId,
  open,
  onOpen,
}: {
  flag: ImageFlag;
  incidentId: string;
  open: boolean;
  onOpen: (on: boolean) => void;
}) {
  const title = IMAGE_FLAG_VI[flag.kind] ?? "Ảnh cần người xem";
  if (flag.status !== "mo") {
    const concluded = IMAGE_CONCLUSION_VI[flag.conclusion as Conclusion] ?? "Đã có kết luận";
    return (
      <li className="rounded-control border border-rule px-3 py-2 text-ink-soft">
        <p>
          {title}: <span className="font-semibold text-ink">{concluded}</span>
          {flag.reviewed_role && `, ${roleLabel(flag.reviewed_role).toLowerCase()} ghi`}
        </p>
        {flag.note && <p className="text-ink">{flag.note}</p>}
      </li>
    );
  }
  return (
    <li className="rounded-control border border-review bg-review-soft px-3 py-2 text-review-ink">
      <p className="font-semibold">{title}</p>
      {flag.reason_vi.toLowerCase() !== title.toLowerCase() && <p>{upper(flag.reason_vi)}</p>}
      {flag.related_incident_id && (
        <Link
          href={`/?id=${encodeURIComponent(flag.related_incident_id)}`}
          className="mr-4 inline-flex min-h-8 items-center font-semibold text-ink underline"
        >
          Mở sự vụ có ảnh trùng
        </Link>
      )}
      {open ? (
        <ReviewForm flag={flag} incidentId={incidentId} onClose={() => onOpen(false)} />
      ) : (
        <button type="button" onClick={() => onOpen(true)} className="mt-1 min-h-8 font-semibold text-ink underline">
          Ghi kết luận
        </button>
      )}
    </li>
  );
}

function ReviewForm({ flag, incidentId, onClose }: { flag: ImageFlag; incidentId: string; onClose: () => void }) {
  const review = useReviewImageFlag(incidentId);
  const [conclusion, setConclusion] = useState<Conclusion | "">("");
  const [note, setNote] = useState("");
  const id = useId();
  const sent = useRef(false); // `isPending` chỉ đổi sau lần vẽ kế tiếp, bấm đúp thì tới trước nó
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!conclusion || sent.current) return;
    sent.current = true;
    const body: FlagReview = { conclusion, note: note.trim() || null };
    // Ghi xong thì biểu mẫu này rời màn hình trước khi `mutate` kịp gọi `onSuccess`: gắn câu báo vào lời hứa.
    void review.mutateAsync({ flagId: flag.flag_id, body }).then(
      (r) => {
        toast.success(`Đã ghi kết luận: ${IMAGE_CONCLUSION_VI[conclusion].toLowerCase()}`, { description: r.hint_vi });
        onClose();
      },
      () => {
        sent.current = false;
      },
    );
  };
  return (
    <form onSubmit={submit} className="mt-2 space-y-3 text-ink">
      <fieldset>
        <legend className={LABEL}>Kết luận của bạn</legend>
        <div className="space-y-1">
          {CONCLUSIONS.map((c, i) => (
            <label key={c} className="flex min-h-8 cursor-pointer items-center gap-2">
              <input
                type="radio"
                name={`${id}-kl`}
                value={c}
                checked={conclusion === c}
                onChange={() => setConclusion(c)}
                autoFocus={i === 0}
                className="size-4 accent-[var(--primary)]"
              />
              {IMAGE_CONCLUSION_VI[c]}
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <label htmlFor={`${id}-note`} className={LABEL}>
          Ghi chú (không bắt buộc)
        </label>
        <textarea
          id={`${id}-note`}
          aria-describedby={`${id}-hint`}
          value={note}
          maxLength={500}
          rows={2}
          onChange={(e) => setNote(e.target.value)}
          className={cn(FIELD, "min-h-16 py-2")}
        />
        <p id={`${id}-hint`} className="mt-1 text-xs text-ink-soft">
          {REASON_PII_HINT}. Kết luận không đổi mức ưu tiên của sự vụ.
        </p>
      </div>
      <ErrorNotice error={review.error} />
      <div className="flex gap-2">
        <Submit pending={review.isPending} disabled={!conclusion}>
          Ghi kết luận
        </Submit>
        <button type="button" onClick={onClose} disabled={review.isPending} className={QUIET}>
          Quay lại
        </button>
      </div>
    </form>
  );
}
