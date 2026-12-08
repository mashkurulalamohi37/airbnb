"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Notification } from "@/lib/types";
import { RequireAuth } from "@/components/RequireAuth";

function List() {
  const [items, setItems] = useState<Notification[] | null>(null);
  const load = () => api<Notification[]>("comms", "/notifications").then(setItems);
  useEffect(() => { load(); }, []);
  return (
    <div className="mx-auto max-w-3xl px-5 py-10">
      <div className="flex items-center justify-between"><h1 className="text-3xl">Notifications</h1>
        <button className="btn btn-ghost !py-2 text-sm" onClick={async () => { await api("comms", "/notifications/read-all", { method: "POST" }); load(); }}>Mark all read</button></div>
      {items?.length === 0 && <p className="mt-6 text-ink-soft">You&apos;re all caught up.</p>}
      <ul className="mt-6 space-y-3">{items?.map((n) => (
        <li key={n.id} className={`card p-4 ${n.read_at ? "opacity-70" : ""}`}>
          <Link href={n.link ?? "#"} className="block"><p className="font-semibold">{!n.read_at && <span className="mr-2 inline-block h-2 w-2 rounded-full bg-clay" />}{n.title}</p>
            <p className="text-sm text-ink-soft">{n.body}</p><p className="mt-1 text-xs text-ink-soft">{new Date(n.created_at).toLocaleString()}</p></Link>
        </li>))}</ul>
    </div>
  );
}

export default function Page() { return <RequireAuth><List /></RequireAuth>; }
