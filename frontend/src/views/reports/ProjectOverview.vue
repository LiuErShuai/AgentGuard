<script setup>
import { useRoute } from 'vue-router'
import ReportOverview from '../../components/reports/ReportOverview.vue'
const route = useRoute()
</script>

<template>
  <div class="report-shell">
    <div class="report-actions">
      <RouterLink :to="'/projects/' + route.params.id">项目详情</RouterLink>
      <RouterLink :to="{path:'/reports', query:{project:route.params.id}}">查看项目报告</RouterLink>
    </div>
    <ReportOverview :project-id="route.params.id" />
  </div>
</template>
