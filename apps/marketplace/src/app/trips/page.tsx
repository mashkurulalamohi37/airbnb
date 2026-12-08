"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { label, money, niceDate, STATUS_STYLE } from "@/lib/format";
import type { Booking } from "@/lib/types";
import { ListingThumb } from "@/components/ListingThumb";
import { RequireAuth } from "@/components/RequireAuth";

function Trips() {
  const [scope, setScope] = useState("upcoming");
  const [items, setItems] = useState<Booking[] | null>(null);
  useEffect(() => { setItems(null); api<Booking[]>("booking", `/me/bookings?scope=${scope}`).then(setItems); }, [scope]);
  return (
    <div className="mx-auto max-w-5xl px-5 py-10">
      <h1 className="text-3xl">Trips</h1>
      <div className="mt-4 flex gap-2">{["upcoming", "past", "all"].map((s) =>
        <button key={s} onClick={() => setScope(s)} className={`rounded-full border px-4 py-1.5 text-sm ${scope === s ? "border-ink bg-ink text-white" : "border-line bg-shell"}`}>{label(s)}</button>)}</div>
      {!items ? <div className="mt-6 h-32 animate-pulse rounded-2xl bg-line" /> : items.length === 0 ? (
        <div className="card mt-6 p-10 text-center"><p>No trips here yet.</p><Link className="btn btn-primary mt-4" href="/search">Find a place</Link></div>
      ) : (
        <ul className="mt-6 space-y-4">{items.map((b) => (
          <li key={b.id}><Link href={b.status === "held" ? `/checkout/${b.id}` : `/trips/${b.id}`} className="card flex flex-col overflow-hidden hover:border-ink-soft sm:flex-row sm:gap-4">
            <ListingThumb id={b.listing_id} className="h-44 w-full shrink-0 sm:h-32 sm:w-44" />
            <div className="flex-1 p-4 sm:py-3 sm:pl-0">
              <div className="flex items-start justify-between gap-2"><h2 className="text-lg">{b.listing_title}</h2>
                <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${STATUS_STYLE[b.status]}`}>{label(b.status)}</span></div>
              <p className="text-sm text-ink-soft">{niceDate(b.check_in)} → {niceDate(b.check_out)} · {b.guests} guests</p>
              <p className="mt-1 text-sm">{money(b.total, b.currency)} · Ref {b.code}</p>
            </div>
          </Link></li>
        ))}</ul>
      )}
    </div>
  );
}

export default function Page() { return <RequireAuth><Trips /></RequireAuth>; }
