<template>
  <q-page padding>
    <div class="text-h4 q-mb-lg">Tenants</div>
    <q-table flat bordered :rows="rows" :columns="cols" :visible-columns="$q.screen.lt.sm ? ['name', 'status', 'actions'] : cols.map((c) => c.name)" row-key="id" :pagination="{ rowsPerPage: 25 }" :filter="filter">
      <template #top-right><q-input v-model="filter" dense outlined placeholder="Search" /></template>
      <template #body-cell-status="p"><q-td :props="p"><StatusChip :status="p.value" /></q-td></template>
      <template #body-cell-actions="p"><q-td :props="p">
        <template v-if="$q.screen.lt.sm">
          <q-btn flat round dense icon="more_vert" aria-label="Actions"><q-menu><q-list style="min-width: 180px">
            <q-item v-if="p.row.status === 'active'" clickable v-close-popup @click="setStatus(p.row, 'suspended')"><q-item-section class="text-negative">Suspend</q-item-section></q-item>
            <q-item v-else clickable v-close-popup @click="setStatus(p.row, 'active')"><q-item-section class="text-positive">Reactivate</q-item-section></q-item>
            <q-item clickable v-close-popup @click="commission(p.row)"><q-item-section>Commission</q-item-section></q-item>
            <q-item clickable v-close-popup :href="`http://localhost:3000/s/${p.row.slug}`" target="_blank"><q-item-section>Booking site</q-item-section></q-item>
          </q-list></q-menu></q-btn>
        </template>
        <template v-else>
        <q-btn v-if="p.row.status === 'active'" flat dense color="negative" label="Suspend" @click="setStatus(p.row, 'suspended')" />
        <q-btn v-else flat dense color="positive" label="Reactivate" @click="setStatus(p.row, 'active')" />
        <q-btn flat dense label="Commission" @click="commission(p.row)" />
        <q-btn flat dense icon="open_in_new" :href="`http://localhost:3000/s/${p.row.slug}`" target="_blank" aria-label="Booking site" />
        </template>
      </q-td></template>
    </q-table>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useQuasar } from "quasar";
import { api, day, nice } from "@/api";
import StatusChip from "@/components/StatusChip.vue";
const $q = useQuasar(); const rows = ref<any[]>([]); const filter = ref("");
const cols = [
  { name: "name", label: "Business", field: "name", align: "left" as const, sortable: true },
  { name: "slug", label: "Slug", field: "slug", align: "left" as const },
  { name: "type", label: "Type", field: (r: any) => nice(r.business_type), align: "left" as const },
  { name: "plan", label: "Plan", field: "plan_code", align: "left" as const },
  { name: "created", label: "Joined", field: "created_at", format: day, sortable: true },
  { name: "status", label: "Status", field: "status", align: "left" as const },
  { name: "actions", label: "", field: "id" },
];
async function load() { rows.value = await api("identity", "/admin/tenants"); }
function setStatus(r: any, status: string) {
  $q.dialog({ title: `${status === "suspended" ? "Suspend" : "Reactivate"} ${r.name}?`, message: "Reason (kept in the audit log):", prompt: { model: "", type: "text" }, cancel: true })
    .onOk(async (reason: string) => { await api("identity", `/admin/tenants/${r.id}/status`, { json: { status, reason } }); load(); });
}
function commission(r: any) {
  $q.dialog({ title: `Commission for ${r.name}`, message: "Percent of stay value (default 12):", prompt: { model: "12", type: "number" }, cancel: true })
    .onOk(async (v: string) => {
      try { await api("payments", `/admin/tenants/${r.id}/commission`, { method: "PUT", json: { commission_pct: Number(v) } }); $q.notify({ type: "positive", message: "Saved" }); }
      catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
    });
}
onMounted(load);
</script>
