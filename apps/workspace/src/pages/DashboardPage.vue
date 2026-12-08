<template>
  <q-page padding>
    <div class="rounded-borders q-mb-lg text-white soft-shadow overflow-hidden" :style="{ background: `linear-gradient(90deg, rgba(8,40,45,.88), rgba(8,40,45,.35)), url(${photoUrl('/photos/hero-1.jpg')}) center/cover`, borderRadius: '18px' }">
      <div class="q-pa-lg q-pa-md-xl"><div class="text-caption text-uppercase" style="letter-spacing:.2em;opacity:.8">{{ today }}</div>
        <div class="display q-mt-xs greet">Good {{ greeting }}, {{ s.me?.full_name?.split(" ")[0] }}</div>
        <div style="opacity:.85">Here's how {{ s.tenant?.tenant_name }} is doing.</div></div>
    </div>
    <div v-if="d" class="row q-col-gutter-md">
      <div class="col-6 col-md-3"><Kpi label="Live listings" :value="d.published_listings" /></div>
      <div class="col-6 col-md-3"><Kpi label="Occupancy, next 30 days" :value="Math.round(d.occupancy_next_30_days * 100) + '%'" /></div>
      <div class="col-6 col-md-3"><Kpi label="Booked revenue this month" :value="money(d.revenue_this_month, d.currency)" hint="Stay value, before commission" /></div>
      <div class="col-6 col-md-3"><Kpi label="Cancellations, 30 days" :value="d.cancellations_last_30_days" /></div>
    </div>
    <div class="row q-col-gutter-md q-mt-sm">
      <div class="col-12 col-md-8">
        <q-card flat bordered>
          <q-card-section class="text-subtitle1 text-weight-medium">Arrivals in the next 7 days</q-card-section>
          <q-list separator>
            <q-item v-for="b in d?.upcoming_arrivals ?? []" :key="b.id" clickable :to="`/reservations/${b.id}`">
              <q-item-section><q-item-label>{{ b.guest_name || b.guest_email }} · {{ b.guests }} guests</q-item-label>
                <q-item-label caption>{{ b.listing_title }} · {{ day(b.check_in) }} → {{ day(b.check_out) }}</q-item-label></q-item-section>
              <q-item-section side>{{ b.code }}</q-item-section>
            </q-item>
            <q-item v-if="d && !d.upcoming_arrivals.length"><q-item-section class="text-grey-7">No arrivals this week.</q-item-section></q-item>
          </q-list>
        </q-card>
      </div>
      <div class="col-12 col-md-4" v-if="s.canFinance && balance">
        <q-card flat bordered><q-card-section>
          <div class="text-subtitle1 text-weight-medium">Balance</div>
          <div v-for="(b, cur) in balance" :key="cur" class="q-mt-sm">
            <div class="text-h5">{{ money(b.available, String(cur)) }}</div>
            <div class="text-caption text-grey-7">available · {{ money(b.pending, String(cur)) }} unlocks at check-in</div>
          </div>
          <div v-if="!Object.keys(balance).length" class="text-grey-7 q-mt-sm">No earnings yet.</div>
          <q-btn flat color="primary" label="Earnings" to="/earnings" class="q-mt-sm q-px-none" />
        </q-card-section></q-card>
      </div>
    </div>
    <q-banner v-if="d && !d.published_listings" class="bg-teal-1 q-mt-md" rounded>
      You have no live listings yet. <q-btn flat dense color="primary" label="Add your first place" to="/listings" />
    </q-banner>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api, day, money, photoUrl } from "@/api";
import { useSession } from "@/stores/session";
import Kpi from "@/components/Kpi.vue";
const s = useSession();
const today = new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
const h = new Date().getHours(); const greeting = h < 12 ? "morning" : h < 18 ? "afternoon" : "evening";
const d = ref<any>(null); const balance = ref<Record<string, any> | null>(null);
onMounted(async () => {
  d.value = await api("booking", "/host/dashboard");
  if (s.canFinance) balance.value = await api("payments", "/host/balance").catch(() => null);
});
</script>
