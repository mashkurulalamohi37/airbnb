<template>
  <q-page padding>
    <div class="text-h4 q-mb-lg">Audit & email</div>
    <div class="row q-col-gutter-md">
      <div class="col-12 col-lg-6"><q-table title="Audit log" flat bordered dense :rows="audit" :columns="auditCols" row-key="id" :pagination="{ rowsPerPage: 20 }" /></div>
      <div class="col-12 col-lg-6"><q-table title="Emails sent" flat bordered dense :rows="emails" :columns="emailCols" row-key="id" :pagination="{ rowsPerPage: 20 }" /></div>
    </div>
    <div class="text-caption text-grey-7 q-mt-md">In local Docker, every email lands in Mailpit at http://localhost:8025.</div>
  </q-page>
</template>
<script setup lang="ts">
import { onMounted, ref } from "vue";
import { api } from "@/api";
const audit = ref<any[]>([]); const emails = ref<any[]>([]);
const when = (v: string) => new Date(v).toLocaleString();
const auditCols = [
  { name: "when", label: "When", field: "created_at", format: when, align: "left" as const },
  { name: "action", label: "Action", field: "action", align: "left" as const },
  { name: "details", label: "Details", field: (r: any) => JSON.stringify(r.details), align: "left" as const, style: "max-width: 260px; white-space: normal" },
];
const emailCols = [
  { name: "when", label: "When", field: "created_at", format: when, align: "left" as const },
  { name: "to", label: "To", field: "to", align: "left" as const },
  { name: "subject", label: "Subject", field: "subject", align: "left" as const, style: "max-width: 260px; white-space: normal" },
  { name: "status", label: "Status", field: "status" },
];
onMounted(async () => { [audit.value, emails.value] = await Promise.all([api("identity", "/admin/audit-logs"), api("comms", "/admin/emails")]); });
</script>
