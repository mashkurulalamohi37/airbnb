<template><q-chip dense square :color="STATUS_COLOR[status] ?? 'grey-5'" text-color="white" class="text-weight-medium">{{ nice(status) }}</q-chip></template>
<script setup lang="ts">
import { nice, STATUS_COLOR } from "@/api";
defineProps<{ status: string }>();
</script>
