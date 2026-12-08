"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useAuth } from "@/lib/auth";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const router = useRouter();
  const next = useSearchParams().get("next") ?? "/";
  const [form, setForm] = useState({ email: "", password: "", name: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      if (mode === "login") await login(form.email, form.password);
      else await register(form.email, form.password, form.name);
      router.replace(next.startsWith("/") ? next : "/");
    } catch (err) { setError((err as Error).message); setBusy(false); }
  }

  return (
    <div className="mx-auto grid max-w-6xl items-stretch gap-0 px-5 py-12 lg:grid-cols-2">
      <div className="relative hidden overflow-hidden rounded-l-[1.6rem] lg:block">
        <img src="/photos/suite-2.jpg" alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 to-transparent" />
        <p className="absolute bottom-8 left-8 right-8 text-3xl text-white" style={{ fontFamily: "var(--font-display)" }}>“Somewhere good to land, wherever you&apos;re headed.”</p>
      </div>
      <form onSubmit={submit} className="card shadow-soft space-y-4 rounded-[1.6rem] p-8 sm:p-10 lg:rounded-l-none">
        <h1 className="text-3xl">{mode === "login" ? "Welcome back" : "Create your account"}</h1>
        {mode === "register" && <div><label className="label" htmlFor="name">Full name</label>
          <input id="name" required className="field" autoComplete="name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>}
        <div><label className="label" htmlFor="email">Email</label>
          <input id="email" type="email" required className="field" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
        <div><label className="label" htmlFor="pw">Password</label>
          <input id="pw" type="password" required minLength={mode === "register" ? 8 : 1} className="field" autoComplete={mode === "login" ? "current-password" : "new-password"}
            value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          {mode === "register" && <p className="mt-1 text-xs text-ink-soft">At least 8 characters.</p>}</div>
        {error && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-900" role="alert">{error}</p>}
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? "One moment…" : mode === "login" ? "Sign in" : "Create account"}</button>
        <p className="text-center text-sm text-ink-soft">{mode === "login"
          ? <>New here? <Link className="underline" href={`/register?next=${encodeURIComponent(next)}`}>Create an account</Link></>
          : <>Already have one? <Link className="underline" href={`/login?next=${encodeURIComponent(next)}`}>Sign in</Link></>}</p>
        {mode === "login" && <p className="text-center text-xs text-ink-soft">Demo guest: guest@xactnest.app / guest12345</p>}
      </form>
    </div>
  );
}
