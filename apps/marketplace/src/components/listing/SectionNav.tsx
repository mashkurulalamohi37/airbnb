"use client";
import { useEffect, useState } from "react";
import { money } from "@/lib/format";
import type { Listing } from "@/lib/types";

const LINKS = [["photos", "Photos"], ["amenities", "Amenities"], ["reviews", "Reviews"], ["location", "Location"], ["host", "Host"]];

/** Appears once the photos scroll away: jump links, and price with Reserve when the booking card is out of view. */
export function SectionNav({ l }: { l: Listing }) {
  const [show, setShow] = useState(false);
  const [bookVisible, setBookVisible] = useState(true);
  const [active, setActive] = useState("photos");
  useEffect(() => {
    const photos = document.getElementById("photos");
    const book = document.getElementById("book");
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (e.target === photos) setShow(!e.isIntersecting && e.boundingClientRect.top < 0);
      if (e.target === book) setBookVisible(e.isIntersecting);
    }));
    if (photos) io.observe(photos);
    if (book) io.observe(book);
    const onScroll = () => {
      let cur = "photos";
      for (const [id] of LINKS) { const el = document.getElementById(id); if (el && el.getBoundingClientRect().top < 140) cur = id; }
      setActive(cur);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => { io.disconnect(); window.removeEventListener("scroll", onScroll); };
  }, []);
  return (
    <div aria-hidden={!show} className={`fixed inset-x-0 top-0 z-50 border-b border-line bg-white/95 backdrop-blur-xl transition duration-200 ${show ? "translate-y-0 opacity-100" : "pointer-events-none -translate-y-full opacity-0"}`}>
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-6 px-5">
        <nav aria-label="Sections" className="no-scrollbar flex h-full gap-6 overflow-x-auto text-sm font-semibold sm:gap-8">
          {LINKS.map(([id, t]) => (
            <a key={id} href={`#${id}`} tabIndex={show ? 0 : -1}
              className={`flex h-full shrink-0 items-center border-b-[3px] transition ${active === id ? "border-ink text-ink" : "border-transparent text-ink-soft hover:text-ink"}`}>{t}</a>
          ))}
        </nav>
        <div className={`hidden shrink-0 items-center gap-5 transition lg:flex ${bookVisible ? "invisible opacity-0" : "opacity-100"}`}>
          <div className="text-right text-sm leading-tight">
            <p><b className="text-base">{money(l.base_price, l.currency)}</b> <span className="text-ink-soft">night</span></p>
            {l.rating_count > 0 && <p className="text-xs text-ink-soft"><span className="text-[#d9a441]">★</span> {l.rating_avg.toFixed(2)} · {l.rating_count} reviews</p>}
          </div>
          <a href="#book" tabIndex={show ? 0 : -1} className="btn btn-primary !px-8">Reserve</a>
        </div>
      </div>
    </div>
  );
}
