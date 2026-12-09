import type { Metadata } from "next";
import { FieldView } from "@/components/console/field-view";

export const metadata: Metadata = { title: "Hiện trường" };

export default function FieldPage() {
  return <FieldView />;
}
