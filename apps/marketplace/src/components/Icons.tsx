/** XactNest icons: 24px grid, crisp strokes with optional soft duotone fills for stay categories. */
const SHADES: Record<string, string[]> = {
  all: ["M16.2 7.8l-2.3 5.9-6.1 2.5 2.3-5.9z"],
  villa: ["M5 9.5h14V16H5z"],
  resort_room: ["M17.5 4.3a2.2 2.2 0 1 1 0 4.4 2.2 2.2 0 0 1 0-4.4z"],
  house: ["M6 11h12v9H6z"],
  apartment: ["M5 4.5h9V21H5z"],
  cabin: ["M4 20l6.5-14L17 20z"],
  cottage: ["M5 12c2-4.5 10-4.5 12 0v8H5z"],
  guesthouse: ["M5 9h14v12H5z", "M8 9a4 4 0 0 1 8 0z"],
  hotel_room: ["M3 16h18v3H3z", "M7 10.5h3.5V13H7z", "M13.5 10.5H17V13h-3.5z"],
  unique_stay: ["M4 19a8 8 0 0 1 16 0z"],
};

const P: Record<string, string[]> = {
  // property kinds
  all: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M16.2 7.8l-2.3 5.9-6.1 2.5 2.3-5.9z", "M12 12h.01"],
  beach: ["M3 18c2 0 2-1.5 4.5-1.5S10 18 12 18s2.5-1.5 4.5-1.5S19 18 21 18", "M12 15V5", "M12 5c-3 0-5.5 2-6 4.5h12C17.5 7 15 5 12 5z"],
  villa: ["M3.5 9.5L12 4.5l8.5 5", "M5 9.5V16M19 9.5V16M3 16h18", "M10 16v-3.5a2 2 0 0 1 4 0V16", "M3 19.5c1.8 0 2.2-1 4-1s2.2 1 4 1 2.2-1 4-1 2.2 1 4 1"],
  cabin: ["M3 20L10.5 4.5 18 20", "M2 20h19", "M8.5 20v-4.5a2 2 0 0 1 4 0V20", "M10.5 10.5v1.5", "M18.5 20v-3", "M16 17l2.5-4.5L21 17h-5z"],
  house: ["M3 11.5L12 4l9 7.5", "M16.5 5.5V8", "M5.5 10.5V20h13v-9.5", "M10 20v-5.5h4V20", "M7.5 13h1.5M15 13h1.5"],
  apartment: ["M5 21V4.5a1 1 0 0 1 1-1h7a1 1 0 0 1 1 1V21", "M14 9.5h4.5a1 1 0 0 1 1 1V21", "M8 7.5h3M8 11h3M8 14.5h3M16.5 13h1M16.5 16.5h1", "M8.5 21v-3h2v3M3 21h18"],
  hotel_room: ["M4 19v-7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v7", "M3 16h18v3H3z", "M7 13v-1.5a1 1 0 0 1 1-1h2.5a1 1 0 0 1 1 1V13M12.5 13v-1.5a1 1 0 0 1 1-1H16a1 1 0 0 1 1 1V13", "M12 3.5v2M10 7h4l-.6-1.8h-2.8z"],
  resort_room: ["M9 20c.3-4.5.8-8.2 2-11.5", "M11 8.5c-2.5-2.5-5.5-2-7-.2 2.2-.3 4.5.2 6 1.7", "M11 8.5c2.2-2.5 5.2-2 6.8-.2-2-.3-4.2.2-5.8 1.7", "M11 8.5c-1.5-3.2 0-5.2 1.8-5.5-1 1.8-1 3.6-.3 5.2", "M17.5 6.5a2.2 2.2 0 1 0 0 .01", "M3 20c2.2 0 2.8-1.2 5-1.2s2.8 1.2 5 1.2 2.8-1.2 5-1.2 2.5 1 3 1.2"],
  guesthouse: ["M8 9a4 4 0 0 1 8 0", "M12 3.5V5", "M4 9h16M5 9v12M19 9v12M3 21h18", "M9 21v-6c0-2 1.5-3.5 3-4.2 1.5.7 3 2.2 3 4.2v6", "M12 12.5v2"],
  cottage: ["M3.5 13C5 7.5 15 7.5 16.5 13", "M5 12.5V20h10v-7.5", "M8.5 20v-4.5a1.5 1.5 0 0 1 3 0V20", "M10 9.8h.01", "M15.5 18a2.3 2.3 0 0 1 4.5.6c0 .8-.6 1.4-1.4 1.4H15", "M3 20h18"],
  unique_stay: ["M3 19h18", "M4 19a8 8 0 0 1 16 0", "M9.5 19v-3.5a2.5 2.5 0 0 1 5 0V19", "M6.5 13.5l5.5-2.2 5.5 2.2", "M12 11v2", "M18.5 5l.5 1.2 1.2.5-1.2.5-.5 1.2-.5-1.2-1.2-.5 1.2-.5z"],
  city: ["M3 21h18", "M5 21V9l4-2v14", "M9 21V4l6 3v14", "M15 21v-9l4 2v7"],
  mountain: ["M2 20l7-12 4 6 3-4 6 10z", "M7.5 10.5l1.5 1.5 1.5-1.5"],
  heart: ["M12 20s-7-4.4-9.2-9A5 5 0 0 1 12 6a5 5 0 0 1 9.2 5C19 15.6 12 20 12 20z"],
  // review categories
  cleanliness: ["M5 21l4-9", "M9 12l6 3", "M7.5 15.5l6 3", "M14.5 3l-3 9", "M18 4l.5 1.5L20 6l-1.5.5L18 8l-.5-1.5L16 6l1.5-.5z"],
  accuracy: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M8 12l3 3 5-6"],
  checkin: ["M15 7a3 3 0 1 1-.01 0", "M12.5 9.5L4 18v2.5h3V19h2v-2h2l1.5-1.5"],
  communication: ["M4 5h16v11H9l-5 4z", "M8 10h8M8 13h5"],
  location: ["M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12z", "M12 6.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z"],
  value: ["M3 12V4h8l10 10-8 8z", "M7.5 7.5h.01"],
  // amenities
  wifi: ["M2 9a15 15 0 0 1 20 0", "M5 12.5a10.5 10.5 0 0 1 14 0", "M8.5 16a5 5 0 0 1 7 0", "M12 19.5h.01"],
  kitchen: ["M7 3v8a2 2 0 0 1-2 2v8", "M3 3v6a2 2 0 0 0 2 2", "M5 3v8", "M17 21V3c-2 0-3.5 3-3.5 7s1.5 5 3.5 5"],
  washer: ["M4 3h16v18H4z", "M12 10a4 4 0 1 0 0 8 4 4 0 0 0 0-8z", "M7 6h.01M10 6h.01"],
  dryer: ["M4 3h16v18H4z", "M12 9a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z", "M7 6h4"],
  air_conditioning: ["M12 2v20", "M4.5 6.5l15 11", "M19.5 6.5l-15 11", "M9 3.5l3 2.5 3-2.5M9 20.5l3-2.5 3 2.5"],
  heating: ["M8 21c-2.5-2-2.5-4.5 0-7s2.5-5 0-8", "M13 21c-2.5-2-2.5-4.5 0-7s2.5-5 0-8", "M18 21c-2.5-2-2.5-4.5 0-7s2.5-5 0-8"],
  workspace: ["M3 18h18", "M5 18V6h14v12", "M9 21h6"],
  tv: ["M3 6h18v12H3z", "M8 21h8", "M9 3l3 3 3-3"],
  pool: ["M3 17c2 0 2-1.5 4.5-1.5S10 17 12 17s2.5-1.5 4.5-1.5S19 17 21 17", "M3 21c2 0 2-1.5 4.5-1.5S10 21 12 21s2.5-1.5 4.5-1.5S19 21 21 21", "M8 14V5a2 2 0 0 1 4 0", "M16 14V5a2 2 0 0 0-4 0", "M8 9h8"],
  hot_tub: ["M3 13h18v3a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z", "M8 10c-1-1.5 1-2.5 0-4", "M12 10c-1-1.5 1-2.5 0-4", "M16 10c-1-1.5 1-2.5 0-4"],
  free_parking: ["M4 3h16v18H4z", "M9.5 17V7h3.5a3 3 0 0 1 0 6H9.5"],
  ev_charger: ["M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16", "M3 21h14", "M10.5 7L8 11.5h4L9.5 16", "M15 9h2a2 2 0 0 1 2 2v5a1 1 0 0 0 2 0V8l-2-2"],
  gym: ["M6 7v10M3 9.5v5M18 7v10M21 9.5v5", "M6 12h12"],
  breakfast: ["M4 9h13v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z", "M17 10.5h1.5a2.5 2.5 0 0 1 0 5H16.5", "M8 3c-1 1.5 1 2.5 0 4M12 3c-1 1.5 1 2.5 0 4", "M3 21h15"],
  bbq_grill: ["M4 9h16a8 8 0 0 1-16 0z", "M8 16.5L6 21M16 16.5l2 4.5", "M9 6c-1-1 1-2 0-3M15 6c-1-1 1-2 0-3"],
  fireplace: ["M3 21V5h18v16", "M3 9h18", "M12 20c-2.5 0-4-1.6-4-3.6 0-2 2-3 2-5 1.5 1 2 2 2 3 .8-.8 1-1.5 1-2.2 2 1.4 3 2.8 3 4.2 0 2-1.5 3.6-4 3.6z"],
  beach_access: ["M3 18c2 0 2-1.5 4.5-1.5S10 18 12 18s2.5-1.5 4.5-1.5S19 18 21 18", "M12 15V5", "M12 5c-3 0-5.5 2-6 4.5h12C17.5 7 15 5 12 5z"],
  lake_access: ["M2 19c2 0 2-1.5 4.5-1.5S9 19 11 19s2.5-1.5 4.5-1.5S20 19 22 19", "M4 15l5-8 3 4 2-2 6 6"],
  ski_in_out: ["M4 20l16-4", "M7 6.5a1.5 1.5 0 1 0 0-.01", "M9 9l3 3-2 4", "M12 12l4-1"],
  pets_allowed: ["M12 13c-3 0-5 3.5-5 5.5S9 21 12 20s5 1.5 5-1.5S15 13 12 13z", "M5.5 10a1.8 2.2 0 1 0 .1 0M18.5 10a1.8 2.2 0 1 0 .1 0M9 5.5a1.8 2.2 0 1 0 .1 0M15 5.5a1.8 2.2 0 1 0 .1 0"],
  step_free_access: ["M3 20h18", "M3 20l18-10", "M14 6a1.5 1.5 0 1 0 0-.01"],
  wide_doorways: ["M4 21V3h16v18", "M2 21h20", "M8 12h8M8 12l2-2M8 12l2 2M16 12l-2-2M16 12l-2 2"],
  accessible_bathroom: ["M10 4.5a1.5 1.5 0 1 0 0-.01", "M10 8v5h5l2 5", "M7.5 10.5a5.5 5.5 0 1 0 7 7"],
  crib: ["M4 4v17M20 4v17", "M4 9h16M4 18h16", "M8 9v9M12 9v9M16 9v9"],
  smoke_alarm: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z", "M12 12h.01"],
  carbon_monoxide_alarm: ["M4 4h16v16H4z", "M10.5 10.5a2 2 0 1 0 0 3M15 10.5a1.5 1.5 0 1 0 0 3 1.5 1.5 0 0 0 0-3z"],
  fire_extinguisher: ["M9 8h6v13H9z", "M12 8V5", "M12 5h4l2 2", "M10 3h4"],
  first_aid_kit: ["M3 7h18v13H3z", "M9 7V4h6v3", "M12 10.5v6M9 13.5h6"],
  self_check_in: ["M5 3h14v18H5z", "M9 12h6", "M12 9v6", "M14.5 7h.01"],
  garden: ["M12 21V11", "M12 11c0-4-3-6-7-6 0 4 3 6 7 6z", "M12 14c0-3 2.5-5 6-5 0 3-2.5 5-6 5z", "M5 21h14"],
  balcony: ["M3 12h18", "M4 12v8M8 12v8M12 12v8M16 12v8M20 12v8", "M3 20h18", "M7 12V4h10v8"],
  sea_view: ["M2 17c2 0 2-1.5 4.5-1.5S9 17 11 17s2.5-1.5 4.5-1.5S20 17 22 17", "M2 21c2 0 2-1.5 4.5-1.5S9 21 11 21s2.5-1.5 4.5-1.5S20 21 22 21", "M17 9a3 3 0 1 0-6 0", "M14 3v1.5M8.5 9H7M21 9h-1.5M18.2 4.8l-1 1M9.8 4.8l1 1"],
  essentials: ["M4 8h16v12H4z", "M9 8V5h6v3", "M4 13h16"],
  hot_water: ["M12 3s-6 6.5-6 11a6 6 0 0 0 12 0c0-4.5-6-11-6-11z", "M10 15a2 2 0 0 0 2 2"],
  hair_dryer: ["M14 6a5 5 0 1 0 0 10H4V6z", "M14 9a2 2 0 1 0 0 4", "M8 16l-1 5h3l1-5"],
  iron: ["M3 18h18c0-5-3-9-9-9H8", "M8 9V6h6", "M7 14h.01M11 14h.01"],
  coffee_maker: ["M6 3h12v4H6z", "M8 7v3h8V7", "M7 21h10", "M8 21v-5a4 4 0 0 1 8 0v5", "M12 11v2"],
  fridge: ["M6 2h12v20H6z", "M6 10h12", "M9 5v2M9 13v3"],
  microwave: ["M3 5h18v14H3z", "M6 8h9v8H6z", "M18 9h.01M18 12h.01M18 15h.01"],
  dishwasher: ["M5 3h14v18H5z", "M5 7h14", "M8 5h.01M11 5h.01", "M12 10a4 4 0 1 0 0 8 4 4 0 0 0 0-8z"],
  bathtub: ["M3 12h18v3a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z", "M6 12V5a2 2 0 0 1 4 0", "M7 20l-1 2M17 20l1 2"],
  safe: ["M4 4h16v16H4z", "M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z", "M12 9v1.5M15 12h-1.5M7 20v1M17 20v1"],
  luggage_dropoff: ["M6 7h12v13H6z", "M9 7V4h6v3", "M10 11v5M14 11v5", "M8 20v1.5M16 20v1.5"],
  long_stays: ["M4 5h16v16H4z", "M4 10h16", "M8 3v4M16 3v4", "M8 14h2M14 14h2M8 17h2"],
  outdoor_dining: ["M3 10h18", "M12 10v11", "M6 10l-2 11M18 10l2 11", "M12 3l7 4H5z"],
  room_service: ["M3 18h18", "M5 18a7 7 0 0 1 14 0", "M12 9V7", "M10 7h4"],
  airport_shuttle: ["M3 7h14l4 5v5H3z", "M3 12h18", "M7 17a2 2 0 1 0 4 0M15 17a2 2 0 1 0 4 0", "M7 7v5M12 7v5"],
  mountain_view: ["M2 20l7-12 4 6 3-4 6 10z", "M7.5 10.5l1.5 1.5 1.5-1.5"],
  city_view: ["M3 21h18", "M5 21V9l4-2v14", "M9 21V4l6 3v14", "M15 21v-9l4 2v7"],
  // ui
  share: ["M12 3v12", "M7.5 7.5L12 3l4.5 4.5", "M5 12v8h14v-8"],
  medal: ["M12 13a5 5 0 1 0 0-10 5 5 0 0 0 0 10z", "M8.5 12l-2 9 5.5-3 5.5 3-2-9", "M12 6l.9 1.8 2 .3-1.4 1.4.3 2L12 10.6l-1.8.9.3-2L9.1 8.1l2-.3z"],
  shield: ["M12 3l8 3v6c0 4.5-3.5 8-8 9-4.5-1-8-4.5-8-9V6z", "M8.5 12l2.5 2.5 4.5-5"],
  calendar: ["M4 5h16v16H4z", "M4 10h16", "M8 3v4M16 3v4"],
  key: ["M15 7a3 3 0 1 1-.01 0", "M12.5 9.5L4 18v2.5h3V19h2v-2h2l1.5-1.5"],
  chat: ["M4 5h16v11H9l-5 4z", "M8 10h8M8 13h5"],
  globe: ["M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z", "M3 12h18", "M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9z"],
  search: ["M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14z", "M20 20l-3.5-3.5"],
  chevron_left: ["M15 5l-7 7 7 7"],
  chevron_right: ["M9 5l7 7-7 7"],
  close: ["M5 5l14 14M19 5L5 19"],
  check: ["M5 12.5l4.5 4.5L19 7"],
};

export function Icon({ name, size = 22, className = "", strokeWidth = 1.6 }: { name: string; size?: number; className?: string; strokeWidth?: number }) {
  const paths = P[name] ?? P.check;
  const shades = SHADES[name];
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={strokeWidth}
      strokeLinecap="round" strokeLinejoin="round" aria-hidden className={`shrink-0 ${className}`}>
      {shades?.map((d, i) => <path key={`s${i}`} d={d} fill="currentColor" fillOpacity="0.16" stroke="none" />)}
      {paths.map((d, i) => <path key={i} d={d} />)}
    </svg>
  );
}

export function Heart({ filled, size = 24 }: { filled: boolean; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden className="drop-shadow-[0_1px_2px_rgba(0,0,0,.35)]">
      <path d={P.heart[0]} fill={filled ? "var(--color-clay)" : "rgba(0,0,0,.35)"} stroke="#fff" strokeWidth="1.8" strokeLinejoin="round" />
    </svg>
  );
}
