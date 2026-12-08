<template>
  <q-page padding>
    <div class="text-h4 q-mb-lg">Platform overview</div>
    <div class="row q-col-gutter-md" v-if="stats">
      <div class="col-6 col-md-3"><Kpi label="Users" :value="stats.users" /></div>
      <div class="col-6 col-md-3"><Kpi label="Tenants" :value="stats.tenants" :hint="`${stats.suspended_tenants} suspended`" /></div>
      <div class="col-6 col-md-3" v-for="(v, cur) in bookings?.gmv ?? {}" :key="'g' + cur"><Kpi :label="`GMV (${cur})`" :value="money(v, String(cur))" hint="Confirmed, in-house and completed" /></div>
      <template v-for="(f, cur) in finance" :key="'f' + cur">
        <div class="col-6 col-md-3"><Kpi :label="`Commission (${cur})`" :value="money(f.commission ?? 0, String(cur))" /></div>
        <div class="col-6 col-md-3"><Kpi :label="`Service fees (${cur})`" :value="money(f.service_fee ?? 0, String(cur))" /></div>
        <div class="col-6 col-md-3"><Kpi :label="`Refunded (${cur})`" :value="money(-(f.guest_refund ?? 0), String(cur))" /></div>
      </template>
    </div>
    <q-card flat bordered class="q-mt-md" v-if="bookings">
      <q-card-section class="text-subtitle1 text-weight-medium">Bookings by status</q-card-section>
      <q-markup-table flat><thead><tr><th class="text-left">Status</th><th>Count</th><th>Value</th></tr></thead>
        <tbody><tr v-for="r in bookings.by_status" :key="r.status + r.currency"><td>{{ nice(r.status) }}</td><td class="text-center">{{ r.count }}</td><td class="text-right">{{ money(r.total, r.currency) }}</td></tr></tbody>
      </q-markup-table>
    </q-card>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api, money, nice } from "@/api";
import Kpi from "@/components/Kpi.vue";
const stats = ref<any>(null); const bookings = ref<any>(null); const finance = ref<Record<string, any>>({});
onMounted(async () => {
  [stats.value, bookings.value, finance.value] = await Promise.all([api("identity", "/admin/stats"), api("booking", "/admin/bookings/summary"), api("payments", "/admin/finance/summary")]);
});
</script>
