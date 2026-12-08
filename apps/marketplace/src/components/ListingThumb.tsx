"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Listing } from "@/lib/types";
import { Photo } from "./Photo";

const cache = new Map<string, Promise<Listing | null>>();

/** First photo of a listing, looked up by id (cached per page load). */
export function ListingThumb({ id, className = "" }: { id: string; className?: string }) {
  const [src, setSrc] = useState<string | null>(null);
  useEffect(() => {
    if (!cache.has(id)) cache.set(id, api<Listing>("catalog", `/listings/${id}`).catch(() => null));
    cache.get(id)!.then((l) => setSrc(l?.photos[0]?.url ?? null));
  }, [id]);
  return <Photo key={src ?? "none"} src={src} alt="" seed={id} className={className} />;
}
