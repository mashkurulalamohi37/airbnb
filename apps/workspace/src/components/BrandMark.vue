<template>
  <span class="row items-center no-wrap" style="gap: 10px">
    <img src="/logo.svg" :width="size" :height="size" alt="" style="filter: drop-shadow(0 6px 12px rgba(26,146,201,.3))" />
    <span v-if="wordmark" class="xn-word" :style="{ fontSize: `${size * 0.62}px` }"><b>Xact</b><i>Nest</i></span>
  </span>
</template>
<script setup lang="ts">
withDefaults(defineProps<{ size?: number; wordmark?: boolean }>(), { size: 34, wordmark: true });
</script>
<style scoped>
.xn-word { letter-spacing: -0.02em; line-height: 1; white-space: nowrap; }
.xn-word b { font-weight: 800; color: #14212b; }
.xn-word i { font-family: var(--xn-display); color: #0d5c63; background: linear-gradient(90deg, #1a92c9, #0d5c63); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; padding-right: 2px; }
</style>
