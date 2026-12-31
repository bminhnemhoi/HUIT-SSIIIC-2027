"use client";

import { classList } from "@/lib/class-list";
import { CrosshairIcon, Loader2Icon, SearchIcon, SendIcon } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { AddressCombobox } from "@/components/address-combobox";
import { composeAddress } from "@/lib/address";
import { ApiError, describeError } from "@/lib/api/client";
import { useCitizenReply, useSendMessage, useTicketLookup } from "@/lib/api/queries";
import type { CitizenReplyKind, SenderKind, TicketReceipt } from "@/lib/api/types";
import { fmtFull } from "@/lib/format";
import { newId } from "@/lib/new-id";
import { checkPhotos, PHOTO_TYPES, postCitizenRequest, readPhoto } from "@/lib/citizen-photos";

const WHO: { value: SenderKind; label: string }[] = [
  { value: "nan_nhan", label: "Tôi đang gặp nạn" },
  { value: "nguoi_than", label: "Tôi báo giúp người thân" },
  { value: "tinh_nguyen", label: "Tôi là tình nguyện viên" },
];

/** Bốn tình huống hay gặp: bấm một chạm để thêm vào tin, khỏi phải gõ. */
const QUICK = ["Nước lên tới mái", "Mắc kẹt, không ra được", "Có người già, trẻ nhỏ", "Có người bị thương"];

/** Cổng người dân (F05, F16): chữ lớn, ít bước, chạy được trên điện thoại rẻ. */
export function CitizenPortal() {
  const [tab, setTab] = useState<"gui" | "tra">("gui");
  return (
    <main className="mx-auto max-w-[28rem] space-y-6 px-4 pt-5 pb-10">
      <div role="tablist" aria-label="Chọn việc" className="chrome-surface grid grid-cols-2 rounded-full p-1">
        {(
          [
            ["gui", "Gửi yêu cầu"],
            ["tra", "Tra mã phiếu"],
          ] as const
        ).map(([k, label]) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={tab === k}
            onClick={() => setTab(k)}
            className={classList(
              "h-11 rounded-full text-ui-md font-semibold transition-colors duration-(--duration-base)",
              tab === k ? "bg-ink text-background" : "text-ink-soft hover:text-ink",
            )}
          >
            {label}
          </button>
        ))}
      </div>
      {tab === "gui" ? <RequestForm onLookup={() => setTab("tra")} /> : <TicketLookup />}
      <footer className="space-y-1.5 border-t border-rule pt-4 text-ui-base text-ink-soft">
        <p>
          Kênh hỗ trợ Ban Chỉ huy Phòng thủ dân sự xã, <strong className="text-ink">không thay thế 112 và 113</strong>.
        </p>
        <p>Tin trả lời là tin tự động. Cán bộ xã có thể gọi lại để xác minh. Bản thử nghiệm, dữ liệu tổng hợp.</p>
      </footer>
    </main>
  );
}

/** Lớp vân bảo an trên cuống phiếu (mask theo màu chữ, hợp cả sáng lẫn tối). */
function Guilloche() {
  return (
    <span
      aria-hidden
      className="pointer-events-none absolute inset-0 bg-ink opacity-[0.07] [mask-image:url(/decor/guilloche-pattern.svg)] [mask-size:240px]"
    />
  );
}

const STEPS = ["Đã ghi nhận", "Đã xác minh", "Đội đang tới", "An toàn"];

const DRAFT_KEY = "ban-truc.citizen-draft";
type DraftLocation = { lat: number; lon: number; accuracy_m: number | null };

interface Draft {
  key: string;
  text: string;
  address: string;
  phone: string;
  who: string;
  location?: DraftLocation | null;
}

function readDraftLocation(place: DraftLocation | null | undefined): DraftLocation | null {
  if (
    place &&
    Number.isFinite(place.lat) &&
    Math.abs(place.lat) <= 90 &&
    Number.isFinite(place.lon) &&
    Math.abs(place.lon) <= 180 &&
    (place.accuracy_m === null || (Number.isFinite(place.accuracy_m) && place.accuracy_m > 0))
  ) {
    return { lat: place.lat, lon: place.lon, accuracy_m: place.accuracy_m };
  }
  return null;
}

function RequestForm({ onLookup }: { onLookup: () => void }) {
  const send = useSendMessage();
  const [text, setText] = useState("");
  const [address, setAddress] = useState("");
  const [who, setWho] = useState<SenderKind>("khong_ro");
  const [phone, setPhone] = useState("");
  const [done, setDone] = useState<TicketReceipt | null>(null);
  const [place, setPlace] = useState<DraftLocation | null>(null);
  const [placeState, setPlaceState] = useState<"idle" | "wait" | "ok" | "denied">("idle");
  const locationRequest = useRef(0);
  const [photos, setPhotos] = useState<File[]>([]);
  const [photoError, setPhotoError] = useState("");
  const [omitted, setOmitted] = useState("");
  const [submitting, setSubmitting] = useState(false);
  // F05 T039: bản nháp giữ trong bộ nhớ phiên của trình duyệt; mỗi bản nháp một khóa, đổi khi gửi xong.
  const draftKey = useRef<string>("");
  const [loaded, setLoaded] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  // Đọc sessionStorage chỉ làm được sau khi gắn vào trình duyệt (tránh lệch khi dựng trước ở máy chủ).
  /* eslint-disable react-hooks/set-state-in-effect */
  useEffect(() => {
    try {
      const raw = window.sessionStorage.getItem(DRAFT_KEY);
      const d = raw ? (JSON.parse(raw) as Partial<Draft>) : null;
      if (d && typeof d.key === "string" && d.key) {
        draftKey.current = d.key;
        setText(String(d.text ?? "").slice(0, 2000));
        setAddress(String(d.address ?? "").slice(0, 200));
        setPhone(String(d.phone ?? "").slice(0, 20));
        if (WHO.some((w) => w.value === d.who)) setWho(d.who as SenderKind);
        const restoredLocation = readDraftLocation(d.location);
        if (restoredLocation) {
          setPlace(restoredLocation);
          setPlaceState("ok");
        }
      }
    } catch {
      /* chế độ riêng tư: bỏ qua bản nháp */
    }
    // Mạng yếu: form hiện ra trước khi mã chạy, người dân đã gõ rồi. Lấy lại chữ đang có trong ô, nếu không lần vẽ sau
    // xóa trắng. Chữ vừa gõ thắng bản nháp cũ.
    const typed = (name: string) => (form.current?.elements.namedItem(name) as HTMLInputElement | null)?.value ?? "";
    if (typed("msg")) setText(typed("msg").slice(0, 2000));
    if (typed("addr")) setAddress(typed("addr").slice(0, 200));
    if (typed("phone")) setPhone(typed("phone").slice(0, 20));
    const picked = typed("who");
    if (WHO.some((w) => w.value === picked)) setWho(picked as SenderKind);
    if (!draftKey.current) draftKey.current = newId();
    setLoaded(true);
  }, []);
  /* eslint-enable react-hooks/set-state-in-effect */
  useEffect(() => {
    if (!loaded || done) return;
    try {
      if (text || address || phone || place) {
        const draft: Draft = { key: draftKey.current, text, address, phone, who, location: place };
        window.sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
      } else window.sessionStorage.removeItem(DRAFT_KEY);
    } catch {
      /* bỏ qua */
    }
  }, [done, loaded, text, address, phone, who, place]);

  // F05 T038 (AC-F05-16): độ chính xác cao, chờ tối đa 15 giây; từ chối hay hết giờ thì form vẫn gửi được.
  const locate = () => {
    if (!navigator.geolocation) {
      setPlaceState("denied");
      return;
    }
    const request = ++locationRequest.current;
    setPlace(null);
    setPlaceState("wait");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        if (request !== locationRequest.current) return;
        const { latitude, longitude, accuracy } = pos.coords;
        const valid = readDraftLocation({ lat: latitude, lon: longitude, accuracy_m: accuracy > 0 ? accuracy : null });
        setPlace(valid);
        setPlaceState(valid ? "ok" : "denied");
      },
      () => {
        if (request !== locationRequest.current) return;
        setPlace(null);
        setPlaceState("denied");
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 0 },
    );
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!loaded || submitting || text.trim().length < 3) return;
    setSubmitting(true);
    setOmitted("");
    locationRequest.current += 1;
    if (placeState === "wait") setPlaceState("idle");
    try {
      const images = await Promise.all(photos.map(readPhoto)).catch(() => {
        setOmitted("Không đọc được ảnh");
        return [];
      });
      const receipt = await postCitizenRequest({
        body: {
          text: text.trim(),
          channel: "web",
          sender_kind: who,
          phone: phone.trim() || null,
          address: address.trim().slice(0, 200) || null,
          ...(place ? { location: place } : {}),
          ...(images.length ? { images } : {}),
        },
        idempotencyKey: draftKey.current,
      }, send.mutateAsync, setOmitted);
      setPhotos([]);
      setPhotoError("");
      setPlace(null);
      setPlaceState("idle");
      setDone(receipt);
      draftKey.current = newId();
      try {
        window.sessionStorage.removeItem(DRAFT_KEY);
      } catch {
        /* Trình duyệt đang chặn bộ nhớ phiên. */
      }
    } catch {
      // useSendMessage giữ lỗi để hiện nút gửi lại. Giữ ảnh trong bộ nhớ cho lần thử tiếp.
    } finally {
      setSubmitting(false);
    }
  };
  const addQuick = (q: string) => setText((t) => (t.includes(q) ? t : t.trim() ? `${t.trim()}. ${q}` : q));

  if (done) {
    return (
      <section aria-live="polite" className="space-y-5">
        <div>
          <p className="text-ui-base text-ink-soft">Đã gửi tới bàn trực xã</p>
          <h1 className="mt-1 font-display text-ui-3xl leading-[1.1]">
            Đã ghi nhận,
            <br />
            <em className="text-primary">giữ máy bên mình</em>
          </h1>
        </div>
        <div className="paper relative overflow-hidden rounded-frame">
          {done.ticket_code && (
            <div className="relative px-6 pt-6 pb-5">
              <Guilloche />
              <p className="relative text-ui-sm text-ink-soft">Mã phiếu của bạn</p>
              <p className="relative mt-1 font-mono text-[2.5rem] font-medium tracking-[0.18em]">{done.ticket_code}</p>
              <p className="relative mt-1 text-ui-base text-ink-soft">Ghi lại mã này để tra trạng thái.</p>
            </div>
          )}
          <div className="tear mx-6" aria-hidden />
          <div className="space-y-4 px-6 pt-5 pb-6">
            <ol className="grid grid-cols-4 gap-1.5" aria-label="Trạng thái">
              {STEPS.map((s, i) => (
                <li key={s} className="text-ui-xs leading-tight" aria-current={i === 0 ? "step" : undefined}>
                  <span className={classList("mb-1.5 block h-1 rounded-full", i === 0 ? "bg-primary" : "bg-rule")} aria-hidden />
                  <span className={i === 0 ? "font-semibold" : "text-ink-soft"}>{s}</span>
                </li>
              ))}
            </ol>
            <p className="rounded-control bg-review-soft px-4 py-2.5 text-ui-md font-semibold text-review-ink">
              Đây chưa phải xác nhận cứu hộ.
            </p>
            {omitted && <p className="text-review-ink">{omitted}. Tin đã được gửi không kèm ảnh.</p>}
            <p className="text-ui-md text-ink-soft">
              Tin tự động.{" "}
              <a href="tel:112" className="relative inline-flex min-h-6 items-center font-semibold text-ink underline">
                Khẩn cấp gọi 112
              </a>
              .
            </p>
            <ul className="space-y-1.5 text-ui-md">
              <li>Lên chỗ cao, giữ pin điện thoại.</li>
              <li>Cán bộ xã có thể gọi lại cho bạn.</li>
              <li>Tình hình đổi thì gửi thêm tin.</li>
            </ul>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={onLookup}
            className="chrome-surface h-12 rounded-full text-ui-md font-semibold hover:bg-secondary"
          >
            Tra mã phiếu
          </button>
          <button
            type="button"
            onClick={() => {
              setDone(null);
              setText("");
              setAddress("");
              setPhone("");
              setWho("khong_ro");
              send.reset();
            }}
            className="chrome-surface h-12 rounded-full text-ui-md font-semibold hover:bg-secondary"
          >
            Gửi tin khác
          </button>
        </div>
      </section>
    );
  }

  const err = send.error ? describeError(send.error) : null;
  return (
    <section aria-labelledby="req" className="space-y-5">
      <h1 id="req" className="font-display text-ui-3xl leading-[1.1]">
        Bạn cần cứu hộ?
        <br />
        <em className="text-primary">Viết vài dòng là đủ</em>
      </h1>
      <form ref={form} onSubmit={submit} className="space-y-5">
        <div className="space-y-2">
          <label htmlFor="msg" className="block text-ui-md font-semibold">
            Bạn ở đâu, chuyện gì đang xảy ra?
          </label>
          <div className="flex flex-wrap gap-2" aria-label="Thêm nhanh tình huống">
            {QUICK.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => addQuick(q)}
                aria-pressed={text.includes(q)}
                className={classList(
                  "h-10 rounded-full border px-3.5 text-ui-base transition-colors duration-(--duration-base)",
                  text.includes(q) ? "border-primary bg-select text-ink" : "border-rule-strong text-ink hover:bg-secondary",
                )}
              >
                {q}
              </button>
            ))}
          </div>
          <textarea
            id="msg"
            aria-describedby="msg-hint"
            required
            minLength={3}
            maxLength={2000}
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Ví dụ: Nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt"
            className="paper w-full rounded-control px-4 py-3 text-ui-lg leading-relaxed text-ink shadow-none placeholder:text-ink-soft/80 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
          />
          <p id="msg-hint" className="text-ui-base text-ink-soft">
            Ghi thôn, xã (tên cũ cũng được) và số người.
          </p>
        </div>

        <div className="space-y-1.5">
          <label htmlFor="addr" className="block text-ui-lg font-semibold">
            Thôn/xóm, xã (tên cũ cũng được)
          </label>
          <p id="addr-hint" className="text-ui-md text-ink-soft">
            Không bắt buộc. Gõ vài chữ, không dấu cũng được, rồi chọn đúng xã trong danh sách nếu có.
          </p>
          <AddressCombobox
            id="addr"
            value={address}
            onChange={setAddress}
            onPick={(s) => setAddress(composeAddress(address, s))}
            live={false}
            describedBy="addr-hint"
            placeholder="Ví dụ: thôn Mỹ Xuân, xã Hòa Thịnh"
            maxLength={200}
          />
        </div>

        <div className="space-y-1.5">
          {loaded && navigator.geolocation && <button
            type="button"
            onClick={locate}
            disabled={submitting || placeState === "wait"}
            className="chrome-surface flex min-h-12 w-full items-center justify-center gap-2 rounded-full px-4 text-ui-md font-semibold hover:bg-secondary disabled:opacity-60"
          >
            {placeState === "wait" ? <Loader2Icon className="size-5 animate-spin" aria-hidden /> : <CrosshairIcon className="size-5" aria-hidden />}
            Gửi vị trí của tôi
          </button>}
          {place && <button type="button" className="min-h-10 underline" disabled={submitting}
            onClick={() => { locationRequest.current++; setPlace(null); setPlaceState("idle"); }}>
            Bỏ vị trí
          </button>}
          <p aria-live="polite" className="text-ui-base text-ink-soft">
            {placeState === "ok" && place
              ? place.accuracy_m === null
                ? "Đã lấy vị trí. Vị trí này chỉ để cán bộ tìm đúng nơi."
                : `Đã lấy vị trí, độ chính xác khoảng ${Math.ceil(place.accuracy_m)} m. Vị trí này chỉ để cán bộ tìm đúng nơi.`
              : null}
            {placeState === "denied" ? "Không lấy được vị trí. Bạn vẫn gửi được: hãy ghi thôn, xã và một mốc gần nhà trong ô trên." : null}
            {placeState === "idle" || placeState === "wait" ? "Không bắt buộc. Nếu không gửi vị trí, hãy ghi thôn, xã và một mốc gần nhà." : null}
          </p>
        </div>

        <fieldset className="space-y-2">
          <legend className="text-ui-md font-semibold">Bạn là ai?</legend>
          <div className="grid gap-2">
            {WHO.map((w) => (
              <label
                key={w.value}
                className={classList(
                  "flex h-12 cursor-pointer items-center gap-3 rounded-control border px-4 text-ui-md transition-colors duration-(--duration-base)",
                  who === w.value ? "border-primary bg-select font-semibold" : "border-rule-strong hover:bg-secondary",
                )}
              >
                <input
                  type="radio"
                  name="who"
                  value={w.value}
                  checked={who === w.value}
                  onChange={() => setWho(w.value)}
                  className="size-6 accent-[var(--primary)]"
                />
                {w.label}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="space-y-1.5">
          <label htmlFor="phone" className="block text-ui-md font-semibold">
            Số để cán bộ gọi lại <span className="font-normal text-ink-soft">(không bắt buộc)</span>
          </label>
          <input
            id="phone"
            type="tel"
            inputMode="tel"
            autoComplete="tel"
            maxLength={20}
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            className="h-12 w-full rounded-control border border-rule-strong bg-panel px-4 text-ui-lg text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
          />
          <p className="text-ui-base text-ink-soft">Số điện thoại lưu riêng, không gửi cho mô hình AI.</p>
        </div>

        <div className="space-y-1.5">
          <label htmlFor="photos" className="text-ui-md font-semibold">Thêm ảnh (ảnh không bắt buộc)</label>
          <input id="photos" type="file" multiple accept={PHOTO_TYPES.join(",")} disabled={!loaded || submitting}
            className="block w-full text-ui-sm text-ink-soft file:mr-3 file:min-h-11 file:rounded-full file:bg-secondary file:px-4 file:text-ink"
            onChange={(event) => {
              const selected = Array.from(event.currentTarget.files ?? []);
              const error = checkPhotos(selected);
              setPhotoError(error ?? "");
              setPhotos(error ? [] : selected);
              if (error) event.currentTarget.value = "";
            }} />
          <p className="text-ui-sm text-ink-soft">Tối đa 3 ảnh JPEG, PNG hoặc WebP, mỗi ảnh tối đa 10 MB. Ảnh không lưu trong bản nháp.</p>
          {photos.length > 0 && <button className="min-h-10 underline" type="button" disabled={submitting}
            onClick={() => {
              const input = form.current?.querySelector<HTMLInputElement>("#photos");
              if (input) input.value = "";
              setPhotos([]);
            }}>Bỏ ảnh đã chọn</button>}
          {photoError && <p role="alert" className="text-p1-ink">{photoError} Bạn vẫn có thể gửi tin không kèm ảnh.</p>}
        </div>

        {err && (
          <div role="alert" className="rounded-control border border-p1 bg-p1-soft px-4 py-3 text-ui-md text-p1-ink">
            <p className="font-semibold">Chưa gửi được.</p>
            <p>
              {send.error instanceof ApiError && send.error.status === 422
                ? "Nội dung chưa hợp lệ, hãy viết rõ hơn."
                : "Không kết nối được hệ thống. Nội dung của bạn vẫn còn. Hãy gọi 112 nếu khẩn cấp."}
            </p>
            {!(send.error instanceof ApiError && send.error.status === 422) && (
              <button
                type="submit"
                className="mt-2 h-12 w-full rounded-full border border-p1-ink bg-panel font-semibold"
              >
                Gửi lại
              </button>
            )}
          </div>
        )}

        <button
          type="submit"
          disabled={!loaded || submitting || text.trim().length < 3}
          className="flex h-14 w-full items-center justify-center gap-2 rounded-full bg-primary text-ui-lg font-semibold text-primary-foreground transition-transform duration-(--duration-base) hover:bg-primary/90 active:scale-[0.98] disabled:opacity-60"
        >
          {submitting ? <Loader2Icon className="size-5 animate-spin" aria-hidden /> : <SendIcon className="size-5" aria-hidden />}
          Gửi yêu cầu
        </button>
      </form>
    </section>
  );
}

function TicketLookup() {
  const lookup = useTicketLookup();
  const reply = useCitizenReply();
  const [code, setCode] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (code.trim().length < 4) return;
    reply.reset();
    lookup.mutate(code);
  };
  const answer = (kind: CitizenReplyKind) => {
    if (lookup.data) reply.mutate({ code: lookup.data.ticket_code, kind });
  };
  const notFound = lookup.error instanceof ApiError && lookup.error.status === 404;
  return (
    <section aria-labelledby="lookup" className="space-y-5">
      <h1 id="lookup" className="font-display text-ui-3xl leading-[1.1]">
        Tra mã phiếu
        <br />
        <em className="text-primary">xem đội đã tới đâu</em>
      </h1>
      <form onSubmit={submit} className="flex gap-2">
        <label htmlFor="code" className="sr-only">
          Mã phiếu
        </label>
        <input
          id="code"
          value={code}
          onChange={(e) => setCode(e.target.value.toUpperCase())}
          maxLength={10}
          autoCapitalize="characters"
          autoComplete="off"
          spellCheck={false}
          placeholder="VD: AT2S7S"
          className="h-14 min-w-0 flex-1 rounded-control border border-rule-strong bg-panel px-4 font-mono text-ui-xl tracking-[0.18em] text-ink uppercase focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
        />
        <button
          type="submit"
          disabled={lookup.isPending}
          aria-label="Tra cứu"
          className="grid size-14 place-items-center rounded-full bg-primary text-primary-foreground hover:bg-primary/90"
        >
          {lookup.isPending ? <Loader2Icon className="size-5 animate-spin" aria-hidden /> : <SearchIcon className="size-5" aria-hidden />}
        </button>
      </form>
      <div aria-live="polite">
        {lookup.data && (
          <div className="paper relative overflow-hidden rounded-frame px-6 py-6">
            <Guilloche />
            <p className="relative font-mono text-ui-md tracking-[0.18em] text-ink-soft">{lookup.data.ticket_code}</p>
            <p className="relative mt-2 font-display text-ui-3xl leading-tight">{lookup.data.status_vi}</p>
            <p className="relative mt-2 text-ui-base text-ink-soft">Cập nhật lúc {fmtFull(lookup.data.updated_at)}</p>
            <p className="relative mt-4 text-ui-base text-ink-soft">Hệ thống không hứa giờ đội tới. Nguy hiểm tăng thì gọi 112.</p>
            <div className="relative mt-4 grid gap-2">
              <button
                type="button"
                onClick={() => answer("an_toan")}
                disabled={reply.isPending}
                className="chrome-surface h-12 rounded-control text-ui-md font-semibold hover:bg-secondary disabled:opacity-60"
              >
                Tôi đã an toàn
              </button>
              <button
                type="button"
                onClick={() => answer("con_nguy_hiem")}
                disabled={reply.isPending}
                className="h-12 rounded-control border border-p1 bg-p1-soft text-ui-md font-semibold text-p1-ink hover:opacity-90 disabled:opacity-60"
              >
                Tôi vẫn còn nguy hiểm
              </button>
            </div>
            {reply.data && (
              <p role="status" className="relative mt-3 rounded-control bg-review-soft px-4 py-2.5 text-ui-md text-review-ink">
                {reply.data.message_vi}
              </p>
            )}
            {reply.error && (
              <p role="alert" className="relative mt-3 rounded-control border border-p1 bg-p1-soft px-4 py-3 text-ui-md text-p1-ink">
                Không gửi được câu trả lời. Hãy gọi 112 nếu khẩn cấp.
              </p>
            )}
          </div>
        )}
        {lookup.error && (
          <p role="alert" className="rounded-control border border-p1 bg-p1-soft px-4 py-3 text-ui-md text-p1-ink">
            {notFound ? "Không tìm thấy mã này. Kiểm tra lại từng ký tự." : "Không kết nối được hệ thống. Hãy gọi 112 nếu khẩn cấp."}
          </p>
        )}
      </div>
    </section>
  );
}
