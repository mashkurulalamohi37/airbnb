"use client";
import { useEffect, useRef, useState } from "react";
import { PlaceArt } from "./PlaceArt";

/** A photo that tries `fallback` if the file is missing, then falls back to generated art. */
export function Photo({ src, alt, seed, type, className = "", eager = false, fallback }:
  { src?: string | null; alt: string; seed: string; type?: string; className?: string; eager?: boolean; fallback?: string }) {
  const [tries, setTries] = useState(0);
  const ref = useRef<HTMLImageElement>(null);
  const current = tries === 0 ? src : tries === 1 ? fallback : null;
  const fail = () => setTries((t) => (t === 0 && fallback ? 1 : 2));
  // An image can fail before React hydrates and attaches onError; catch that case after mount.
  useEffect(() => {
    const img = ref.current;
    if (img && img.complete && img.naturalWidth === 0) fail();
  }, [current]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!current) return <PlaceArt seed={seed} type={type} className={className} />;
  return <img ref={ref} key={current} src={current} alt={alt} loading={eager ? "eager" : "lazy"} decoding="async"
    onError={fail} className={`object-cover ${className}`} />;
}
