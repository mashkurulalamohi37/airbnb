<template>
  <q-page padding>
    <div class="row items-center q-mb-md"><div class="text-h4 col">Listings</div>
      <q-btn v-if="s.canManage" color="primary" unelevated icon="add" label="New listing" @click="create" /></div>
    <q-table flat bordered :rows="rows" :columns="cols" row-key="id" :visible-columns="$q.screen.lt.sm ? ['title', 'status', 'actions'] : cols.map((c) => c.name)" :loading="loading" :pagination="{ rowsPerPage: 20 }" @row-click="(_e: any, r: any) => router.push(`/listings/${r.id}`)">
      <template #body-cell-title="p"><q-td :props="p"><div class="row items-center no-wrap q-gutter-sm">
        <img v-if="p.row.photos[0]" :src="photoUrl(p.row.photos[0].url)" class="thumb" alt="" /><div v-else class="thumb" />
        <div class="col" style="white-space: normal"><div class="text-weight-medium">{{ p.value }}</div><div v-if="$q.screen.lt.sm" class="text-caption text-grey-7">{{ p.row.city }} · {{ money(p.row.base_price, p.row.currency) }}</div></div></div></q-td></template>
      <template #body-cell-status="p"><q-td :props="p"><StatusChip :status="p.value" /></q-td></template>
      <template #body-cell-actions="p"><q-td :props="p" @click.stop>
        <q-btn v-if="s.canManage && ['draft','paused'].includes(p.row.status)" flat dense color="positive" label="Publish" @click="act(p.row, 'publish')" />
        <q-btn v-if="s.canManage && p.row.status === 'published'" flat dense color="warning" label="Pause" @click="act(p.row, 'pause')" />
        <q-btn v-if="p.row.status === 'published'" flat dense icon="calendar_month" :to="`/calendar/${p.row.id}`" aria-label="Calendar" />
      </q-td></template>
      <template #no-data><div class="full-width text-center q-pa-lg text-grey-7">No listings yet. Create one to get started.</div></template>
    </q-table>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useQuasar } from "quasar";
import { api, money, nice, photoUrl } from "@/api";
import { useSession } from "@/stores/session";
import StatusChip from "@/components/StatusChip.vue";
const s = useSession(); const router = useRouter(); const $q = useQuasar();
const rows = ref<any[]>([]); const loading = ref(true);
const cols = [
  { name: "title", label: "Listing", field: "title", align: "left" as const, sortable: true },
  { name: "type", label: "Type", field: (r: any) => nice(r.property_type), align: "left" as const },
  { name: "city", label: "Location", field: (r: any) => `${r.city}${r.country ? ", " + r.country : ""}`, align: "left" as const },
  { name: "price", label: "Base / night", field: (r: any) => money(r.base_price, r.currency), sortable: true },
  { name: "status", label: "Status", field: "status", align: "left" as const },
  { name: "actions", label: "", field: "id" },
];
async function load() { loading.value = true; rows.value = await api("catalog", "/host/listings"); loading.value = false; }
async function act(r: any, a: string) {
  try { await api("catalog", `/host/listings/${r.id}/${a}`, { method: "POST" }); $q.notify({ type: "positive", message: `${nice(a)}ed` }); load(); }
  catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
}
function create() {
  $q.dialog({ title: "New listing", message: "Give it a working title. You can change everything later.", prompt: { model: "", type: "text" }, cancel: true })
    .onOk(async (title: string) => {
      try { const l = await api("catalog", "/host/listings", { json: { title } }); router.push(`/listings/${l.id}`); }
      catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
    });
}
onMounted(load);
</script>
