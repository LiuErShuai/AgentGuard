<script setup>
import { useRoute } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'

const route = useRoute()
</script>

<template>
  <PageHeader :title="route.meta.title" :description="route.meta.description" />
  <section class="panel empty-panel">
    <el-tag type="info" round>待开发</el-tag>
    <h2>此模块尚未开放</h2>
    <RouterLink class="action-link" to="/dashboard">返回工作台</RouterLink>
  </section>
</template>
