<script setup>
import PageHeader from '../../components/common/PageHeader.vue'
</script>

<template>
  <PageHeader title="页面未找到" description="请检查地址，或返回工作台继续使用。" />
  <section class="panel empty-panel">
    <span class="error-number mono">404</span>
    <RouterLink class="action-link" to="/dashboard">返回工作台</RouterLink>
  </section>
</template>
