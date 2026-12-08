<template>
  <q-page padding>
    <div class="row items-center q-mb-md"><div class="text-h4 col">Payouts</div>
      <q-btn-toggle v-model="status" no-caps unelevated toggle-color="primary" color="grey-3" text-color="dark" :options="[{ label: 'Pending', value: 'pending' }, { label: 'Paid', value: 'paid' }]" @update:model-value="load" /></div>
    <q-table flat bordered :rows="rows" :columns="cols" :visible-columns="$q.screen.lt.sm ? ['tenant', 'amount', 'actions'] : cols.map((c) => c.name)" row-key="id">
      <template #body-cell-actions="p"><q-td :props="p"><q-btn v-if="p.row.status === 'pending'" flat dense color="primary" label="Mark paid" @click="paid(p.row)" /></q-td></template>
      <template #no-data><div class="full-width text-center q-pa-lg text-grey-7">Nothing here.</div></template>
    </q-table>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api, day, money } from "@/api";
const rows = ref<any[]>([]); const status = ref("pending");
const cols = [
  { name: "tenant", label: "Tenant", field: "tenant_id", align: "left" as const },
  { name: "amount", label: "Amount", field: (r: any) => money(r.amount, r.currency) },
  { name: "requested", label: "Requested", field: "created_at", format: day },
  { name: "paid", label: "Paid", field: (r: any) => (r.paid_at ? day(r.paid_at) : "") },
  { name: "actions", label: "", field: "id" },
];
async function load() { rows.value = await api("payments", `/admin/payouts?status=${status.value}`); }
async function paid(r: any) { await api("payments", `/admin/payouts/${r.id}/mark-paid`, { method: "POST" }); load(); }
onMounted(load);
</script>
