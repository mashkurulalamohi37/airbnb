"use client";
import { useState } from "react";
import { label } from "@/lib/format";
import { Icon } from "../Icons";
import { Modal } from "./Modal";

const GROUPS: [string, string[]][] = [
  ["Scenic views", ["sea_view", "mountain_view", "city_view"]],
  ["Bathroom", ["hot_water", "hair_dryer", "bathtub", "essentials"]],
  ["Bedroom and laundry", ["washer", "dryer", "iron", "crib"]],
  ["Internet and office", ["wifi", "workspace", "tv"]],
  ["Heating and cooling", ["air_conditioning", "heating", "fireplace"]],
  ["Kitchen and dining", ["kitchen", "fridge", "microwave", "dishwasher", "coffee_maker", "breakfast", "bbq_grill", "outdoor_dining"]],
  ["Outdoor and wellness", ["pool", "hot_tub", "garden", "balcony", "beach_access", "lake_access", "ski_in_out", "gym"]],
  ["Parking and arrival", ["free_parking", "ev_charger", "self_check_in", "luggage_dropoff", "airport_shuttle"]],
  ["Services", ["room_service", "long_stays", "pets_allowed", "safe"]],
  ["Accessibility", ["step_free_access", "wide_doorways", "accessible_bathroom"]],
  ["Home safety", ["smoke_alarm", "carbon_monoxide_alarm", "fire_extinguisher", "first_aid_kit"]],
];
const SAFETY = ["smoke_alarm", "carbon_monoxide_alarm", "fire_extinguisher", "first_aid_kit"];
const NAMES: Record<string, string> = { wifi: "Wifi", tv: "TV", bbq_grill: "BBQ grill", ev_charger: "EV charger", ski_in_out: "Ski-in / ski-out",
  self_check_in: "Self check-in", carbon_monoxide_alarm: "Carbon monoxide alarm", essentials: "Towels, sheets, soap and toilet paper",
  long_stays: "Long stays allowed", luggage_dropoff: "Luggage drop-off allowed", safe: "In-room safe", hot_water: "Hot water" };
export const amenityName = (a: string) => NAMES[a] ?? label(a);

/** Headline amenities first, so the short list shows what makes this place special. */
const HEADLINE = ["sea_view", "mountain_view", "city_view", "pool", "hot_tub", "beach_access", "lake_access", "ski_in_out", "fireplace",
  "breakfast", "kitchen", "wifi", "workspace", "free_parking", "self_check_in", "air_conditioning", "garden", "balcony"];

export function Amenities({ items }: { items: string[] }) {
  const [open, setOpen] = useState(false);
  const ordered = [...items].sort((a, b) => (HEADLINE.indexOf(a) + 1 || 99) - (HEADLINE.indexOf(b) + 1 || 99));
  const missing = SAFETY.filter((a) => !items.includes(a));
  const row = (a: string, off = false) => (
    <li key={a} className={`flex items-center gap-4 py-2.5 ${off ? "text-ink-soft line-through decoration-ink-soft/60" : ""}`}>
      <Icon name={a} size={24} className={off ? "text-ink-soft/60" : "text-ink"} />{amenityName(a)}
    </li>
  );
  return (
    <section id="amenities" className="scroll-mt-24 border-t border-line pt-10">
      <h2 className="text-2xl sm:text-[1.7rem]">What this place offers</h2>
      <ul className="mt-5 grid gap-x-8 sm:grid-cols-2">{ordered.slice(0, 10).map((a) => row(a))}{ordered.length <= 10 && missing.slice(0, 1).map((a) => row(a, true))}</ul>
      {ordered.length > 10 && <button onClick={() => setOpen(true)} className="btn btn-ghost mt-6 !rounded-xl !px-6 font-semibold">Show all {items.length} amenities</button>}
      {open && (
        <Modal title="What this place offers" onClose={() => setOpen(false)}>
          {GROUPS.map(([g, keys]) => {
            const have = keys.filter((k) => items.includes(k));
            if (!have.length) return null;
            return <div key={g} className="mb-6"><h3 className="text-lg">{g}</h3><ul className="mt-1 divide-y divide-line">{have.map((a) => row(a))}</ul></div>;
          })}
          {missing.length > 0 && <div><h3 className="text-lg">Not included</h3><ul className="mt-1 divide-y divide-line">{missing.map((a) => row(a, true))}</ul></div>}
        </Modal>
      )}
    </section>
  );
}
