<template>
  <q-page padding>
    <div class="row items-center q-gutter-md q-mb-md">
      <div class="text-h4 col-12 col-sm-auto">Calendar & pricing</div>
      <q-select class="col-12 col-sm" style="max-width: 360px" v-model="listingId" :options="listings" emit-value map-options outlined dense label="Listing" @update:model-value="pick" />
    </div>
    <q-banner v-if="!listings.length && loaded" class="bg-grey-2" rounded>Publish a listing to manage its calendar.</q-banner>
    <div v-if="listingId" class="row q-col-gutter-lg">
      <div class="col-12 col-lg-8">
        <q-card flat bordered><q-card-section>
          <div class="row items-center q-mb-sm">
            <q-btn flat round icon="chevron_left" @click="shift(-28)" aria-label="Earlier" />
            <div class="col text-center text-subtitle1">{{ day(start) }} – {{ day(endLabel) }}</div>
            <q-btn flat round icon="chevron_right" @click="shift(28)" aria-label="Later" />
          </div>
          <div class="cal">
            <div v-for="w in ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']" :key="w" class="text-caption text-grey-7 text-center">{{ w }}</div>
            <div v-for="n in pad" :key="'p' + n" />
            <div v-for="d in days" :key="d.date" :class="['cell', d.status]" :title="d.booking_code ?? d.status">
              <div class="text-caption">{{ new Date(d.date + 'T00:00:00').getDate() }}</div>
              <div class="text-weight-medium">{{ money(d.price, pricing?.currency) }}</div>
              <div class="text-caption ellipsis gt-xs">{{ d.booking_code ?? (d.status === 'available' ? '' : nice(d.status)) }}</div>
            </div>
          </div>
          <div class="row q-gutter-md q-mt-sm text-caption"><span><span class="dot available" /> Open</span><span><span class="dot booked" /> Booked</span>
            <span><span class="dot held" /> Being paid</span><span><span class="dot blocked" /> Blocked</span></div>
        </q-card-section></q-card>
      </div>
      <div class="col-12 col-lg-4 q-gutter-y-md">
        <q-card flat bordered v-if="pricing"><q-form @submit="savePricing"><q-card-section class="q-gutter-sm">
          <div class="text-subtitle1 text-weight-medium">Pricing rules</div>
          <div class="text-caption text-grey-7">Base {{ money(pricing.base_price, pricing.currency) }} / night (edit on the listing)</div>
          <q-input v-model.number="weekend" type="number" step="0.01" label="Friday & Saturday price (optional)" outlined dense :readonly="!s.canManage" />
          <div class="row q-col-gutter-sm">
            <q-input class="col-6" v-model.number="pricing.min_nights" type="number" label="Min nights" outlined dense :readonly="!s.canManage" />
            <q-input class="col-6" v-model.number="pricing.max_nights" type="number" label="Max nights" outlined dense :readonly="!s.canManage" />
            <q-input class="col-6" v-model.number="pricing.weekly_discount_pct" type="number" label="Weekly discount %" outlined dense :readonly="!s.canManage" />
            <q-input class="col-6" v-model.number="pricing.monthly_discount_pct" type="number" label="Monthly discount %" outlined dense :readonly="!s.canManage" />
          </div>
          <q-btn v-if="s.canManage" type="submit" color="primary" unelevated label="Save rules" />
        </q-card-section></q-form></q-card>
        <q-card flat bordered><q-card-section class="q-gutter-sm">
          <div class="text-subtitle1 text-weight-medium">Seasonal prices</div>
          <q-list dense separator><q-item v-for="r in seasons" :key="r.id">
            <q-item-section><q-item-label>{{ r.label || 'Season' }} · {{ money(r.nightly_price, pricing?.currency) }}</q-item-label>
              <q-item-label caption>{{ day(r.start_date) }} → {{ day(r.end_date) }}</q-item-label></q-item-section>
            <q-item-section side v-if="s.canManage"><q-btn flat dense round icon="delete" @click="del('seasonal-rates', r.id)" aria-label="Delete season" /></q-item-section>
          </q-item></q-list>
          <q-form v-if="s.canManage" @submit="addSeason" class="row q-col-gutter-sm">
            <q-input class="col-12" v-model="season.label" label="Label, e.g. Eid holidays" outlined dense />
            <q-input class="col-6" v-model="season.start_date" type="date" label="From" stack-label outlined dense />
            <q-input class="col-6" v-model="season.end_date" type="date" label="Until (checkout)" stack-label outlined dense />
            <q-input class="col-8" v-model.number="season.price" type="number" step="0.01" label="Nightly price" outlined dense />
            <div class="col-4"><q-btn type="submit" outline color="primary" label="Add" class="full-width" /></div>
          </q-form>
        </q-card-section></q-card>
        <q-card flat bordered><q-card-section class="q-gutter-sm">
          <div class="text-subtitle1 text-weight-medium">Blocked dates</div>
          <q-list dense separator><q-item v-for="b in blocks" :key="b.id">
            <q-item-section><q-item-label>{{ nice(b.reason) }}</q-item-label><q-item-label caption>{{ day(b.start_date) }} → {{ day(b.end_date) }} {{ b.note }}</q-item-label></q-item-section>
            <q-item-section side v-if="s.canManage"><q-btn flat dense round icon="lock_open" @click="del('blocks', b.id)" aria-label="Unblock" /></q-item-section>
          </q-item></q-list>
          <q-form v-if="s.canManage" @submit="addBlock" class="row q-col-gutter-sm">
            <q-input class="col-6" v-model="block.start_date" type="date" label="From" stack-label outlined dense />
            <q-input class="col-6" v-model="block.end_date" type="date" label="Until" stack-label outlined dense />
            <q-select class="col-8" v-model="block.reason" :options="['owner_use','maintenance','other']" outlined dense label="Reason" />
            <div class="col-4"><q-btn type="submit" outline color="primary" label="Block" class="full-width" /></div>
          </q-form>
        </q-card-section></q-card>
      </div>
    </div>
  </q-page>
</template>
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { useQuasar } from "quasar";
import { api, day, money, nice } from "@/api";
import { useSession } from "@/stores/session";
const props = defineProps<{ id?: string }>();
const s = useSession(); const $q = useQuasar(); const router = useRouter();
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const monday = () => { const d = new Date(); d.setDate(d.getDate() - ((d.getDay() + 6) % 7)); return iso(d); };
const listings = ref<{ value: string; label: string }[]>([]); const loaded = ref(false);
const listingId = ref<string | undefined>(props.id);
const start = ref(monday()); const days = ref<any[]>([]); const pricing = ref<any>(null);
const weekend = ref<number | null>(null); const seasons = ref<any[]>([]); const blocks = ref<any[]>([]);
const season = reactive({ label: "", start_date: "", end_date: "", price: 0 });
const block = reactive({ start_date: "", end_date: "", reason: "owner_use" });
const pad = computed(() => (new Date(start.value + "T00:00:00").getDay() + 6) % 7);
const endLabel = computed(() => days.value.at(-1)?.date ?? start.value);
const err = (e: any) => $q.notify({ type: "negative", message: e.message });
async function loadAll() {
  if (!listingId.value) return;
  const id = listingId.value;
  [days.value, pricing.value, seasons.value, blocks.value] = await Promise.all([
    api("booking", `/host/listings/${id}/calendar?start=${start.value}&days=42`), api("booking", `/host/listings/${id}/pricing`),
    api("booking", `/host/listings/${id}/seasonal-rates`), api("booking", `/host/listings/${id}/blocks`)]);
  weekend.value = pricing.value.weekend_price ? pricing.value.weekend_price / 100 : null;
}
function pick(id: string) { router.replace(`/calendar/${id}`); listingId.value = id; loadAll().catch(err); }
function shift(n: number) { const d = new Date(start.value + "T00:00:00"); d.setDate(d.getDate() + n); start.value = iso(d); loadAll().catch(err); }
async function savePricing() {
  try {
    const p = pricing.value;
    await api("booking", `/host/listings/${listingId.value}/pricing`, { method: "PUT", json: { weekend_price: weekend.value ? Math.round(weekend.value * 100) : null,
      min_nights: p.min_nights, max_nights: p.max_nights, weekly_discount_pct: p.weekly_discount_pct, monthly_discount_pct: p.monthly_discount_pct } });
    $q.notify({ type: "positive", message: "Pricing saved" }); loadAll();
  } catch (e) { err(e); }
}
async function addSeason() {
  try { await api("booking", `/host/listings/${listingId.value}/seasonal-rates`, { json: { label: season.label, start_date: season.start_date, end_date: season.end_date, nightly_price: Math.round(season.price * 100) } }); loadAll(); }
  catch (e) { err(e); }
}
async function addBlock() {
  try { await api("booking", `/host/listings/${listingId.value}/blocks`, { json: { ...block } }); loadAll(); } catch (e) { err(e); }
}
async function del(kind: string, id: string) { try { await api("booking", `/host/${kind}/${id}`, { method: "DELETE" }); loadAll(); } catch (e) { err(e); } }
onMounted(async () => {
  const all = await api<any[]>("catalog", "/host/listings?status=published");
  listings.value = all.map((l) => ({ value: l.id, label: l.title }));
  if (!listingId.value && all.length) listingId.value = all[0].id;
  loaded.value = true;
  loadAll().catch(err);
});
</script>
<style scoped>
.cal { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 4px; }
.cell { border-radius: 8px; padding: 6px; min-height: 68px; background: #eef6f4; border: 1px solid #d5e6e2; }
.cell.booked { background: #0e6e6b; color: white; border-color: #0e6e6b; }
.cell.held { background: #fbe7c6; border-color: #e9c27d; }
.cell.blocked { background: repeating-linear-gradient(45deg, #eceae6, #eceae6 6px, #e0ddd7 6px, #e0ddd7 12px); color: #555; }
@media (max-width: 599px) { .cal { gap: 3px; } .cell { padding: 4px 3px; min-height: 52px; font-size: 11px; } .cell .text-weight-medium { font-size: 10.5px; letter-spacing: -.02em; } }
.dot { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 4px; vertical-align: middle; }
.dot.available { background: #eef6f4; border: 1px solid #c5ddd8; } .dot.booked { background: #0e6e6b; } .dot.held { background: #fbe7c6; } .dot.blocked { background: #dcd9d3; }
</style>
