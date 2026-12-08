"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Icon } from "./Icons";

export const CATEGORIES = [
  { key: "", label: "All stays", icon: "all" },
  { key: "villa", label: "Villas", icon: "villa" },
  { key: "resort_room", label: "Resorts", icon: "resort_room" },
  { key: "house", label: "Homes", icon: "house" },
  { key: "apartment", label: "Apartments", icon: "apartment" },
  { key: "cabin", label: "Cabins", icon: "cabin" },
  { key: "cottage", label: "Cottages", icon: "cottage" },
  { key: "guesthouse", label: "Heritage", icon: "guesthouse" },
  { key: "hotel_room", label: "Hotels", icon: "hotel_room" },
  { key: "unique_stay", label: "Unique", icon: "unique_stay" },
];

/** Icon tabs for kinds of stay. As links (home) or as a controlled filter (search results). */
export function CategoryStrip({ value, onChange, className = "" }: { value?: string; onChange?: (key: string) => void; className?: string }) {
  const row = useRef<HTMLDivElement>(null);
  const [edge, setEdge] = useState({ start: true, end: true });
  const measure = () => {
    const el = row.current;
    if (el) setEdge({ start: el.scrollLeft < 8, end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 8 });
  };
  useEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);
  const nudge = (d: number) => row.current?.scrollBy({ left: d * 280, behavior: "smooth" });
  const mask = (!edge.start && !edge.end)
    ? "linear-gradient(to right, transparent, black 32px, black calc(100% - 32px), transparent)"
    : !edge.start ? "linear-gradient(to right, transparent, black 32px)"
    : !edge.end ? "linear-gradient(to right, black calc(100% - 32px), transparent)"
    : undefined;
  return (
    <div className={`relative ${className}`}>
      <div ref={row} onScroll={measure} style={mask ? { maskImage: mask, WebkitMaskImage: mask } : undefined}
        className="no-scrollbar flex gap-1 overflow-x-auto sm:gap-3 xl:justify-between" role={onChange ? "tablist" : undefined} aria-label="Kind of stay">
        {CATEGORIES.map((c) => {
          const active = value === c.key;
          const cls = `group flex min-w-[4.6rem] shrink-0 flex-col items-center gap-1.5 border-b-2 px-2 pb-2.5 pt-1 text-xs font-semibold transition-all duration-200 sm:min-w-[5.2rem] ${active
            ? "border-ink text-ink" : "border-transparent text-ink-soft hover:border-line hover:text-ink"}`;
          const inner = (
            <>
              <span className={`grid h-12 w-12 place-items-center rounded-2xl transition-all duration-200 ${active
                ? "-translate-y-0.5 scale-105 bg-gradient-to-br from-[#14808a] to-[#083f45] text-white shadow-[0_12px_22px_-10px_var(--brand)]"
                : "bg-white text-[var(--brand)] shadow-[0_4px_12px_-6px_rgba(13,92,99,.18)] ring-1 ring-line/90 group-hover:-translate-y-0.5 group-hover:bg-[#f4fbfb] group-hover:ring-[var(--brand)]/35"}`}>
                <Icon name={c.icon} size={26} strokeWidth={1.65} />
              </span>
              <span className="whitespace-nowrap">{c.label}</span>
            </>
          );
          return onChange
            ? <button key={c.key || "all"} role="tab" aria-selected={active} onClick={() => onChange(c.key)} className={cls}>{inner}</button>
            : <Link key={c.key || "all"} href={c.key ? `/search?property_type=${c.key}` : "/search"} className={cls}>{inner}</Link>;
        })}
      </div>
      {!edge.start && (
        <button aria-label="Scroll kinds of stay left" onClick={() => nudge(-1)}
          className="absolute -left-1 top-3 hidden h-8 w-8 place-items-center rounded-full border border-line bg-white text-ink shadow-sm transition hover:scale-105 hover:shadow active:scale-95 md:grid xl:hidden">
          <Icon name="chevron_left" size={16} strokeWidth={2} />
        </button>
      )}
      {!edge.end && (
        <button aria-label="Scroll kinds of stay right" onClick={() => nudge(1)}
          className="absolute -right-1 top-3 hidden h-8 w-8 place-items-center rounded-full border border-line bg-white text-ink shadow-sm transition hover:scale-105 hover:shadow active:scale-95 md:grid xl:hidden">
          <Icon name="chevron_right" size={16} strokeWidth={2} />
        </button>
      )}
    </div>
  );
}
