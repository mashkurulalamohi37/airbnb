"use client";
import { useRouter } from "next/navigation";
import { useEffect, useSyncExternalStore } from "react";
import { api } from "./api";
import { useAuth } from "./auth";
import type { Listing } from "./types";

/** One shared copy of the signed-in guest's saved stays, so every heart on the page agrees. */
let ids = new Set<string>();
let loadedFor: string | null = null;
const subs = new Set<() => void>();
const emit = () => subs.forEach((f) => f());
const subscribe = (f: () => void) => { subs.add(f); return () => { subs.delete(f); }; };

export function useSaved() {
  const { user } = useAuth();
  const router = useRouter();
  const snapshot = useSyncExternalStore(subscribe, () => ids, () => ids);
  useEffect(() => {
    if (!user) { if (loadedFor) { ids = new Set(); loadedFor = null; emit(); } return; }
    if (loadedFor === user.id) return;
    loadedFor = user.id;
    api<Listing[]>("catalog", "/me/wishlist").then((w) => { ids = new Set(w.map((l) => l.id)); emit(); }).catch(() => { loadedFor = null; });
  }, [user]);

  async function toggle(id: string) {
    if (!user) { router.push(`/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`); return; }
    const on = ids.has(id);
    ids = new Set(ids); if (on) ids.delete(id); else ids.add(id);
    emit();
    try { await api("catalog", `/me/wishlist/${id}`, { method: on ? "DELETE" : "PUT" }); }
    catch { ids = new Set(ids); if (on) ids.add(id); else ids.delete(id); emit(); }
  }
  return { isSaved: (id: string) => snapshot.has(id), toggle };
}

/** Our "Guest favourite" mark: consistently loved, with enough reviews to mean it. */
export const isFavourite = (l: Listing) => l.rating_avg >= 4.75 && l.rating_count >= 10;
