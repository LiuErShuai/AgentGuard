<script setup>
import { Operation } from '@element-plus/icons-vue'
import { ElPopover } from 'element-plus'
import { useTaskStore } from '../../stores/tasks.js'

const tasks = useTaskStore()
</script>

<template>
  <ElPopover v-if="tasks.statistics" width="280" trigger="click" placement="bottom-end">
    <template #reference>
      <el-button :icon="Operation" plain size="small" aria-label="分析任务状态">
        任务 {{ tasks.statistics.by_status.RUNNING || 0 }}
      </el-button>
    </template>
    <p>等待审批 {{ tasks.statistics.by_status.WAITING_APPROVAL || 0 }} · 失败 {{ tasks.statistics.by_status.FAILED || 0 }}</p>
    <ul v-if="tasks.recent.length">
      <li v-for="item in tasks.recent" :key="item.task_id">
        <RouterLink :to="{ path: '/tasks', query: { task: item.task_id } }">
          {{ item.task_type }} · {{ item.status }}<span v-if="item.progress != null"> · {{ item.progress }}%</span>
        </RouterLink>
      </li>
    </ul>
    <RouterLink to="/tasks">打开任务中心</RouterLink>
  </ElPopover>
  <RouterLink v-else class="task-home-link" to="/tasks">任务中心</RouterLink>
</template>

<style scoped>
.task-home-link { color: #1f5381; white-space: nowrap; }
</style>
