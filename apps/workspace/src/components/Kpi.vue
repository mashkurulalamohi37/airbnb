<template>
  <q-card flat bordered class="col soft-shadow"><q-card-section>
    <div class="text-caption text-grey-7 text-uppercase" style="letter-spacing: .06em">{{ label }}</div>
    <div class="kpi-value q-mt-sm">{{ value }}</div><div v-if="hint" class="text-caption text-grey-7">{{ hint }}</div>
  </q-card-section></q-card>
</template>
<script setup lang="ts">defineProps<{ label: string; value: string | number; hint?: string }>();</script>
