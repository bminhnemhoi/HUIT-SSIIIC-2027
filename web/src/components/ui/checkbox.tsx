"use client"

import * as React from "react"
import { cn } from "@/lib/utils"
import { Checkbox as CheckboxPrimitive } from "radix-ui"
import { CheckIcon } from "lucide-react"

/**
 * Hộp chọn 24 × 24 (F41 T037): vùng bấm đủ 24 px, ô vẽ 16 px bằng lớp before để bố cục không đổi.
 */
function Checkbox({
  className,
  ...props
}: React.ComponentProps<typeof CheckboxPrimitive.Root>) {
  return (
    <CheckboxPrimitive.Root
      data-slot="checkbox"
      className={cn(
        "peer relative flex size-6 shrink-0 items-center justify-center rounded-control group-has-disabled/field:opacity-50 group-has-[:focus-visible]/field-label:not-data-checked:before:border-input focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:before:border-destructive dark:before:bg-input/30 dark:aria-invalid:before:border-destructive/50 data-checked:before:border-primary data-checked:before:bg-primary dark:data-checked:before:bg-primary before:absolute before:size-4 before:rounded-control before:border before:border-input before:bg-transparent before:transition-colors",
        className
      )}
      {...props}
    >
      <CheckboxPrimitive.Indicator
        data-slot="checkbox-indicator"
        className="relative z-10 grid place-content-center text-primary-foreground transition-none [&>svg]:size-3.5"
      >
        <CheckIcon />
      </CheckboxPrimitive.Indicator>
    </CheckboxPrimitive.Root>
  )
}

export { Checkbox }
