import { PhoneCallIcon } from "lucide-react";
import { CitizenFonts } from "@/components/citizen-fonts";
import { PublicProviders } from "@/components/public-providers";
import { PRODUCT_NAME } from "@/lib/config";

/** Trang người dân theo chế độ của máy (.theme-auto): máy sáng thì "sổ sách", máy tối thì "phòng trực đêm". */
export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <PublicProviders>
      <CitizenFonts />
      <div className="theme-auto desk-surface min-h-dvh text-base text-ink">
        <header className="sticky top-0 z-30 border-b border-rule bg-background">
          <div className="mx-auto flex max-w-[28rem] items-center justify-between gap-3 px-4 py-2.5">
            <p className="flex items-center gap-2">
              <span className="grid size-8 place-items-center rounded-full border border-rule-strong font-display text-ui-lg italic" aria-hidden>
                K
              </span>
              <span className="font-display text-ui-lg">{PRODUCT_NAME}</span>
            </p>
            <a
              href="tel:112"
              className="inline-flex h-11 items-center gap-1.5 rounded-full bg-emergency px-4 text-ui-md font-semibold text-public-emergency-ink"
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
