"use client";

import { activeCardFor, channelWarningVi, useTeamCards, type TeamCard } from "@/lib/api/queries-field";
import type { IncidentView } from "@/lib/api/types";
import { Chip } from "./marks";

export function CardChannel({ card }: { card: TeamCard }) {
  const warning = channelWarningVi(card);
  if (!warning && !card.channel_simulated) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {card.channel_simulated && <Chip tone="info">Kênh nhắn tin mô phỏng</Chip>}
      {warning && <Chip tone="warn">{warning}</Chip>}
    </div>
  );
}

export function DeskCardChannel({ incident }: { incident: IncidentView }) {
  const cards = useTeamCards(incident.assigned_team_id ?? "");
  const card = activeCardFor(cards.data ?? [], incident);
  return card ? <div className="px-5 pb-3"><CardChannel card={card} /></div> : null;
}
