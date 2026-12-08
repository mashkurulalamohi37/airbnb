<template>
  <q-page padding v-if="t">
    <div class="text-h4 q-mb-lg">Settings</div>
    <div class="row q-col-gutter-lg">
      <div class="col-12 col-md-6">
        <q-card flat bordered><q-form @submit="save"><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Business & branding</div>
          <q-input v-model="name" label="Business name" outlined :readonly="!admin" />
          <q-input v-model="b.tagline" label="Tagline on your booking site" outlined :readonly="!admin" />
          <q-input v-model="b.logo_url" label="Logo URL" outlined :readonly="!admin" />
          <div class="row q-col-gutter-sm">
            <q-input class="col-6" v-model="b.primary_color" label="Primary colour" outlined :readonly="!admin">
              <template #append><input type="color" v-model="b.primary_color" :disabled="!admin" aria-label="Pick primary colour" /></template></q-input>
            <q-input class="col-6" v-model="b.accent_color" label="Accent colour" outlined :readonly="!admin">
              <template #append><input type="color" v-model="b.accent_color" :disabled="!admin" aria-label="Pick accent colour" /></template></q-input>
          </div>
          <q-input v-model="domain" label="Custom domain (Enterprise)" placeholder="book.yourhotel.com" outlined :readonly="!admin" hint="Point a CNAME at the platform; TLS and routing are a later phase." />
          <div class="rounded-borders q-pa-md text-white" :style="{ background: b.primary_color }">
            <div class="text-h6">{{ name }}</div><div>{{ b.tagline }}</div>
            <q-btn class="q-mt-sm" unelevated :style="{ background: b.accent_color }" label="Preview button" />
          </div>
          <div class="row q-gutter-sm">
            <q-btn v-if="admin" type="submit" color="primary" unelevated label="Save" />
            <q-btn flat icon="open_in_new" label="Open booking site" :href="`http://localhost:3000/s/${t.slug}`" target="_blank" />
          </div>
        </q-card-section></q-form></q-card>
      </div>
      <div class="col-12 col-md-6">
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Plan</div>
          <div>You're on <b>{{ plans.find((p) => p.code === t.plan_code)?.name ?? t.plan_code }}</b>.
            <span v-if="t.trial_ends_at" class="text-grey-7">Trial ends {{ day(t.trial_ends_at) }}.</span></div>
          <q-list bordered separator class="rounded-borders">
            <q-item v-for="p in plans" :key="p.code" tag="label" :disable="s.role !== 'owner'">
              <q-item-section avatar><q-radio v-model="plan" :val="p.code" :disable="s.role !== 'owner'" /></q-item-section>
              <q-item-section><q-item-label>{{ p.name }} · {{ money(p.monthly_price, p.currency) }}/month</q-item-label>
                <q-item-label caption>{{ p.max_listings }} listings · {{ p.max_staff }} team · {{ p.features.map(nice).join(', ') }}</q-item-label></q-item-section>
            </q-item>
          </q-list>
          <q-btn v-if="s.role === 'owner'" color="primary" unelevated label="Change plan" :disable="plan === t.plan_code" @click="changePlan" />
          <div class="text-caption text-grey-7">Subscription billing is recorded here; charging the card for plans is the next payments phase.</div>
        </q-card-section></q-card>
      </div>
    </div>
  </q-page>
</template>
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useQuasar } from "quasar";
import { api, day, money, nice } from "@/api";
import { useSession } from "@/stores/session";
const s = useSession(); const $q = useQuasar();
const t = ref<any>(null); const plans = ref<any[]>([]); const plan = ref("");
const name = ref(""); const domain = ref<string | null>(null);
const b = reactive({ tagline: "", logo_url: "", primary_color: "#0E6E6B", accent_color: "#D4613A" });
const admin = computed(() => ["owner", "admin"].includes(s.role ?? ""));
function fill(x: any) { t.value = x; name.value = x.name; domain.value = x.custom_domain; plan.value = x.plan_code; Object.assign(b, x.branding); }
async function save() {
  try {
    fill(await api("identity", "/tenants/current", { method: "PATCH", json: { name: name.value, custom_domain: domain.value || null,
      branding: { ...b, primary_color: b.primary_color.toUpperCase(), accent_color: b.accent_color.toUpperCase(), logo_url: b.logo_url || null } } }));
    $q.notify({ type: "positive", message: "Saved" }); s.load();
  } catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
}
async function changePlan() {
  try { fill(await api("identity", "/tenants/current/plan", { json: { plan_code: plan.value } })); $q.notify({ type: "positive", message: "Plan changed" }); }
  catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
}
onMounted(async () => { plans.value = await api("identity", "/plans"); fill(await api("identity", "/tenants/current")); });
</script>
