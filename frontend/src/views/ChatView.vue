<template>
  <div class="chat-view">
    <header class="chat-header">
      <h2>聊天机器人</h2>
      <label class="agent-toggle">
        <input v-model="useAgent" type="checkbox" />
        Agent 模式（联网搜索）
      </label>
    </header>

    <div ref="messagesBox" class="messages">
      <p v-if="!messages.length" class="empty">开始一段对话吧。</p>
      <div v-for="(m, i) in messages" :key="i" :class="['bubble', m.role]">
        <div class="bubble-role">{{ m.role === 'user' ? '我' : '助手' }}</div>
        <div class="bubble-content">{{ m.content }}</div>
      </div>
      <p v-if="loading" class="hint">正在输入…</p>
      <p v-if="error" class="error">{{ error }}</p>
    </div>

    <aside v-if="steps.length || sources.length" class="agent-panel">
      <div v-if="steps.length">
        <h3>工具步骤</h3>
        <ol>
          <li v-for="(s, i) in steps" :key="i">
            {{ s.tool }} · {{ s.query }}（{{ s.results }} 条结果）
          </li>
        </ol>
      </div>
      <div v-if="sources.length">
        <h3>参考来源</h3>
        <ul>
          <li v-for="(src, i) in sources" :key="i">
            <a :href="src.url" target="_blank" rel="noopener noreferrer">
              {{ src.title || src.url }}
            </a>
          </li>
        </ul>
      </div>
    </aside>

    <form class="input-bar" @submit.prevent="onSend">
      <input
        v-model.trim="draft"
        type="text"
        placeholder="输入消息…"
        :disabled="loading"
      />
      <button type="submit" :disabled="loading || !draft">发送</button>
    </form>
  </div>
</template>

<script setup>
import { ref, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useChatStore } from '../stores/chat'

const route = useRoute()
const store = useChatStore()

const { messages, loading, error, steps, sources } = storeToRefs(store)

const draft = ref('')
const useAgent = ref(false)
const messagesBox = ref(null)

// 路由切换到某个会话时，加载对应历史
watch(
  () => route.params.sessionId,
  (id) => {
    if (id) store.loadMessages(id)
  },
  { immediate: true },
)

// 新消息到来后滚动到底部
watch(
  () => store.messages,
  async () => {
    await nextTick()
    if (messagesBox.value) {
      messagesBox.value.scrollTop = messagesBox.value.scrollHeight
    }
  },
)

async function onSend() {
  if (!draft.value) return
  await store.send(draft.value, useAgent.value)
  draft.value = ''
}
</script>

<style scoped>
.chat-view {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 720px;
  margin: 0 auto;
  padding: 16px;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.agent-toggle {
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.messages {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-height: 320px;
  max-height: 55vh;
  overflow-y: auto;
  padding: 12px;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  background: #f9fafb;
}

.empty,
.hint,
.error {
  color: #6b7280;
  margin: 0;
}

.error {
  color: #dc2626;
}

.bubble {
  max-width: 75%;
  padding: 8px 12px;
  border-radius: 12px;
}

.bubble.user {
  align-self: flex-end;
  background: #2563eb;
  color: #fff;
}

.bubble.assistant {
  align-self: flex-start;
  background: #fff;
  border: 1px solid #e5e7eb;
}

.bubble-role {
  font-size: 12px;
  opacity: 0.8;
  margin-bottom: 4px;
}

.bubble-content {
  white-space: pre-wrap;
  line-height: 1.5;
}

.agent-panel {
  padding: 12px;
  border: 1px dashed #93c5fd;
  border-radius: 12px;
  background: #eff6ff;
  font-size: 14px;
}

.agent-panel h3 {
  margin: 0 0 6px;
  font-size: 14px;
}

.agent-panel a {
  color: #2563eb;
}

.input-bar {
  display: flex;
  gap: 8px;
}

.input-bar input {
  flex: 1;
  padding: 10px 12px;
  border: 1px solid #d1d5db;
  border-radius: 10px;
  font-size: 14px;
}

.input-bar button {
  padding: 10px 18px;
  border: none;
  border-radius: 10px;
  background: #2563eb;
  color: #fff;
  cursor: pointer;
}

.input-bar button:disabled {
  background: #93c5fd;
  cursor: not-allowed;
}
</style>
