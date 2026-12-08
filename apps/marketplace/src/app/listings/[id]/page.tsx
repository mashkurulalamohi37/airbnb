"use client";
import { Suspense, use, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { addDays, isoDay, label, money, niceDate } from "@/lib/format";
import { isFavourite, useSaved } from "@/lib/saved";
import type { Booking, Listing, Quote, ReviewPage } from "@/lib/types";
import { Photo } from "@/components/Photo";
import { Icon } from "@/components/Icons";
import { Amenities } from "@/components/listing/Amenities";
import { HostCard } from "@/components/listing/HostCard";
import { LocationMap } from "@/components/listing/LocationMap";
import { Reviews } from "@/components/listing/Reviews";
import { SectionNav } from "@/components/listing/SectionNav";

const POLICY_TEXT: Record<string, string> = {
  flexible: "Full refund up to 1 day before arrival, then 50% of the stay.",
  moderate: "Full refund up to 5 days before arrival, then 50% of the stay.",
  strict: "Full refund up to 14 days before arrival, 50% up to 7 days, then non-refundable.",
};

function BookingPanel({ l }: { l: Listing }) {
  const params = useSearchParams();
  const router = useRouter();
  const { user } = useAuth();
  const today = isoDay(new Date());
  const [checkIn, setCheckIn] = useState(params.get("check_in") ?? isoDay(addDays(new Date(), 14)));
  const [checkOut, setCheckOut] = useState(params.get("check_out") ?? isoDay(addDays(new Date(), 17)));
  const [guests, setGuests] = useState(Number(params.get("guests") ?? 2));
  const [quote, setQuote] = useState<Quote | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [unavailable, setUnavailable] = useState<Set<string>>(new Set());

  useEffect(() => {
    api<{ unavailable: string[] }>("booking", `/listings/${l.id}/availability`).then((a) => setUnavailable(new Set(a.unavailable))).catch(() => {});
  }, [l.id]);

  useEffect(() => {
    setError(""); setQuote(null);
    if (!checkIn || !checkOut || checkOut <= checkIn) return;
    const t = setTimeout(() => {
      api<Quote>("booking", "/quotes", { method: "POST", json: { listing_id: l.id, check_in: checkIn, check_out: checkOut, guests } })
        .then(setQuote).catch((e: ApiError) => setError(e.message));
    }, 250);
    return () => clearTimeout(t);
  }, [l.id, checkIn, checkOut, guests]);

  async function reserve() {
    if (!user) { router.push(`/login?next=${encodeURIComponent(`/listings/${l.id}?check_in=${checkIn}&check_out=${checkOut}&guests=${guests}`)}`); return; }
    setBusy(true); setError("");
    try {
      const b = await api<Booking>("booking", "/bookings", { method: "POST", json: { listing_id: l.id, check_in: checkIn, check_out: checkOut, guests } });
      router.push(`/checkout/${b.id}`);
    } catch (e) { setError((e as Error).message); setBusy(false); }
  }

  const nextBusy = [...unavailable].filter((d) => d >= today).sort().slice(0, 4);

  return (
    <aside id="book" className="card shadow-soft sticky top-24 scroll-mt-24 rounded-[1.4rem] p-6">
      <div className="flex items-end justify-between gap-3">
        <p className="text-2xl font-semibold">{money(l.base_price, l.currency)} <span className="text-base font-normal text-ink-soft">/ night</span></p>
        {l.rating_count > 0 && <a href="#reviews" className="pb-1 text-sm text-ink-soft"><span className="text-[#d9a441]">★</span> <b className="text-ink">{l.rating_avg.toFixed(2)}</b> · <span className="underline">{l.rating_count} reviews</span></a>}
      </div>
      <div className="mt-4 grid grid-cols-2 gap-2">
        <div><label className="label" htmlFor="bci">Arrive</label><input id="bci" className="field" type="date" min={today} value={checkIn} onChange={(e) => setCheckIn(e.target.value)} /></div>
        <div><label className="label" htmlFor="bco">Leave</label><input id="bco" className="field" type="date" min={checkIn} value={checkOut} onChange={(e) => setCheckOut(e.target.value)} /></div>
        <div className="col-span-2"><label className="label" htmlFor="bg">Guests (max {l.max_guests})</label>
          <input id="bg" className="field" type="number" min={1} max={l.max_guests} value={guests} onChange={(e) => setGuests(Number(e.target.value))} /></div>
      </div>
      {nextBusy.length > 0 && <p className="mt-2 text-xs text-ink-soft">Already booked: {nextBusy.map(niceDate).join(", ")}{unavailable.size > 4 ? "…" : ""}</p>}
      {error && <p className="mt-3 rounded-lg bg-rose-50 p-3 text-sm text-rose-900" role="alert">{error}</p>}
      {quote && (
        <div className="mt-4 space-y-1.5 text-sm" aria-live="polite">
          <p className="mb-2 flex items-center gap-2 rounded-xl bg-[var(--brand)]/[.07] px-3 py-2 text-xs font-semibold text-[var(--brand)]"><Icon name="check" size={15} strokeWidth={2.4} />Prices include all fees</p>
          <Row k={`${quote.nights} nights`} v={money(quote.subtotal, quote.currency)} />
          {quote.discount > 0 && <Row k={quote.notes.join(", ")} v={`−${money(quote.discount, quote.currency)}`} />}
          {quote.cleaning_fee > 0 && <Row k="Cleaning" v={money(quote.cleaning_fee, quote.currency)} />}
          <Row k="XactNest service fee" v={money(quote.service_fee, quote.currency)} />
          <Row k="Taxes" v={money(quote.taxes, quote.currency)} />
          <div className="border-t border-line pt-2"><Row k={<b>Total</b>} v={<b>{money(quote.total, quote.currency)}</b>} /></div>
          {!quote.available && <p className="rounded-lg bg-amber-50 p-2 text-amber-900">Some of these nights are taken. Try other dates.</p>}
        </div>
      )}
      <button className="btn btn-primary mt-4 w-full" disabled={!quote?.available || busy} onClick={reserve}>
        {busy ? "Holding your dates…" : user ? "Reserve" : "Sign in to reserve"}
      </button>
      <p className="mt-3 text-center text-sm text-ink-soft">You won&apos;t be charged yet</p>
      <p className="mt-1 text-center text-xs text-ink-soft">We hold the dates for 15 minutes while you pay.</p>
    </aside>
  );
}

function Row({ k, v }: { k: React.ReactNode; v: React.ReactNode }) {
  return <div className="flex justify-between gap-4"><span className="text-ink-soft">{k}</span><span>{v}</span></div>;
}

function Gallery({ l }: { l: Listing }) {
  const [open, setOpen] = useState(false);
  const [slide, setSlide] = useState(0);
  const pics = l.photos.length ? l.photos : [{ url: "", caption: "" }];
  // Mosaic adapts to how many photos exist, so we never pad it with placeholder art.
  const count = pics.length >= 5 ? 5 : pics.length >= 3 ? 3 : pics.length;
  const tiles = pics.slice(0, count);
  const tileClass = (i: number) => {
    if (i === 0) return count === 1 ? "col-span-4 row-span-2" : "col-span-4 row-span-2 sm:col-span-2";
    if (count === 2) return "hidden sm:block col-span-2 row-span-2";
    if (count === 3) return "hidden sm:block col-span-2";
    return "hidden sm:block";
  };
  useEffect(() => {
    if (!open) return;
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [open]);
  return (
    <>
      <div className="relative -mx-5 mt-5 sm:hidden">
        <div className="no-scrollbar flex snap-x snap-mandatory overflow-x-auto" onScroll={(e) => setSlide(Math.round(e.currentTarget.scrollLeft / e.currentTarget.clientWidth))}>
          {pics.map((p, i) => (
            <button key={i} onClick={() => setOpen(true)} className="aspect-[4/3] w-full shrink-0 snap-center" aria-label={`Photo ${i + 1} of ${pics.length}`}>
              <Photo src={p.url} alt={p.caption || l.title} seed={l.id + i} type={l.property_type} className="h-full w-full" eager={i === 0} />
            </button>
          ))}
        </div>
        {pics.length > 1 && <span className="absolute bottom-3 right-4 rounded-full bg-black/60 px-2.5 py-1 text-xs font-semibold text-white">{slide + 1} / {pics.length}</span>}
      </div>
      <div className="relative mt-6 hidden h-[24rem] grid-cols-4 grid-rows-2 gap-2 overflow-hidden rounded-[1.6rem] sm:grid sm:h-[30rem]">
        {tiles.map((p, i) => (
          <button key={i} onClick={() => setOpen(true)} aria-label="Show all photos"
            className={`group relative overflow-hidden ${tileClass(i)}`}>
            <Photo src={p?.url} alt={p?.caption || l.title} seed={l.id + i} type={l.property_type} className="img-zoom h-full w-full" eager={i === 0} />
            <span className="absolute inset-0 bg-black/0 transition group-hover:bg-black/10" />
          </button>
        ))}
        {l.photos.length > 1 && <button onClick={() => setOpen(true)} className="btn absolute bottom-4 right-4 bg-white !py-2 text-sm text-ink shadow">Show all {l.photos.length} photos</button>}
      </div>
      {open && (
        <div role="dialog" aria-modal="true" aria-label="Photos" className="fixed inset-0 z-50 overflow-y-auto bg-[#0b1418]/95 p-5" onClick={() => setOpen(false)}>
          <button className="btn fixed right-5 top-5 bg-white/10 text-white" onClick={() => setOpen(false)}>Close ✕</button>
          <div className="mx-auto mt-14 max-w-4xl space-y-4" onClick={(e) => e.stopPropagation()}>
            {pics.map((p, i) => <figure key={i}><Photo src={p.url} alt={p.caption || l.title} seed={l.id + i} type={l.property_type} className="w-full rounded-xl" />
              {p.caption && <figcaption className="mt-1 text-sm text-white/70">{p.caption}</figcaption>}</figure>)}
          </div>
        </div>
      )}
    </>
  );
}

const SAFETY_NOTES: Record<string, string> = { smoke_alarm: "Smoke alarm", carbon_monoxide_alarm: "Carbon monoxide alarm",
  fire_extinguisher: "Fire extinguisher", first_aid_kit: "First aid kit" };

function Highlights({ l, cats }: { l: Listing; cats: ReviewPage["categories"] }) {
  const items: [string, string, string][] = [];
  if (l.amenities.includes("self_check_in")) items.push(["checkin", "Self check-in", "Let yourself in with the smart lock or keypad."]);
  else if ((cats.checkin ?? 0) >= 4.8) items.push(["checkin", "Smooth check-in", `Recent guests gave check-in ${cats.checkin!.toFixed(1)} out of 5.`]);
  if ((cats.location ?? 0) >= 4.8) items.push(["location", "Great location", `Guests rated the location ${cats.location!.toFixed(1)} out of 5.`]);
  if ((cats.communication ?? 0) >= 4.9) items.push(["communication", "Host who answers", `Communication scored ${cats.communication!.toFixed(1)} from recent guests.`]);
  if (l.cancellation_policy === "flexible") items.push(["calendar", "Free cancellation", "Full refund up to a day before you arrive."]);
  else if (l.cancellation_policy === "moderate") items.push(["calendar", "Free cancellation for 5 days", "Full refund up to 5 days before you arrive."]);
  if (l.amenities.includes("workspace")) items.push(["workspace", "Dedicated workspace", "A desk and fast wifi, good for working."]);
  if (!items.length) return null;
  return (
    <ul className="space-y-5 border-t border-line pt-8">{items.slice(0, 3).map(([icon, t, d]) => (
      <li key={t} className="flex gap-5"><Icon name={icon} size={26} className="mt-0.5 text-ink" /><div><p className="font-semibold">{t}</p><p className="text-sm text-ink-soft">{d}</p></div></li>
    ))}</ul>
  );
}

function Detail({ id }: { id: string }) {
  const [l, setL] = useState<Listing | null>(null);
  const [cats, setCats] = useState<ReviewPage["categories"]>({});
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const { isSaved, toggle } = useSaved();
  useEffect(() => {
    if (!window.location.hash) {
      window.scrollTo({ top: 0, left: 0, behavior: "instant" });
    }
  }, [id]);
  useEffect(() => { api<Listing>("catalog", `/listings/${id}`).then(setL).catch((e) => setError(e.message)); }, [id]);
  useEffect(() => { api<ReviewPage>("catalog", `/listings/${id}/reviews?limit=1`).then((p) => setCats(p.categories ?? {})).catch(() => {}); }, [id]);

  async function share() {
    const url = window.location.href.split("?")[0];
    try {
      if (navigator.share && window.matchMedia("(max-width: 640px)").matches) await navigator.share({ title: l?.title, url });
      else { await navigator.clipboard.writeText(url); setCopied(true); setTimeout(() => setCopied(false), 2200); }
    } catch { /* closed the share sheet */ }
  }

  if (error) return <p className="p-16 text-center">{error}</p>;
  if (!l) return (
    <div className="mx-auto max-w-7xl px-5 py-8">
      <div className="skeleton h-9 w-2/5 rounded-full" />
      <div className="skeleton mt-6 h-[22rem] rounded-[1.6rem] sm:h-[30rem]" />
      <div className="mt-10 grid gap-12 lg:grid-cols-[1fr_380px] lg:gap-20">
        <div className="space-y-4">
          <div className="skeleton h-7 w-1/2 rounded-full" />
          <div className="skeleton h-4 w-2/3 rounded-full" />
          <div className="skeleton mt-6 h-28 rounded-2xl" />
        </div>
        <div className="skeleton h-80 rounded-[1.4rem]" />
      </div>
    </div>
  );
  const saved = isSaved(l.id);
  const fav = isFavourite(l);
  const safety = Object.entries(SAFETY_NOTES).filter(([k]) => l.amenities.includes(k)).map(([, v]) => v);
  const action = "flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-sm font-semibold underline underline-offset-4 transition hover:bg-black/[.04]";
  return (
    <div className="mx-auto max-w-7xl px-5 pb-28 pt-6 sm:py-8 lg:pb-8">
      <div className="flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
        <h1 className="text-[2rem] leading-tight sm:text-[2.6rem]">{l.title}</h1>
        <div className="-mr-2.5 flex items-center gap-1">
          <button onClick={share} className={action}><Icon name="share" size={17} />{copied ? "Link copied" : "Share"}</button>
          <button onClick={() => toggle(l.id)} className={action} aria-pressed={saved}>
            <svg width="17" height="17" viewBox="0 0 24 24" aria-hidden><path d="M12 20s-7-4.4-9.2-9A5 5 0 0 1 12 6a5 5 0 0 1 9.2 5C19 15.6 12 20 12 20z" fill={saved ? "var(--color-clay)" : "none"} stroke={saved ? "var(--color-clay)" : "currentColor"} strokeWidth="1.8" /></svg>
            {saved ? "Saved" : "Save"}
          </button>
        </div>
      </div>
      <div id="photos" className="scroll-mt-24"><Gallery l={l} /></div>
      <SectionNav l={l} />
      <div className="mt-8 grid gap-12 lg:mt-10 lg:grid-cols-[1fr_380px] lg:gap-20">
        <div className="min-w-0 space-y-8">
          <div>
            <h2 className="text-[1.45rem] leading-snug sm:text-[1.7rem]">{label(l.property_type)} in {l.city}, {l.country}</h2>
            <p className="mt-1 text-ink-soft">{l.max_guests} guests · {l.bedrooms} bedroom{l.bedrooms === 1 ? "" : "s"} · {l.beds} bed{l.beds === 1 ? "" : "s"} · {l.bathrooms} bath{l.bathrooms === 1 ? "" : "s"}</p>
            {!fav && l.rating_count > 0 && <a href="#reviews" className="mt-1 inline-block font-semibold"><span className="text-[#d9a441]">★</span> {l.rating_avg.toFixed(2)} · <span className="underline">{l.rating_count} reviews</span></a>}
          </div>
          {fav && (
            <a href="#reviews" className="flex items-center gap-4 rounded-[1.3rem] border border-[#e6d3ad] bg-gradient-to-r from-[#fffaf0] to-white p-4 shadow-[0_14px_30px_-24px_#b8935a] sm:gap-6 sm:px-6">
              <span className="flex shrink-0 items-center gap-2"><span className="grid h-11 w-11 place-items-center rounded-full bg-gradient-to-br from-[#e2c27f] to-[#b8935a] text-white"><Icon name="medal" size={22} strokeWidth={1.8} /></span>
                <span className="text-lg leading-tight" style={{ fontFamily: "var(--font-display)" }}>Guest<br />favourite</span></span>
              <span className="hidden flex-1 text-sm text-ink-soft sm:block">One of the most loved stays on XactNest, according to guests</span>
              <span className="ml-auto flex shrink-0 divide-x divide-[#e6d3ad] text-center">
                <span className="pr-4"><b className="block text-lg">{l.rating_avg.toFixed(2)}</b><span className="text-[10px] tracking-tight text-[#d9a441]">★★★★★</span></span>
                <span className="pl-4"><b className="block text-lg">{l.rating_count}</b><span className="text-xs text-ink-soft underline">Reviews</span></span>
              </span>
            </a>
          )}
          {l.host_name && (
            <a href="#host" className="flex items-center gap-4 border-t border-line pt-8">
              <span className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-gradient-to-br from-[#14808a] to-[#0a3f47] font-semibold text-white">{l.host_name.slice(0, 1)}</span>
              <span><b className="block">Hosted by {l.host_name}</b><span className="text-sm text-ink-soft">Host company on XactNest</span></span>
            </a>
          )}
          <Highlights l={l} cats={cats} />
          <p className="whitespace-pre-line border-t border-line pt-8 leading-relaxed text-ink/80">{l.description}</p>
          <Amenities items={l.amenities} />
        </div>
        <Suspense><BookingPanel l={l} /></Suspense>
      </div>
      <div className="mt-12 space-y-12">
        <Reviews l={l} />
        <LocationMap l={l} />
        <HostCard l={l} />
        <section className="border-t border-line pt-10">
          <h2 className="text-2xl sm:text-[1.7rem]">Things to know</h2>
          <div className="mt-6 grid gap-8 sm:grid-cols-3">
            <div><h3 className="text-base font-semibold" style={{ fontFamily: "inherit" }}>House rules</h3>
              <p className="mt-2 text-sm text-ink-soft">Check-in after {l.check_in_time}<br />Check-out before {l.check_out_time}<br />{l.max_guests} guests maximum</p>
              <p className="mt-2 whitespace-pre-line text-sm text-ink-soft">{l.house_rules || "Be kind to the place and the neighbours."}</p></div>
            <div><h3 className="text-base font-semibold" style={{ fontFamily: "inherit" }}>Safety &amp; property</h3>
              <p className="mt-2 whitespace-pre-line text-sm text-ink-soft">{safety.length ? safety.join("\n") : "Ask the host about safety equipment."}</p>
              <p className="mt-2 text-sm text-ink-soft">{l.amenities.includes("pool") || l.amenities.includes("hot_tub") ? "Pool or hot tub on the property: supervise children" : "No pool or hot tub"}</p></div>
            <div><h3 className="text-base font-semibold" style={{ fontFamily: "inherit" }}>Cancellation policy</h3>
              <p className="mt-2 text-sm text-ink-soft"><b className="text-ink">{label(l.cancellation_policy)}.</b> {POLICY_TEXT[l.cancellation_policy]}</p>
              <p className="mt-2 text-sm text-ink-soft">Refunds go straight back to the card you paid with.</p></div>
          </div>
        </section>
      </div>
      <div className="fixed inset-x-0 bottom-0 z-30 flex items-center justify-between gap-4 border-t border-line bg-white/95 px-5 py-3 backdrop-blur-xl lg:hidden">
        <div className="text-sm"><b className="text-base">{money(l.base_price, l.currency)}</b> <span className="text-ink-soft">night</span>
          {l.rating_count > 0 && <p className="text-xs text-ink-soft"><span className="text-[#d9a441]">★</span> {l.rating_avg.toFixed(2)} · {l.rating_count} reviews</p>}
          <p className="text-[11px] text-ink-soft">Prices include all fees</p></div>
        <a href="#book" className="btn btn-primary !px-7">Reserve</a>
      </div>
    </div>
  );
}

export default function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <Detail id={id} />;
}
