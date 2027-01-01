import type { Metadata } from "next";
import { FieldView } from "@/components/console/field-view";

export const metadata: Metadata = { title: "Hiện trường" };

export default async function FieldPage({ searchParams }: { searchParams: Promise<{ team?: string | string[] }> }) {
  const { team } = await searchParams;
  return <FieldView initialTeam={typeof team === "string" ? team : ""} />;
}
