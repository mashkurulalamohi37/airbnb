"use client";
import Link from "next/link";
import { useState } from "react";
import { money, label } from "@/lib/format";
import { isFavourite, useSaved } from "@/lib/saved";
import type { Listing } from "@/lib/types";
import { Heart, Icon } from "./Icons";
import { Photo } from "./Photo";

/** Nights between check_in and check_out in a "?check_in=..&check_out=.." query, or 0. */
function nightsIn(query: string) {
  const p = new URLSearchParams(query.replace(/^\?/, ""));
  const a = p.get("check_in"), b = p.get("check_out");
  if (!a || !b) return 0;
  return Math.max(0, Math.round((Date.parse(b) - Date.parse(a)) / 86400000));
}

export function ListingCardSkeleton({ delay = 0 }: { delay?: number }) {
  return (
    <div className="fade-up min-w-0" style={delay ? { animationDelay: `${delay}ms` } : undefined}>
      <div className="skeleton aspect-[4/3.4] rounded-[var(--radius-card)]" />
      <div className="mt-3.5 space-y-2">
        <div className="flex items-center justify-between gap-4">
          <div className="skeleton h-4 w-3/5 rounded-full" />
          <div className="skeleton h-4 w-12 rounded-full" />
        </div>
        <div className="skeleton h-3.5 w-2/5 rounded-full" />
        <div className="skeleton h-3.5 w-1/2 rounded-full" />
        <div className="skeleton mt-1 h-4 w-24 rounded-full" />
      </div>
    </div>
  );
}

export function ListingCard({ l, query = "", delay = 0 }: { l: Listing; query?: string; delay?: number }) {
  const photos = l.photos.length ? l.photos : [{ url: "", caption: "" }];
  const [i, setI] = useState(0);
  const [popping, setPopping] = useState(false);
  const step = (e: React.MouseEvent, d: number) => { e.preventDefault(); setI((i + d + photos.length) % photos.length); };
  const { isSaved, toggle } = useSaved();
  const saved = isSaved(l.id);
  const nights = nightsIn(query);
  const fav = isFavourite(l);
  return (
    <Link href={`/listings/${l.id}${query}`} className="group block min-w-0 fade-up" style={delay ? { animationDelay: `${delay}ms` } : undefined}>
      <div className="relative aspect-[4/3.4] overflow-hidden rounded-[var(--radius-card)] bg-line shadow-[0_18px_40px_-28px_rgba(20,33,43,.6)]">
        <div className="flex h-full w-full transition-transform duration-300 ease-out" style={{ transform: `translateX(-${i * 100}%)` }}>
          {photos.map((p, idx) => (
            <div key={idx} className="h-full w-full shrink-0 overflow-hidden">
              <Photo src={p.url} alt={p.caption || l.title} seed={l.id + idx} type={l.property_type} className="img-zoom h-full w-full" />
            </div>
          ))}
        </div>
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-black/45 to-transparent" />
        {fav
          ? <span className="absolute left-3 top-3 flex items-center gap-1 rounded-full bg-white/95 py-1 pl-1.5 pr-2.5 text-[11.5px] font-bold text-ink shadow-sm backdrop-blur">
              <span className="grid h-5 w-5 place-items-center rounded-full bg-gradient-to-br from-[#e2c27f] to-[#b8935a] text-white"><Icon name="medal" size={13} strokeWidth={2} /></span>Guest favourite</span>
          : <span className="absolute left-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider text-ink backdrop-blur">{label(l.property_type)}</span>}
        <button aria-label={saved ? `Remove ${l.title} from saved` : `Save ${l.title}`} aria-pressed={saved}
          onClick={(e) => {
            e.preventDefault();
            setPopping(false);
            requestAnimationFrame(() => setPopping(true));
            toggle(l.id);
          }}
          onAnimationEnd={() => setPopping(false)}
          className={`absolute right-2.5 top-2.5 grid h-9 w-9 place-items-center rounded-full transition hover:scale-110 active:scale-95 ${popping ? "heart-pop" : ""}`}>
          <Heart filled={saved} />
        </button>
        {photos.length > 1 && (
          <>
            <button aria-label="Previous photo" onClick={(e) => step(e, -1)} className="absolute left-2 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-full bg-white/90 text-ink opacity-0 shadow transition hover:scale-105 hover:bg-white active:scale-95 group-hover:opacity-100">‹</button>
            <button aria-label="Next photo" onClick={(e) => step(e, 1)} className="absolute right-2 top-1/2 grid h-8 w-8 -translate-y-1/2 place-items-center rounded-full bg-white/90 text-ink opacity-0 shadow transition hover:scale-105 hover:bg-white active:scale-95 group-hover:opacity-100">›</button>
            <div className="pointer-events-none absolute inset-x-0 bottom-3 flex items-center justify-center gap-1.5">
              {photos.map((_, n) => {
                const dist = Math.abs(n - i);
                return (
                  <span key={n} className={`h-1.5 rounded-full bg-white transition-all duration-200 ${n === i ? "w-4 opacity-100" : dist === 1 ? "w-1.5 opacity-75" : "w-1 opacity-50"}`} />
                );
              })}
            </div>
          </>
        )}
      </div>
      <div className="mt-3.5 flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h3 className="truncate text-[1.12rem] leading-snug">{l.title}</h3>
          <p className="mt-0.5 truncate text-sm text-ink-soft">{l.city}, {l.country}</p>
          <p className="truncate text-sm text-ink-soft">{label(l.property_type)} · {l.bedrooms} bedroom{l.bedrooms === 1 ? "" : "s"}</p>
        </div>
        <span className="shrink-0 text-sm">{l.rating_count > 0 ? <span className="flex items-center gap-1"><span className="text-[#d9a441]">★</span><b className="font-semibold">{l.rating_avg.toFixed(2)}</b><span className="text-ink-soft">({l.rating_count})</span></span> : <span className="rounded-full bg-[var(--color-gold)]/15 px-2 py-0.5 text-xs font-semibold text-[#8a6a35]">New</span>}</span>
      </div>
      {nights > 0
        ? <p className="mt-1.5 text-[0.95rem]"><span className="font-semibold underline decoration-line underline-offset-4">{money(l.base_price * nights + l.cleaning_fee, l.currency)}</span> <span className="text-ink-soft">for {nights} night{nights === 1 ? "" : "s"}</span>
            <span className="block text-xs text-ink-soft">{money(l.base_price, l.currency)} a night · cleaning included</span></p>
        : <p className="mt-1.5 text-[0.95rem]"><span className="font-semibold">{money(l.base_price, l.currency)}</span> <span className="text-ink-soft">night</span></p>}
    </Link>
  );
}
