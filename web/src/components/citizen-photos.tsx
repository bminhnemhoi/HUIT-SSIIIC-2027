"use client";

import { CameraIcon, CheckIcon, ImageIcon, Loader2Icon, RotateCwIcon, XIcon } from "lucide-react";
import { MAX_PHOTOS } from "@/lib/photo";
import type { usePhotos } from "@/lib/use-photos";

/** Ô chọn ảnh của form người dân (F21 T034, F05 T038): không bắt buộc, tối đa ba ảnh, tải lên ngay khi chọn. */
export function CitizenPhotos({
  photos,
  note,
  add,
  retry,
  remove,
  disabled,
}: Pick<ReturnType<typeof usePhotos>, "photos" | "note" | "add" | "retry" | "remove"> & { disabled: boolean }) {
  const full = photos.length >= MAX_PHOTOS;
  return (
    <div role="group" aria-labelledby="photo-title" className="space-y-1.5">
      <p id="photo-title" className="text-ui-md font-semibold">
        Ảnh nơi bạn ở <span className="font-normal text-ink-soft">(không bắt buộc)</span>
      </p>
      {photos.length > 0 && (
        <ul className="grid grid-cols-3 gap-2 pt-1">
          {photos.map((p, i) => (
            <li key={p.key} className="space-y-1">
              <div className="relative grid aspect-square place-items-center overflow-hidden rounded-control border border-rule-strong bg-panel text-ink-soft">
                {p.url ? (
                  // Ảnh trong máy người gửi, không qua bộ tối ưu ảnh của Next
                  // eslint-disable-next-line @next/next/no-img-element
                  <img src={p.url} alt={`Ảnh ${i + 1} bạn vừa chọn`} className="size-full object-cover" />
                ) : (
                  <ImageIcon className="size-6" aria-hidden />
                )}
                <button
                  type="button"
                  onClick={() => remove(p.key)}
                  disabled={disabled}
                  aria-label={`Bỏ ảnh ${i + 1}`}
                  className="absolute top-1 right-1 grid size-10 place-items-center rounded-full bg-panel text-ink disabled:opacity-60"
                >
                  <XIcon className="size-5" aria-hidden />
                </button>
              </div>
              {p.state === "chua_tai_duoc" ? (
                <button
                  type="button"
                  onClick={() => retry(p.key)}
                  disabled={disabled}
                  aria-label={`Thử tải lại ảnh ${i + 1}`}
                  className="flex min-h-10 w-full items-center gap-1 text-ui-base font-semibold text-ink underline disabled:opacity-60"
                >
                  <RotateCwIcon className="size-4 shrink-0" aria-hidden />
                  Thử lại
                </button>
              ) : (
                <p className="flex items-center gap-1 text-ui-base text-ink-soft">
                  {p.state === "da_tai" ? (
                    <CheckIcon className="size-4 shrink-0" aria-hidden />
                  ) : (
                    <Loader2Icon className="size-4 shrink-0 animate-spin" aria-hidden />
                  )}
                  {p.state === "da_tai" ? "Đã tải" : "Đang tải"}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
      {!full && (
        <label className="chrome-surface flex min-h-12 w-full cursor-pointer items-center justify-center gap-2 rounded-full px-4 text-ui-md font-semibold hover:bg-secondary has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-focus-ring has-disabled:cursor-default has-disabled:opacity-60">
          <CameraIcon className="size-5" aria-hidden />
          {photos.length ? "Thêm ảnh nữa" : "Thêm ảnh"}
          <input
            type="file"
            accept="image/*"
            multiple
            disabled={disabled}
            onChange={(e) => {
              add(Array.from(e.target.files ?? []));
              e.target.value = ""; // chọn lại đúng ảnh vừa bỏ vẫn được
            }}
            className="sr-only"
          />
        </label>
      )}
      <p aria-live="polite" className={note ? "text-ui-base text-ink" : "text-ui-base text-ink-soft"}>
        {note ??
          (photos.some((p) => p.state === "chua_tai_duoc")
            ? "Ảnh chưa tải được. Bạn cứ gửi yêu cầu, tin vẫn đi dù thiếu ảnh."
            : `Tối đa ${MAX_PHOTOS} ảnh. Giờ chụp và vị trí ghi trong ảnh chỉ để cán bộ tìm đúng nơi.`)}
      </p>
    </div>
  );
}
