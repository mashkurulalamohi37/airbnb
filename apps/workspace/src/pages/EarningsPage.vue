<template>
  <q-page padding>
    <div class="row items-center q-mb-md"><div class="text-h4 col">Earnings</div>
      <q-btn v-if="['owner','finance'].includes(s.role ?? '')" color="primary" unelevated label="Request payout" @click="payout" /></div>
    <div class="row q-col-gutter-md">
      <div v-for="(b, cur) in balance" :key="cur" class="col-12 col-md-4">
        <q-card flat bordered><q-card-section>
          <div class="text-caption text-grey-7">AVAILABLE ({{ cur }})</div><div class="text-h4">{{ money(b.available, String(cur)) }}</div>
          <div class="text-grey-7">{{ money(b.pending, String(cur)) }} unlocks on guests' check-in dates · {{ money(b.paid_out, String(cur)) }} paid out so far</div>
        </q-card-section></q-card>
      </div>
      <div v-if="!Object.keys(balance).length" class="col-12 text-grey-7">No earnings yet. They appear here when guests pay.</div>
    </div>
    <div class="row q-col-gutter-md q-mt-sm">
      <div class="col-12 col-md-7">
        <q-table title="Ledger" flat bordered :rows="tx" :columns="txCols" row-key="id" :pagination="{ rowsPerPage: 15 }" />
      </div>
      <div class="col-12 col-md-5">
        <q-table title="Payouts" flat bordered :rows="payouts" :columns="poCols" row-key="id">
          <template #body-cell-status="p"><q-td :props="p"><StatusChip :status="p.value" /></q-td></template>
        </q-table>
      </div>
    </div>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useQuasar } from "quasar";
import { api, day, money, nice } from "@/api";
import { useSession } from "@/stores/session";
import StatusChip from "@/components/StatusChip.vue";
const s = useSession(); const $q = useQuasar();
const balance = ref<Record<string, any>>({}); const tx = ref<any[]>([]); const payouts = ref<any[]>([]);
const txCols = [
  { name: "when", label: "Date", field: "created_at", format: (v: string) => day(v), align: "left" as const },
  { name: "type", label: "Entry", field: (r: any) => r.type === "host_earning" ? (r.amount < 0 ? "Refund adjustment" : "Booking earning") : nice(r.type), align: "left" as const },
  { name: "eligible", label: "Unlocks", field: (r: any) => r.eligible_on ? day(r.eligible_on) : "" },
  { name: "amount", label: "Amount", field: (r: any) => money(r.amount, r.currency) },
];
const poCols = [
  { name: "when", label: "Requested", field: "created_at", format: (v: string) => day(v), align: "left" as const },
  { name: "amount", label: "Amount", field: (r: any) => money(r.amount, r.currency) },
  { name: "status", label: "Status", field: "status", align: "left" as const },
];
async function load() {
  [balance.value, tx.value, payouts.value] = await Promise.all([api("payments", "/host/balance"), api("payments", "/host/transactions"), api("payments", "/host/payouts")]);
}
async function payout() {
  try { await api("payments", "/host/payouts", { method: "POST" }); $q.notify({ type: "positive", message: "Payout requested" }); load(); }
  catch (e: any) { $q.notify({ type: "warning", message: e.message }); }
}
onMounted(load);
</script>
