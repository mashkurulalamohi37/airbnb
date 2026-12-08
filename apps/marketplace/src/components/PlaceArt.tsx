/** Original generated artwork used until a host uploads photos: a landscape built from the listing id. */
const PALETTES = [
  ["#0e6e6b", "#7fb7a4", "#f2d6a2"], ["#1d3557", "#457b9d", "#f1c27d"], ["#5d7b4b", "#a7c4a0", "#f4e3c1"],
  ["#8c3b2e", "#d4613a", "#f7d9b0"], ["#3d405b", "#81b29a", "#f2cc8f"], ["#264653", "#2a9d8f", "#e9c46a"],
];

function hash(s: string) { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) | 0; return Math.abs(h); }

export function PlaceArt({ seed, type, className = "" }: { seed: string; type?: string; className?: string }) {
  const h = hash(seed);
  const [deep, mid, sky] = PALETTES[h % PALETTES.length];
  const peak = 30 + (h % 25);
  const sun = 20 + (h % 60);
  const water = ["villa", "resort_room", "house", "apartment"].includes(type ?? "");
  return (
    <svg viewBox="0 0 100 70" preserveAspectRatio="xMidYMid slice" className={className} role="img" aria-label="Illustration of the place">
      <rect width="100" height="70" fill={sky} />
      <circle cx={sun} cy="18" r="7" fill="#fff8e7" opacity=".9" />
      <path d={`M0 52 L${peak - 18} 30 L${peak} 42 L${peak + 22} 22 L100 46 L100 70 L0 70Z`} fill={mid} />
      <path d={`M0 60 Q30 ${48 + (h % 6)} 55 58 T100 55 L100 70 L0 70Z`} fill={deep} />
      {water && <path d="M0 64 Q25 61 50 64 T100 64 L100 70 L0 70Z" fill="#ffffff" opacity=".25" />}
      <g transform={`translate(${55 + (h % 20)} ${44 + (h % 5)})`} fill="#fffdf9">
        <path d="M0 8 L7 1 L14 8 V15 H0Z" /><rect x="5" y="10" width="4" height="5" fill={deep} />
      </g>
    </svg>
  );
}
