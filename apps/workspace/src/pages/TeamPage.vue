<template>
  <q-page padding>
    <div class="text-h4 q-mb-lg">Team</div>
    <div class="row q-col-gutter-md">
      <div class="col-12 col-md-7">
        <q-card flat bordered><q-list separator>
          <q-item v-for="m in members" :key="m.user_id">
            <q-item-section avatar><q-avatar color="grey-4">{{ m.full_name[0] }}</q-avatar></q-item-section>
            <q-item-section><q-item-label>{{ m.full_name }}</q-item-label><q-item-label caption class="ellipsis">{{ m.email }}</q-item-label><q-item-label v-if="$q.screen.lt.sm" caption>{{ nice(m.role) }}</q-item-label></q-item-section>
            <q-item-section side class="gt-xs"><q-chip dense>{{ nice(m.role) }}</q-chip></q-item-section>
            <q-item-section side v-if="admin && m.role !== 'owner'"><q-btn flat round dense icon="person_remove" @click="remove(m)" aria-label="Remove" /></q-item-section>
          </q-item>
        </q-list></q-card>
      </div>
      <div class="col-12 col-md-5" v-if="admin">
        <q-card flat bordered><q-form @submit="invite"><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Add a team member</div>
          <div class="text-caption text-grey-7">They need a XactNest account first. Roles: managers run listings and bookings, front desk handles arrivals, finance sees earnings.</div>
          <q-input v-model="email" type="email" label="Email" outlined dense />
          <q-select v-model="role" :options="roles" emit-value map-options label="Role" outlined dense />
          <q-btn type="submit" color="primary" unelevated label="Add" />
        </q-card-section></q-form></q-card>
      </div>
    </div>
  </q-page>
</template>
<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useQuasar } from "quasar";
import { api, nice } from "@/api";
import { useSession } from "@/stores/session";
const s = useSession(); const $q = useQuasar();
const members = ref<any[]>([]); const email = ref(""); const role = ref("manager");
const admin = computed(() => ["owner", "admin"].includes(s.role ?? ""));
const roles = ["admin", "manager", "front_desk", "housekeeping", "finance"].map((v) => ({ value: v, label: nice(v) }));
async function load() { members.value = await api("identity", "/tenants/current/members"); }
async function invite() {
  try { await api("identity", "/tenants/current/members", { json: { email: email.value, role: role.value } }); email.value = ""; load(); }
  catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
}
async function remove(m: any) { await api("identity", `/tenants/current/members/${m.user_id}`, { method: "DELETE" }); load(); }
onMounted(load);
</script>
