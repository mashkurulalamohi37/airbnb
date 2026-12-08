export type Listing = {
  id: string; tenant_id: string; title: string; property_type: string; description: string; city: string; country: string;
  address_line: string; lat: number | null; lng: number | null; max_guests: number; bedrooms: number; beds: number; bathrooms: number;
  amenities: string[]; house_rules: string; check_in_time: string; check_out_time: string; cancellation_policy: string;
  base_price: number; cleaning_fee: number; currency: string; photos: { url: string; caption: string }[]; status: string;
  rating_avg: number; rating_count: number; host_name?: string | null; host_slug?: string | null;
};
export type SearchPage = { items: Listing[]; total: number; page: number; page_size: number };
export type Quote = {
  listing_id: string; check_in: string; check_out: string; guests: number; available: boolean; nights: number;
  nightly: { date: string; price: number }[]; subtotal: number; discount: number; cleaning_fee: number; service_fee: number;
  taxes: number; total: number; currency: string; notes: string[]; cancellation_policy: string;
};
export type Booking = Omit<Quote, "available" | "nights" | "notes"> & {
  id: string; code: string; tenant_id: string; listing_title: string; guest_name: string; status: string;
  special_requests: string; hold_expires_at: string | null; confirmed_at: string | null; cancelled_at: string | null;
  cancelled_by: string | null; refund_amount: number; payment_intent_id: string | null; created_at: string;
};
export type User = { id: string; email: string; full_name: string; platform_role: string };
export type Notification = { id: string; kind: string; title: string; body: string; link: string | null; read_at: string | null; created_at: string };
export type Message = { id: string; sender_role: string; body: string; created_at: string };
export type PublicTenant = { id: string; name: string; slug: string; business_type: string;
  branding: { primary_color?: string; accent_color?: string; tagline?: string; logo_url?: string } };
export type Review = {
  id: string; listing_id: string; author_name: string; author_location: string; rating: number; body: string;
  stayed_on: string; source: string; created_at: string;
} & Partial<Record<ReviewCategory, number | null>>;
export type ReviewCategory = "cleanliness" | "accuracy" | "checkin" | "communication" | "location" | "value";
export type ReviewPage = {
  items: Review[]; total: number; rating_avg: number; rating_count: number;
  categories: Partial<Record<ReviewCategory, number>>; distribution: Record<string, number>;
};
