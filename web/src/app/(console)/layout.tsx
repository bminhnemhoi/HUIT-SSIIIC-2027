import { AppHeader } from "@/components/app-header";
import { ConsoleProviders } from "@/components/providers";

export default function ConsoleLayout({ children }: { children: React.ReactNode }) {
  return (
    <ConsoleProviders>
      <div className="flex h-dvh flex-col">
        <AppHeader />
        <main className="min-h-0 flex-1">{children}</main>
      </div>
    </ConsoleProviders>
  );
}
