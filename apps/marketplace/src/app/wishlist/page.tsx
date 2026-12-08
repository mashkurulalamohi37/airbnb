"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Listing } from "@/lib/types";
import { ListingCard } from "@/components/ListingCard";
import { RequireAuth } from "@/components/RequireAuth";

function Saved() {
  const [items, setItems] = useState<Listing[] | null>(null);
  useEffect(() => { api<Listing[]>("catalog", "/me/wishlist").then(setItems); }, []);
  return (
    <div className="mx-auto max-w-7xl px-5 py-10">
      <h1 className="text-3xl">Saved places</h1>
      {items && items.length === 0 && <p className="mt-6 text-ink-soft">Tap “Save” on any place to keep it here.</p>}
      <div className="mt-6 grid gap-x-6 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">{items?.map((l) => <ListingCard key={l.id} l={l} />)}</div>
    </div>
  );
}

export default function Page() { return <RequireAuth><Saved /></RequireAuth>; }
