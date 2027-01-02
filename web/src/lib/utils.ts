import { createCn } from "cn/config"

/**
 * `cn` của dự án. Bảng lớp mặc định coi `text-<từ>` lạ là màu chữ, nên thang chữ `text-ui-*`
 * (F41, tokens.css) bị gộp mất khi đứng cạnh `text-ink`/`text-background`. Khai báo tám bậc này
 * là cỡ chữ để chúng giữ nguyên khi gộp.
 */
export const cn = createCn({
  extend: {
    classGroups: {
      "font-size": [
        { text: ["ui-xs", "ui-sm", "ui-base", "ui-md", "ui-lg", "ui-xl", "ui-2xl", "ui-3xl"] },
      ],
    },
  },
})
