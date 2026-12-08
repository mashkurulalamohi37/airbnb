<template>
  <q-page padding>
    <div class="row items-center q-gutter-md q-mb-md">
      <div class="text-h4 col-12 col-sm">Reservations</div>
      <div class="col-12 col-sm-auto toggle-scroll"><q-btn-toggle v-model="status" no-caps no-wrap unelevated toggle-color="primary" color="grey-3" text-color="dark" @update:model-value="load"
        :options="[{ label: 'All', value: '' }, { label: 'Confirmed', value: 'confirmed' }, { label: 'In house', value: 'checked_in' }, { label: 'Being paid', value: 'held' }, { label: 'Cancelled', value: 'cancelled' }]" /></div>
    </div>
    <q-table flat bordered :rows="rows" :columns="cols" row-key="id" :loading="loading" :visible-columns="$q.screen.lt.sm ? ['guest', 'status'] : cols.map((c) => c.name)" @row-click="(_e: any, r: any) => open(r)" :pagination="{ rowsPerPage: 25 }">
      <template #body-cell-guest="p"><q-td :props="p"><div>{{ p.value }}</div><div v-if="$q.screen.lt.sm" class="text-caption text-grey-7 ellipsis" style="max-width: 190px">{{ p.row.listing_title }}</div><div v-if="$q.screen.lt.sm" class="text-caption text-grey-7">{{ day(p.row.check_in) }} → {{ day(p.row.check_out) }}</div></q-td></template>
      <template #body-cell-status="p"><q-td :props="p"><StatusChip :status="p.value" /></q-td></template>
      <template #no-data><div class="full-width text-center q-pa-lg text-grey-7">No reservations match.</div></template>
    </q-table>
    <q-dialog v-model="show">
      <q-card v-if="sel" style="width: 520px; max-width: 95vw">
        <q-card-section class="row items-center"><div class="text-h6 col">{{ sel.code }}</div><StatusChip :status="sel.status" /></q-card-section>
        <q-card-section class="q-pt-none">
          <div class="text-subtitle1">{{ sel.guest_name || sel.guest_email }}</div>
          <div class="text-grey-7">{{ sel.guest_email }} · {{ sel.guests }} guests</div>
          <div class="q-mt-sm">{{ sel.listing_title }}</div>
          <div>{{ day(sel.check_in) }} → {{ day(sel.check_out) }} ({{ sel.nightly.length }} nights)</div>
          <div v-if="sel.special_requests" class="q-mt-sm bg-grey-2 q-pa-sm rounded-borders">“{{ sel.special_requests }}”</div>
          <q-separator class="q-my-md" />
          <div class="row"><div class="col text-grey-7">Guest paid</div><div>{{ money(sel.total, sel.currency) }}</div></div>
          <div class="row"><div class="col text-grey-7">Stay value (before commission)</div><div>{{ money(sel.total - sel.service_fee - sel.taxes, sel.currency) }}</div></div>
          <div v-if="sel.refund_amount" class="row text-negative"><div class="col">Refunded</div><div>{{ money(sel.refund_amount, sel.currency) }}</div></div>
          <div v-if="sel.cancel_reason" class="text-caption text-grey-7 q-mt-sm">Cancelled by {{ sel.cancelled_by }}: {{ sel.cancel_reason }}</div>
        </q-card-section>
        <q-card-actions align="right">
          <q-btn flat label="Message guest" icon="forum" :to="`/inbox?booking=${sel.id}`" v-if="['confirmed','checked_in','completed'].includes(sel.status)" />
          <q-btn v-if="sel.status === 'confirmed'" flat color="negative" label="No-show" @click="act('no-show')" />
          <q-btn v-if="sel.status === 'confirmed' && s.canManage" flat color="negative" label="Cancel" @click="cancel" />
          <q-btn v-if="sel.status === 'confirmed'" unelevated color="primary" label="Check in" @click="act('check-in')" />
          <q-btn v-if="sel.status === 'checked_in'" unelevated color="primary" label="Check out" @click="act('check-out')" />
        </q-card-actions>
      </q-card>
    </q-dialog>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useQuasar } from "quasar";
import { api, day, money } from "@/api";
import { useSession } from "@/stores/session";
import StatusChip from "@/components/StatusChip.vue";
const props = defineProps<{ id?: string }>();
const s = useSession(); const $q = useQuasar();
const rows = ref<any[]>([]); const loading = ref(false); const status = ref("");
const sel = ref<any>(null); const show = ref(false);
const cols = [
  { name: "code", label: "Ref", field: "code", align: "left" as const },
  { name: "guest", label: "Guest", field: (r: any) => r.guest_name || r.guest_email, align: "left" as const },
  { name: "listing", label: "Listing", field: "listing_title", align: "left" as const },
  { name: "in", label: "Arrive", field: "check_in", format: day, sortable: true },
  { name: "out", label: "Leave", field: "check_out", format: day },
  { name: "total", label: "Total", field: (r: any) => money(r.total, r.currency) },
  { name: "status", label: "Status", field: "status", align: "left" as const },
];
async function load() { loading.value = true; rows.value = await api("booking", `/host/bookings${status.value ? `?status=${status.value}` : ""}`); loading.value = false; }
function open(r: any) { sel.value = r; show.value = true; }
async function act(a: string) {
  try { sel.value = await api("booking", `/host/bookings/${sel.value.id}/${a}`, { method: "POST" }); load(); }
  catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
}
function cancel() {
  $q.dialog({ title: "Cancel this booking?", message: "The guest gets a full refund when the host cancels. Tell them why:", prompt: { model: "", type: "text" }, cancel: true })
    .onOk(async (reason: string) => {
      try { sel.value = await api("booking", `/host/bookings/${sel.value.id}/cancel`, { json: { reason } }); load(); }
      catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
    });
}
async function openFromRoute() { if (props.id) { try { open(await api("booking", `/host/bookings/${props.id}`)); } catch { /* not ours */ } } }
watch(() => props.id, openFromRoute);
onMounted(() => { load(); openFromRoute(); });
</script>
