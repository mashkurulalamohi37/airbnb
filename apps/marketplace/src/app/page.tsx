"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { SearchBar } from "@/components/SearchBar";
import { CategoryStrip } from "@/components/CategoryStrip";
import { ListingCardSkeleton } from "@/components/ListingCard";
import { Reveal } from "@/components/Reveal";
import { StayRow } from "@/components/StayRow";
import { Photo } from "@/components/Photo";
import { api } from "@/lib/api";
import { money, monthYear } from "@/lib/format";
import { isFavourite } from "@/lib/saved";
import type { Listing, Review, ReviewPage, SearchPage } from "@/lib/types";

const DESTINATIONS = [
  { city: "Bali", country: "Indonesia", img: "/photos/dest-bali.jpg", alt: "/photos/villa-2.jpg" },
  { city: "Oia", label: "Santorini", country: "Greece", img: "/photos/dest-santorini.jpg", alt: "/photos/santorini-1.jpg" },
  { city: "Kyoto", country: "Japan", img: "/photos/dest-kyoto.jpg", alt: "/photos/ryokan-1.jpg" },
  { city: "Marrakech", country: "Morocco", img: "/photos/dest-marrakech.jpg", alt: "/photos/riad-1.jpg" },
  { city: "Lisbon", country: "Portugal", img: "/photos/dest-lisbon.jpg", alt: "/photos/courtyard-1.jpg" },
  { city: "Baa Atoll", label: "Maldives", country: "Maldives", img: "/photos/dest-maldives.jpg", alt: "/photos/overwater-1.jpg" },
  { city: "Zermatt", label: "Swiss Alps", country: "Switzerland", img: "/photos/dest-alps.jpg", alt: "/photos/chalet-1.jpg" },
  { city: "Bergen", country: "Norway", img: "/photos/dest-bergen.jpg", alt: "/photos/cabin-1.jpg" },
  { city: "Cox's Bazar", country: "Bangladesh", img: "/photos/dest-coxs-bazar.jpg", alt: "/photos/beachhouse-1.jpg" },
  { city: "Dubai", country: "UAE", img: "/photos/dest-dubai.jpg", alt: "/photos/penthouse-1.jpg" },
];

const COLLECTIONS = [
  { title: "Pool villas", note: "Private water, long afternoons", img: "/photos/villa-1.jpg", href: "/search?property_type=villa" },
  { title: "Cabins & chalets", note: "Fireplaces, fjords and fresh snow", img: "/photos/chalet-1.jpg", alt: "/photos/cabin-1.jpg", href: "/search?property_type=cabin" },
  { title: "Heritage hotels", note: "Riads, ryokans and courtyards", img: "/photos/riad-1.jpg", alt: "/photos/courtyard-1.jpg", href: "/search?property_type=guesthouse" },
  { title: "Unique stays", note: "Treehouses, domes and more", img: "/photos/treehouse-1.jpg", alt: "/photos/suite-1.jpg", href: "/search?property_type=unique_stay" },
];

const PROMISES = [
  ["M4 12h16M12 4v16", "The price is the price", "Cleaning, service fee and taxes are in the total before you pay. No surprises at checkout."],
  ["M4 6h16v10H8l-4 4z", "Hosts who answer", "Every confirmed stay opens a direct conversation with the people who run the place."],
  ["M5 12l4 4L19 6", "Fair cancellations", "Each stay shows its policy in plain words, and refunds go straight back to your card."],
];

function Stars({ n }: { n: number }) {
  return <span className="text-[#d9a441]" aria-label={`${n} out of 5`}>{"★★★★★".slice(0, n)}<span className="text-line">{"★★★★★".slice(n)}</span></span>;
}

export default function Home() {
  const [all, setAll] = useState<Listing[]>([]);
  const [quotes, setQuotes] = useState<(Review & { listing: Listing })[]>([]);
  useEffect(() => {
    api<SearchPage>("catalog", "/listings?page_size=100&sort=rating").then(async (p) => {
      setAll(p.items);
      const top = p.items.filter((l) => l.rating_count > 0).slice(0, 6);
      const pages = await Promise.all(top.map((l) => api<ReviewPage>("catalog", `/listings/${l.id}/reviews?limit=3`).catch(() => null)));
      const picked = pages.flatMap((pg, i) => (pg?.items ?? []).filter((r) => r.rating === 5 && r.body.length > 70).slice(0, 1).map((r) => ({ ...r, listing: top[i] })));
      setQuotes(picked.slice(0, 3));
    }).catch(() => {});
  }, []);
  const stats = useMemo(() => {
    const reviews = all.reduce((s, l) => s + l.rating_count, 0);
    const avg = reviews ? all.reduce((s, l) => s + l.rating_avg * l.rating_count, 0) / reviews : 0;
    return { stays: all.length, countries: new Set(all.map((l) => l.country)).size, hosts: new Set(all.map((l) => l.host_slug)).size, reviews, avg };
  }, [all]);
  const featured = all.find((l) => l.property_type === "villa") ?? all[0];
  const perCity = (city: string) => all.filter((l) => l.city === city).length;
  const has = (l: Listing, ...a: string[]) => a.some((x) => l.amenities.includes(x));
  const rows = [
    { title: "Guest favourites", note: "The most loved stays on XactNest, by rating and reviews", href: "/search?sort=rating",
      items: all.filter(isFavourite) },
    { title: "Popular stays in Bangladesh", note: "Sea breeze in Cox's Bazar, tea hills in Sreemangal, skyline in Dhaka", href: "/search?q=Bangladesh",
      items: all.filter((l) => l.country === "Bangladesh") },
    { title: "Beach & island escapes", note: "Sea views, private pools and sand a few steps away", href: "/search?amenities=sea_view",
      items: all.filter((l) => has(l, "sea_view", "beach_access")) },
    { title: "Mountains, lakes & fjords", note: "Fireplaces, saunas and fresh air", href: "/search?property_type=cabin",
      items: all.filter((l) => has(l, "mountain_view", "lake_access", "ski_in_out", "fireplace")) },
    { title: "City & culture", note: "Courtyards, townhouses and skyline lofts", href: "/search?amenities=city_view",
      items: all.filter((l) => has(l, "city_view") || ["guesthouse", "hotel_room"].includes(l.property_type)) },
  ];

  return (
    <>
      {/* Hero */}
      <section className="relative isolate z-30 flex min-h-[82vh] items-center lg:min-h-[84vh]">
        <div className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <img src="/photos/hero-sky.jpg" alt="" className="hero-pan absolute inset-0 -z-10 h-full w-full object-cover" />
          <div className="absolute inset-0 -z-10 bg-[linear-gradient(115deg,rgba(6,38,44,.84)_0%,rgba(8,63,69,.56)_46%,rgba(13,92,99,.24)_76%,rgba(6,34,38,.78)_100%)]" />
          <div className="absolute inset-0 -z-10 bg-[linear-gradient(180deg,rgba(5,32,37,.62)_0%,transparent_28%,transparent_64%,rgba(5,34,38,.86)_100%)]" />
          <div className="absolute inset-0 -z-10 bg-[#083f45]/25 sm:hidden" />
          <div className="ambient-float absolute -left-32 -top-32 -z-10 h-[34rem] w-[34rem] rounded-full bg-[#19959f]/25 blur-3xl" />
          <div className="ambient-float absolute -bottom-24 right-8 -z-10 h-[26rem] w-[26rem] rounded-full bg-[#e0b86a]/15 blur-3xl" style={{ animationDelay: "-6s" }} />
          <div className="absolute inset-x-0 bottom-0 -z-10 h-28 bg-gradient-to-t from-[#05262b]/65 to-transparent" />
        </div>
        <div className="mx-auto grid w-full max-w-7xl items-end gap-10 px-5 pb-16 pt-28 sm:pb-20 sm:pt-32 lg:grid-cols-[1fr_320px]">
          <div>
            <p className="fade-up inline-flex items-center gap-2 rounded-full border border-white/25 bg-[#063237]/60 px-3.5 py-1.5 text-xs font-semibold uppercase tracking-[.2em] text-white shadow-sm backdrop-blur-md">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#f0d49c]" /> Hand-picked homes, villas &amp; hotels
            </p>
            <h1 className="fade-up mt-5 max-w-3xl text-[2.9rem] leading-[1.02] text-white sm:text-7xl lg:text-[5.25rem]" style={{ animationDelay: ".08s", textShadow: "0 4px 30px rgba(4,28,32,.6)" }}>
              Stay somewhere <em className="shimmer-gold">worth</em> the journey.
            </h1>
            <p className="fade-up mt-5 max-w-xl text-lg text-white/90" style={{ animationDelay: ".16s", textShadow: "0 2px 14px rgba(4,28,32,.65)" }}>
              Beach houses, mountain chalets and boutique hotels run by people who care. Every fee shown up front.
            </p>
            <div id="hero-search" className="fade-up relative z-30 mt-8 max-w-5xl" style={{ animationDelay: ".24s" }}><SearchBar variant="glass" /></div>
            {stats.stays > 0 && (
              <div className="fade-up mt-7 flex flex-wrap items-center gap-x-8 gap-y-3 text-sm text-white/85" style={{ animationDelay: ".32s" }}>
                <span className="flex items-center gap-3">
                  <span className="flex -space-x-2">{["#14808a", "#c8553d", "#b8935a", "#5d7b4b"].map((c, i) => (
                    <span key={c} className="grid h-8 w-8 place-items-center rounded-full text-[11px] font-bold text-white ring-2 ring-white/80" style={{ background: c }}>{"HMPA"[i]}</span>))}
                  </span>
                  <span><b className="text-white">★ {stats.avg.toFixed(2)}</b> from {stats.reviews} guest reviews</span>
                </span>
                <span><b className="text-white">{stats.stays}</b> stays in <b className="text-white">{stats.countries}</b> countries</span>
                <span><b className="text-white">{stats.hosts}</b> trusted host companies</span>
              </div>
            )}
          </div>
          {featured && (
            <Link href={`/listings/${featured.id}`} className="fade-up glass group hidden overflow-hidden rounded-[1.6rem] border-white/50 p-2.5 shadow-[0_28px_60px_-20px_rgba(4,28,32,.7)] transition duration-500 hover:-translate-y-1.5 hover:shadow-[0_36px_72px_-20px_rgba(4,28,32,.85)] lg:block" style={{ animationDelay: ".4s" }}>
              <div className="relative aspect-[4/3] overflow-hidden rounded-[1.2rem]">
                <Photo src={featured.photos[0]?.url} alt={featured.title} seed={featured.id} className="img-zoom h-full w-full" eager />
                <span className="absolute left-3 top-3 inline-flex items-center gap-1.5 rounded-full bg-white/95 px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider text-ink shadow-sm">
                  <span className="h-1.5 w-1.5 rounded-full bg-[var(--color-sea)]" /> Stay of the week
                </span>
              </div>
              <div className="px-2 pb-1 pt-3">
                <p className="truncate text-lg text-ink" style={{ fontFamily: "var(--font-display)" }}>{featured.title}</p>
                <p className="flex items-center justify-between text-sm text-ink-soft">
                  <span>{featured.city}, {featured.country}</span>
                  <span><span className="text-[#d9a441]">★</span> {featured.rating_avg.toFixed(2)}</span>
                </p>
                <p className="mt-1 flex items-center justify-between text-sm">
                  <span><b>{money(featured.base_price, featured.currency)}</b> <span className="text-ink-soft">night</span></span>
                  <span className="text-xs font-semibold text-[var(--color-sea)] transition group-hover:translate-x-0.5">View stay →</span>
                </p>
              </div>
            </Link>
          )}
        </div>
      </section>

      {/* Kinds of stay + curated rows */}
      <section className="mx-auto max-w-7xl px-5 pt-8">
        <CategoryStrip />
        {all.length === 0 && <div className="mt-12 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">{Array.from({ length: 4 }).map((_, i) =>
          <ListingCardSkeleton key={i} />)}</div>}
        {rows.map((r) => <Reveal key={r.title}><StayRow {...r} /></Reveal>)}
        {all.length > 0 && (
          <Reveal>
            <div className="mt-12 flex flex-col items-center gap-3 rounded-[1.4rem] border border-line bg-white/80 px-6 py-8 text-center shadow-[0_14px_30px_-24px_rgba(20,33,43,.25)] sm:flex-row sm:justify-between sm:text-left">
              <div><p className="text-xl" style={{ fontFamily: "var(--font-display)" }}>Still looking? There are {all.length} stays to explore.</p>
                <p className="text-sm text-ink-soft">Filter by dates, price, amenities and kind of place.</p></div>
              <Link href="/search" className="btn btn-primary shrink-0">Browse all stays</Link>
            </div>
          </Reveal>
        )}
      </section>

      {/* Destinations */}
      <Reveal>
        <section className="mx-auto max-w-7xl px-5 pt-20">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div><p className="eyebrow">Trending destinations</p><h2 className="mt-2 text-3xl sm:text-4xl">Where guests are heading this season</h2></div>
          <Link href="/search" className="text-sm font-semibold underline underline-offset-4">See all stays</Link>
        </div>
        <div className="no-scrollbar -mx-5 mt-8 flex snap-x gap-4 overflow-x-auto px-5 pb-6">
          {DESTINATIONS.map((d) => (
            <Link key={d.city} href={`/search?city=${encodeURIComponent(d.city)}`}
              className="group relative block aspect-[3/4] w-56 shrink-0 snap-start overflow-hidden rounded-[1.4rem] shadow-soft sm:w-60">
              <Photo src={d.img} fallback={d.alt} alt={d.label ?? d.city} seed={d.city} className="img-zoom absolute inset-0 h-full w-full" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/5 to-transparent" />
              <div className="absolute inset-x-0 bottom-0 p-4 text-white">
                <p className="text-xs uppercase tracking-[.18em] text-white/70">{d.country}</p>
                <h3 className="text-2xl">{d.label ?? d.city}</h3>
                {perCity(d.city) > 0 && <p className="mt-1 text-xs text-white/80">{perCity(d.city)} {perCity(d.city) === 1 ? "stay" : "stays"}</p>}
              </div>
            </Link>
          ))}
        </div>
      </section>
      </Reveal>

      <Reveal>
      <div className="mx-auto max-w-7xl px-5">
        {/* Collections */}
        <section className="pt-14">
          <p className="eyebrow">Collections</p>
          <h2 className="mt-2 text-3xl sm:text-4xl">Find your kind of escape</h2>
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {COLLECTIONS.map((c) => (
              <Link key={c.title} href={c.href} className="group relative block aspect-[4/5] overflow-hidden rounded-[1.4rem] shadow-soft">
                <Photo src={c.img} fallback={c.alt} alt="" seed={c.title} className="img-zoom absolute inset-0 h-full w-full" />
                <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/5 to-transparent" />
                <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 p-5 text-white">
                  <div><h3 className="text-2xl">{c.title}</h3><p className="text-sm text-white/80">{c.note}</p></div>
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-white/20 backdrop-blur transition group-hover:bg-white group-hover:text-ink">→</span>
                </div>
              </Link>
            ))}
          </div>
        </section>
      </div>
      </Reveal>

      {/* Testimonials */}
      {quotes.length > 0 && (
        <Reveal>
        <section className="relative isolate mt-24 overflow-hidden bg-[#f3ede2] py-20">
          <div className="absolute -right-24 top-0 -z-10 h-80 w-80 rounded-full bg-[#14808a]/10 blur-3xl" />
          <div className="mx-auto max-w-7xl px-5">
            <p className="eyebrow">Guest stories</p>
            <div className="mt-2 flex flex-wrap items-end justify-between gap-4">
              <h2 className="text-3xl sm:text-4xl">Loved by {stats.reviews}+ travellers</h2>
              <p className="text-ink-soft"><span className="text-xl text-[#d9a441]">★★★★★</span> <b className="text-ink">{stats.avg.toFixed(2)}</b> average rating</p>
            </div>
            <div className="mt-10 grid gap-6 md:grid-cols-3">
              {quotes.map((q) => (
                <Link key={q.id} href={`/listings/${q.listing.id}`} className="card group flex min-w-0 flex-col p-6 sm:p-7 shadow-soft transition hover:-translate-y-1">
                  <Stars n={q.rating} />
                  <p className="mt-4 flex-1 text-[1.15rem] leading-relaxed text-ink" style={{ fontFamily: "var(--font-display)" }}>“{q.body}”</p>
                  <div className="mt-6 flex items-center gap-3 border-t border-line pt-5">
                    <div className="h-12 w-12 overflow-hidden rounded-xl"><Photo src={q.listing.photos[0]?.url} alt="" seed={q.listing.id} className="h-full w-full" /></div>
                    <div className="min-w-0 text-sm">
                      <p className="font-semibold">{q.author_name}{q.author_location && <span className="font-normal text-ink-soft"> · {q.author_location}</span>}</p>
                      <p className="truncate text-ink-soft">Stayed at {q.listing.title}{q.stayed_on && `, ${monthYear(q.stayed_on)}`}</p>
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </section>
        </Reveal>
      )}

      {/* Promise */}
      <Reveal>
      <section className="mx-auto mt-20 grid max-w-7xl gap-6 px-5 sm:grid-cols-3">
        {PROMISES.map(([icon, t, d]) => (
          <div key={t} className="rounded-[1.4rem] border border-line bg-white/80 p-7 transition duration-300 hover:-translate-y-1 hover:shadow-soft">
            <span className="grid h-11 w-11 place-items-center rounded-2xl bg-gradient-to-br from-[#14808a] to-[#0a3f47] text-white shadow-[0_10px_20px_-10px_#0d5c63]">
              <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden><path d={icon} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </span>
            <h3 className="mt-5 text-xl">{t}</h3><p className="mt-2 text-ink-soft">{d}</p>
          </div>
        ))}
      </section>
      </Reveal>

      {/* Host CTA */}
      <Reveal>
      <section className="relative isolate mx-auto mt-24 max-w-7xl overflow-hidden sm:rounded-[2rem]">
        <img src="/photos/hero-2.jpg" alt="" className="absolute inset-0 -z-10 h-full w-full object-cover" />
        <div className="absolute inset-0 -z-10 bg-gradient-to-r from-[rgba(6,24,30,.92)] via-[rgba(6,24,30,.6)] to-transparent" />
        <div className="grid gap-10 px-6 py-16 text-white sm:px-14 sm:py-20 lg:grid-cols-[1.2fr_1fr]">
          <div className="max-w-xl">
            <p className="eyebrow !text-[#f3dfb8]">For hosts, hotels &amp; agencies</p>
            <h2 className="mt-3 text-3xl sm:text-5xl">Run your rooms. Get your own booking site.</h2>
            <p className="mt-4 text-white/85">Calendar, pricing, reservations, team and payouts in one workspace, plus a branded site that takes bookings in your colours.</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <a href="http://localhost:9000" className="btn bg-white text-ink hover:bg-[#fff8ea]">Open the host workspace</a>
              <Link href="/s/sunrise-resorts" className="btn border border-white/30 text-white hover:bg-white/10">See a branded site</Link>
            </div>
          </div>
          <div className="grid max-w-md grid-cols-2 gap-3 self-end lg:ml-auto">
            {[["14 days", "free trial on every plan"], ["$29", "a month to start"], ["5 min", "to publish a stay"], ["24/7", "guest messaging"]].map(([k, v]) => (
              <div key={v} className="rounded-2xl border border-white/15 bg-white/10 p-5 backdrop-blur">
                <p className="text-3xl" style={{ fontFamily: "var(--font-display)" }}>{k}</p><p className="mt-1 text-sm text-white/75">{v}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
      </Reveal>
    </>
  );
}
