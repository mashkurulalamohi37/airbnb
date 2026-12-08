"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { Listing } from "@/lib/types";
import { Icon } from "./Icons";
import { ListingCard } from "./ListingCard";

/** A titled, swipeable row of stays with arrow buttons on larger screens. */
export function StayRow({ title, note, href, items }: { title: string; note?: string; href: string; items: Listing[] }) {
  const row = useRef<HTMLDivElement>(null);
  const [edge, setEdge] = useState({ start: true, end: false });
  const measure = () => {
    const el = row.current;
    if (el) setEdge({ start: el.scrollLeft < 8, end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 8 });
  };
  useEffect(measure, [items.length]);
  if (!items.length) return null;
  const go = (d: number) => row.current?.scrollBy({ left: d * row.current.clientWidth * 0.85, behavior: "smooth" });
  const arrow = "grid h-9 w-9 place-items-center rounded-full border border-line bg-white text-ink shadow-sm transition hover:scale-105 hover:shadow active:scale-95 disabled:opacity-35 disabled:shadow-none disabled:hover:scale-100";
  const mask = (!edge.start && !edge.end)
    ? "linear-gradient(to right, transparent, black 28px, black calc(100% - 28px), transparent)"
    : !edge.start ? "linear-gradient(to right, transparent, black 28px)"
    : !edge.end ? "linear-gradient(to right, black calc(100% - 28px), transparent)"
    : undefined;
  return (
    <section className="pt-10 sm:pt-12">
      <div className="flex items-end justify-between gap-4">
        <Link href={href} className="group min-w-0">
          <h2 className="flex items-center gap-1.5 text-2xl sm:text-[1.9rem]">{title}
            <Icon name="chevron_right" size={20} strokeWidth={2} className="transition group-hover:translate-x-1" /></h2>
          {note && <p className="mt-1 text-sm text-ink-soft">{note}</p>}
        </Link>
        <div className="hidden shrink-0 gap-2 sm:flex">
          <button aria-label={`Previous ${title}`} className={arrow} disabled={edge.start} onClick={() => go(-1)}><Icon name="chevron_left" size={16} strokeWidth={2} /></button>
          <button aria-label={`More ${title}`} className={arrow} disabled={edge.end} onClick={() => go(1)}><Icon name="chevron_right" size={16} strokeWidth={2} /></button>
        </div>
      </div>
      <div ref={row} onScroll={measure} style={mask ? { maskImage: mask, WebkitMaskImage: mask } : undefined}
        className="no-scrollbar -mx-5 mt-5 flex snap-x snap-mandatory gap-5 overflow-x-auto scroll-px-5 px-5 pb-2">
        {items.map((l, idx) => (
          <div key={l.id} className="w-[78%] shrink-0 snap-start sm:w-[calc((100%-1.25rem)/2)] md:w-[calc((100%-2.5rem)/3)] lg:w-[calc((100%-3.75rem)/4)]">
            <ListingCard l={l} delay={Math.min(idx, 5) * 40} />
          </div>
        ))}
      </div>
    </section>
  );
}
