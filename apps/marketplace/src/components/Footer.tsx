"use client";
import Link from "next/link";
import { useState } from "react";
import { Logo, PoweredBy } from "./Logo";

const COLUMNS: [string, [string, string][]][] = [
  ["Explore", [["All stays", "/search"], ["Pool villas", "/search?property_type=villa"], ["Cabins & chalets", "/search?property_type=cabin"],
    ["Boutique hotels", "/search?property_type=hotel_room"], ["Unique stays", "/search?property_type=unique_stay"]]],
  ["Destinations", [["Bali", "/search?city=Bali"], ["Lisbon", "/search?city=Lisbon"], ["Kyoto", "/search?city=Kyoto"],
    ["Marrakech", "/search?city=Marrakech"], ["Cox's Bazar", "/search?city=Cox's Bazar"]]],
  ["Your trips", [["Trips", "/trips"], ["Saved places", "/wishlist"], ["Notifications", "/notifications"], ["Sign in", "/login"]]],
  ["For hosts", [["Host workspace", "http://localhost:9000"], ["Branded booking sites", "/s/sunrise-resorts"], ["Create an account", "/register"]]],
];

function Newsletter() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  return (
    <section className="relative isolate z-10 mx-4 -mb-20 max-w-6xl overflow-hidden rounded-[2rem] px-6 py-10 sm:mx-auto sm:px-14 sm:py-12 text-white shadow-soft">
      <div className="absolute inset-0 -z-10 bg-[linear-gradient(120deg,#0a3f47_0%,#0d5c63_45%,#14808a_100%)]" />
      <div className="absolute -right-24 -top-24 -z-10 h-72 w-72 rounded-full bg-[#e0b86a]/30 blur-3xl" />
      <div className="absolute -bottom-32 left-1/3 -z-10 h-72 w-72 rounded-full bg-white/10 blur-3xl" />
      <div className="grid items-center gap-8 md:grid-cols-[1.2fr_1fr]">
        <div>
          <p className="eyebrow !text-[#f0d49c]">The XactNest letter</p>
          <h2 className="mt-2 text-3xl sm:text-4xl">First look at new stays, once a month.</h2>
          <p className="mt-3 max-w-md text-white/75">Hand-picked places, quiet-season prices and the odd hidden gem. No spam, unsubscribe any time.</p>
        </div>
        {done ? (
          <p className="rounded-2xl border border-white/20 bg-white/10 p-5 text-lg">Thank you. The next letter is on its way to <b>{email}</b>.</p>
        ) : (
          <form onSubmit={(e) => { e.preventDefault(); if (email.includes("@")) setDone(true); }}
            className="flex flex-col gap-2 rounded-3xl border border-white/20 bg-white/10 p-1.5 backdrop-blur sm:flex-row sm:rounded-full">
            <label className="sr-only" htmlFor="nl-email">Email</label>
            <input id="nl-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com"
              className="min-w-0 flex-1 rounded-full bg-transparent px-5 py-3 text-white placeholder:text-white/50 focus:outline-none" />
            <button className="btn bg-white text-ink hover:bg-[#fff8ea]">Subscribe</button>
          </form>
        )}
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="mt-32">
      <Newsletter />
      <div className="relative isolate overflow-hidden bg-[#0c1a20] pt-36 text-white/70">
        <div className="absolute -left-40 top-10 -z-10 h-96 w-96 rounded-full bg-[#14808a]/20 blur-3xl" />
        <div className="absolute -right-32 bottom-0 -z-10 h-80 w-80 rounded-full bg-[#e0b86a]/10 blur-3xl" />
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-x-6 gap-y-10 px-5 pb-14 sm:grid-cols-4 lg:grid-cols-[1.5fr_repeat(4,1fr)] lg:gap-12">
          <div className="col-span-2 sm:col-span-4 lg:col-span-1">
            <Logo light />
            <p className="mt-5 max-w-xs text-sm leading-relaxed">Homes, villas and boutique hotels in 12 countries, booked with every fee shown up front and hosts who answer.</p>
            <div className="mt-6 flex flex-wrap gap-2 text-xs">
              {["Secure card payments", "Free cancellation options", "24/7 host messaging"].map((t) => (
                <span key={t} className="rounded-full border border-white/10 bg-white/5 px-3 py-1.5">{t}</span>
              ))}
            </div>
          </div>
          {COLUMNS.map(([h, links]) => (
            <div key={h}>
              <p className="text-sm font-semibold text-white">{h}</p>
              <ul className="mt-4 space-y-2.5 text-sm">
                {links.map(([t, href]) => <li key={t}><Link className="transition hover:text-[#f0d49c]" href={href}>{t}</Link></li>)}
              </ul>
            </div>
          ))}
        </div>
        <p aria-hidden className="pointer-events-none select-none text-center text-[17vw] font-extrabold leading-[.8] tracking-[-0.06em] text-transparent [-webkit-text-stroke:1px_rgba(240,212,156,.16)]">
          XactNest
        </p>
        <div className="border-t border-white/10">
          <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-5 py-6 text-xs text-white/45 sm:flex-row">
            <p>© {new Date().getFullYear()} XactNest. All rights reserved. · Demo photos from Unsplash</p>
            <PoweredBy />
          </div>
        </div>
      </div>
    </footer>
  );
}
