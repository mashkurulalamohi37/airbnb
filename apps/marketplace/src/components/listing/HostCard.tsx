"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { label } from "@/lib/format";
import type { Listing, PublicTenant, SearchPage } from "@/lib/types";
import { Icon } from "../Icons";

/** "Meet your host": the host company, with numbers worked out from its published stays. */
export function HostCard({ l }: { l: Listing }) {
  const [tenant, setTenant] = useState<PublicTenant | null>(null);
  const [stays, setStays] = useState<Listing[]>([]);
  useEffect(() => {
    if (!l.host_slug) return;
    api<PublicTenant>("identity", `/public/tenants/${l.host_slug}`).then(setTenant).catch(() => {});
    api<SearchPage>("catalog", `/listings?tenant=${l.host_slug}&page_size=100`).then((p) => setStays(p.items)).catch(() => {});
  }, [l.host_slug]);
  if (!l.host_slug || !l.host_name) return null;
  const reviews = stays.reduce((s, x) => s + x.rating_count, 0);
  const rating = reviews ? stays.reduce((s, x) => s + x.rating_avg * x.rating_count, 0) / reviews : 0;
  const places = [...new Set(stays.map((x) => x.city))];
  const colour = tenant?.branding.primary_color ?? "#0d5c63";
  const initials = l.host_name.split(/[\s&]+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  return (
    <section id="host" className="scroll-mt-24 border-t border-line pt-10">
      <h2 className="text-2xl sm:text-[1.7rem]">Meet your host</h2>
      <div className="mt-6 grid items-start gap-8 md:grid-cols-[minmax(0,340px)_1fr]">
        <div className="card grid grid-cols-[1.25fr_1fr] items-center gap-4 rounded-[1.6rem] p-6 shadow-[0_18px_40px_-24px_rgba(20,33,43,.45)]">
          <div className="text-center">
            <span className="relative mx-auto grid h-24 w-24 place-items-center rounded-full text-3xl font-semibold text-white" style={{ background: `linear-gradient(135deg, ${colour}, #0a2b31)` }}>
              {tenant?.branding.logo_url ? <img src={tenant.branding.logo_url} alt="" className="h-full w-full rounded-full object-cover" /> : initials}
              <span className="absolute bottom-0 right-0 grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-[#e2c27f] to-[#b8935a] text-white ring-4 ring-white"><Icon name="shield" size={16} strokeWidth={2} /></span>
            </span>
            <p className="mt-3 text-xl leading-tight" style={{ fontFamily: "var(--font-display)" }}>{l.host_name}</p>
            <p className="mt-1 text-xs font-semibold text-ink-soft">{tenant ? label(tenant.business_type) : "Host company"}</p>
          </div>
          <dl className="divide-y divide-line">
            <div className="pb-2.5"><dt className="sr-only">Reviews</dt><dd className="text-xl font-semibold">{reviews}</dd><p className="text-[11px] font-semibold text-ink-soft">Reviews</p></div>
            <div className="py-2.5"><dt className="sr-only">Rating</dt><dd className="text-xl font-semibold">{rating ? rating.toFixed(2) : "New"} <span className="text-sm text-[#d9a441]">★</span></dd><p className="text-[11px] font-semibold text-ink-soft">Rating</p></div>
            <div className="pt-2.5"><dt className="sr-only">Stays</dt><dd className="text-xl font-semibold">{stays.length || "–"}</dd><p className="text-[11px] font-semibold text-ink-soft">Stays on XactNest</p></div>
          </dl>
        </div>
        <div className="min-w-0 space-y-5">
          {tenant?.branding.tagline && <p className="text-lg leading-relaxed text-ink" style={{ fontFamily: "var(--font-display)" }}>“{tenant.branding.tagline}”</p>}
          <ul className="space-y-3 text-sm text-ink-soft">
            {places.length > 0 && <li className="flex gap-3"><Icon name="globe" size={20} className="text-ink" />Hosts guests in {places.slice(0, 4).join(", ")}{places.length > 4 ? ` and ${places.length - 4} more` : ""}</li>}
            <li className="flex gap-3"><Icon name="chat" size={20} className="text-ink" />Message the host directly from your trip as soon as you book</li>
            <li className="flex gap-3"><Icon name="key" size={20} className="text-ink" />Check-in from {l.check_in_time}, check-out by {l.check_out_time}</li>
          </ul>
          <div className="flex flex-wrap gap-3">
            <Link href={`/s/${l.host_slug}`} className="btn btn-primary !rounded-xl">See all their stays</Link>
            <a href="#book" className="btn btn-ghost !rounded-xl">Check availability</a>
          </div>
          <p className="flex items-start gap-2.5 border-t border-line pt-5 text-xs text-ink-soft">
            <Icon name="shield" size={18} className="text-[var(--brand)]" />
            To protect your payment, always pay and message through XactNest. Never transfer money outside the platform.
          </p>
        </div>
      </div>
    </section>
  );
}
