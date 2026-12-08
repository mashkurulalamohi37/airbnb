<template>
  <q-layout><q-page-container><q-page class="row">
    <div class="col-md-7 gt-sm relative-position" :style="{ background: `linear-gradient(0deg, rgba(8,30,36,.75), rgba(8,30,36,.1)), url(${photoUrl('/photos/hero-2.jpg')}) center/cover` }">
      <div class="absolute-bottom q-pa-xl text-white">
        <div class="display" style="font-size: 2.6rem; line-height: 1.1">Run every room from one calm place.</div>
        <div class="q-mt-sm" style="opacity: .85; font-size: 1.05rem">Listings, calendar, reservations, team and payouts for hosts, hotels and agencies.</div>
      </div>
    </div>
    <div class="col-12 col-md-5 flex flex-center q-pa-lg">
    <q-card flat style="width: 420px; max-width: 92vw; background: transparent" class="q-pa-md">
      <q-card-section>
        <div class="row items-center q-gutter-sm"><BrandMark :size="44" /><div class="text-h6 text-grey-7" style="margin-top:4px">Workspace</div></div>
        <div class="text-grey-7 q-mt-sm">For hosts, hotels, agencies and the platform team.</div>
      </q-card-section>
      <q-form @submit="submit" class="q-gutter-md q-px-md">
        <q-input v-model="email" type="email" label="Email" outlined autofocus :rules="[(v) => !!v || 'Required']" />
        <q-input v-model="password" type="password" label="Password" outlined :rules="[(v) => !!v || 'Required']" />
        <q-banner v-if="error" class="bg-red-1 text-negative" rounded>{{ error }}</q-banner>
        <q-btn type="submit" color="primary" label="Sign in" class="full-width" unelevated :loading="busy" />
        <div class="text-caption text-grey-7">Demo: demo-host@xactnest.app / demo12345 · admin@xactnest.app / admin12345</div>
        <div class="q-pt-lg"><PoweredBy /></div>
      </q-form>
    </q-card>
    </div>
  </q-page></q-page-container></q-layout>
</template>
<script setup lang="ts">
import BrandMark from "@/components/BrandMark.vue";
import PoweredBy from "@/components/PoweredBy.vue";
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useSession } from "@/stores/session";
import { photoUrl } from "@/api";
const s = useSession(); const router = useRouter(); const route = useRoute();
const email = ref(""); const password = ref(""); const error = ref(""); const busy = ref(false);
async function submit() {
  busy.value = true; error.value = "";
  try { await s.login(email.value, password.value); router.replace((route.query.next as string) || "/start"); }
  catch (e: any) { error.value = e.message; }
  busy.value = false;
}
</script>
