<template>
  <q-page padding v-if="l">
    <div class="row items-center q-gutter-sm q-mb-md">
      <q-btn flat round icon="arrow_back" to="/listings" aria-label="Back" />
      <div class="text-h4 col">{{ l.title }}</div><StatusChip :status="l.status" />
      <q-btn v-if="s.canManage && ['draft','paused'].includes(l.status)" color="positive" unelevated label="Publish" @click="act('publish')" />
      <q-btn v-if="s.canManage && l.status === 'published'" outline color="warning" label="Pause" @click="act('pause')" />
      <q-btn v-if="s.canManage && l.status !== 'archived'" flat color="grey-8" label="Archive" @click="act('archive')" />
    </div>
    <q-form @submit="save" class="row q-col-gutter-lg">
      <div class="col-12 col-md-8 q-gutter-y-md">
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">The place</div>
          <q-input v-model="f.title" label="Title" outlined :readonly="ro" />
          <q-select v-model="f.property_type" :options="meta.property_types.map(o)" emit-value map-options label="Type" outlined :readonly="ro" />
          <q-input v-model="f.description" type="textarea" autogrow label="Description" outlined :readonly="ro" hint="At least 20 characters to publish" />
          <div class="row q-col-gutter-sm">
            <q-input class="col-6 col-sm-3" v-model.number="f.max_guests" type="number" label="Guests" outlined :readonly="ro" />
            <q-input class="col-6 col-sm-3" v-model.number="f.bedrooms" type="number" label="Bedrooms" outlined :readonly="ro" />
            <q-input class="col-6 col-sm-3" v-model.number="f.beds" type="number" label="Beds" outlined :readonly="ro" />
            <q-input class="col-6 col-sm-3" v-model.number="f.bathrooms" type="number" step="0.5" label="Baths" outlined :readonly="ro" />
          </div>
          <q-select v-model="f.amenities" :options="meta.amenities.map(o)" emit-value map-options multiple use-chips label="Amenities" outlined :readonly="ro" />
        </q-card-section></q-card>
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Location</div>
          <q-input v-model="f.address_line" label="Street address (shared after booking)" outlined :readonly="ro" />
          <div class="row q-col-gutter-sm">
            <q-input class="col-6" v-model="f.city" label="City" outlined :readonly="ro" />
            <q-input class="col-6" v-model="f.country" label="Country" outlined :readonly="ro" />
            <q-input class="col-6" v-model.number="f.lat" type="number" step="any" label="Latitude" outlined :readonly="ro" />
            <q-input class="col-6" v-model.number="f.lng" type="number" step="any" label="Longitude" outlined :readonly="ro" />
          </div>
        </q-card-section></q-card>
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Photos</div>
          <div class="text-caption text-grey-7">Paste image links you own or have licensed. Uploads to object storage are the next phase.</div>
          <div v-for="(p, i) in f.photos" :key="i" class="row q-col-gutter-sm items-center">
            <div class="col-auto"><img v-if="p.url" :src="photoUrl(p.url)" class="thumb" style="width:96px;height:68px" alt="" /></div>
            <q-input class="col" v-model="p.url" label="Image URL" outlined dense :readonly="ro" />
            <q-input class="col-4" v-model="p.caption" label="Caption" outlined dense :readonly="ro" />
            <q-btn v-if="!ro" flat round icon="delete" @click="f.photos.splice(i, 1)" aria-label="Remove photo" />
          </div>
          <q-btn v-if="!ro" flat icon="add_photo_alternate" label="Add photo" @click="f.photos.push({ url: '', caption: '' })" />
        </q-card-section></q-card>
      </div>
      <div class="col-12 col-md-4 q-gutter-y-md">
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Price</div>
          <q-input v-model.number="price" type="number" step="0.01" label="Nightly price" :prefix="f.currency" outlined :readonly="ro" />
          <q-input v-model.number="cleaning" type="number" step="0.01" label="Cleaning fee" :prefix="f.currency" outlined :readonly="ro" />
          <q-select v-model="f.currency" :options="['USD','EUR','GBP','BDT','INR','IDR','NOK']" label="Currency" outlined :readonly="ro" />
          <div class="text-caption text-grey-7">Weekend prices, seasons and discounts live in <router-link :to="`/calendar/${l.id}`">Calendar & pricing</router-link> once published.</div>
        </q-card-section></q-card>
        <q-card flat bordered><q-card-section class="q-gutter-md">
          <div class="text-subtitle1 text-weight-medium">Stay rules</div>
          <q-select v-model="f.cancellation_policy" :options="meta.cancellation_policies.map(o)" emit-value map-options label="Cancellation policy" outlined :readonly="ro" />
          <div class="row q-col-gutter-sm">
            <q-input class="col-6" v-model="f.check_in_time" label="Check-in from" mask="##:##" outlined :readonly="ro" />
            <q-input class="col-6" v-model="f.check_out_time" label="Check-out by" mask="##:##" outlined :readonly="ro" />
          </div>
          <q-input v-model="f.house_rules" type="textarea" autogrow label="House rules" outlined :readonly="ro" />
          <q-input v-model="f.check_in_instructions" type="textarea" autogrow label="Check-in instructions (guests see after booking)" outlined :readonly="ro" />
        </q-card-section></q-card>
        <q-btn v-if="!ro" type="submit" color="primary" unelevated label="Save changes" class="full-width" :loading="busy" />
      </div>
    </q-form>
  </q-page>
</template>
<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useQuasar } from "quasar";
import { api, nice, photoUrl } from "@/api";
import { useSession } from "@/stores/session";
import StatusChip from "@/components/StatusChip.vue";
const props = defineProps<{ id: string }>();
const s = useSession(); const $q = useQuasar();
const l = ref<any>(null); const busy = ref(false);
const meta = ref({ property_types: [] as string[], amenities: [] as string[], cancellation_policies: [] as string[] });
const f = reactive<any>({});
const price = ref(0); const cleaning = ref(0);
const ro = computed(() => !s.canManage || l.value?.status === "archived");
const o = (v: string) => ({ value: v, label: nice(v) });
const FIELDS = ["title", "property_type", "description", "address_line", "city", "country", "lat", "lng", "max_guests", "bedrooms", "beds",
  "bathrooms", "amenities", "house_rules", "check_in_instructions", "check_in_time", "check_out_time", "cancellation_policy", "currency", "photos"];
function fill(x: any) {
  l.value = x;
  FIELDS.forEach((k) => (f[k] = Array.isArray(x[k]) ? JSON.parse(JSON.stringify(x[k])) : x[k]));
  price.value = x.base_price / 100; cleaning.value = x.cleaning_fee / 100;
}
async function save() {
  busy.value = true;
  try {
    const body: any = { ...f, base_price: Math.round(price.value * 100), cleaning_fee: Math.round(cleaning.value * 100),
      photos: f.photos.filter((p: any) => p.url) };
    if (body.lat === "" ) body.lat = null; if (body.lng === "") body.lng = null;
    fill(await api("catalog", `/host/listings/${props.id}`, { method: "PATCH", json: body }));
    $q.notify({ type: "positive", message: "Saved" });
  } catch (e: any) { $q.notify({ type: "negative", message: e.message }); }
  busy.value = false;
}
async function act(a: string) {
  try { fill(await api("catalog", `/host/listings/${props.id}/${a}`, { method: "POST" })); $q.notify({ type: "positive", message: `Listing ${l.value.status}` }); }
  catch (e: any) { $q.notify({ type: "negative", message: e.message, timeout: 5000 }); }
}
onMounted(async () => {
  meta.value = await api("catalog", "/meta");
  fill(await api("catalog", `/host/listings/${props.id}`));
});
</script>
