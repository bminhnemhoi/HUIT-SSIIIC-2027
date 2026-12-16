/** Nhãn "mô phỏng": màn dùng dữ liệu tổng hợp hoặc tính năng GĐ2+ (luật: không trình bày mục tiêu như kết quả). */
export function SimulatedLabel({ phase }: { phase?: string }) {
  return (
    <span className="inline-flex h-6 items-center gap-1.5 rounded-full border border-dashed border-review/70 px-2.5 font-mono text-[0.6875rem] text-review-ink">
      mô phỏng{phase ? ` · ${phase}` : ""}
    </span>
  );
}
