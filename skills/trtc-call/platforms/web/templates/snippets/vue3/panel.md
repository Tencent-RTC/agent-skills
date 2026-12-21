# CallPanel.vue

@trtc/calls-uikit-vue@4.7.1 · 按[开发环境隔离](../../../playbooks/dev-only.md)加载，仅在明确选择 quick-test 后使用，按需删去未选择的按钮，采用宿主表单和按钮样式，不作为官方 Demo 或业务默认界面，本地模式必须保留常驻警告，正式业务接入不复制调试面板。将[双语文案和操作列表](../quick-test.ts)与 call.ts 放在同一目录。仅保留所需 actions 条目，保留两种语言的警告。没有设计系统时将[调试样式](../quick-test.css)复制到同级并保留样式导入。使用宿主组件时移除该导入。根组件已有挂载时省略重复部分。

```vue
<script setup lang="ts">
import './quick-test.css'
import { accountLabel, actions, hasGroup, copy, type Message } from './quick-test'
import { computed, ref } from 'vue'
import { TUICallKit } from '@trtc/calls-uikit-vue'
import { login, logout, dial, RecipientError, type Identity } from './call'
const lang = ref<'en' | 'zh'>('en')
const t = computed(() => copy[lang.value])
const props = defineProps<{ getIdentity: () => Promise<Identity> }>()
const me = ref(''), ids = ref(''), message = ref<Message>(''), pending = ref(false)
async function run(task: () => Promise<void>) {
  if (pending.value) return
  pending.value = true
  message.value = ''
  try { await task() }
  catch (error) { message.value = error instanceof RecipientError ? error.code : 'failed' }
  finally { pending.value = false }
}
async function toggle() {
  if (me.value) { await logout(); me.value = ''; return }
  const identity = await props.getIdentity()
  await login(identity)
  me.value = identity.userID
}
</script>
<template>
  <TUICallKit style="position: fixed; inset: 0; margin: auto; width: 100%; max-width: 950px; height: 100%; z-index: 1000" />
  <section class="trtc-quick-test" :lang="lang">
    <div class="test-heading">
      <h2>{{ t.title }}</h2>
      <label class="trtc-language" lang="en">
        <span aria-hidden="true">Language</span>
        <select aria-label="Language" v-model="lang">
          <option value="en" lang="en">English</option>
          <option value="zh" lang="zh">中文</option>
        </select>
      </label>
    </div>
    <p role="note" data-call-test-warning="true">{{ t.warning }}</p>
    <fieldset :disabled="pending">
      <div class="test-account">
        <div v-if="me"><strong>{{ accountLabel(me, t) }}</strong><small>ID: <bdi>{{ me }}</bdi></small></div>
        <button type="button" @click="run(toggle)">{{ me ? t.logout : t.login }}</button>
      </div>
      <template v-if="me">
        <p>{{ hasGroup ? t.hint : t.singleHint }}</p>
        <input :aria-label="t.label" v-model="ids" :placeholder="hasGroup ? t.placeholder : t.singlePlaceholder" />
        <button type="button" v-for="action in actions" :key="action.key"
          @click="run(() => dial(ids.split(/[,，]/), action.video, action.group))">{{ t[action.key] }}</button>
      </template>
      <output aria-live="polite">{{ message ? t.errors[message] : '' }}</output>
    </fieldset>
  </section>
</template>
```
