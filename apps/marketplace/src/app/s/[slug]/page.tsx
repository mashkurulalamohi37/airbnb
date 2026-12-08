"use client";
import { Suspense, use, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import type { PublicTenant } from "@/lib/types";
import { SearchBar } from "@/components/SearchBar";
import { Results } from "@/components/Results";

/** White-label booking site for one business: its colours, its name, only its inventory. */
function TenantSite({ slug }: { slug: string }) {
  const params = useSearchParams();
  const [tenant, setTenant] = useState<PublicTenant | null>(null);
  const [missing, setMissing] = useState(false);
  useEffect(() => { api<PublicTenant>("identity", `/public/tenants/${slug}`).then(setTenant).catch(() => setMissing(true)); }, [slug]);
  if (missing) return <p className="p-16 text-center">This booking site is not available.</p>;
  if (!tenant) return <div className="h-64 animate-pulse bg-line" />;
  const style = { "--brand": tenant.branding.primary_color ?? "#0e6e6b", "--brand-deep": tenant.branding.primary_color ?? "#0a4f4d",
    "--accent": tenant.branding.accent_color ?? "#d4613a" } as React.CSSProperties;
  return (
    <div style={style}>
      <section className="relative isolate overflow-hidden text-white">
        <img src="/photos/hero-2.jpg" alt="" className="absolute inset-0 -z-10 h-full w-full object-cover" />
        <div className="absolute inset-0 -z-10 opacity-85" style={{ background: "linear-gradient(110deg, var(--brand) 25%, transparent 110%)" }} />
        <div className="mx-auto max-w-7xl px-5 pb-24 pt-20">
          {tenant.branding.logo_url && <img src={tenant.branding.logo_url} alt="" className="mb-4 h-12" />}
          <h1 className="text-5xl sm:text-6xl">{tenant.name}</h1>
          {tenant.branding.tagline && <p className="mt-3 text-lg opacity-90">{tenant.branding.tagline}</p>}
        </div>
      </section>
      <div className="relative z-10 mx-auto -mt-12 max-w-7xl px-5">
        <SearchBar basePath={`/s/${slug}`} initial={Object.fromEntries(params.entries())} />
        <Results params={new URLSearchParams(params.toString())} fixed={{ tenant: slug }} />
      </div>
    </div>
  );
}

export default function Page({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  return <Suspense><TenantSite slug={slug} /></Suspense>;
}
