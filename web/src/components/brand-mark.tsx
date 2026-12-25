/**
 * Dấu Kairos (H-07, hướng B): vòng trực mở một góc phần tư cho một điểm chốt. Nguồn: design/logo/chon/mark.svg.
 * Màu lấy từ token nên đúng ở cả hai nền.
 */
export function BrandMark({ size = 24, className }: { size?: number; className?: string }) {
  return (
    <svg viewBox="0 0 32 32" width={size} height={size} className={className} aria-hidden>
      <path d="M28 16A12 12 0 1 1 16 4v4a8 8 0 1 0 8 8h4Z" fill="var(--ink)" />
      <circle cx="24" cy="8" r="4" fill="var(--primary)" />
    </svg>
  );
}
