<script setup>
import { ElButton } from 'element-plus'
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import PageHeader from '../../components/common/PageHeader.vue'
import StatusTag from '../../components/common/StatusTag.vue'
import { numericContext, useReportContext } from '../../stores/reportContext.js'
import DependencyGraph from '../../components/dependency/DependencyGraph.vue'
import DependencyEvidence from '../../components/dependency/DependencyEvidence.vue'
import DependencyHistory from '../../components/dependency/DependencyHistory.vue'
import ImpactSummary from '../../components/dependency/ImpactSummary.vue'
import { useDependenciesStore } from '../../stores/dependencies.js'
import { impactLabels, nodeLabels, relationLabels, statusLabels } from '../../utils/dependency.js'
import { localDate } from '../../utils/project.js'

const route = useRoute()
const store = useDependenciesStore()
const context = useReportContext()
const tab = ref('graph')
const source = ref('')
const target = ref('')
const pathRelation = ref('')
const includeCandidate = ref(false)
const keyword = ref('')
const rememberedPathNodes = ref({})
const depth = ref(10)
const resultType = ref('')
const direction = ref(false)
const certainty = ref('')
const filters = store.filters
const data = store.data
const tabs = { graph: '关系图', impact: '影响范围', paths: '依赖路径', cycles: '循环依赖' }
const counters = { total_nodes: '节点', total_edges: '关系', resolved_edges: '已解析',
  candidate_edges: '候选', unresolved_edges: '未解析', external_edges: '外部',
  circular_dependency_groups: '循环导入' }
const impact = computed(() => data.impact?.sides?.[filters.side] || data.impact || data.change?.sides?.[filters.side])
const changed = computed(() => (data.change?.changed || []).filter((row) => row.side === filters.side))
const analysisId = computed(() => route.params.dependencyId)
const pathChoices = computed(() => {
  const choices = new Map((data.nodes?.items || []).map((item) => [item.node_key, item]))
  for (const key of [source.value, target.value]) {
    if (key && !choices.has(key) && rememberedPathNodes.value[key]) {
      choices.set(key, rememberedPathNodes.value[key])
    }
  }
  return [...choices.values()]
})

watch(() => [analysisId.value, route.query.impact], async ([id, saved], _, onCleanup) => {
  if (!id) return
  let active = true
  onCleanup(() => { active = false })
  tab.value = saved ? 'impact' : 'graph'
  source.value = target.value = keyword.value = ''
  rememberedPathNodes.value = {}
  await store.open(id)
  if (active && String(store.current?.id) === id) {
    context.select(store.current.project_id, store.current.project_name)
    context.setComparison(store.current.comparison_id,store.current.base_commit_sha,store.current.commit_sha)
  }
  if (active && saved && /^\d+$/.test(saved) && String(store.current?.id) === id) store.historyDetail(saved)
}, { immediate: true })

function changeSide() {
  source.value = target.value = keyword.value = ''
  rememberedPathNodes.value = {}
  store.sideChanged()
}
function focus(node) {
  tab.value = 'graph'
  store.chooseNode(node)
}
function expand(node) {
  filters.file_path = node.file_path || ''
  filters.node_type = ''
  filters.node_key = ''
  store.loadGraph()
}
function subgraph(node) {
  filters.node_key = node.node_key
  filters.node_type = filters.file_path = ''
  store.loadGraph()
}
function showImpact(node, direct) {
  tab.value = 'impact'
  store.analyze(node, direct, depth.value, resultType.value)
}
function neighbors(incoming, page = 1) {
  direction.value = incoming
  store.neighbors(incoming, certainty.value, page)
}
function findPath() {
  if (!source.value || !target.value) return
  store.paths({ source_node_key: source.value, target_node_key: target.value,
    relations: pathRelation.value ? [pathRelation.value] : undefined,
    include_candidate: includeCandidate.value, max_depth: depth.value, max_paths: 5 })
}
function rememberNode(key) {
  const node = data.nodes?.items.find((item) => item.node_key === key)
  if (node) rememberedPathNodes.value[key] = node
}
</script>

<template>
  <template v-if="!analysisId">
    <RouterLink class="project-back project-link" to="/dashboard">返回工作台</RouterLink>
    <PageHeader title="依赖影响分析" />
    <DependencyHistory :project="numericContext(route.query.project)" />
  </template>
  <template v-else>
    <RouterLink v-if="store.current" class="project-back project-link" :to="`/structures/${store.current.structure_analysis_id}`">返回代码结构分析</RouterLink>
    <PageHeader title="依赖影响分析" :description="store.current?.project_name" />
    <p v-if="store.loading.analysis" role="status">正在读取依赖分析…</p>
    <p v-if="store.errors.analysis" role="alert" class="git-error">{{ store.errors.analysis }}</p>
    <template v-if="store.current">
      <section class="panel git-workspace" aria-label="依赖统计">
        <div class="git-inline dependency-header">
          <StatusTag :status="store.current.status" />
          <label class="dependency-field">分析版本
            <select v-model="filters.side" @change="changeSide">
              <option value="target">目标</option><option v-if="store.current.base_commit_sha" value="base">基准</option>
            </select>
          </label>
          <code :title="filters.side === 'target' ? store.current.analysis_options.target_sha || store.current.commit_sha : store.current.base_commit_sha">
            {{ (filters.side === 'target' ? store.current.analysis_options.target_sha || store.current.commit_sha : store.current.base_commit_sha)?.slice(0, 12) }}
          </code>
          <time>{{ localDate(store.current.created_at) }}</time>
        </div>
        <dl v-if="store.statistics" class="git-stats">
          <div v-for="(label, key) in counters" :key="key"><dt>{{ label }}</dt><dd>{{ store.statistics[key] }}</dd></div>
        </dl>
        <p v-if="store.statistics" class="git-muted">已有符号覆盖 {{ store.statistics.covered_files }} / {{ store.statistics.known_files }} 个历史 Python 文件。</p>
        <p v-for="warning in store.current.warnings" :key="warning" class="git-error">{{ warning }}</p>
      </section>
      <nav class="dependency-tabs" aria-label="依赖分析视图">
        <button v-for="(label, key) in tabs" :key="key" type="button" :aria-current="tab === key ? 'page' : undefined" @click="tab = key">{{ label }}</button>
      </nav>
      <div v-if="tab === 'graph'" class="dependency-layout">
        <section class="panel git-workspace" aria-label="关系图">
          <h2>关系图</h2>
          <form class="dependency-tools" @submit.prevent="store.loadGraph()">
            <label class="dependency-field">节点类型<select v-model="filters.node_type">
              <option value="">全部</option><option v-for="(label, key) in nodeLabels" :key="key" :value="key">{{ label }}</option>
            </select></label>
            <label class="dependency-field">关系类型<select v-model="filters.edge_type">
              <option value="">全部</option><option v-for="(label, key) in relationLabels" :key="key" :value="key">{{ label }}</option>
            </select></label>
            <label class="dependency-field">解析状态<select v-model="filters.resolution_status">
              <option value="">全部</option><option v-for="(label, key) in statusLabels" :key="key" :value="key">{{ label }}</option>
            </select></label>
            <label class="dependency-field">文件路径<input v-model="filters.file_path" maxlength="255"></label>
            <ElButton native-type="submit" size="small">筛选关系图</ElButton>
            <ElButton v-if="filters.node_key" size="small" @click="filters.node_key = ''; store.loadGraph()">退出邻居图</ElButton>
          </form>
          <p v-if="store.loading.graph" role="status">正在读取图数据…</p>
          <p v-else-if="store.errors.graph" role="alert" class="git-error">{{ store.errors.graph }}</p>
          <p v-else-if="!store.graphNodes.length" class="git-muted">当前筛选没有节点。</p>
          <DependencyGraph v-else :nodes="store.graphNodes" :edges="store.graphEdges"
            :selected="store.selectedNode?.node_key" @node="store.chooseNode" @edge="store.chooseEdge" />
          <div v-if="data.graph?.truncated" class="git-pagination">
            <span>本页 {{ data.graph.nodes.length }} / {{ data.graph.total_nodes }} 个节点</span>
            <ElButton size="small" :disabled="data.graph.page === 1" @click="store.loadGraph(data.graph.page - 1)">上一页</ElButton>
            <ElButton size="small" :disabled="data.graph.page * data.graph.page_size >= data.graph.total_nodes" @click="store.loadGraph(data.graph.page + 1)">下一页</ElButton>
          </div>
        </section>
        <section class="panel git-workspace" aria-label="关系详情">
          <template v-if="store.selectedNode">
            <h2>节点详情</h2>
            <p><code>{{ store.selectedNode.qualified_name }}</code> · {{ nodeLabels[store.selectedNode.node_type] }}</p>
            <p class="git-muted">{{ store.selectedNode.file_path || '命名空间' }}<template v-if="store.selectedNode.metadata.start_line">:{{ store.selectedNode.metadata.start_line }}</template></p>
            <div class="dependency-tools">
              <ElButton v-if="store.selectedNode.node_type === 'module' && store.selectedNode.file_path" size="small" @click="expand(store.selectedNode)">展开文件内符号</ElButton>
              <ElButton size="small" @click="subgraph(store.selectedNode)">查看邻居图</ElButton>
            </div>
            <div class="dependency-tools">
              <label class="dependency-field">相邻关系状态<select v-model="certainty">
                <option value="">已解析</option><option v-for="key in ['candidate','unresolved','external']" :key="key" :value="key">{{ statusLabels[key] }}</option>
              </select></label>
              <ElButton size="small" @click="neighbors(false)">直接依赖</ElButton>
              <ElButton size="small" @click="neighbors(true)">直接使用方</ElButton>
            </div>
            <div class="dependency-tools">
              <label class="dependency-field">传播深度<input v-model.number="depth" type="number" min="1" max="40"></label>
              <label class="dependency-field">影响节点类型<select v-model="resultType">
                <option value="">全部</option><option v-for="(label,key) in nodeLabels" :key="key" :value="key">{{ label }}</option>
              </select></label>
              <ElButton size="small" @click="showImpact(store.selectedNode, true)">分析直接影响</ElButton>
              <ElButton size="small" @click="showImpact(store.selectedNode, false)">分析传递影响</ElButton>
            </div>
            <p v-if="store.loading.relations" role="status">正在读取相邻关系…</p>
            <p v-else-if="store.errors.relations" role="alert" class="git-error">{{ store.errors.relations }}</p>
            <template v-else-if="data.relations">
              <h3>{{ direction ? '直接使用方' : '直接依赖' }}</h3>
              <p v-if="!data.relations.items.length" class="git-muted">没有匹配的相邻关系。</p>
              <ul class="dependency-evidence"><li v-for="entry in data.relations.items" :key="entry.id">
                <button type="button" class="dependency-link" @click="store.chooseEdge(entry)">{{ entry.node?.qualified_name || statusLabels[entry.resolution_status] }}</button>
                <DependencyEvidence :edges="[entry]" />
              </li></ul>
              <div v-if="data.relations.total > data.relations.page_size" class="git-pagination">
                <ElButton size="small" :disabled="data.relations.page === 1" @click="neighbors(direction, data.relations.page - 1)">上一页</ElButton>
                <ElButton size="small" :disabled="data.relations.page * data.relations.page_size >= data.relations.total" @click="neighbors(direction, data.relations.page + 1)">下一页</ElButton>
              </div>
            </template>
          </template>
          <template v-else-if="store.selectedEdge">
            <h2>边证据</h2><DependencyEvidence :edges="[store.selectedEdge]" />
            <p class="git-muted">来源 {{ store.selectedEdge.source_file }}</p>
          </template>
          <template v-else><h2>关系详情</h2><p class="git-muted">选择节点或关系，查看它的依赖和源码证据。</p></template>
        </section>
      </div>
      <section v-else-if="tab === 'impact'" class="panel git-workspace" aria-label="静态依赖影响范围">
        <h2>静态依赖影响范围</h2>
        <p v-if="data.change?.unknown_changes" class="git-muted">{{ data.change.unknown_changes }} 条符号变化缺少可靠的版本或节点对应。</p>
        <div v-if="changed.length" class="dependency-graph-list">
          <h3>变更节点（{{ data.change.changed_totals[filters.side] || 0 }}）</h3>
          <ul><li v-for="row in changed" :key="row.node.node_key">
            <button class="dependency-link" type="button" @click="focus(row.node)">{{ row.node.qualified_name }}</button>
            <span>{{ { added: '新增', deleted: '删除', modified: '修改', renamed: '重命名候选', unknown: '未知' }[row.change_type] }}</span>
            <RouterLink v-if="row.evidence?.length" class="project-link" :to="{ path: `/changes/${store.current.comparison_id}`,
              query: { file: row.evidence[0].file_id, side: row.evidence[0].side, line: row.evidence[0].line_number } }">Git 证据</RouterLink>
          </li></ul>
        </div>
        <p v-if="store.loading.impact || store.loading.change" role="status">正在读取影响范围…</p>
        <p v-if="store.errors.impact || store.errors.change" role="alert" class="git-error">{{ store.errors.impact || store.errors.change }}</p>
        <template v-else-if="impact">
          <h3>{{ data.impact ? impactLabels[data.impact.impact_type] : '本次变更影响' }}
            <small v-if="data.impact?.side">（{{ data.impact.side === 'base' ? '基准' : '目标' }}）</small>
          </h3>
          <ImpactSummary :result="impact" :unknown="data.impact?.unresolved_edges ?? store.statistics?.unresolved_edges ?? 0" @node="focus" />
        </template>
        <details v-if="data.history?.items.length" class="dependency-graph-list">
          <summary>影响分析历史（{{ data.history.total }}）</summary>
          <ul><li v-for="row in data.history.items" :key="row.id">
            <button class="dependency-link" type="button" @click="store.historyDetail(row.id)">{{ impactLabels[row.impact_type] }} #{{ row.id }}</button>
            <time>{{ localDate(row.created_at) }}</time>
          </li></ul>
          <div v-if="data.history.total > data.history.page_size" class="git-pagination">
            <ElButton size="small" :disabled="data.history.page === 1" @click="store.loadHistory(data.history.page - 1)">上一页</ElButton>
            <ElButton size="small" :disabled="data.history.page * data.history.page_size >= data.history.total" @click="store.loadHistory(data.history.page + 1)">下一页</ElButton>
          </div>
        </details>
      </section>
      <section v-else-if="tab === 'paths'" class="panel git-workspace" aria-label="依赖路径">
        <h2>最短依赖路径</h2>
        <form class="dependency-tools" @submit.prevent="store.loadNodes(1, keyword.trim())">
          <label class="dependency-field">搜索路径节点<input v-model="keyword" maxlength="120"></label>
          <ElButton native-type="submit" size="small">搜索节点</ElButton>
          <span v-if="data.nodes">{{ data.nodes.items.length }} / {{ data.nodes.total }} 个节点</span>
        </form>
        <p v-if="store.errors.nodes" role="alert" class="git-error">{{ store.errors.nodes }}</p>
        <form class="dependency-tools" @submit.prevent="findPath">
          <label class="dependency-field">起点<select v-model="source" aria-label="起点" @change="rememberNode(source)">
            <option value="">请选择</option><option v-for="node in pathChoices" :key="node.node_key" :value="node.node_key">{{ node.qualified_name }} · {{ node.file_path }}</option>
          </select></label>
          <label class="dependency-field">终点<select v-model="target" aria-label="终点" @change="rememberNode(target)">
            <option value="">请选择</option><option v-for="node in pathChoices" :key="node.node_key" :value="node.node_key">{{ node.qualified_name }} · {{ node.file_path }}</option>
          </select></label>
          <label class="dependency-field">路径关系<select v-model="pathRelation">
            <option value="">全部</option><option v-for="(label,key) in relationLabels" :key="key" :value="key">{{ label }}</option>
          </select></label>
          <label><input v-model="includeCandidate" type="checkbox">包含候选</label>
          <label class="dependency-field">路径长度上限<input v-model.number="depth" type="number" min="1" max="40"></label>
          <ElButton native-type="submit" size="small" :disabled="!source || !target" :loading="store.loading.paths">查询路径</ElButton>
        </form>
        <p v-if="store.errors.paths" role="alert" class="git-error">{{ store.errors.paths }}</p>
        <p v-if="data.paths && !data.paths.found" role="status">在当前条件和深度内没有可达路径。</p>
        <ol v-if="data.paths?.found" class="dependency-impact-list">
          <li v-for="(path, index) in data.paths.paths" :key="index">
            <p><code>{{ path.nodes.map((node) => node.qualified_name).join(' → ') }}</code> · {{ path.depth }} 步 · {{ statusLabels[path.resolution_status] }}</p>
            <DependencyEvidence :edges="path.evidence" />
          </li>
        </ol>
      </section>
      <section v-else class="panel git-workspace" aria-label="循环依赖">
        <h2>循环依赖</h2>
        <p v-if="store.loading.cycles" role="status">正在读取循环组…</p>
        <p v-else-if="store.errors.cycles" role="alert" class="git-error">{{ store.errors.cycles }}</p>
        <p v-else-if="!data.cycles?.items.length" class="git-muted">当前快照未发现循环关系。</p>
        <ol v-else class="dependency-impact-list">
          <li v-for="(group, index) in data.cycles.items" :key="index">
            <h3>{{ group.edge_type === 'IMPORT' ? '模块循环导入' : '符号循环调用' }} · {{ statusLabels[group.resolution_status] }}</h3>
            <p><code>{{ group.members.map((node) => node.qualified_name).join(' · ') }}</code></p>
            <p class="git-muted">{{ group.member_count }} 个成员<span v-if="group.truncated"> · 已截断</span></p>
            <p><code>{{ group.path_names.join(' → ') }}</code></p>
            <DependencyEvidence :edges="group.evidence" />
          </li>
        </ol>
        <div v-if="data.cycles?.total > data.cycles?.page_size" class="git-pagination">
          <ElButton size="small" :disabled="data.cycles.page === 1" @click="store.loadCycles(data.cycles.page - 1)">上一页</ElButton>
          <ElButton size="small" :disabled="data.cycles.page * data.cycles.page_size >= data.cycles.total" @click="store.loadCycles(data.cycles.page + 1)">下一页</ElButton>
        </div>
      </section>
    </template>
  </template>
</template>
