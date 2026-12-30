"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api/client";
import { canRevealContact, contactUntil, type Contact, type FieldSession, type TeamCard } from "@/lib/api/queries-field";
import { SENDER_VI } from "@/lib/vocab";
import { Button } from "@/components/ui/button";

/** Số chỉ nằm trong bộ nhớ của thẻ đang mở, xóa khi hết hạn hoặc ẩn trang. */
export function CardContact({ card, session }: { card: TeamCard; session?: FieldSession }) {
  const [contact, setContact] = useState<Contact | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const until = session && contact ? contactUntil(card, session, contact) : null;
  useEffect(() => {
    const clear = () => {
      controller.current?.abort();
      setPending(false);
      setContact(null);
    };
    const onHidden = () => { if (document.hidden) clear(); };
    document.addEventListener("visibilitychange", onHidden);
    const timer = until ? window.setTimeout(clear, Math.max(0, until - Date.now())) : undefined;
    return () => {
      document.removeEventListener("visibilitychange", onHidden);
      window.clearTimeout(timer);
      controller.current?.abort();
    };
  }, [until]);
  if (!card.has_contact) return <span>Chưa có số liên lạc</span>;
  if (!session || !canRevealContact(card, session)) return <span>Gọi qua bàn trực</span>;
  async function reveal() {
    if (!session || pending || !canRevealContact(card, session)) return;
    const next = new AbortController();
    controller.current = next;
    setError(false);
    setPending(true);
    try {
      const data = await api<Contact>(`/api/cards/${encodeURIComponent(card.card_id)}/contact`, { signal: next.signal });
      if (next.signal.aborted) return;
      if (contactUntil(card, session, data)) setContact(data);
      else setError(true);
    } catch {
      if (!next.signal.aborted) setError(true);
    } finally {
      if (!next.signal.aborted) setPending(false);
    }
  }
  return (
    <div className="flex flex-wrap items-center gap-2">
      {contact && until ? (
        <>
          <span>{SENDER_VI[contact.sender_kind]}</span>
          <a className="font-mono underline" href={`tel:${contact.phone}`}>{contact.phone}</a>
          <Button variant="outline" onClick={() => setContact(null)}>Ẩn số</Button>
        </>
      ) : <Button disabled={pending} variant="outline" onClick={reveal}>Xem số</Button>}
      {error && <p role="alert">Không xem được số. Gọi qua bàn trực.</p>}
    </div>
  );
}
