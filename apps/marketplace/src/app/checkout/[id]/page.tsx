"use client";
import Link from "next/link";
import { use, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Booking } from "@/lib/types";
import { BookingSummary } from "@/components/BookingSummary";
import { RequireAuth } from "@/components/RequireAuth";

type Intent = { id: string; status: string; failure_reason: string | null };

function Checkout({ id }: { id: string }) {
  const [b, setB] = useState<Booking | null>(null);
  const [intent, setIntent] = useState<Intent | null>(null);
  const [card, setCard] = useState({ number: "4242 4242 4242 4242", exp: "12/30", cvc: "123", name: "" });
  const [error, setError] = useState("");
  const [paying, setPaying] = useState(false);
  const [left, setLeft] = useState<number | null>(null);

  const load = () => api<Booking>("booking", `/bookings/${id}`).then(setB);
  useEffect(() => { load().catch((e) => setError(e.message)); }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (b?.status !== "held" || intent) return;
    api<Intent>("payments", "/payment-intents", { method: "POST", json: { booking_id: id }, headers: { "Idempotency-Key": `booking-${id}` } })
      .then(setIntent).catch((e) => setError(e.message));
  }, [b?.status, id, intent]);
  useEffect(() => {
    if (!b?.hold_expires_at || b.status !== "held") return;
    const tick = () => setLeft(Math.max(0, Math.floor((new Date(b.hold_expires_at!).getTime() - Date.now()) / 1000)));
    tick();
    const t = setInterval(tick, 1000);
    return () => clearInterval(t);
  }, [b?.hold_expires_at, b?.status]);

  async function pay(e: React.FormEvent) {
    e.preventDefault();
    if (!intent) return;
    setPaying(true); setError("");
    const [m, y] = card.exp.split("/").map((x) => Number(x.trim()));
    try {
      const r = await api<Intent>("payments", `/payment-intents/${intent.id}/confirm`, { method: "POST",
        json: { number: card.number, exp_month: m, exp_year: y < 100 ? 2000 + y : y, cvc: card.cvc, name: card.name } });
      setIntent(r);
      if (r.status !== "succeeded") { setError(r.failure_reason ?? "Payment failed"); setPaying(false); return; }
      for (let i = 0; i < 30; i++) {  // confirmation arrives through the event bus
        const nb = await api<Booking>("booking", `/bookings/${id}`);
        if (nb.status !== "held") { setB(nb); break; }
        await new Promise((r) => setTimeout(r, 700));
      }
    } catch (err) { setError((err as Error).message); }
    setPaying(false);
  }

  if (!b) return <p className="p-10 text-center">{error || "Loading…"}</p>;
  return (
    <div className="mx-auto grid max-w-5xl gap-10 px-5 py-10 md:grid-cols-[1fr_380px]">
      <div>
        {b.status === "confirmed" ? (
          <div className="card p-8">
            <p className="text-4xl">🎉</p>
            <h1 className="mt-3 text-3xl">You&apos;re going!</h1>
            <p className="mt-2 text-ink-soft">Booking {b.code} is confirmed. A receipt is on its way to your inbox, and you can message your host from your trip.</p>
            <Link href={`/trips/${b.id}`} className="btn btn-primary mt-6">View trip</Link>
          </div>
        ) : b.status !== "held" ? (
          <div className="card p-8"><h1 className="text-2xl">This booking is {b.status}</h1><p className="mt-2 text-ink-soft">Search again to pick new dates.</p>
            <Link href="/search" className="btn btn-ghost mt-4">Back to search</Link></div>
        ) : (
          <form onSubmit={pay} className="card space-y-4 p-6">
            <div className="flex items-baseline justify-between"><h1 className="text-2xl">Confirm and pay</h1>
              {left !== null && <span className={`text-sm ${left < 120 ? "text-rose-700" : "text-ink-soft"}`}>Dates held for {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span>}</div>
            <p className="rounded-xl bg-sand p-3 text-xs text-ink-soft">Demo payments: 4242 4242 4242 4242 succeeds, 4000 0000 0000 0002 is declined. No real card is charged.</p>
            <div><label className="label" htmlFor="cn">Card number</label><input id="cn" className="field" inputMode="numeric" autoComplete="cc-number" value={card.number} onChange={(e) => setCard({ ...card, number: e.target.value })} /></div>
            <div className="grid grid-cols-2 gap-3">
              <div><label className="label" htmlFor="ce">Expiry (MM/YY)</label><input id="ce" className="field" autoComplete="cc-exp" value={card.exp} onChange={(e) => setCard({ ...card, exp: e.target.value })} /></div>
              <div><label className="label" htmlFor="cc">CVC</label><input id="cc" className="field" inputMode="numeric" autoComplete="cc-csc" value={card.cvc} onChange={(e) => setCard({ ...card, cvc: e.target.value })} /></div>
            </div>
            <div><label className="label" htmlFor="nm">Name on card</label><input id="nm" className="field" autoComplete="cc-name" value={card.name} onChange={(e) => setCard({ ...card, name: e.target.value })} /></div>
            {error && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-900" role="alert">{error}</p>}
            <button className="btn btn-primary w-full" disabled={!intent || paying || left === 0}>{paying ? "Processing…" : "Pay and confirm"}</button>
          </form>
        )}
      </div>
      <BookingSummary b={b} />
    </div>
  );
}

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <RequireAuth><Checkout id={id} /></RequireAuth>;
}
