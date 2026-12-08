"use client";
import { use, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { money } from "@/lib/format";
import type { Booking, Message } from "@/lib/types";
import { BookingSummary } from "@/components/BookingSummary";
import { RequireAuth } from "@/components/RequireAuth";

function Thread({ bookingId }: { bookingId: string }) {
  const [conv, setConv] = useState<{ id: string } | null>(null);
  const [msgs, setMsgs] = useState<Message[]>([]);
  const [text, setText] = useState("");
  useEffect(() => {
    // the conversation is created from the booking.confirmed event, so it can lag the confirmation slightly
    let tries = 0;
    let timer: ReturnType<typeof setTimeout>;
    const attempt = () => api<{ id: string }>("comms", `/conversations/by-booking/${bookingId}`).then(setConv)
      .catch(() => { if (++tries < 10) timer = setTimeout(attempt, 1500); });
    attempt();
    return () => clearTimeout(timer);
  }, [bookingId]);
  useEffect(() => {
    if (!conv) return;
    const load = () => api<Message[]>("comms", `/conversations/${conv.id}/messages`).then(setMsgs);
    load();
    const t = setInterval(load, 8000);
    return () => clearInterval(t);
  }, [conv]);
  if (!conv) return <p className="text-sm text-ink-soft">Messaging with your host opens once the booking is confirmed.</p>;
  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim() || !conv) return;
    const m = await api<Message>("comms", `/conversations/${conv.id}/messages`, { method: "POST", json: { body: text } });
    setMsgs([...msgs, m]); setText("");
  }
  return (
    <div className="card p-5">
      <h2 className="text-xl">Messages with your host</h2>
      <ul className="mt-4 max-h-80 space-y-3 overflow-y-auto">{msgs.map((m) => (
        <li key={m.id} className={m.sender_role === "system" ? "text-center text-xs text-ink-soft" : m.sender_role === "guest" ? "ml-auto max-w-[80%] rounded-2xl rounded-br-sm bg-[var(--brand)] px-4 py-2 text-white" : "max-w-[80%] rounded-2xl rounded-bl-sm bg-sand px-4 py-2"}>
          {m.body}</li>))}</ul>
      <form onSubmit={send} className="mt-4 flex gap-2">
        <input aria-label="Message" className="field" value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask about parking, arrival time…" />
        <button className="btn btn-primary">Send</button>
      </form>
    </div>
  );
}

function Trip({ id }: { id: string }) {
  const [b, setB] = useState<Booking | null>(null);
  const [preview, setPreview] = useState<{ refund_amount: number; explanation: string } | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api<Booking>("booking", `/bookings/${id}`).then(setB); }, [id]);
  if (!b) return <p className="p-10 text-center">Loading…</p>;
  const cancellable = ["held", "confirmed"].includes(b.status);
  async function askCancel() { setPreview(await api("booking", `/bookings/${id}/cancellation`)); }
  async function cancel() {
    setBusy(true);
    setB(await api<Booking>("booking", `/bookings/${id}/cancel`, { method: "POST", json: { reason: "Cancelled by guest" } }));
    setPreview(null); setBusy(false);
  }
  return (
    <div className="mx-auto grid max-w-5xl gap-8 px-5 py-10 md:grid-cols-[1fr_380px]">
      <div className="space-y-6">
        <h1 className="text-3xl">Your trip</h1>
        <Thread bookingId={b.id} />
        {cancellable && (
          <div className="card p-5">
            <h2 className="text-xl">Need to cancel?</h2>
            {!preview ? <button className="btn btn-ghost mt-3" onClick={askCancel}>See refund</button> : (
              <div className="mt-3 space-y-3">
                <p>You&apos;ll get back <b>{money(preview.refund_amount, b.currency)}</b>. <span className="text-ink-soft">{preview.explanation}.</span></p>
                <div className="flex gap-2"><button className="btn bg-rose-700 text-white" disabled={busy} onClick={cancel}>Cancel booking</button>
                  <button className="btn btn-ghost" onClick={() => setPreview(null)}>Keep it</button></div>
              </div>
            )}
          </div>
        )}
      </div>
      <BookingSummary b={b} />
    </div>
  );
}

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <RequireAuth><Trip id={id} /></RequireAuth>;
}
