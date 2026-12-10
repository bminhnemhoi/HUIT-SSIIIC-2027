import type { Metadata } from "next";
import { Suspense } from "react";
import { DeskView } from "@/components/console/desk-view";

export const metadata: Metadata = { title: "Bàn trực" };

export default function DeskPage() {
  return (
    <Suspense fallback={null}>
      <DeskView />
    </Suspense>
  );
}
