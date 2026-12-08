"use client";
import { money, niceDate, STATUS_STYLE, label } from "@/lib/format";
import type { Booking } from "@/lib/types";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Photo } from "./Photo";

export function BookingSummary({ b }: { b: Booking }) {
  const [photo, setPhoto] = useState<string | null>(null);
  useEffect(() => { api<{ photos: { url: string }[] }>("catalog", `/listings/${b.listing_id}`).then((l) => setPhoto(l.photos[0]?.url ?? null)).catch(() => {}); }, [b.listing_id]);
  const rows: [string, number][] = [[`${b.nightly.length} nights`, b.subtotal]];
  if (b.discount) rows.push(["Stay discount", -b.discount]);
  if (b.cleaning_fee) rows.push(["Cleaning", b.cleaning_fee]);
  rows.push(["Service fee", b.service_fee], ["Taxes", b.taxes]);
  return (
    <div className="card shadow-soft overflow-hidden rounded-[1.4rem]">
      <Photo src={photo} alt={b.listing_title} seed={b.listing_id} className="h-44 w-full" />
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-xl">{b.listing_title}</h2>
          <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${STATUS_STYLE[b.status] ?? ""}`}>{label(b.status)}</span>
        </div>
        <p className="mt-1 text-sm text-ink-soft">{niceDate(b.check_in)} → {niceDate(b.check_out)} · {b.guests} guests · Ref {b.code}</p>
        <dl className="mt-4 space-y-1.5 text-sm">
          {rows.map(([k, v]) => <div key={k} className="flex justify-between"><dt className="text-ink-soft">{k}</dt><dd>{money(v, b.currency)}</dd></div>)}
          <div className="flex justify-between border-t border-line pt-2 font-semibold"><dt>Total</dt><dd>{money(b.total, b.currency)}</dd></div>
          {b.refund_amount > 0 && <div className="flex justify-between text-emerald-800"><dt>Refunded</dt><dd>{money(b.refund_amount, b.currency)}</dd></div>}
        </dl>
      </div>
    </div>
  );
}
