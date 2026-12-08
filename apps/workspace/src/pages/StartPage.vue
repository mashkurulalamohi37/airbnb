<template>
  <q-layout><q-page-container><q-page class="bg-grey-2 q-pa-lg">
    <div style="max-width: 760px; margin: 0 auto">
      <div class="row items-center justify-between q-mb-lg">
        <div class="text-h5">Hi {{ s.me?.full_name?.split(" ")[0] }}, where to?</div>
        <q-btn flat label="Sign out" @click="s.logout(); router.push('/login')" />
      </div>
      <q-card v-if="s.isAdmin" flat bordered class="q-mb-md cursor-pointer" @click="router.push('/admin')">
        <q-item><q-item-section avatar><q-avatar color="secondary" text-color="white" icon="admin_panel_settings" /></q-item-section>
          <q-item-section><q-item-label class="text-weight-medium">Platform admin console</q-item-label><q-item-label caption>Tenants, payouts, finance, activity</q-item-label></q-item-section>
          <q-item-section side><q-icon name="chevron_right" /></q-item-section></q-item>
      </q-card>
      <div v-if="s.me?.memberships.length" class="text-subtitle2 text-grey-7 q-mb-sm">Your workspaces</div>
      <q-card v-for="m in s.me?.memberships" :key="m.tenant_id" flat bordered class="q-mb-sm cursor-pointer" @click="open(m.tenant_id)">
        <q-item><q-item-section avatar><q-avatar color="primary" text-color="white">{{ m.tenant_name[0] }}</q-avatar></q-item-section>
          <q-item-section><q-item-label class="text-weight-medium">{{ m.tenant_name }}</q-item-label><q-item-label caption>{{ m.tenant_slug }} · {{ nice(m.role) }}</q-item-label></q-item-section>
          <q-item-section side><q-icon name="chevron_right" /></q-item-section></q-item>
      </q-card>
      <q-card flat bordered class="q-mt-lg">
        <q-card-section><div class="text-h6">Set up a new business</div><div class="text-grey-7">Start a free trial. You can change plans any time.</div></q-card-section>
        <q-form @submit="create" class="q-pa-md q-gutter-md">
          <q-input v-model="form.name" label="Business name" outlined :rules="[(v) => v.length > 1 || 'Required']" @update:model-value="autoSlug" />
          <q-input v-model="form.slug" label="Web address" prefix="xactnest.app/s/" outlined hint="Lowercase letters, digits and hyphens" />
          <q-select v-model="form.business_type" :options="types" emit-value map-options label="Business type" outlined />
          <q-option-group v-model="form.plan_code" :options="plans" type="radio" />
          <q-banner v-if="error" class="bg-red-1 text-negative" rounded>{{ error }}</q-banner>
          <q-btn type="submit" color="primary" unelevated label="Create workspace" :loading="busy" />
        </q-form>
      </q-card>
    </div>
  </q-page></q-page-container></q-layout>
</template>
<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import { api, money, nice } from "@/api";
import { useSession } from "@/stores/session";
const s = useSession(); const router = useRouter();
const form = reactive({ name: "", slug: "", business_type: "host", plan_code: "starter" });
const types = ["host", "hotel", "resort", "agency", "property_manager"].map((v) => ({ value: v, label: nice(v) }));
const plans = ref<{ value: string; label: string }[]>([]);
const error = ref(""); const busy = ref(false);
onMounted(async () => {
  const p = await api<any[]>("identity", "/plans");
  plans.value = p.map((x) => ({ value: x.code, label: `${x.name} · ${money(x.monthly_price, x.currency)}/month · up to ${x.max_listings} listings, ${x.max_staff} team members · ${x.trial_days}-day trial` }));
});
function autoSlug(v: string | number | null) { form.slug = String(v ?? "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60); }
async function open(id: string) { await s.switchTenant(id); router.push("/"); }
async function create() {
  busy.value = true; error.value = "";
  try { await s.createTenant(form); router.push("/listings"); } catch (e: any) { error.value = e.message; }
  busy.value = false;
}
</script>
