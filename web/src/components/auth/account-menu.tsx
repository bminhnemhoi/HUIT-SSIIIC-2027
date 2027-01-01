"use client";

import { ChevronDownIcon, Loader2Icon } from "lucide-react";
import { Popover as PopoverPrimitive } from "radix-ui";
import { useState } from "react";
import { ErrorNotice } from "@/components/console/error-notice";
import { Button } from "@/components/ui/button";
import { useCommunes } from "@/lib/api/gd1-queries";
import { signOut, type Session } from "@/lib/auth";
import { roleLabel } from "@/lib/identity";
import { cn } from "@/lib/utils";

/** Ai đang ngồi bàn trực (F26 T024): thay ô chọn vai demo khi máy chủ bật đăng nhập. */
export function AccountMenu({ session, className }: { session: Session; className?: string }) {
  const role = roleLabel(session.identity.role);
  return (
    <PopoverPrimitive.Root>
      <PopoverPrimitive.Trigger asChild>
        <button
          type="button"
          aria-label={`Tài khoản ${session.displayName}, vai ${role}`}
          className={cn(
            "inline-flex min-w-0 items-center gap-1 text-left text-ink transition-colors hover:bg-secondary focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-focus-ring",
            className,
          )}
        >
          <span className="min-w-0">
            <span className="block max-w-32 truncate text-ui-sm leading-tight font-semibold">{session.displayName}</span>
            <span className="block max-w-32 truncate text-xs leading-tight text-ink-soft">{role}</span>
          </span>
          <ChevronDownIcon className="size-4 shrink-0 text-ink-faint" aria-hidden />
        </button>
      </PopoverPrimitive.Trigger>
      <PopoverPrimitive.Portal>
        <PopoverPrimitive.Content
          aria-label="Tài khoản"
          side="bottom"
          align="end"
          collisionPadding={8}
          className="z-50 w-72 max-w-[calc(100vw-1rem)] rounded-control border border-rule bg-panel p-4 text-ui-sm text-ink shadow-float focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
        >
          <AccountDetails session={session} role={role} />
        </PopoverPrimitive.Content>
      </PopoverPrimitive.Portal>
    </PopoverPrimitive.Root>
  );
}

function AccountDetails({ session, role }: { session: Session; role: string }) {
  const communes = useCommunes("");
  const names = session.communes.map((code) => communes.data?.find((c) => c.commune_code === code)?.name).filter(Boolean);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const leave = async () => {
    setBusy(true);
    setError(null);
    try {
      await signOut();
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };
  return (
    <>
      <p className="text-ui-md font-semibold">{session.displayName}</p>
      <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
        <dt className="text-ink-soft">Mã người dùng</dt>
        <dd className="min-w-0 break-words">{session.identity.actorId}</dd>
        <dt className="text-ink-soft">Vai</dt>
        <dd>{role}</dd>
        {names.length > 0 && (
          <>
            <dt className="text-ink-soft">Phụ trách</dt>
            <dd>{names.join(", ")}</dd>
          </>
        )}
      </dl>
      <Button type="button" variant="outline" className="mt-4 h-10 w-full rounded-control" onClick={leave} disabled={busy} aria-busy={busy}>
        {busy && <Loader2Icon className="animate-spin" aria-hidden />}
        Đăng xuất
      </Button>
      <ErrorNotice error={error} />
    </>
  );
}
