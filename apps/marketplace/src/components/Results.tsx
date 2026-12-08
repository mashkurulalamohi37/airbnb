"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { label } from "@/lib/format";
import type { SearchPage } from "@/lib/types";
import { CategoryStrip } from "./CategoryStrip";
import { ListingCard, ListingCardSkeleton } from "./ListingCard";

const QUICK_AMENITIES = ["wifi", "kitchen", "pool", "free_parking", "workspace", "pets_allowed", "step_free_access", "sea_view"];

/** Filters + results grid. `fixed` params (e.g. a tenant slug) are always applied. */
export function Results({ params, fixed = {} }: { params: URLSearchParams; fixed?: Record<string, string> }) {
  const [type, setType] = useState(params.get("property_type") ?? "");
  const [maxPrice, setMaxPrice] = useState(params.get("max_price") ?? "");
  const [amenities, setAmenities] = useState<string[]>(params.get("amenities")?.split(",").filter(Boolean) ?? []);
  const [sort, setSort] = useState(params.get("sort") ?? "recommended");
  const [data, setData] = useState<SearchPage | null>(null);
  const [error, setError] = useState("");

  const base = params.toString();
  useEffect(() => {
    const p = new URLSearchParams(base);
    Object.entries(fixed).forEach(([k, v]) => p.set(k, v));
    if (type) p.set("property_type", type); else p.delete("property_type");
    if (maxPrice) p.set("max_price", String(Number(maxPrice) * 100)); else p.delete("max_price");
    if (amenities.length) p.set("amenities", amenities.join(",")); else p.delete("amenities");
    p.set("sort", sort);
    setError("");
    api<SearchPage>("catalog", `/listings?${p}`).then(setData).catch((e) => setError(e.message));
  }, [base, type, maxPrice, amenities, sort, JSON.stringify(fixed)]); // eslint-disable-line react-hooks/exhaustive-deps

  const stayQuery = ["check_in", "check_out", "guests"].filter((k) => params.get(k)).map((k) => `${k}=${params.get(k)}`).join("&");

  return (
    <div className="mt-6">
      <CategoryStrip value={type} onChange={setType} className="border-b border-line" />
      <div className="no-scrollbar -mx-5 mt-4 flex items-center gap-2 overflow-x-auto px-5 text-sm sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0">
        {QUICK_AMENITIES.map((a) => {
          const on = amenities.includes(a);
          return (
            <button key={a} aria-pressed={on} onClick={() => setAmenities(on ? amenities.filter((x) => x !== a) : [...amenities, a])}
              className={`shrink-0 whitespace-nowrap rounded-full border px-3.5 py-1.5 transition ${on ? "border-[var(--brand)] bg-[var(--brand)] text-white" : "border-line bg-white hover:border-ink-soft"}`}>
              {label(a)}
            </button>
          );
        })}
        <span className="mx-1 hidden h-6 w-px bg-line sm:block" />
        <input aria-label="Max price per night" className="field !w-36 shrink-0 !rounded-full !py-1.5" type="number" min={0} placeholder="Max $ / night" value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} />
        <select aria-label="Sort" className="field !w-auto shrink-0 !rounded-full !py-1.5" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="recommended">Recommended</option><option value="price_asc">Price: low to high</option>
          <option value="price_desc">Price: high to low</option><option value="rating">Top rated</option><option value="newest">Newest</option>
        </select>
      </div>
      {error && <p className="mt-8 rounded-xl bg-rose-50 p-4 text-rose-900">{error}</p>}
      {!data && !error && <div className="mt-8 grid grid-cols-1 gap-x-7 gap-y-12 sm:grid-cols-2 lg:grid-cols-4">{Array.from({ length: 8 }).map((_, i) =>
        <ListingCardSkeleton key={i} delay={i * 35} />)}</div>}
      {data && (
        <>
          <p className="mt-6 text-sm text-ink-soft">{data.total} {data.total === 1 ? "place" : "places"}{params.get("check_in") ? " available for your dates" : ""}</p>
          {data.total === 0
            ? <div className="card mt-4 p-10 text-center"><h3 className="text-xl">Nothing matches yet</h3><p className="mt-2 text-ink-soft">Try other dates, fewer filters or a nearby town.</p></div>
            : <div className="mt-4 grid grid-cols-1 gap-x-7 gap-y-12 sm:grid-cols-2 lg:grid-cols-4">{data.items.map((l, idx) => <ListingCard key={l.id} l={l} query={stayQuery ? `?${stayQuery}` : ""} delay={Math.min(idx, 7) * 35} />)}</div>}
        </>
      )}
    </div>
  );
}
