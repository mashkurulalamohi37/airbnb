<template>
  <q-layout view="hHh LpR fFf">
    <q-header bordered class="bg-white text-dark" style="border-color:#e9e2d6">
      <q-toolbar>
        <q-btn flat round dense icon="menu" class="lt-md" @click="drawer = !drawer" aria-label="Menu" />
        <router-link to="/" class="q-mr-sm" aria-label="XactNest home" style="display:flex"><BrandMark :size="32" :wordmark="false" /></router-link>
        <q-toolbar-title class="display" style="font-size:1.35rem">{{ s.tenant?.tenant_name }}</q-toolbar-title>
        <q-btn flat dense no-caps icon="open_in_new" :label="$q.screen.gt.sm ? 'Booking site' : ''" :href="`http://localhost:3000/s/${s.tenant?.tenant_slug}`" target="_blank" />
        <q-btn flat round icon="notifications" @click="notes = true" aria-label="Notifications">
          <q-badge v-if="unread" color="accent" floating>{{ unread }}</q-badge></q-btn>
        <q-btn flat no-caps :round="$q.screen.lt.sm" :icon="$q.screen.lt.sm ? 'account_circle' : undefined" :label="$q.screen.lt.sm ? undefined : s.me?.full_name" aria-label="Account">
          <q-menu><q-list style="min-width: 200px">
            <q-item clickable v-close-popup to="/start"><q-item-section>Switch workspace</q-item-section></q-item>
            <q-item v-if="s.isAdmin" clickable v-close-popup to="/admin"><q-item-section>Admin console</q-item-section></q-item>
            <q-item clickable v-close-popup @click="s.logout(); router.push('/login')"><q-item-section>Sign out</q-item-section></q-item>
          </q-list></q-menu>
        </q-btn>
      </q-toolbar>
    </q-header>
    <q-drawer v-model="drawer" show-if-above :width="240" style="background:#f1ede5">
      <q-list padding>
        <q-item v-for="n in nav" :key="n.to" clickable :to="n.to" :exact="n.to === '/'" class="nav-item" active-class="text-white bg-primary">
          <q-item-section avatar><q-icon :name="n.icon" /></q-item-section><q-item-section>{{ n.label }}</q-item-section>
        </q-item>
      </q-list>
      <div class="q-pa-md text-caption text-grey-7">Signed in as {{ nice(s.role ?? "") }}</div>
      <div class="absolute-bottom q-pa-md column q-gutter-sm" style="border-top:1px solid #e3dccf"><BrandMark :size="26" /><PoweredBy /></div>
    </q-drawer>
    <q-drawer v-model="notes" side="right" overlay bordered :width="340">
      <div class="row items-center q-pa-md"><div class="text-h6 col">Notifications</div><q-btn flat dense label="Mark all read" @click="readAll" /></div>
      <q-list separator>
        <q-item v-for="n in notifications" :key="n.id" clickable @click="go(n.link)" :class="n.read_at ? 'text-grey-6' : ''">
          <q-item-section><q-item-label class="text-weight-medium">{{ n.title }}</q-item-label><q-item-label caption>{{ n.body }}</q-item-label></q-item-section>
        </q-item>
        <q-item v-if="!notifications.length"><q-item-section class="text-grey-7">Nothing yet.</q-item-section></q-item>
      </q-list>
    </q-drawer>
    <q-page-container><router-view /></q-page-container>
  </q-layout>
</template>
<script setup lang="ts">
import BrandMark from "@/components/BrandMark.vue";
import PoweredBy from "@/components/PoweredBy.vue";
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import { useQuasar } from "quasar";
import { api, nice } from "@/api";
import { useSession } from "@/stores/session";
const s = useSession(); const router = useRouter(); const $q = useQuasar();
const drawer = ref(false); const notes = ref(false);
const notifications = ref<any[]>([]);
const unread = computed(() => notifications.value.filter((n) => !n.read_at).length);
const nav = computed(() => [
  { to: "/", icon: "space_dashboard", label: "Today" },
  { to: "/listings", icon: "home_work", label: "Listings" },
  { to: "/calendar", icon: "calendar_month", label: "Calendar & pricing" },
  { to: "/reservations", icon: "event_available", label: "Reservations" },
  { to: "/inbox", icon: "forum", label: "Inbox" },
  ...(s.canFinance ? [{ to: "/earnings", icon: "payments", label: "Earnings" }] : []),
  { to: "/team", icon: "groups", label: "Team" },
  { to: "/settings", icon: "tune", label: "Settings" },
]);
async function load() { notifications.value = await api("comms", "/notifications").catch(() => []); }
async function readAll() { await api("comms", "/notifications/read-all", { method: "POST" }); load(); }
function go(link: string | null) { notes.value = false; if (link) router.push(link); }
let t: number;
onMounted(() => { load(); t = window.setInterval(load, 20000); });
onUnmounted(() => clearInterval(t));
</script>
