/* eslint-disable @next/next/no-img-element -- ảnh WebP nhỏ đã nén sẵn, chạy cả khi không có mạng */
import { XIcon } from "lucide-react";
import { LANDMARK_DIR, type Landmark, type SightPhoto } from "./landmarks";

/** Thẻ danh thắng: ảnh chụp thật (nếu có) cạnh mẫu 3D, kèm tác giả và giấy phép theo yêu cầu của nguồn. */
export function SightCard({ sight, photo, onClose }: { sight: Landmark; photo?: SightPhoto; onClose: () => void }) {
  return (
    <section aria-label="Danh thắng đang xem" className="fixed right-3 bottom-13 z-20 w-64 overflow-hidden rounded-control border border-rule bg-panel text-ui-sm shadow-float max-[860px]:bottom-[calc(46dvh+60px)] max-[860px]:left-3 max-[860px]:flex max-[860px]:w-auto">
      {photo && (
        <img src={`${LANDMARK_DIR}/anh/${sight.id}.webp`} width={photo.rong} height={photo.cao} alt={`Ảnh chụp ${sight.ten}`} className="aspect-3/2 h-auto w-full bg-secondary object-cover max-[860px]:aspect-auto max-[860px]:h-auto max-[860px]:w-28 max-[860px]:shrink-0 max-[860px]:self-stretch" />
      )}
      <div className="grid min-w-0 flex-1 content-start gap-1 p-3">
        <div className="flex items-start justify-between gap-2">
          <h2 className="text-ui-md font-semibold text-balance text-ink">{sight.ten}</h2>
          <button type="button" onClick={onClose} aria-label="Đóng thẻ danh thắng" className="-mt-2 -mr-2 grid size-9 shrink-0 place-items-center rounded-control text-ink-soft transition-colors hover:bg-secondary hover:text-ink max-[860px]:size-11">
            <XIcon className="size-4" aria-hidden />
          </button>
        </div>
        <p className="text-ink-soft">{sight.tinh}</p>
        {photo ? (
          <p className="text-ui-xs text-ink-soft">
            <a href={photo.trang_goc} target="_blank" rel="noreferrer" className="underline underline-offset-2 hover:text-ink">
              Ảnh {photo.nam ? `năm ${photo.nam}` : "chụp thật"}: {photo.tac_gia}, {photo.giay_phep}
            </a>
            . Đã thu nhỏ và cắt.
          </p>
        ) : (
          <p className="text-ui-xs text-ink-soft">Chưa có ảnh thật dùng được cho nơi này.</p>
        )}
      </div>
    </section>
  );
}
