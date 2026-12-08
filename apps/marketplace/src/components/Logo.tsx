import Link from "next/link";
import { useId } from "react";

/** XactNest mark: crossed roof rafters make the X, over a nest holding a golden egg. Sky-to-lagoon tile.
 *  Same artwork as public/logo.svg and app/icon.svg. */
export function LogoMark({ size = 36 }: { size?: number }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden className="shrink-0 drop-shadow-[0_6px_14px_rgba(26,146,201,.35)]">
      <defs>
        <linearGradient id={`${id}bg`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#7cd8fa" /><stop offset=".5" stopColor="#2399d0" /><stop offset="1" stopColor="#0a4f6a" /></linearGradient>
        <radialGradient id={`${id}egg`} cx=".36" cy=".3" r=".85"><stop offset="0" stopColor="#fff6de" /><stop offset=".5" stopColor="#f2d08e" /><stop offset="1" stopColor="#c58f38" /></radialGradient>
        <linearGradient id={`${id}sh`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".3" /><stop offset=".45" stopColor="#fff" stopOpacity="0" /></linearGradient>
      </defs>
      <rect width="48" height="48" rx="14" fill={`url(#${id}bg)`} />
      <rect width="48" height="48" rx="14" fill={`url(#${id}sh)`} />
      <path d="M9.8 29.5 C11.6 37.8 17.2 42 24 42 S36.4 37.8 38.2 29.5 Z" fill="#fff" opacity=".16" />
      <path d="M9.8 29.5 C11.6 37.8 17.2 42 24 42 S36.4 37.8 38.2 29.5 L18.4 9.7" fill="none" stroke="#fff" strokeWidth="3.3" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9.8 29.5 29.6 9.7" fill="none" stroke="#fff" strokeWidth="3.3" strokeLinecap="round" />
      <ellipse cx="24" cy="31" rx="4.6" ry="5.7" fill={`url(#${id}egg)`} />
      <path d="M22.2 27.6a2.2 2.6 0 0 1 2.3-1.7" fill="none" stroke="#fff" strokeWidth="1.1" strokeLinecap="round" opacity=".9" />
      <path d="M33.5 6.5l.7 1.6 1.6.7-1.6.7-.7 1.6-.7-1.6-1.6-.7 1.6-.7z" fill="#ffe7b0" className="logo-twinkle" />
    </svg>
  );
}

export function Wordmark({ light = false, className = "" }: { light?: boolean; className?: string }) {
  return (
    <span className={`whitespace-nowrap tracking-[-0.02em] ${className}`}>
      <b className={`font-extrabold ${light ? "text-white" : "text-ink"}`} style={{ fontFamily: "var(--font-sans)" }}>Xact</b>
      <span className={`italic ${light ? "text-[#f0d49c]" : "bg-gradient-to-r from-[#1a92c9] to-[#0d5c63] bg-clip-text pr-0.5 text-transparent"}`} style={{ fontFamily: "var(--font-display)" }}>Nest</span>
    </span>
  );
}

export function Logo({ light = false, size = 36 }: { light?: boolean; size?: number }) {
  return (
    <Link href="/" aria-label="XactNest home" className="flex items-center gap-2.5 text-[1.5rem] leading-none">
      <LogoMark size={size} />
      <Wordmark light={light} />
    </Link>
  );
}

export const XACTPULSE_URL = "https://www.xactpulse.com/review/index.html";

export function PoweredBy({ light = true }: { light?: boolean }) {
  return (
    <a href={XACTPULSE_URL} target="_blank" rel="noopener"
      className={`group inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs transition ${light
        ? "border-white/15 bg-white/5 text-white/70 hover:border-[#f0d49c]/60 hover:text-white"
        : "border-line bg-white text-ink-soft hover:border-ink-soft hover:text-ink"}`}>
      <span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-[#f0d49c] opacity-60" /><span className="relative inline-flex h-2 w-2 rounded-full bg-[#e0b86a]" /></span>
      Powered by <b className={`font-semibold ${light ? "text-white" : "text-ink"}`}>XactPulse</b>
      <span aria-hidden className="transition group-hover:translate-x-0.5">↗</span>
    </a>
  );
}
