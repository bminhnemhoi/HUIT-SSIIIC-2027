import { PhoneCallIcon } from "lucide-react";
import { PublicProviders } from "@/components/providers";
import { PRODUCT_NAME } from "@/lib/config";

/** Trang người dân theo chế độ của máy (.theme-auto): máy sáng thì "sổ sách", máy tối thì "phòng trực đêm". */
export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <PublicProviders>
      <div className="theme-auto desk-surface min-h-dvh text-base text-ink">
        <header className="sticky top-0 z-30 border-b border-rule bg-background/90 backdrop-blur">
          <div className="mx-auto flex max-w-[28rem] items-center justify-between gap-3 px-4 py-2.5">
            <p className="flex items-center gap-2">
              <span className="grid size-8 place-items-center rounded-full border border-rule-strong font-display text-[1.0625rem] italic" aria-hidden>
                K
              </span>
              <span className="font-display text-[1.125rem]">{PRODUCT_NAME}</span>
            </p>
            <a
              href="tel:112"
              className="inline-flex h-11 items-center gap-1.5 rounded-full bg-emergency px-4 text-[0.9375rem] font-semibold text-public-emergency-ink"
            >
              <PhoneCallIcon className="size-4" aria-hidden /> Gọi 112
            </a>
          </div>
        </header>
        {children}
      </div>
    </PublicProviders>
  );
}
