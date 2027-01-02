import type { Metadata } from "next";
import { SandboxView } from "@/components/sandbox/sandbox-view";

export const metadata: Metadata = { title: "Sa bàn nước dâng" };

export default function SandboxPage() {
  return <SandboxView />;
}
