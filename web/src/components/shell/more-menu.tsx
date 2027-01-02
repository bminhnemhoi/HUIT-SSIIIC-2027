"use client";

import { EllipsisIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Popover as PopoverPrimitive } from "radix-ui";
import type { ReactNode } from "react";
import type { Role } from "@/lib/api/types";
import { useIdentity } from "@/lib/identity";
import { cn } from "@/lib/utils";

/** Các việc không làm hằng phút: gom sau một nút có chữ, để thanh icon không dài thêm. Mỗi vai chỉ thấy việc của mình. */
const TASKS: { href: string; label: string; roles: Role[] }[] = [
  { href: "/diem-danh", label: "Điểm danh an toàn", roles: ["truc_xa", "chi_huy"] },
  { href: "/tinh", label: "Tổng quan theo xã", roles: ["truc_xa", "chi_huy", "quan_tri"] },
  { href: "/ban-113", label: "Bàn 113 (mô phỏng)", roles: ["truc_xa", "chi_huy"] },
  // Bàn trực đã làm việc trên bản đồ 3D; màn riêng còn giữ cho các công cụ xem kỹ từng căn nhà
  { href: "/toan-canh", label: "Toàn cảnh 3D Đông Hòa", roles: ["truc_xa", "chi_huy", "quan_tri"] },
  { href: "/phan-anh", label: "Phản ánh về dữ liệu cá nhân", roles: ["chi_huy", "quan_tri"] },
];

/** `children`: chữ dưới icon ở thanh đáy. Vai không có việc nào ở đây thì không hiện nút. */
export function MoreMenu({ side, className, children }: { side: "right" | "top"; className: string; children?: ReactNode }) {
  const pathname = usePathname();
  const { role } = useIdentity();
  const tasks = TASKS.filter((t) => t.roles.includes(role));
  const active = TASKS.some((t) => pathname.startsWith(t.href));
  if (tasks.length === 0) return null;
  return (
    <PopoverPrimitive.Root>
      <PopoverPrimitive.Trigger asChild>
        <button type="button" aria-label="Việc khác" className={cn(className, active && "bg-ink text-background hover:bg-ink hover:text-background")}>
          <EllipsisIcon className="size-[18px]" strokeWidth={1.75} aria-hidden />
          {children}
        </button>
      </PopoverPrimitive.Trigger>
      <PopoverPrimitive.Portal>
        <PopoverPrimitive.Content
          aria-label="Việc khác"
          side={side}
          align={side === "right" ? "start" : "end"}
          sideOffset={10}
          collisionPadding={8}
          className="z-50 w-64 rounded-control border border-rule bg-panel p-1.5 text-ink shadow-float focus-visible:outline-none"
        >
          {tasks.map((t) => (
            <PopoverPrimitive.Close asChild key={t.href}>
              <Link
                href={t.href}
                aria-current={pathname.startsWith(t.href) ? "page" : undefined}
                className="flex min-h-10 items-center rounded-control px-3 text-ui-base font-medium transition-colors hover:bg-secondary focus-visible:bg-secondary focus-visible:outline-none aria-[current=page]:font-semibold aria-[current=page]:text-primary"
              >
                {t.label}
              </Link>
            </PopoverPrimitive.Close>
          ))}
        </PopoverPrimitive.Content>
      </PopoverPrimitive.Portal>
    </PopoverPrimitive.Root>
  );
}
