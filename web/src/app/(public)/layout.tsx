import { PhoneCallIcon } from "lucide-react";
import { PublicProviders } from "@/components/public-providers";
import { PRODUCT_NAME } from "@/lib/config";

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <PublicProviders>
      <div className="min-h-dvh bg-background text-base">
        <header className="bg-chrome text-chrome-foreground">
          <div className="mx-auto flex max-w-xl items-center justify-between gap-3 px-4 py-3">
            <p className="font-semibold">{PRODUCT_NAME}</p>
            <a
              href="tel:112"
              className="inline-flex items-center gap-1.5 rounded-md bg-p1-ink px-3 py-1.5 text-[0.9375rem] font-semibold text-white"
            >
              <PhoneCallIcon className="size-4" aria-hidden /> Khẩn cấp: gọi 112
            </a>
          </div>
        </header>
        {children}
      </div>
    </PublicProviders>
  );
}
