"use client"

import { Toaster as Sonner, type ToasterProps } from "sonner"
import { CheckIcon, InfoIcon, Loader2Icon, SirenIcon, XIcon } from "lucide-react"

/** Đĩa màu nhỏ mang nghĩa của thông báo; phần còn lại giữ một nền để không tranh với màu mức ưu tiên. */
const disc = "toast-disc grid size-6 place-items-center rounded-full"

/** Thông báo: một dải gọn rơi xuống từ mép trên, giữa hàng đợi và khối chi tiết, không đè dòng nguồn bản đồ. */
const Toaster = (props: ToasterProps) => (
  <Sonner
    position="top-center"
    closeButton
    expand
    gap={8}
    visibleToasts={3}
    offset={{ top: 12 }}
    mobileOffset={{ top: 56, left: 12, right: 12 }}
    className="toaster"
    icons={{
      success: <span className={`${disc} bg-ok-soft text-ok-ink`}><CheckIcon className="size-3.5" /></span>,
      info: <span className={`${disc} bg-secondary text-ink-soft`}><InfoIcon className="size-3.5" /></span>,
      warning: <span className={`${disc} toast-disc-alert bg-destructive/15 text-destructive`}><SirenIcon className="size-3.5" /></span>,
      error: <span className={`${disc} bg-destructive/15 text-destructive`}><XIcon className="size-3.5" /></span>,
      loading: <span className={`${disc} bg-secondary text-ink-soft`}><Loader2Icon className="size-3.5 animate-spin" /></span>,
      close: <XIcon className="size-3.5" />,
    }}
    toastOptions={{
      unstyled: true,
      classNames: {
        toast:
          "inset-x-0 mx-auto flex w-fit max-w-full items-center font-sans max-[600px]:mx-0 max-[600px]:!w-[calc(100%-24px)] gap-2.5 rounded-frame bg-popover py-1.5 pr-1.5 pl-2 text-ink shadow-float",
        content: "min-w-0 flex-1 py-1",
        title: "text-ui-sm font-semibold",
        description: "text-ui-xs text-ink-soft",
        actionButton:
          "min-h-8 shrink-0 rounded-control bg-secondary px-3 text-ui-sm font-semibold text-ink transition-transform hover:bg-accent active:scale-[0.97]",
        closeButton:
          "order-last grid size-8 shrink-0 place-items-center rounded-control text-ink-faint hover:bg-secondary hover:text-ink",
      },
    }}
    {...props}
  />
)

export { Toaster }
