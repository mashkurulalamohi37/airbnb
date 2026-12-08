"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Notification } from "@/lib/types";
import { Icon } from "./Icons";
import { Logo, Wordmark } from "./Logo";
import { SearchBar } from "./SearchBar";

const WORKSPACE_URL = "http://localhost:9000";
const NAV: [string, string, string][] = [
  ["Stays", "/search", "all"],
  ["Villas", "/search?property_type=villa", "villa"],
  ["Cabins", "/search?property_type=cabin", "cabin"],
  ["Hotels", "/search?property_type=hotel_room", "hotel_room"],
  ["Unique", "/search?property_type=unique_stay", "unique_stay"],
];

export function Header() {
  const { user, logout, ready } = useAuth();
  const [unread, setUnread] = useState(0);
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [heroPassed, setHeroPassed] = useState(false);
  const path = usePathname();
  const home = path === "/";
  const overHero = home && !scrolled;

  const prevPath = useRef(path);
  useEffect(() => {
    setMenu(false);
    setOpen(false);
    setSearchOpen(false);
    if (prevPath.current !== path) {
      prevPath.current = path;
      if (!window.location.hash) {
        window.scrollTo({ top: 0, left: 0, behavior: "instant" });
      }
    }
  }, [path]);
  useEffect(() => {
    if (!searchOpen) return;
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setSearchOpen(false);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [searchOpen]);
  useEffect(() => {
    const on = () => {
      setScrolled(window.scrollY > 40);
      if (home) {
        const hs = document.getElementById("hero-search");
        setHeroPassed(hs ? hs.getBoundingClientRect().bottom < 72 : window.scrollY > 420);
      } else {
        setHeroPassed(false);
      }
    };
    on();
    window.addEventListener("scroll", on, { passive: true });
    window.addEventListener("resize", on, { passive: true });
    return () => {
      window.removeEventListener("scroll", on);
      window.removeEventListener("resize", on);
    };
  }, [home]);
  useEffect(() => {
    if (!user) return;
    const load = () => api<Notification[]>("comms", "/notifications?unread=true").then((n) => setUnread(n.length)).catch(() => {});
    load();
    const t = setInterval(load, 20000);
    return () => clearInterval(t);
  }, [user]);

  if (path.startsWith("/s/")) {
    return (
      <div className="flex items-center justify-center gap-2 bg-ink px-5 py-2 text-center text-xs text-white/70">
        <span className="inline-block h-1.5 w-1.5 rounded-full bg-[#e0b86a]" /> Secure booking powered by
        <Link href="/" className="text-sm"><Wordmark light /></Link>
      </div>
    );
  }
  const solid = !overHero || menu || searchOpen;
  const showCompactSearch = (home && heroPassed) || (!home && path !== "/search");
  const link = overHero && !searchOpen ? "text-white/85 hover:text-white hover:bg-white/10" : "text-ink/75 hover:text-ink hover:bg-black/[.04]";
  return (
    <>
      {searchOpen && (
        <div aria-hidden onClick={() => setSearchOpen(false)}
          className="scrim-in fixed inset-0 z-30 bg-black/30 backdrop-blur-[2px]" />
      )}
      <header className={`${home ? "fixed" : "sticky"} inset-x-0 top-0 z-40 transition-all duration-300 ${!solid
        ? "bg-gradient-to-b from-[#083f45]/45 to-transparent"
        : "border-b border-line/80 bg-white/92 shadow-[0_10px_30px_-20px_rgba(20,33,43,.35)] backdrop-blur-xl"}`}>
        <div className={`mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 transition-all duration-300 ${overHero && !searchOpen ? "py-5" : "py-3"}`}>
          <Logo light={!solid} />
          {home && !heroPassed && !searchOpen ? (
            <nav aria-label="Browse" className={`hidden items-center gap-0.5 rounded-full p-1 text-sm font-medium transition-all duration-200 lg:flex ${overHero
              ? "border border-white/20 bg-white/10 backdrop-blur-md"
              : "border border-line bg-sand/80"}`}>
              {NAV.map(([t, href, icon]) => (
                <Link key={t} href={href} className={`group inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 transition ${link}`}>
                  <Icon name={icon} size={17} strokeWidth={1.7} className="opacity-90 transition-transform duration-200 group-hover:scale-110" />
                  <span>{t}</span>
                </Link>
              ))}
            </nav>
          ) : showCompactSearch ? (
            <button type="button" onClick={() => setSearchOpen((v) => !v)} aria-expanded={searchOpen} aria-label="Open search"
              className={`pop-in hidden items-center rounded-full border py-1.5 pl-5 pr-1.5 text-sm transition-all duration-200 lg:flex ${searchOpen
                ? "scale-[0.98] border-[var(--brand)]/40 bg-sand shadow-inner"
                : "border-line bg-white shadow-[0_4px_14px_-6px_rgba(20,33,43,.25)] hover:-translate-y-0.5 hover:shadow-[0_10px_24px_-8px_rgba(20,33,43,.32)]"}`}>
              <span className="font-semibold text-ink">Anywhere</span>
              <span className="mx-4 h-5 w-px bg-line" />
              <span className="font-semibold text-ink">Any week</span>
              <span className="mx-4 h-5 w-px bg-line" />
              <span className="text-ink-soft">Add guests</span>
              <span className="ml-3 grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-[#14808a] to-[#083f45] text-white transition-transform duration-200">
                <Icon name={searchOpen ? "close" : "search"} size={14} strokeWidth={2.4} />
              </span>
            </button>
          ) : <span className="hidden lg:block" />}
        <div className="flex items-center gap-1.5 text-sm font-medium">
          <a href={WORKSPACE_URL} className={`hidden rounded-full px-3.5 py-2 transition md:inline ${link}`}>List your place</a>
          {ready && user ? (
            <div className="relative ml-1">
              <button onClick={() => setOpen(!open)} aria-expanded={open}
                className="flex items-center gap-2.5 rounded-full border border-line bg-white p-1 lg:pl-3 text-ink shadow-sm transition hover:shadow-md">
                <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden className="hidden lg:block"><path d="M2 4h12M2 8h12M2 12h12" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" /></svg>
                <span className="relative grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-[#14808a] to-[#0a3f47] text-xs font-bold text-white">
                  {user.full_name.slice(0, 1).toUpperCase()}
                  {unread > 0 && <span className="absolute -right-1 -top-1 grid h-4 min-w-4 place-items-center rounded-full bg-clay px-1 text-[10px] ring-2 ring-white">{unread}</span>}
                </span>
              </button>
              {open && (
                <div className="card absolute right-0 mt-2 w-64 overflow-hidden py-2 text-ink shadow-soft" onClick={() => setOpen(false)}>
                  <p className="px-4 pb-2 pt-1 text-xs text-ink-soft">Signed in as<br /><b className="text-sm text-ink">{user.full_name}</b></p>
                  <div className="my-1 border-t border-line" />
                  <Link className="block px-4 py-2.5 hover:bg-sand" href="/trips">Trips</Link>
                  <Link className="block px-4 py-2.5 hover:bg-sand" href="/wishlist">Saved places</Link>
                  <Link className="block px-4 py-2.5 hover:bg-sand" href="/notifications">Notifications {unread > 0 && `(${unread})`}</Link>
                  <div className="my-1 border-t border-line" />
                  <a className="block px-4 py-2.5 hover:bg-sand" href={WORKSPACE_URL}>Host workspace ↗</a>
                  <button className="block w-full px-4 py-2.5 text-left hover:bg-sand" onClick={logout}>Sign out</button>
                </div>
              )}
            </div>
          ) : ready ? (
            <>
              <Link href="/login" className={`hidden rounded-full px-3.5 py-2 transition sm:inline ${link}`}>Sign in</Link>
              <Link href="/register" className={`btn !px-5 !py-2 ${!solid ? "bg-white text-ink shadow-lg hover:bg-[#fff8ea]" : "btn-primary"}`}>Join free</Link>
            </>
          ) : null}
          {showCompactSearch && (
            <button type="button" onClick={() => setSearchOpen((v) => !v)} aria-expanded={searchOpen} aria-label="Search stays"
              className="grid h-10 w-10 place-items-center rounded-full border border-line bg-white text-ink transition active:scale-95 lg:hidden">
              <Icon name={searchOpen ? "close" : "search"} size={17} strokeWidth={2.2} />
            </button>
          )}
          <button onClick={() => setMenu(!menu)} aria-expanded={menu} aria-label={menu ? "Close menu" : "Open menu"}
            className={`ml-1 grid h-10 w-10 place-items-center rounded-full border transition lg:hidden ${!solid ? "border-white/30 bg-white/10 text-white backdrop-blur" : "border-line bg-white text-ink"}`}>
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden>{menu
              ? <path d="M4 4l10 10M14 4L4 14" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              : <path d="M3 5h12M3 9h12M3 13h12" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />}</svg>
          </button>
        </div>
      </div>
      {searchOpen && (
        <div className="drawer-down border-t border-line/70 bg-white/95 px-5 pb-6 pt-4 shadow-soft backdrop-blur-xl">
          <div className="mx-auto max-w-4xl">
            <SearchBar backdrop={false} onSearch={() => setSearchOpen(false)} />
          </div>
        </div>
      )}
      {menu && (
        <nav aria-label="Menu" className="fade-up border-t border-line bg-white/95 px-5 pb-6 pt-3 backdrop-blur-xl lg:hidden">
          <div className="grid grid-cols-2 gap-2">
            {NAV.map(([t, href, icon]) => (
              <Link key={t} href={href} className="flex items-center gap-2.5 rounded-2xl border border-line bg-sand/60 px-4 py-3 text-sm font-medium text-ink">
                <Icon name={icon} size={18} className="text-[var(--brand)]" />
                <span>{t}</span>
              </Link>
            ))}
            <a href={WORKSPACE_URL} className="rounded-2xl border border-line bg-sand/60 px-4 py-3 text-sm font-medium text-ink">List your place</a>
          </div>
          {ready && !user && (
            <div className="mt-4 grid grid-cols-2 gap-2">
              <Link href="/login" className="btn btn-ghost">Sign in</Link>
              <Link href="/register" className="btn btn-primary">Join free</Link>
            </div>
          )}
        </nav>
      )}
    </header>
    </>
  );
}
