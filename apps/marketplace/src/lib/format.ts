export const money = (minor: number, currency = "USD") =>
  new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: minor % 100 === 0 ? 0 : 2 }).format(minor / 100);

export const niceDate = (iso: string) =>
  new Date(iso + (iso.length === 10 ? "T00:00:00" : "")).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

export const label = (s: string) => s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

export const addDays = (d: Date, n: number) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
export const isoDay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export const STATUS_STYLE: Record<string, string> = {
  held: "bg-amber-100 text-amber-900", confirmed: "bg-emerald-100 text-emerald-900", checked_in: "bg-sky-100 text-sky-900",
  completed: "bg-stone-200 text-stone-800", cancelled: "bg-rose-100 text-rose-900", expired: "bg-stone-200 text-stone-600",
  no_show: "bg-rose-100 text-rose-900",
};
export const monthYear = (ym: string) => (ym ? new Date(`${ym}-01T00:00:00`).toLocaleDateString("en-US", { month: "long", year: "numeric" }) : "");
