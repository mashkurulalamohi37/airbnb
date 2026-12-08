"use client";
import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { monthYear } from "@/lib/format";
import type { Listing, ReviewCategory, ReviewPage } from "@/lib/types";
import { Icon } from "../Icons";
import { Modal } from "./Modal";

const CATS: [ReviewCategory, string][] = [["cleanliness", "Cleanliness"], ["accuracy", "Accuracy"], ["checkin", "Check-in"],
  ["communication", "Communication"], ["location", "Location"], ["value", "Value"]];
const MENTIONS: [string, RegExp][] = [["Spotless", /spotless|clean/i], ["Great host", /host/i], ["Views", /\bview/i],
  ["Easy check-in", /check-in/i], ["Comfy beds", /comfortable|\bbed\b/i], ["Location", /location|walking distance/i],
  ["Peaceful", /quiet|calm|slow week/i], ["Well equipped", /kitchen|amenities|everything/i], ["Fair price", /price|value/i],
  ["Family friendly", /kids|space/i], ["Thoughtful touches", /detail|welcome basket|touch/i]];

function Stars({ n, size = "text-sm" }: { n: number; size?: string }) {
  return <span className={`${size} tracking-tight text-[#d9a441]`} aria-label={`${n} out of 5`}>{"★".repeat(n)}<span className="text-line">{"★".repeat(5 - n)}</span></span>;
}

export function Reviews({ l }: { l: Listing }) {
  const [page, setPage] = useState<ReviewPage | null>(null);
  const [all, setAll] = useState(false);
  const [mention, setMention] = useState<string | null>(null);
  useEffect(() => { api<ReviewPage>("catalog", `/listings/${l.id}/reviews?limit=100`).then(setPage).catch(() => {}); }, [l.id]);
  const mentions = useMemo(() => !page ? [] : MENTIONS.map(([t, re]) => [t, re, page.items.filter((r) => re.test(r.body)).length] as const)
    .filter(([, , n]) => n > 0).sort((a, b) => b[2] - a[2]).slice(0, 7), [page]);
  if (!page || page.rating_count === 0) return null;
  const filtered = mention ? page.items.filter((r) => MENTIONS.find(([t]) => t === mention)![1].test(r.body)) : page.items;
  const total = Object.values(page.distribution ?? {}).reduce((s, n) => s + n, 0) || 1;
  const card = (r: ReviewPage["items"][number]) => (
    <article key={r.id} className="min-w-0">
      <div className="flex items-center gap-3">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-gradient-to-br from-[#14808a] to-[#0a3f47] font-semibold text-white">{r.author_name.slice(0, 1)}</span>
        <div className="min-w-0"><p className="font-semibold">{r.author_name}</p><p className="truncate text-xs text-ink-soft">{r.author_location || "Verified guest"}</p></div>
      </div>
      <p className="mt-2.5 flex items-center gap-1.5 text-xs text-ink-soft"><Stars n={r.rating} size="text-xs" /> · <b className="font-semibold text-ink">{r.stayed_on ? monthYear(r.stayed_on) : "Recent stay"}</b>{r.source === "guest" && <> · Stayed with XactNest</>}</p>
      <p className="mt-2 leading-relaxed text-ink/85">{r.body}</p>
    </article>
  );
  const cats = CATS.filter(([k]) => page.categories?.[k] != null);
  return (
    <section id="reviews" className="scroll-mt-24 border-t border-line pt-10">
      <h2 className="flex items-center gap-2 text-2xl sm:text-[1.7rem]"><span className="text-[#d9a441]">★</span> {page.rating_avg.toFixed(2)} · {page.rating_count} reviews</h2>
      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,210px)_1fr]">
        <div className="min-w-0">
          <p className="text-sm font-semibold">Overall rating</p>
          <div className="mt-2 space-y-1">{[5, 4, 3, 2, 1].map((n) => {
            const c = page.distribution?.[String(n)] ?? 0;
            return <div key={n} className="flex items-center gap-2 text-xs text-ink-soft"><span className="w-2">{n}</span>
              <span className="h-1 flex-1 overflow-hidden rounded-full bg-line"><span className="block h-full rounded-full bg-ink" style={{ width: `${(c / total) * 100}%` }} /></span></div>;
          })}</div>
        </div>
        {cats.length > 0 && (
          <div className="no-scrollbar -mx-5 flex overflow-x-auto px-5 lg:mx-0 lg:px-0">
            {cats.map(([k, t]) => (
              <div key={k} className="flex min-w-[8.5rem] flex-1 flex-col justify-between border-line pr-4 lg:border-l lg:pl-5">
                <div><p className="text-sm font-semibold">{t}</p><p className="mt-0.5 text-lg font-semibold">{page.categories[k]!.toFixed(1)}</p></div>
                <Icon name={k} size={30} className="mt-5 text-ink/80" strokeWidth={1.4} />
              </div>
            ))}
          </div>
        )}
      </div>
      {mentions.length > 0 && (
        <div className="mt-9">
          <p className="text-sm font-semibold">Guests mention</p>
          <div className="mt-3 flex flex-wrap gap-2">{mentions.map(([t, , n]) => (
            <button key={t} aria-pressed={mention === t} onClick={() => setMention(mention === t ? null : t)}
              className={`rounded-full border px-4 py-2 text-sm transition ${mention === t ? "border-[var(--brand)] bg-[var(--brand)] text-white" : "border-line bg-white hover:border-ink-soft"}`}>
              {t} <span className={mention === t ? "text-white/75" : "text-ink-soft"}>{n}</span></button>))}
          </div>
        </div>
      )}
      <div className="mt-9 grid gap-x-12 gap-y-9 sm:grid-cols-2">{filtered.slice(0, 6).map(card)}</div>
      {filtered.length > 6 && <button onClick={() => setAll(true)} className="btn btn-ghost mt-9 !rounded-xl !px-6 font-semibold">Show all {filtered.length} reviews</button>}
      {all && (
        <Modal wide title={`★ ${page.rating_avg.toFixed(2)} · ${page.rating_count} reviews${mention ? ` mentioning “${mention}”` : ""}`} onClose={() => setAll(false)}>
          <div className="grid gap-x-12 gap-y-9 sm:grid-cols-2">{filtered.map(card)}</div>
        </Modal>
      )}
    </section>
  );
}
