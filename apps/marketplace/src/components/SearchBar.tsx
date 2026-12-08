"use client";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { addDays, isoDay } from "@/lib/format";
import { Icon } from "./Icons";

type Panel = "where" | "when" | "who" | null;

/** Places we have stays in, with a reason to go. Tile colours are our own palette. */
const DESTINATIONS = [
  { q: "Cox's Bazar", country: "Bangladesh", note: "The world's longest natural sea beach", icon: "beach", tone: "sky" },
  { q: "Dhaka", country: "Bangladesh", note: "Skyline lofts in Gulshan", icon: "city", tone: "lagoon" },
  { q: "Sreemangal", country: "Bangladesh", note: "Tea gardens and treetop hideaways", icon: "garden", tone: "moss" },
  { q: "Bali", country: "Indonesia", note: "Pool villas and rice terraces", icon: "resort_room", tone: "gold" },
  { q: "Baa Atoll", country: "Maldives", note: "Overwater villas on the house reef", icon: "sea_view", tone: "sky" },
  { q: "Oia", country: "Santorini, Greece", note: "Caldera sunsets from a cave suite", icon: "villa", tone: "clay" },
  { q: "Kyoto", country: "Japan", note: "Ryokan rooms and quiet gardens", icon: "guesthouse", tone: "moss" },
  { q: "Lisbon", country: "Portugal", note: "Old-town courtyards and trams", icon: "apartment", tone: "gold" },
  { q: "Marrakech", country: "Morocco", note: "Riads with rooftop terraces", icon: "guesthouse", tone: "clay" },
  { q: "Paris", country: "France", note: "A townhouse in Le Marais", icon: "apartment", tone: "lagoon" },
  { q: "Zermatt", country: "Switzerland", note: "Ski-in chalets below the Matterhorn", icon: "mountain", tone: "sky" },
  { q: "Bergen", country: "Norway", note: "Fjord cabins with a sauna", icon: "cabin", tone: "lagoon" },
  { q: "Bled", country: "Slovenia", note: "A lake house with its own dock", icon: "lake_access", tone: "moss" },
  { q: "Dubai", country: "United Arab Emirates", note: "Marina penthouses and desert domes", icon: "city", tone: "gold" },
];
const TONES: Record<string, string> = {
  sky: "bg-[#e3f4fd] text-[#1683bf]", lagoon: "bg-[#e2f0f1] text-[#0d5c63]", moss: "bg-[#e9f0e3] text-[#4f6e3c]",
  gold: "bg-[#f8efdf] text-[#a37a3a]", clay: "bg-[#fbe9e4] text-[#b6472f]",
};
const WEEK = ["S", "M", "T", "W", "T", "F", "S"];
const monthName = (d: Date) => d.toLocaleDateString("en-US", { month: "long", year: "numeric" });
const short = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-US", { month: "short", day: "numeric" });

function Month({ first, checkIn, checkOut, hover, today, onPick, onHover }: {
  first: Date; checkIn: string; checkOut: string; hover: string; today: string;
  onPick: (iso: string) => void; onHover: (iso: string) => void;
}) {
  const days = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  const lead = first.getDay();
  const end = checkOut || (checkIn && hover > checkIn ? hover : "");
  return (
    <div className="min-w-0 flex-1">
      <p className="text-center font-semibold">{monthName(first)}</p>
      <div className="mt-4 grid grid-cols-7 text-center text-xs font-semibold text-ink-soft">{WEEK.map((w, i) => <span key={i} className="py-1">{w}</span>)}</div>
      <div className="mt-1 grid grid-cols-7 gap-y-1">
        {Array.from({ length: lead }).map((_, i) => <span key={`b${i}`} />)}
        {Array.from({ length: days }).map((_, i) => {
          const iso = isoDay(new Date(first.getFullYear(), first.getMonth(), i + 1));
          const past = iso < today;
          const edge = iso === checkIn || iso === end;
          const inside = checkIn && end && iso > checkIn && iso < end;
          return (
            <div key={iso} className={`relative ${inside ? "bg-[#e2f0f1]" : ""} ${iso === checkIn && end ? "rounded-l-full bg-gradient-to-r from-transparent from-50% to-[#e2f0f1] to-50%" : ""} ${iso === end && checkIn ? "rounded-r-full bg-gradient-to-r from-[#e2f0f1] from-50% to-transparent to-50%" : ""}`}>
              <button type="button" disabled={past} onClick={() => onPick(iso)} onMouseEnter={() => onHover(iso)}
                aria-label={new Date(`${iso}T00:00:00`).toDateString()} aria-pressed={edge}
                className={`mx-auto grid aspect-square w-full max-w-10 place-items-center rounded-full text-sm font-semibold transition ${past
                  ? "cursor-not-allowed text-ink-soft/35 line-through decoration-ink-soft/30"
                  : edge ? "bg-gradient-to-br from-[#14808a] to-[#083f45] text-white shadow-[0_6px_14px_-6px_#0d5c63]"
                    : "hover:ring-2 hover:ring-ink"}`}>
                {i + 1}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function Counter({ title, note, value, min = 0, max, onChange }: { title: string; note: React.ReactNode; value: number; min?: number; max: number; onChange: (n: number) => void }) {
  const btn = "grid h-9 w-9 place-items-center rounded-full border border-line text-lg text-ink transition active:scale-90 hover:border-ink disabled:cursor-not-allowed disabled:opacity-30 disabled:hover:border-line";
  return (
    <div className="flex items-center justify-between gap-6 border-b border-line py-3.5 last:border-0 sm:py-4">
      <div><p className="font-semibold">{title}</p><p className="text-sm text-ink-soft">{note}</p></div>
      <div className="flex items-center gap-4">
        <button type="button" className={btn} disabled={value <= min} onClick={() => onChange(value - 1)} aria-label={`Fewer ${title.toLowerCase()}`}>−</button>
        <span key={value} className="pop-in w-5 text-center font-medium tabular-nums" aria-live="polite">{value}</span>
        <button type="button" className={btn} disabled={value >= max} onClick={() => onChange(value + 1)} aria-label={`More ${title.toLowerCase()}`}>+</button>
      </div>
    </div>
  );
}

/** Where / When / Who search. Each part opens its own panel: destinations, a two-month calendar, and guest counters. */
export function SearchBar({ initial = {} as Record<string, string>, basePath = "/search", variant = "solid" as "solid" | "glass", backdrop = true, onSearch }: {
  initial?: Record<string, string>; basePath?: string; variant?: "solid" | "glass"; backdrop?: boolean; onSearch?: () => void;
}) {
  const router = useRouter();
  const today = isoDay(new Date());
  const [panel, setPanel] = useState<Panel>(null);
  const [q, setQ] = useState(initial.q ?? initial.city ?? "");
  const [checkIn, setCheckIn] = useState(initial.check_in ?? "");
  const [checkOut, setCheckOut] = useState(initial.check_out ?? "");
  const [hover, setHover] = useState("");
  const [mode, setMode] = useState<"dates" | "flexible">("dates");
  const [flexLen, setFlexLen] = useState<"weekend" | "week" | "month">("weekend");
  const [offset, setOffset] = useState(0);
  const [adults, setAdults] = useState(Number(initial.guests ?? 0));
  const [children, setChildren] = useState(0);
  const [infants, setInfants] = useState(0);
  const [pets, setPets] = useState(initial.amenities?.includes("pets_allowed") ? 1 : 0);
  const [popPos, setPopPos] = useState<{ openUp: boolean; maxH: number }>({ openUp: false, maxH: 520 });
  const root = useRef<HTMLFormElement>(null);
  const where = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!panel) return;
    const out = (e: MouseEvent) => { if (root.current && !root.current.contains(e.target as Node)) setPanel(null); };
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setPanel(null);
    document.addEventListener("mousedown", out); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", out); document.removeEventListener("keydown", esc); };
  }, [panel]);

  useEffect(() => {
    if (!panel || !root.current) return;
    const headerGap = 88;
    const pad = 20;
    const compute = (scrollIfNeeded: boolean) => {
      const el = root.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const vh = window.innerHeight;
      const maxScroll = Math.max(0, document.documentElement.scrollHeight - vh);
      const spaceBelow = vh - rect.bottom - pad;
      let projectedShift = 0;

      if (scrollIfNeeded && (spaceBelow < 420 || rect.top < headerGap)) {
        const targetY = Math.max(0, Math.min(window.scrollY + rect.top - headerGap, maxScroll));
        projectedShift = targetY - window.scrollY;
        if (Math.abs(projectedShift) > 12) {
          window.scrollTo({ top: targetY, behavior: "smooth" });
        } else {
          projectedShift = 0;
        }
      }

      const finalTop = rect.top - projectedShift;
      const finalBottom = rect.bottom - projectedShift;
      const finalBelow = vh - finalBottom - pad;
      const finalAbove = finalTop - headerGap;
      const openUp = finalBelow < 320 && finalAbove > finalBelow;
      const available = openUp ? finalAbove : finalBelow;
      setPopPos({ openUp, maxH: Math.min(560, Math.max(220, Math.floor(available))) });
    };

    compute(true);
    const onResize = () => compute(false);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, [panel]);

  const suggestions = useMemo(() => {
    const t = q.trim().toLowerCase();
    return t ? DESTINATIONS.filter((d) => `${d.q} ${d.country} ${d.note}`.toLowerCase().includes(t)) : DESTINATIONS.slice(0, 6);
  }, [q]);
  const base = new Date(); base.setDate(1); base.setMonth(base.getMonth() + offset);
  const next = new Date(base.getFullYear(), base.getMonth() + 1, 1);
  const flexMonths = Array.from({ length: 6 }, (_, i) => new Date(new Date().getFullYear(), new Date().getMonth() + i, 1));
  const guests = adults + children;

  function pick(iso: string) {
    if (!checkIn || checkOut || iso <= checkIn) { setCheckIn(iso); setCheckOut(""); return; }
    setCheckOut(iso);
    setTimeout(() => setPanel("who"), 250);
  }
  function flexible(month: Date) {
    let start = new Date(Math.max(month.getTime(), addDays(new Date(), 1).getTime()));
    if (flexLen === "weekend") { while (start.getDay() !== 5) start = addDays(start, 1); }
    if (flexLen === "week") { while (start.getDay() !== 6) start = addDays(start, 1); }
    const nights = flexLen === "weekend" ? 2 : flexLen === "week" ? 7 : 28;
    setCheckIn(isoDay(start)); setCheckOut(isoDay(addDays(start, nights)));
    setTimeout(() => setPanel("who"), 200);
  }
  function choose(dest: string) { setQ(dest); setPanel("when"); }
  function nearby() {
    navigator.geolocation?.getCurrentPosition((pos) => {
      const { latitude: la, longitude: lo } = pos.coords; const d = 1.5;
      router.push(`${basePath}?bbox=${[lo - d, la - d, lo + d, la + d].map((n) => n.toFixed(3)).join(",")}`);
    }, () => where.current?.focus());
  }
  function submit(e?: React.FormEvent) {
    e?.preventDefault();
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    if (checkIn && checkOut) { p.set("check_in", checkIn); p.set("check_out", checkOut); }
    if (guests) p.set("guests", String(guests));
    if (pets) p.set("amenities", "pets_allowed");
    setPanel(null);
    onSearch?.();
    router.push(`${basePath}?${p}`);
  }

  const whoText = guests ? [`${guests} guest${guests > 1 ? "s" : ""}`, infants && `${infants} infant${infants > 1 ? "s" : ""}`, pets && `${pets} pet${pets > 1 ? "s" : ""}`].filter(Boolean).join(", ") : "";
  const seg = (p: Panel) => `relative flex min-w-0 flex-col justify-center rounded-[1.4rem] px-6 py-3 text-left transition-all duration-200 ${panel === p
    ? "bg-white shadow-[0_12px_32px_-12px_rgba(8,63,69,.42)] ring-1 ring-black/5" : panel ? "hover:bg-black/[.06]" : "hover:bg-black/[.04]"}`;
  const clear = (fn: () => void, label: string) => (
    <span role="button" tabIndex={0} aria-label={`Clear ${label}`} onClick={(e) => { e.stopPropagation(); fn(); }}
      onKeyDown={(e) => e.key === "Enter" && fn()}
      className="absolute right-3 top-1/2 grid h-6 w-6 -translate-y-1/2 place-items-center rounded-full bg-line text-ink transition hover:bg-ink-soft/30 active:scale-90"><Icon name="close" size={11} strokeWidth={3} /></span>
  );
  const pop = `pop-in absolute ${popPos.openUp ? "bottom-[calc(100%+12px)]" : "top-[calc(100%+12px)]"} z-50 overflow-y-auto rounded-[2rem] border border-line/70 bg-white p-5 text-ink shadow-[0_30px_70px_-25px_rgba(8,40,45,.48)] sm:p-6`;

  return (
    <>
      {panel && backdrop && (
        <div aria-hidden onClick={() => setPanel(null)}
          className="scrim-in fixed inset-0 z-20 bg-black/25 backdrop-blur-[1.5px]" />
      )}
      <form ref={root} onSubmit={submit} role="search"
        className={`relative z-30 ${variant === "glass" ? "glass" : "card"} ${panel ? "!bg-[#eef3f6]" : ""} shadow-soft grid gap-1 rounded-[1.9rem] p-2 transition-all duration-200 sm:grid-cols-[1.4fr_1.4fr_1fr_auto] sm:items-center`}>
      <label className={seg("where")} onClick={() => setPanel("where")}>
        <span className="text-xs font-bold text-ink">Where</span>
        <input ref={where} className="w-full truncate bg-transparent pr-6 text-[15px] text-ink outline-none placeholder:text-ink-soft focus:outline-none focus-visible:outline-none"
          placeholder="Search destinations" style={{ outline: "none" }} value={q} onFocus={() => setPanel("where")}
          onChange={(e) => { setQ(e.target.value); setPanel("where"); }} />
        {q && panel === "where" && clear(() => setQ(""), "destination")}
      </label>
      <button type="button" className={`${seg("when")} sm:border-l sm:border-line/60`} onClick={() => setPanel(panel === "when" ? null : "when")} aria-expanded={panel === "when"}>
        <span className="text-xs font-bold text-ink">When</span>
        <span className={`truncate pr-6 text-[15px] ${checkIn ? "text-ink" : "text-ink-soft"}`}>{checkIn ? `${short(checkIn)}${checkOut ? ` – ${short(checkOut)}` : " – add departure"}` : "Add dates"}</span>
        {checkIn && panel === "when" && clear(() => { setCheckIn(""); setCheckOut(""); }, "dates")}
      </button>
      <button type="button" className={`${seg("who")} sm:border-l sm:border-line/60`} onClick={() => setPanel(panel === "who" ? null : "who")} aria-expanded={panel === "who"}>
        <span className="text-xs font-bold text-ink">Who</span>
        <span className={`truncate pr-6 text-[15px] ${whoText ? "text-ink" : "text-ink-soft"}`}>{whoText || "Add guests"}</span>
        {whoText && panel === "who" && clear(() => { setAdults(0); setChildren(0); setInfants(0); setPets(0); }, "guests")}
      </button>
      <button className="btn btn-primary m-1 h-14 rounded-[1.4rem] !bg-gradient-to-br from-[#14808a] to-[#083f45] px-7 text-[15px]" aria-label="Search">
        <Icon name="search" size={18} strokeWidth={2.4} />
        <span className={panel ? "" : "sm:hidden lg:inline"}>Search</span>
      </button>

      {panel === "where" && (
        <div key="where" className={`${pop} left-0 w-full sm:w-[27rem]`} style={{ maxHeight: popPos.maxH }}>
          <p className="text-sm font-semibold text-ink-soft">{q ? "Matching destinations" : "Suggested destinations"}</p>
          <ul className="mt-2.5 space-y-1">
            {!q && (
              <li><button type="button" onClick={nearby} className="flex w-full items-center gap-3.5 rounded-2xl px-2 py-1.5 text-left transition hover:bg-sand">
                <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-[#eef3f6] text-ink"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" aria-hidden><path d="M20 4 3.5 10.5l7 2.5 2.5 7z" /></svg></span>
                <span><b className="block font-semibold">Nearby</b><span className="text-sm text-ink-soft">Find stays around you</span></span>
              </button></li>
            )}
            {suggestions.map((d) => (
              <li key={d.q}><button type="button" onClick={() => choose(d.q)} className="flex w-full items-center gap-3.5 rounded-2xl px-2 py-1.5 text-left transition hover:bg-sand">
                <span className={`grid h-12 w-12 shrink-0 place-items-center rounded-2xl ${TONES[d.tone]}`}><Icon name={d.icon} size={23} /></span>
                <span className="min-w-0"><b className="block truncate font-semibold">{d.q}, {d.country}</b><span className="block truncate text-sm text-ink-soft">{d.note}</span></span>
              </button></li>
            ))}
            {q && suggestions.length === 0 && <li className="p-2 text-sm text-ink-soft">No suggestions. Press Search to look for “{q}” anyway.</li>}
          </ul>
        </div>
      )}

      {panel === "when" && (
        <div key="when" className={`${pop} left-0 w-full`} style={{ maxHeight: popPos.maxH }}>
          <div className="mx-auto flex w-fit rounded-full bg-[#eef3f6] p-1 text-sm font-semibold">
            {(["dates", "flexible"] as const).map((m) => (
              <button key={m} type="button" onClick={() => setMode(m)} className={`rounded-full px-7 py-2 capitalize transition ${mode === m ? "bg-white shadow" : "text-ink-soft hover:text-ink"}`}>{m}</button>
            ))}
          </div>
          {mode === "dates" ? (
            <>
              <div className="relative mt-4 flex gap-10" onMouseLeave={() => setHover("")}>
                <button type="button" aria-label="Previous month" disabled={offset === 0} onClick={() => setOffset(offset - 1)}
                  className="absolute left-0 top-0 grid h-8 w-8 place-items-center rounded-full hover:bg-sand disabled:opacity-25"><Icon name="chevron_left" size={16} strokeWidth={2.2} /></button>
                <button type="button" aria-label="Next month" onClick={() => setOffset(offset + 1)}
                  className="absolute right-0 top-0 grid h-8 w-8 place-items-center rounded-full hover:bg-sand"><Icon name="chevron_right" size={16} strokeWidth={2.2} /></button>
                <Month first={base} checkIn={checkIn} checkOut={checkOut} hover={hover} today={today} onPick={pick} onHover={setHover} />
                <div className="hidden flex-1 md:block"><Month first={next} checkIn={checkIn} checkOut={checkOut} hover={hover} today={today} onPick={pick} onHover={setHover} /></div>
              </div>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3 text-sm">
                <span className="text-ink-soft">{checkIn && checkOut ? `${Math.round((Date.parse(checkOut) - Date.parse(checkIn)) / 864e5)} nights · ${short(checkIn)} – ${short(checkOut)}` : checkIn ? "Now pick your departure date" : "Pick your arrival date"}</span>
                <span className="flex gap-2">
                  {[["This weekend", 5, 2], ["Next week", 7, 7]].map(([t, , n]) => (
                    <button key={t as string} type="button" className="rounded-full border border-line px-3.5 py-1.5 hover:border-ink" onClick={() => {
                      let s = addDays(new Date(), 1); const target = t === "This weekend" ? 5 : 1;
                      while (s.getDay() !== target) s = addDays(s, 1);
                      if (t === "Next week" && isoDay(s) <= today) s = addDays(s, 7);
                      setCheckIn(isoDay(s)); setCheckOut(isoDay(addDays(s, n as number)));
                    }}>{t}</button>
                  ))}
                </span>
              </div>
            </>
          ) : (
            <div className="mt-6 text-center">
              <p className="text-lg font-semibold">How long would you like to stay?</p>
              <div className="mt-3 flex justify-center gap-2">
                {(["weekend", "week", "month"] as const).map((l) => (
                  <button key={l} type="button" onClick={() => setFlexLen(l)} className={`rounded-full border px-5 py-2 text-sm capitalize transition ${flexLen === l ? "border-ink bg-ink text-white" : "border-line hover:border-ink"}`}>{l === "weekend" ? "Weekend" : `A ${l}`}</button>
                ))}
              </div>
              <p className="mt-6 text-lg font-semibold">Go anytime in</p>
              <div className="no-scrollbar mt-3 flex gap-3 overflow-x-auto pb-2 sm:justify-center">
                {flexMonths.map((m) => (
                  <button key={m.toISOString()} type="button" onClick={() => flexible(m)}
                    className="flex w-28 shrink-0 flex-col items-center gap-2 rounded-2xl border border-line px-3 py-4 transition hover:border-ink hover:shadow">
                    <Icon name="calendar" size={28} className="text-[#14808a]" />
                    <span className="text-sm font-semibold">{m.toLocaleDateString("en-US", { month: "long" })}</span>
                    <span className="text-xs text-ink-soft">{m.getFullYear()}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {panel === "who" && (
        <div key="who" className={`${pop} right-0 w-full py-2 sm:w-[26rem] sm:py-3`} style={{ maxHeight: popPos.maxH }}>
          <Counter title="Adults" note="Ages 13 or above" value={adults} min={children || infants || pets ? 1 : 0} max={16 - children}
            onChange={setAdults} />
          <Counter title="Children" note="Ages 2 – 12" value={children} max={16 - adults} onChange={(n) => { setChildren(n); if (!adults) setAdults(1); }} />
          <Counter title="Infants" note="Under 2" value={infants} max={5} onChange={(n) => { setInfants(n); if (!adults) setAdults(1); }} />
          <Counter title="Pets" note={pets ? "Pet-friendly stays only" : "Service animals always welcome"} value={pets} max={3} onChange={(n) => { setPets(n); if (!adults) setAdults(1); }} />
        </div>
      )}
    </form>
    </>
  );
}
