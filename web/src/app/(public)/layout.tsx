import { PRODUCT_NAME } from "@/lib/config";

/** Hình "phone-call" của lucide, viết thẳng: thẻ của lucide-react là mã trình duyệt, thêm một tệp phải tải (AC-F05-19). */
function PhoneCallIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="size-4"
      aria-hidden
    >
      <path d="M13 2a9 9 0 0 1 9 9" />
      <path d="M13 6a5 5 0 0 1 5 5" />
      <path d="M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384" />
    </svg>
  );
}

/** Trang người dân theo chế độ của máy (.theme-auto): máy sáng thì "sổ sách", máy tối thì "phòng trực đêm". */
export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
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
            <PhoneCallIcon /> Gọi 112
          </a>
        </div>
      </header>
      {children}
    </div>
  );
}
