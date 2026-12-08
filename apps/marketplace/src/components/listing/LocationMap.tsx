import type { Listing } from "@/lib/types";
import { Icon } from "../Icons";

/** "Where you'll be": an OpenStreetMap view of the area. The exact address comes after booking. */
export function LocationMap({ l }: { l: Listing }) {
  if (l.lat == null || l.lng == null) return null;
  const d = 0.045;
  const bbox = [l.lng - d * 1.6, l.lat - d, l.lng + d * 1.6, l.lat + d].map((n) => n.toFixed(4)).join(",");
  return (
    <section id="location" className="scroll-mt-24 border-t border-line pt-10">
      <h2 className="text-2xl sm:text-[1.7rem]">Where you&apos;ll be</h2>
      <p className="mt-2 text-ink-soft">{l.city}, {l.country}</p>
      <div className="relative mt-5 h-[22rem] overflow-hidden rounded-[1.4rem] border border-line bg-[#e8efe9] sm:h-[28rem]">
        <div className="absolute inset-0 grid place-items-center text-sm text-ink-soft">Loading map…</div>
        <iframe title={`Map of the area around ${l.title}`} loading="lazy" className="relative h-full w-full"
          src={`https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik`} />
        <span className="pointer-events-none absolute left-1/2 top-1/2 grid h-16 w-16 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-[var(--brand)]/20">
          <span className="grid h-11 w-11 place-items-center rounded-full bg-gradient-to-br from-[#14808a] to-[#0a3f47] text-white shadow-lg ring-4 ring-white"><Icon name="house" size={20} strokeWidth={2} /></span>
        </span>
      </div>
      <p className="mt-3 flex items-center justify-between gap-4 text-sm text-ink-soft">
        <span>Exact location is shared once your booking is confirmed.</span>
        <a className="shrink-0 font-semibold text-ink underline underline-offset-4" target="_blank" rel="noreferrer"
          href={`https://www.openstreetmap.org/?mlat=${l.lat}&mlon=${l.lng}#map=13/${l.lat}/${l.lng}`}>Open larger map</a>
      </p>
    </section>
  );
}
