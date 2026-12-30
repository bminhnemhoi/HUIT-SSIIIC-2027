import { cn } from "@/lib/utils";
import { PhoneCallIcon, PhoneIcon, PhoneOffIcon } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import type { Verification } from "@/lib/api/types";
import type { VerificationMark as Mark, VerificationTone } from "@/lib/callback";
import { Chip } from "./marks";

const ICON: Record<Verification, typeof PhoneIcon> = {
  chua_xac_minh: PhoneIcon,
  da_xac_minh: PhoneCallIcon,
  goi_lai_bao_sai: PhoneOffIcon,
  da_an_toan: PhoneCallIcon,
};
const TEXT: Record<VerificationTone, string> = {
  warn: "rounded-full bg-review-soft px-1.5 font-medium text-review-ink",
  quiet: "text-ink-soft",
  ok: "text-ok-ink",
};

/** Nhãn xác minh trên phiếu chi tiết: câu đầy đủ, viết hoa chữ đầu như các nhãn đứng cạnh (F10 T011). */
export function VerificationChip({ mark }: { mark: Mark }) {
  const Icon = ICON[mark.status];
  return (
    <Chip tone={mark.tone}>
      <Icon className="size-3" aria-hidden /> {mark.text.charAt(0).toUpperCase() + mark.text.slice(1)}
    </Chip>
  );
}

/**
 * Nhãn xác minh trên dòng hàng đợi và danh sách cần gọi lại: chữ ngắn đứng cạnh tên nơi, không thêm dòng. Câu đầy đủ có
 * trong gợi ý và cho trình đọc màn hình. Màn 861–1180 px (cột trái chỉ rộng 300 px) thì chữ thu thành biểu tượng, nhường
 * chỗ cho tên nơi.
 */
export function VerificationText({ mark }: { mark: Mark }) {
  const Icon = ICON[mark.status];
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span className={cn("shrink-0 text-xs leading-5 whitespace-nowrap", TEXT[mark.tone])}>
          <Icon className="hidden size-3.5 min-[861px]:max-[1180px]:my-1 min-[861px]:max-[1180px]:block" aria-hidden />
          <span aria-hidden={mark.short !== mark.text || undefined} className="min-[861px]:max-[1180px]:sr-only">
            {mark.short}
          </span>
          {mark.short !== mark.text && <span className="sr-only">{mark.text}</span>}
        </span>
      </TooltipTrigger>
      <TooltipContent side="bottom">{mark.text}</TooltipContent>
    </Tooltip>
  );
}
