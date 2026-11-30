<script setup>
defineProps({ before: Object, after: Object, details: { type: Object, required: true } })
const labels = { kind: '参数类别', default: '默认值', annotation: '类型注解',
  order: '顺序', type_comment: '类型注释' }
</script>

<template>
  <section v-if="before || after" class="structure-section" aria-label="签名比较">
    <h3>签名比较</h3>
    <dl class="structure-signatures">
      <div><dt>基准</dt><dd><code>{{ before?.display || '无签名' }}</code></dd></div>
      <div><dt>目标</dt><dd><code>{{ after?.display || '无签名' }}</code></dd></div>
    </dl>
    <ul v-if="details.signature_changed" class="structure-list">
      <li v-for="param in details.added_parameters" :key="'add-' + param.name">
        新增参数 <code>{{ param.name }}</code>
        <span v-if="param.default === null && !param.kind.startsWith('var_')"> · 必填</span>
      </li>
      <li v-for="param in details.removed_parameters" :key="'remove-' + param.name">
        删除参数 <code>{{ param.name }}</code>
      </li>
      <li v-for="param in details.modified_parameters" :key="param.name">
        <code>{{ param.name }}</code> · {{ param.fields.map((field) => labels[field]).join('、') }}
        <dl v-if="param.fields.includes('default') || param.fields.includes('annotation')" class="structure-values">
          <div v-if="param.fields.includes('default')"><dt>默认值</dt><dd><code>{{ param.old.default ?? '无' }} → {{ param.new.default ?? '无' }}</code></dd></div>
          <div v-if="param.fields.includes('annotation')"><dt>注解</dt><dd><code>{{ param.old.annotation ?? '无' }} → {{ param.new.annotation ?? '无' }}</code></dd></div>
        </dl>
      </li>
      <li v-if="details.parameter_order_changed">参数顺序变化</li>
      <li v-if="details.returns_changed">返回注解 <code>{{ before?.returns ?? '无' }} → {{ after?.returns ?? '无' }}</code></li>
      <li v-if="details.async_changed">同步 / 异步定义变化</li>
    </ul>
  </section>
</template>
