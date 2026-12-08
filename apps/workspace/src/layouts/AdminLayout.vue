<template>
  <q-layout view="hHh LpR fFf">
    <q-header class="bg-secondary">
      <q-toolbar>
        <q-btn flat round dense icon="menu" class="lt-md" @click="drawer = !drawer" aria-label="Menu" />
        <img src="/logo.svg" width="30" height="30" alt="" class="q-mr-sm" />
        <q-toolbar-title><b>Xact</b><i class="display">Nest</i> <span class="gt-xs" style="opacity:.7;font-size:.9em">platform admin</span></q-toolbar-title>
        <q-btn flat no-caps :label="$q.screen.lt.sm ? undefined : 'Workspaces'" :icon="$q.screen.lt.sm ? 'apps' : undefined" to="/start" aria-label="Workspaces" />
        <q-btn flat no-caps :label="$q.screen.lt.sm ? undefined : 'Sign out'" :icon="$q.screen.lt.sm ? 'logout' : undefined" @click="s.logout(); router.push('/login')" aria-label="Sign out" />
      </q-toolbar>
    </q-header>
    <q-drawer v-model="drawer" show-if-above bordered :width="220">
      <q-list padding>
        <q-item v-for="n in nav" :key="n.to" clickable :to="n.to" :exact="n.to === '/admin'" class="nav-item" active-class="text-white bg-primary">
          <q-item-section avatar><q-icon :name="n.icon" /></q-item-section><q-item-section>{{ n.label }}</q-item-section>
        </q-item>
      </q-list>
      <div class="absolute-bottom q-pa-md"><PoweredBy /></div>
    </q-drawer>
    <q-page-container><router-view /></q-page-container>
  </q-layout>
</template>
<script setup lang="ts">
import PoweredBy from "@/components/PoweredBy.vue";
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useSession } from "@/stores/session";
const s = useSession(); const router = useRouter(); const drawer = ref(false);
const nav = [
  { to: "/admin", icon: "insights", label: "Overview" },
  { to: "/admin/tenants", icon: "storefront", label: "Tenants" },
  { to: "/admin/payouts", icon: "account_balance", label: "Payouts" },
  { to: "/admin/activity", icon: "history", label: "Audit & email" },
];
</script>
