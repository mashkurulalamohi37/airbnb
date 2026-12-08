<template>
  <q-page padding>
    <div class="text-h4 q-mb-lg">Inbox</div>
    <div class="row q-col-gutter-md">
      <div class="col-12 col-md-4">
        <q-card flat bordered><q-list separator>
          <q-item v-for="c in convs" :key="c.id" clickable :active="c.id === current?.id" active-class="bg-teal-1" @click="select(c)">
            <q-item-section><q-item-label class="text-weight-medium">{{ c.guest_name || 'Guest' }}</q-item-label>
              <q-item-label caption>{{ c.listing_title }} · {{ c.booking_code }}</q-item-label></q-item-section>
            <q-item-section side class="text-caption">{{ new Date(c.last_message_at).toLocaleDateString() }}</q-item-section>
          </q-item>
          <q-item v-if="!convs.length"><q-item-section class="text-grey-7">Conversations start when a booking is confirmed.</q-item-section></q-item>
        </q-list></q-card>
      </div>
      <div class="col-12 col-md-8" v-if="current">
        <q-card flat bordered class="column" style="height: 70vh">
          <q-card-section class="text-subtitle1 text-weight-medium">{{ current.guest_name }} · {{ current.listing_title }}</q-card-section>
          <q-separator />
          <q-scroll-area class="col q-pa-md">
            <div v-for="m in msgs" :key="m.id">
              <div v-if="m.sender_role === 'system'" class="text-center text-caption text-grey-7 q-my-sm">{{ m.body }}</div>
              <q-chat-message v-else :text="[m.body]" :sent="m.sender_role === 'host'" :name="m.sender_role === 'host' ? 'You' : current.guest_name"
                :bg-color="m.sender_role === 'host' ? 'primary' : 'grey-3'" :text-color="m.sender_role === 'host' ? 'white' : 'dark'"
                :stamp="new Date(m.created_at).toLocaleString()" />
            </div>
          </q-scroll-area>
          <q-form @submit="send" class="row q-pa-sm q-gutter-sm">
            <q-input v-model="text" class="col" outlined dense placeholder="Write a reply…" />
            <q-btn type="submit" color="primary" unelevated icon="send" aria-label="Send" />
          </q-form>
        </q-card>
      </div>
    </div>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, onUnmounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/api";
const props = defineProps<{ id?: string }>();
const route = useRoute(); const router = useRouter();
const convs = ref<any[]>([]); const current = ref<any>(null); const msgs = ref<any[]>([]); const text = ref("");
async function select(c: any) { current.value = c; router.replace(`/inbox/${c.id}`); msgs.value = await api("comms", `/conversations/${c.id}/messages`); }
async function send() {
  if (!text.value.trim()) return;
  msgs.value.push(await api("comms", `/conversations/${current.value.id}/messages`, { json: { body: text.value } }));
  text.value = "";
}
let t: number;
onMounted(async () => {
  convs.value = await api("comms", "/conversations");
  const byBooking = route.query.booking as string | undefined;
  const pick = convs.value.find((c) => c.id === props.id || c.booking_id === byBooking) ?? convs.value[0];
  if (pick) select(pick);
  t = window.setInterval(() => current.value && api("comms", `/conversations/${current.value.id}/messages`).then((m) => (msgs.value = m)), 10000);
});
onUnmounted(() => clearInterval(t));
</script>
